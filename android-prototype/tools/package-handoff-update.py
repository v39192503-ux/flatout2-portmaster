#!/usr/bin/env python3
"""Assemble a private FlatOut 2 update APK from the verified v0.7.1 handoff.

This tool does not sign, install, or interpret the engine's gameplay behavior.
"""
import argparse
import hashlib
import json
import mmap
from pathlib import Path, PurePosixPath
import struct
import sys
import tarfile
import zipfile
import zlib

MAX32 = 0xffffffff
zipfile.ZIP64_LIMIT = MAX32
CHUNK = 1024 * 1024
RECOVERY_SHA256 = 'd9b6f3fb4081c293211ddb2ce46630d8024ad5b1d6155ac78a383b05ffae2481'
CERT = '280d9fc01f919a3bd0f0309a4207bf8748941eac281c30450a1815801f58712c'
VERSIONS = {'0.7.2': 18, '0.7.3': 19, '0.7.4': 20, '0.7.5': 21, '0.7.6': 22,
            '0.7.7': 23, '0.7.8': 24, '0.7.9': 25, '0.7.10': 26, '0.7.11': 27,
            '0.7.12': 28, '0.7.13': 29, '0.7.14': 30, '0.7.15': 31, '0.7.16': 32,
            '0.7.17': 33, '0.7.18': 34, '0.7.19': 35, '0.7.20': 36, '0.7.21': 37,
            '0.7.22': 38, '0.7.23': 39, '0.7.24': 40, '0.7.25': 41, '0.7.26': 42, '0.7.27': 43,
            '0.7.28': 44, '0.7.29': 45}
UC_GENERATED_SHA256 = 'c9f5693f2ac9bb850debcddf4a1102949c4e6bcc28cab465401e6f150aa19ae8'
UC_VEHICLE_GENERATED_SHA256 = '1a6309e8b0e3842570a34ac7b7b42271ecf1f304882d92a0fa8c08385d6b11f5'
UC_TUNING_GENERATED_SHA256 = '0cd705f07b01a3cafd83fc87c4e25173cc51c6f21ef3ffabec84dd4ab6107747'
AI_DRIVING_GENERATED_SHA256 = '5114f5b12e0c61253347e9152bdf6de4e144bd74b7be40854e65f35d45d2a323'
TURBO_GENERATED_SHA256 = '3b85b4abb8ea8f0d2eeae4696f0611f1da91dc6a489cc1580e0b8fa21f85c406'
V0726_GENERATED_SHA256 = '7e77b8cb79e1316fc06336886d713d8bf945c1ec3a185cc85996a0a9a8e2d663'
V0727_GENERATED_SHA256 = '62b344377f63f1d18dbf99123d1df454ee678ba33f4a9109fb1799a1c3bd80ce'
V0728_GENERATED_SHA256 = 'f83a4e98527f82fd6625c19124a6493e402e29c36d109e3af1fbe9d5f171f2b4'
CAREER_ASSET = 'assets/career/patch1.bfs'


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def patch_manifest(original, version="0.7.2"):
    """Update package version fields in the exact handoff manifest."""
    expected = 'e4b96009f07fcc794720873c436a85b184048f628af309c5c1dec621a4db1e4c'
    if hashlib.sha256(original).hexdigest() != expected:
        raise ValueError('Unexpected FlatOut 2 binary manifest')
    updated = bytearray(original)
    if version not in VERSIONS:
        raise ValueError('Unsupported version')
    code_offset = 1712
    if len(version) == 5:
        # The original UTF-16 name entry has five characters.
        updated[878] = ord(version[-1])
        changes = [878, code_offset]
    else:
        # Append the longer UTF-16 entry to the string pool and point the
        # existing versionName index to it. Attribute indices stay identical.
        chunk = 8
        _, header, size, count, styles, flags, strings, styles_start = struct.unpack_from(
            '<HHIIIIII', original, chunk)
        if styles or flags or styles_start:
            raise ValueError('Unexpected manifest string-pool layout')
        start = chunk + strings
        offset_slots = range(chunk + header, chunk + header + 4 * count, 4)
        slot, = (position for position in offset_slots
                 if start + struct.unpack_from('<I', original, position)[0] == 868)
        entry = struct.pack('<H', len(version)) + version.encode('utf-16le') + b'\0\0'
        entry += bytes(-len(entry) % 4)
        end = chunk + size
        struct.pack_into('<I', updated, slot, end - start)
        updated[end:end] = entry
        struct.pack_into('<I', updated, chunk + 4, size + len(entry))
        struct.pack_into('<I', updated, 4, len(updated))
        code_offset += len(entry)
        changes = [4, chunk + 4, slot, end, code_offset]
    updated[code_offset] = VERSIONS[version]
    return bytes(updated), changes


def entry_name(path):
    if not path.startswith('FlatOut2/'):
        return None
    p = path[len('FlatOut2/'):]
    if p.startswith('apk-resources/'):
        return p[len('apk-resources/'):]
    if p.startswith('app/assets/'):
        return p[len('app/'):]
    if p.startswith('app/jniLibs/'):
        return 'lib/' + p[len('app/jniLibs/'):]
    return None


def validate_hud_update(operations, generated, root, dex, live_order, timer_operations):
    hud_draw_units = {f'recomp_{i:04d}.c' for i in range(344, 360)}
    settings = {
        'race-standings-v076': ([11, 21, 21, 21], {f'recomp_{i:04d}.c' for i in range(365, 368)}),
        'opponent-wreck-center-v076': ([31, 31, 1], hud_draw_units | {'recomp_0567.c'}),
        'lap-time-popup-v076': ([31, 31], hud_draw_units),
    }
    if live_order:
        settings['live-standings-v077'] = ([21, 21, 21], settings['race-standings-v076'][1])
    if len(operations) != len(settings) or {row['operation'] for row in operations} != settings.keys():
        raise ValueError('Missing or duplicate HUD update operations')
    files = {row['path']: row for row in generated['files']}
    final_hashes = {}
    for row in operations:
        copies, names = settings[row['operation']]
        units = row['files']
        if row['copies'] != copies or len(units) != len(names) or {u['path'] for u in units} != names:
            raise ValueError('Unexpected HUD update scope')
        for unit in units:
            name = unit['path']
            if name in final_hashes and unit['before'] != final_hashes[name]:
                raise ValueError('HUD source stages do not match: ' + name)
            final_hashes[name] = unit['after']
    for timer in timer_operations:
        units = timer['files']
        expected = {f'recomp_{i:04d}.c' for i in range(344, 361)} | {'recomp_0362.c'}
        if (not timer['applied'] or len(units) != len(expected)
                or {u['path'] for u in units} != expected
                or sum(u['function_copies'] for u in units) != 43):
            raise ValueError('Unexpected Derby timer sources')
        for unit in units:
            name = unit['path']
            if name in final_hashes and unit['before_sha256'] != final_hashes[name]:
                raise ValueError('Derby timer does not follow the verified HUD edits: ' + name)
            final_hashes[name] = unit['after_sha256']
    for name, identity in final_hashes.items():
        path = root / name
        if identity != sha(path) or files[name]['sha256'] != identity or files[name]['bytes'] != path.stat().st_size:
            raise ValueError('HUD source and manifest differ: ' + name)
    if (len(dex) < 112 or not dex.startswith(b'dex\n') or dex[7] != 0
            or struct.unpack_from('<II', dex, 32) != (len(dex), 112)
            or struct.unpack_from('<I', dex, 8)[0] != zlib.adler32(dex[12:])
            or hashlib.sha1(dex[32:]).digest() != dex[12:32]
            or b'Lflatout/com/ControlsLayout;\0' not in dex or b'RIVALS\0' not in dex):
        raise ValueError('Invalid DEX or missing rivals controls')
    profile = {'columns': 4, 'rows': 2, 'order': 'column-major', 'background': False,
            'opponent_wreck_centered': True, 'lap_time_scale': 0.7, 'lap_time_below_standings': True,
            'controls_dex_sha256': hashlib.sha256(dex).hexdigest()}
    if live_order:
        operation, = (row for row in operations if row['operation'] == 'live-standings-v077')
        if operation['order'] != 'stock-standings':
            raise ValueError('Unexpected live standings order')
        profile['live_order'] = 'stock-standings'
    return profile


def validate_opponent_balance(generated, root, version_code, ai_unit_stages):
    operations = [row for row in generated['postprocessing'] if row['operation'] == 'opponent-balance-v078']
    if len(operations) != (version_code >= 24):
        raise ValueError('The opponent balance operation requires v0.7.8')
    if not operations:
        return None
    ai, = operations
    source = root / 'recomp_0010.c'
    row, = (entry for entry in generated['files'] if entry['path'] == source.name)
    changes = json.dumps(ai['changes'], sort_keys=True, separators=(',', ':')).encode()
    expected_source = 'e29fe3ff9944feb49f0d86770badca6385a42ca4c8df41b6556aeddeb73ecfee'
    final_source = expected_source
    for stage in ai_unit_stages:
        edit = stage[source.name]
        if edit['before_sha256'] != final_source:
            raise ValueError('Career AI tuning must follow the verified opponent balance')
        final_source = edit['after_sha256']
    if (ai['unit'] != source.name or ai['site'] != '0x004092AB' or ai['classes'] != [0, 1, 2]
            or hashlib.sha256(changes).hexdigest() != 'e5f7d5a6057b7095cc18654aeff393777fb4ff85cd2f430beee521aff6661a76'
            or ai['before_sha256'] != '64569270248e7ebea2dbd386f2d2e658397373a0efeb547e4d95f1084168c577'
            or ai['after_sha256'] != expected_source or row['sha256'] != final_source
            or sha(source) != final_source or row['bytes'] != source.stat().st_size):
        raise ValueError('Wrong opponent balance scope or generated source')
    return {key: ai[key] for key in ('site', 'classes', 'changes')}


def validate_road_pole_tuning(tuning):
    expected_units = {
        'recomp_0708.c': '0ad618a2b12cb91b8bde235c89aed5deab212ebdc74a6184db2c0b3b83558f8d',
        'recomp_0043.c': '4f67c3c7c0539748bf5e4da9c05060f01ef90968068532af2e881c7eed44fbca',
    }
    units = tuning['units']
    if (len(units) != len(expected_units)
            or {edit['unit']: edit['after_sha256'] for edit in units} != expected_units
            or tuning['final_mass_site'] != '0x00591119'
            or tuning['other_effective_mass_multiplier'] != 0.90
            or tuning['changed_restitution_multiplier'] != 0.90
            or tuning['accepted_vehicle_damage_multiplier'] != 1.17
            or tuning['mass_overrides'] != {'metal_lightpole': 12000, 'wood_electricpole': 15000,
                                           'wood_electricpole_new': 15000, 'wood_Desert_Electricpole': 15000}):
        raise ValueError('Wrong road pole tuning scope or generated source')
    return {edit['unit']: edit for edit in units}


def validate_downtown_pole_mass(mass):
    profiles = json.dumps(mass['mass_profiles'], sort_keys=True, separators=(',', ':')).encode()
    if (mass['unit'] != 'recomp_0708.c'
            or mass['after_sha256'] != '6557574e47cb6b003e2ac8b1407176d62d7dda04bbfc1133e54a7329ff46114e'
            or mass['final_mass_site'] != '0x00591119'
            or mass['source_mod_sha256'] != 'f2103e1e2b8af1b78aca0b3a0a3bce5ef135558cadc9ef8ff4d40bf30d112211'
            or mass['pre_mod_baseline'] != 'v0.7.4'
            or mass['mass_increase_factor'] != 0.80
            or hashlib.sha256(profiles).hexdigest() != '23c81063449199755915b975a3bcd88dde1264e07564da70f20f36649e8fee21'):
        raise ValueError('Wrong Downtown pole mass scope or generated source')
    return {mass['unit']: mass}


def validate_downtown_pole_gains(gains):
    profiles = json.dumps(gains['mass_profiles'], sort_keys=True, separators=(',', ':')).encode()
    if (gains['unit'] != 'recomp_0708.c'
            or gains['after_sha256'] != '3bf0ecf68e5ca66543d47c766ab8985e0374edd29d974e282cce4ee73ff91098'
            or gains['final_mass_site'] != '0x00591119'
            or gains['gain_multiplier'] != 0.70
            or gains['racing_streetlight_restitution'] != 0.66
            or hashlib.sha256(profiles).hexdigest() != '78b8ec8d8fe5be9eca10a0ba3e2aa38a31eb1b7951b5af3807e4778e32ab3d38'
            or gains['restitution_profile'] != {
                'type': 'wood_electricpole_new', 'model_prefix': 'dyn_lightpoleb_',
                'pre_mod_restitution': 0.01, 'uc35_restitution': 0.99, 'restitution': 0.696,
            }):
        raise ValueError('Wrong Downtown pole gain scope or generated source')
    return {gains['unit']: gains}


def validate_downtown_mass_reduction(reduction):
    expected_body, expected_profiles, factor = {
        'downtown-pole-mass-v0712': (
            '0afc945dbef2726323f863cc025d51ef4f4d66044490ce79b481d306dfd6691d',
            'efe1d8a3e45263fdbdf4082d50e0f76e6d7796eaef82453f8b626fcb83f5f67b', 0.49,
        ),
        'downtown-pole-mass-v0713': (
            'bde0d528e50644ab55da1d578835b7a9e8152a2a93e92deb5623c72a772061b3',
            '41259c3260b16c0158ed08c84425480be7bbe18c33838b7b01d662d0a40ca566', 0.245,
        ),
    }[reduction['operation']]
    profiles = json.dumps(reduction['mass_profiles'], sort_keys=True, separators=(',', ':')).encode()
    if (reduction['unit'] != 'recomp_0708.c'
            or reduction['after_sha256'] != expected_body
            or reduction['final_mass_site'] != '0x00591119'
            or reduction['mass_gain_multiplier'] != factor
            or hashlib.sha256(profiles).hexdigest() != expected_profiles):
        raise ValueError('Wrong Downtown mass reduction or generated source')
    return {reduction['unit']: reduction}


def validate_uc_physics(path, operations, generated, expected_hash, timer_operations, object_operations):
    tail = operations + timer_operations + object_operations
    if sha(path) != expected_hash or generated['postprocessing'][-len(tail):] != tail:
        raise ValueError('Expected the exact Ultimate Carnage source stage')
    unit_stages = []
    final_edits = {}
    for operation in operations + object_operations:
        stage = {edit['unit']: edit for edit in operation['units']}
        if len(stage) != len(operation['units']):
            raise ValueError('Duplicate Ultimate Carnage source units')
        for name, edit in stage.items():
            if name in final_edits and final_edits[name]['after_sha256'] != edit['before_sha256']:
                raise ValueError('Ultimate Carnage source stages do not match: ' + name)
        final_edits.update(stage)
        unit_stages.append(stage)
    files = {row['path']: row for row in generated['files']}
    for name, edit in final_edits.items():
        source = path.parent / 'generated' / name
        if (files[name]['sha256'] != edit['after_sha256'] or files[name]['bytes'] != source.stat().st_size
                or sha(source) != edit['after_sha256']):
            raise ValueError('Wrong Ultimate Carnage generated unit: ' + name)
    return unit_stages


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--version', choices=VERSIONS, default='0.7.2')
    p.add_argument('--archive', type=Path, required=True)
    p.add_argument('--engine', type=Path, required=True)
    p.add_argument('--engine-receipt', type=Path, required=True)
    p.add_argument('--generated-manifest', type=Path, required=True)
    p.add_argument('--dex', type=Path)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--receipt', type=Path, required=True)
    args = p.parse_args()
    version_code = VERSIONS[args.version]
    hud_release = version_code >= 22
    uc_release = version_code >= 30
    uc_vehicle_release = version_code >= 31
    uc_tuning_release = version_code >= 32
    ai_driving_release = version_code >= 33
    turbo_release = version_code >= 34
    editor_release = version_code >= 35
    editor_audio_release = version_code >= 36
    editor_shapes_release = version_code >= 37
    flatout_up_release = version_code >= 38
    flatout_up_screen_release = version_code >= 39
    flatout_up_amber_release = version_code >= 40
    race_hud_chassis_release = version_code >= 41
    stunt_impact_release = version_code >= 42
    automatic_standings_release = version_code >= 43
    career_corners_release = version_code >= 44
    expanded_economy_release = version_code >= 45
    if hud_release != (args.dex is not None):
        p.error('--dex is required for the HUD update only')
    for path in (args.output, args.receipt):
        if path.exists() or path.is_symlink():
            raise ValueError('Refusing to overwrite ' + str(path))
    er = json.loads(args.engine_receipt.read_text())
    engine_hash = sha(args.engine)
    generated = json.loads(args.generated_manifest.read_text())
    uc_operations = [row for row in generated.get('postprocessing', [])
                     if row.get('operation') == 'stock-uc-physics-v0714']
    if len(uc_operations) != uc_release:
        raise ValueError('The stock Ultimate Carnage physics operation requires v0.7.14')
    uc_vehicle_operations = [row for row in generated.get('postprocessing', [])
                             if row.get('operation') == 'stock-uc-vehicles-v0715']
    if len(uc_vehicle_operations) != uc_vehicle_release:
        raise ValueError('The stock Ultimate Carnage vehicle operation requires v0.7.15')
    uc_tuning_operations = [row for row in generated.get('postprocessing', [])
                            if row.get('operation') == 'stock-uc-tuning-and-impact-v0716']
    if len(uc_tuning_operations) != uc_tuning_release:
        raise ValueError('The Ultimate Carnage tuning and impact operation requires v0.7.16')
    driving_operations = [row for row in generated.get('postprocessing', [])
                          if row.get('operation') == 'ai-driving-v0717']
    if len(driving_operations) != ai_driving_release:
        raise ValueError('The career AI driving operation requires v0.7.17')
    turbo_operations = [row for row in generated.get('postprocessing', [])
                        if row.get('operation') == 'turbo-tuning-v0718']
    if len(turbo_operations) != turbo_release:
        raise ValueError('The turbo tuning operation requires v0.7.18')
    chassis_operations = [row for row in generated['postprocessing']
                          if row.get('operation') == 'restore-stock-fo2-com-suspension-preserve-uc-mass-v0725']
    timer_operations = [row for row in generated['postprocessing']
                        if row.get('operation') == 'derby-timer-scale-0.9']
    object_operations = [row for row in generated['postprocessing']
                         if row.get('operation') == 'object-mass-minus-15-restitution-minus-7-v0725']
    impact_grade_operations = [row for row in generated['postprocessing']
                               if row.get('operation') == 'durability-hit-grades-v0726']
    player_turbo_operations = [row for row in generated['postprocessing']
                               if row.get('operation') == 'player-turbo-v0726']
    if any(len(rows) != stunt_impact_release for rows in (impact_grade_operations, player_turbo_operations)):
        raise ValueError('Durability-based hit grades and the player turbo adjustment require v0.7.26')
    if impact_grade_operations:
        hit_grades, = impact_grade_operations
        hit_grade_profile = {'basis': 'credited post-cap durability reduction per victim contact batch',
                             'threshold_percentage_points': [4, 8, 16],
                             'scope': 'local player against other cars',
                             'unchanged': ['damage', 'ejection', 'wreck events', 'Points Derby conversion']}
        if ([edit['unit'] for edit in hit_grades['units']] != ['recomp_0043.c', 'recomp_0149.c']
                or hit_grades['profile'] != hit_grade_profile):
            raise ValueError('Unexpected durability-based hit grade scope')
        player_turbo, = player_turbo_operations
        if ([edit['unit'] for edit in player_turbo['units']] != ['recomp_0087.c'] or
                player_turbo['profile'] != {'site': '0x0044184F', 'field': 'TurboAcceleration',
                                           'owner_type': 1, 'before': 0.05, 'addition': 0.03}):
            raise ValueError('Unexpected player turbo adjustment scope')
    race_contact_operations = [row for row in generated['postprocessing']
                               if row.get('operation') == 'race-ai-contact-damage-v0727']
    auto_standings_operations = [row for row in generated['postprocessing']
                                 if row.get('operation') == 'auto-standings-v0727']
    player_contact_operations = [row for row in generated['postprocessing']
                                 if row.get('operation') == 'player-contact-damage-v0727']
    career_credits_operations = [row for row in generated['postprocessing']
                                 if row.get('operation') == 'hit-grade-and-race-wreck-credits-v0727']
    release_operations = (race_contact_operations, auto_standings_operations, player_contact_operations,
                          career_credits_operations)
    if any(len(rows) != automatic_standings_release for rows in release_operations):
        raise ValueError('Automatic standings and the race/player damage adjustments require v0.7.27')
    if automatic_standings_release:
        race_contact, = race_contact_operations
        auto_standings, = auto_standings_operations
        player_contact, = player_contact_operations
        career_credits, = career_credits_operations
        race_contact_profile = {k: v for k, v in race_contact['profile'].items() if k != 'preserved'}
        standings_profile = auto_standings['profile']
        if ([edit['unit'] for edit in race_contact['units']] != ['recomp_0043.c']
                or race_contact_profile != {'site': '0x00426F11', 'event': 0, 'classes': 'all',
                                             'contact': 'distinct AI vehicles with valid participant IDs and backlinks',
                                             'positive_delta_multiplier': 0.9}):
            raise ValueError('Unexpected race AI contact damage scope')
        if ([edit['unit'] for edit in auto_standings['units']] != ['recomp_0343.c']
                or standings_profile != {'event_types': [0, 3], 'init_site': '0x004B79DD'}):
            raise ValueError('Unexpected automatic standings scope')
        if ([edit['unit'] for edit in player_contact['units']] != ['recomp_0043.c']
                or player_contact['profile']['site'] != '0x00426F11'
                or player_contact['profile']['positive_player_contact_delta_multiplier'] != 0.85):
            raise ValueError('Unexpected local-player contact damage scope')
        credits_profile = career_credits['profile']
        if ([edit['unit'] for edit in career_credits['units']] != ['recomp_0123.c']
                or credits_profile['hit_grade_credits'] != {'Whammo': 400, 'PowerHit': 600, 'BlastOut': 800}
                or credits_profile['race_and_derby_wreck_credits'] != 5000
                or (credits_profile['race_event'], credits_profile['derby_event']) != (0, 3)):
            raise ValueError('Unexpected race and Derby career credit awards')
    event_award_operations = [row for row in generated['postprocessing']
                              if row.get('operation') == 'career-event-awards-v0728']
    cup_prize_operations = [row for row in generated['postprocessing']
                            if row.get('operation') == 'career-cup-podium-prizes-v0728']
    if any(len(rows) != career_corners_release for rows in (event_award_operations, cup_prize_operations)):
        raise ValueError('The revised career event and cup awards require v0.7.28')
    if career_corners_release:
        event_awards, = event_award_operations
        cup_prizes, = cup_prize_operations
        event_award_profile = event_awards['profile']
        cup_prize_profile = cup_prizes['profile']
        per_award = event_award_profile['per_award']
        if ([edit['unit'] for edit in event_awards['units']] != ['recomp_0123.c']
                or event_award_profile['event_types'] != [0, 3]
                or per_award != {'SuperFlip': 350, 'Whammo': 300, 'PowerHit': 500,
                                 'BlastOut': 700, 'Wrecked': 1500, 'Ragdolled': 550}
                or event_award_profile['category'] != {'BestWrecker': 1000, 'BlastMaster': 600,
                                                       'FastestLap': 300, 'DareDevil': 500}):
            raise ValueError('Unexpected career event awards')
        if ([edit['unit'] for edit in cup_prizes['units']] != ['recomp_0123.c']
                or cup_prize_profile['site'] != '0x0045EB08' or cup_prize_profile['multiplier'] != 3
                or cup_prize_profile['activation'] != 'derived career archive opened by the runtime'
                or cup_prize_profile['scope'] != {'career_mode': 1, 'class_cup_limits': [8, 9, 10, 3],
                                                   'positions': [1, 2, 3]}):
            raise ValueError('Unexpected career cup prize scope')
        credits_profile = {**credits_profile,
                           'hit_grade_credits': {name: per_award[name] for name in ('Whammo', 'PowerHit', 'BlastOut')},
                           'race_and_derby_wreck_credits': per_award['Wrecked'],
                           'preserved': event_award_profile['unchanged']}
    following_physics_operations = (object_operations + impact_grade_operations + player_turbo_operations
                                    + race_contact_operations + auto_standings_operations + player_contact_operations
                                    + career_credits_operations + event_award_operations + cup_prize_operations)
    if any(len(rows) != race_hud_chassis_release for rows in (chassis_operations, timer_operations, object_operations)):
        raise ValueError('The chassis, track object and Derby timer stages require v0.7.25')
    if chassis_operations:
        chassis, = chassis_operations
        if {unit['unit'] for unit in chassis['units']} != {'recomp_0076.c', 'recomp_0077.c'}:
            raise ValueError('Unexpected chassis source units')
        chassis_profile = chassis['profile']
        objects, = object_operations
        profile = objects['profile']
        if ([unit['unit'] for unit in objects['units']] != ['recomp_0708.c'] or
                profile['mass_factor'] != 0.85 or profile['restitution_factor'] != 0.93 or
                len(profile['mass_rows']) != 170 or len(profile['restitution_rows']) != 24):
            raise ValueError('Unexpected track object adjustment scope')
        object_profile = {'mass_factor': profile['mass_factor'], 'mass_types': len(profile['mass_rows']),
                          'restitution_factor': profile['restitution_factor'],
                          'restitution_types': len(profile['restitution_rows'])}
    ai_operations = driving_operations + turbo_operations
    uc_unit_stages = []
    ai_unit_stages = []
    if uc_release:
        uc, = uc_operations
        expected = {30: UC_GENERATED_SHA256, 31: UC_VEHICLE_GENERATED_SHA256,
                    32: UC_TUNING_GENERATED_SHA256,
                    33: AI_DRIVING_GENERATED_SHA256,
                    34: TURBO_GENERATED_SHA256, 35: TURBO_GENERATED_SHA256,
                    36: TURBO_GENERATED_SHA256, 37: TURBO_GENERATED_SHA256,
                    38: TURBO_GENERATED_SHA256, 39: TURBO_GENERATED_SHA256,
                    40: TURBO_GENERATED_SHA256,
                    41: '4b5789d7196381fe784751b7e4debbf603ff1e3f57941e1e2f75649eda5e3885',
                    42: V0726_GENERATED_SHA256, 43: V0727_GENERATED_SHA256,
                    44: V0728_GENERATED_SHA256, 45: V0728_GENERATED_SHA256}[version_code]
        uc_unit_stages = validate_uc_physics(
            args.generated_manifest,
            uc_operations + uc_vehicle_operations + uc_tuning_operations + ai_operations + chassis_operations,
            generated, expected, timer_operations, following_physics_operations)
        if ai_operations:
            ai_end = len(uc_unit_stages) - len(chassis_operations) - len(following_physics_operations)
            ai_unit_stages = uc_unit_stages[ai_end-len(ai_operations):ai_end]
        uc_profile = uc['profile']
        contact_profile = uc_profile['contact_damage']
        if automatic_standings_release:
            contact_profile = {**contact_profile,
                               'player_multiplier': player_contact['profile']['positive_player_contact_delta_multiplier']}
    if uc_vehicle_release:
        vehicles, = uc_vehicle_operations
        uc_vehicle_profile = vehicles['profile']
    if uc_tuning_release:
        tuning_operation, = uc_tuning_operations
        uc_tuning_profile = tuning_operation['profile']
    if ai_driving_release:
        driving_operation, = driving_operations
        driving_profile = driving_operation['profile']
        if set(ai_unit_stages[0]) != {'recomp_0010.c'}:
            raise ValueError('Unexpected career AI driving source units')
    if turbo_release:
        turbo_operation, = turbo_operations
        turbo_profile = turbo_operation['profile']
        if stunt_impact_release:
            turbo_profile = {**turbo_profile, 'player': {**turbo_profile['player'],
                                                       'addition': player_turbo['profile']['addition']}}
        if set(ai_unit_stages[-1]) != {'recomp_0010.c', 'recomp_0087.c'}:
            raise ValueError('Unexpected turbo tuning source units')
    hud_operations = [row for row in generated.get('postprocessing', [])
                      if row.get('operation') in ('race-standings-v076', 'opponent-wreck-center-v076',
                                                  'lap-time-popup-v076', 'live-standings-v077')]
    if not hud_release and hud_operations:
        raise ValueError('Race HUD operations require v0.7.6')
    if hud_release:
        dex = args.dex.read_bytes()
        hud_profile = validate_hud_update(hud_operations, generated, args.generated_manifest.parent / 'generated',
                                          dex, version_code >= 23, timer_operations)
    if editor_release and any(marker not in dex for marker in (
            b'Lflatout/com/ControlsEditor;\0', b'Lflatout/com/ControlCustomization;\0', b'EDITOR\0')):
        raise ValueError('Missing touch layout editor in DEX')
    if editor_audio_release and b'needsPauseForEditor\0' not in dex:
        raise ValueError('Missing the editor pause policy in DEX')
    if editor_shapes_release and any(marker not in dex for marker in (
            b'Lflatout/com/ControlCustomization$ButtonShape;\0', b'previewHit\0', b'setAspectRatio\0')):
        raise ValueError('Missing touch button shapes or hidden-button selection in DEX')
    if flatout_up_release and any(marker not in dex for marker in (
            b'Lflatout/com/FlatOutUpControls;\0',
            b'flatout_up_layout\0' if race_hud_chassis_release else b'FlatOutUP\0',
            (b'flatout_up_layout_v2\0' if automatic_standings_release else
             b'Reset\0' if flatout_up_amber_release else b'PgDn\0'))):
        raise ValueError('Missing FlatOutUP in DEX')
    if flatout_up_screen_release and b'Lflatout/com/ControlsLayout$Viewport;\0' not in dex:
        raise ValueError('Missing full-screen FlatOutUP coordinates in DEX')
    rivals_label = 'Список соперников'.encode() + b'\0'
    if flatout_up_amber_release and not automatic_standings_release and rivals_label not in dex:
        raise ValueError('Missing the updated FlatOutUP opponents-list control in DEX')
    if automatic_standings_release and (rivals_label in dex or 'Вернуть на трассу (R)'.encode() + b'\0' not in dex):
        raise ValueError('Missing the updated Pause and Reset layout in DEX')
    if career_corners_release and any(marker not in dex for marker in (b'flatout_up_layout_v3\0', b'setControlMode\0')):
        raise ValueError('Missing the revised corner layout in DEX')
    if race_hud_chassis_release and b'use_flatout_up\0' in dex:
        raise ValueError('Obsolete race layout selector in DEX')
    if stunt_impact_release and b'nativeControlSnapshot\0' not in dex:
        raise ValueError('Missing event-aware Stunt controls in DEX')
    pole_operations = [row for row in generated.get('postprocessing', [])
                       if row.get('operation') == 'road-poles-v074']
    weight_operations = [row for row in generated.get('postprocessing', [])
                         if row.get('operation') == 'road-weights-uc35-v075']
    tuning_operations = [row for row in generated.get('postprocessing', [])
                         if row.get('operation') == 'road-pole-tuning-v079']
    if len(tuning_operations) != (version_code >= 25):
        raise ValueError('The road pole tuning requires v0.7.9 or later')
    mass_operations = [row for row in generated.get('postprocessing', [])
                       if row.get('operation') == 'downtown-pole-mass-v0710']
    if len(mass_operations) != (version_code >= 26):
        raise ValueError('The Downtown pole mass adjustment requires v0.7.10 or later')
    gain_operations = [row for row in generated.get('postprocessing', [])
                       if row.get('operation') == 'downtown-pole-mass-v0711']
    if len(gain_operations) != (version_code >= 27):
        raise ValueError('The Downtown pole gain adjustment requires v0.7.11 or later')
    reduction_operations = []
    for op, minimum_code in (('downtown-pole-mass-v0712', 28), ('downtown-pole-mass-v0713', 29)):
        matches = [row for row in generated.get('postprocessing', []) if row.get('operation') == op]
        if len(matches) != (version_code >= minimum_code):
            raise ValueError('Missing or unexpected Downtown mass adjustment: ' + op)
        reduction_operations.extend(matches)
    tuning_units = {}
    if tuning_operations:
        tuning, = tuning_operations
        tuning_units = validate_road_pole_tuning(tuning)
        tuning_profile = {key: tuning[key] for key in (
            'final_mass_site', 'mass_overrides', 'other_effective_mass_multiplier',
            'changed_restitution_multiplier', 'accepted_vehicle_damage_multiplier')}
    mass_units = {}
    if mass_operations:
        mass, = mass_operations
        mass_units = validate_downtown_pole_mass(mass)
        mass_profile = {key: mass[key] for key in (
            'pre_mod_baseline', 'source_mod_sha256', 'mass_increase_factor', 'mass_profiles')}
    gain_units = {}
    if gain_operations:
        gains, = gain_operations
        gain_units = validate_downtown_pole_gains(gains)
        mass_profile.update(mass_increase_factor=gains['gain_multiplier'],
                            mass_profiles=gains['mass_profiles'],
                            restitution_profile=gains['restitution_profile'],
                            racing_streetlight_restitution=gains['racing_streetlight_restitution'])
    reduction_units = []
    for reduction in reduction_operations:
        reduction_units.append(validate_downtown_mass_reduction(reduction))
        mass_profile.update(mass_increase_factor=reduction['mass_gain_multiplier'],
                            mass_profiles=reduction['mass_profiles'])
    pole_tuning_tail = (tuning_operations + mass_operations + gain_operations + reduction_operations
                        + uc_operations + uc_vehicle_operations + uc_tuning_operations
                        + ai_operations + chassis_operations + timer_operations + following_physics_operations)
    if pole_tuning_tail and generated['postprocessing'][-len(pole_tuning_tail):] != pole_tuning_tail:
        raise ValueError('Unexpected road pole tuning stage order')
    if version_code < 20 and pole_operations:
        raise ValueError('Road pole operation requires v0.7.4 or later')
    if version_code < 21 and weight_operations:
        raise ValueError('UC 3.5 road weights require v0.7.5 or later')
    operations = [row for row in generated.get('postprocessing', [])
                  if row.get('operation') == 'contact-damage-v072']
    if len(operations) != 1:
        raise ValueError('Missing or duplicate contact damage operation')
    operation = operations[0]
    if (operation.get('unit') != 'recomp_0043.c'
            or operation.get('guest_accumulation') != '0x00426F11'
            or operation.get('positive_delta_multiplier') != 1.5
            or operation.get('local_player_positive_delta_multiplier') != 0.7
            or (version_code < 20 and operation.get('after_sha256') != sha(args.generated_manifest.parent / 'generated' / 'recomp_0043.c'))):
        raise ValueError('Wrong contact damage operation or generated source')
    nitro_operations = [row for row in generated.get('postprocessing', [])
                        if row.get('operation') == 'nitro-boost-v073']
    if args.version == '0.7.2' and nitro_operations:
        raise ValueError('The nitro boost operation requires --version 0.7.3')
    if version_code >= 19:
        if len(nitro_operations) != 1:
            raise ValueError('Missing or duplicate nitro boost operation')
        nitro = nitro_operations[0]
        if (nitro.get('unit') != 'recomp_0050.c'
                or nitro.get('before_sha256') != '9a4d07b3bf2a3fb33eb4780261e92d1b6b7d20d1b0132d6458441d1b17bc716e'
                or nitro.get('after_sha256') != sha(args.generated_manifest.parent / 'generated' / 'recomp_0050.c')
                or nitro.get('guest_addition') != '0x0042B371'
                or nitro.get('local_player_multiplier') != 1.3
                or nitro.get('occurrences') != 2):
            raise ValueError('Wrong nitro boost operation or generated source')
    if version_code >= 20:
        if len(pole_operations) != 1:
            raise ValueError('Missing or duplicate road pole operation')
        pole = pole_operations[0]
        expected_before = {
            'recomp_0043.c': 'a5b461c04cad5e529f5938aa75f910e1a265010e3196a9bc5a27f8f18d132aca',
            'recomp_0708.c': 'ed439ae698eb6fb260551c0061538efe3de616781c8d40596e5387ca11387ea2',
            'recomp_0724.c': 'c22eabcd41e01db87aa82623872db8e97e2901f49c470e0b4a6c6309a75c9932',
        }
        units = pole.get('units')
        if (pole.get('guest_mass') != '0x0059110B'
                or pole.get('guest_damage') != '0x00426F11'
                or pole.get('mass_multiplier') != 1.3
                or pole.get('positive_delta_multiplier') != 1.3
                or not isinstance(units, list) or len(units) != len(expected_before)
                or any(not isinstance(row, dict) for row in units)
                or {row.get('unit') for row in units} != set(expected_before)):
            raise ValueError('Wrong road pole operation')
        if version_code >= 21:
            if len(weight_operations) != 1:
                raise ValueError('Missing or duplicate UC 3.5 road weights operation')
            weight = weight_operations[0]
            stages = generated['postprocessing']
            if ((not hud_release and stages[-1] is not weight) or stages.index(pole) >= stages.index(weight)
                    or any(stages.index(hud) <= stages.index(weight) for hud in hud_operations)
                    or weight.get('unit') != 'recomp_0708.c'
                    or weight.get('guest_restitution') != '0x00591119'
                    or weight.get('source_mod_sha256') != 'f2103e1e2b8af1b78aca0b3a0a3bce5ef135558cadc9ef8ff4d40bf30d112211'):
                raise ValueError('Wrong UC 3.5 road weights operation')
            uc35_profile = {
                'reference': 'Ultimate Carnage object weight mod v3.5',
                'source_mod_sha256': weight['source_mod_sha256'],
                'initializer_site': weight['guest_restitution'],
                'parameters': ['mass', 'body_restitution'],
                'scope': 'Selected poles, fences and posts, rocks, water tank and tire types',
            }
        for row in units:
            name = row['unit']
            source = args.generated_manifest.parent / 'generated' / name
            files = [entry for entry in generated.get('files', []) if entry.get('path') == name]
            final_hash = row.get('after_sha256')
            if version_code >= 21 and name == 'recomp_0708.c':
                if weight.get('before_sha256') != final_hash:
                    raise ValueError('Road pole and UC 3.5 stages do not match')
                final_hash = weight.get('after_sha256')
            for edits in (tuning_units, mass_units, gain_units, *reduction_units, *uc_unit_stages):
                if name in edits:
                    edit = edits[name]
                    if edit['before_sha256'] != final_hash:
                        raise ValueError('Previous and final road pole stages do not match')
                    final_hash = edit['after_sha256']
            if (row.get('before_sha256') != expected_before[name]
                    or final_hash != sha(source)
                    or len(files) != 1 or files[0].get('sha256') != final_hash
                    or files[0].get('bytes') != source.stat().st_size):
                raise ValueError('Wrong road pole generated unit or manifest row: ' + name)
        if operation.get('after_sha256') != expected_before['recomp_0043.c']:
            raise ValueError('Contact damage and road pole stages do not match')
    ai_profile = validate_opponent_balance(generated, args.generated_manifest.parent / 'generated',
                                           version_code, ai_unit_stages)
    build_dir = args.engine_receipt.parent
    build_inputs = json.loads((build_dir / 'tool-inputs.json').read_text())
    build_result = json.loads((build_dir / 'build-results.json').read_text())
    fingerprint = hashlib.sha256(json.dumps(build_inputs, sort_keys=True).encode()).hexdigest()
    if (build_inputs.get('generated_manifest_sha256') != sha(args.generated_manifest)
            or er.get('fingerprint') != fingerprint or build_result.get('completed') is not True
            or build_result.get('exit') != 0 or build_result.get('link', {}).get('exit') != 0):
        raise ValueError('Engine build or generated manifest receipt mismatch')
    if er.get('sha256') != engine_hash or er.get('bytes') != args.engine.stat().st_size:
        raise ValueError('Engine receipt does not match library')
    if editor_audio_release:
        staged_receipt = build_dir / 'staged-patches.json'
        if sha(staged_receipt) != build_inputs.get('staged_patches'):
            raise ValueError('Engine source staging receipt does not match build inputs')
        state_files = {row['path']: row['staged_sha256']
                       for row in json.loads(staged_receipt.read_text())['changed_files']}
        sources = Path(__file__).resolve().parents[1] / 'native-engine/game-state'
        older_control_files = {
            'control_state.h': 'e06e47e1f83c2e3a456b7f45f5a76ce4af6863d69abe50af18a2fb91f49061ec',
            'control_state.inc': 'cdbde4e5815d29e0a7df5d51b76b8c2e7bd5430f398d303138b2f9415920b4e0',
        }
        for name, previous in older_control_files.items():
            acceptable = {sha(sources / name)}
            if not expanded_economy_release:
                acceptable.add(previous)
            if state_files.get('runtime/guest/' + name) not in acceptable:
                raise ValueError('Engine is missing the confirmed in-game pause state: ' + name)
        if race_hud_chassis_release:
            sources = Path(__file__).resolve().parents[1] / 'native-engine/hud-layout'
            for name in ('hud_layout.h', 'hud_layout.inc'):
                if state_files.get('runtime/guest/' + name) != sha(sources / name):
                    raise ValueError('Engine is missing the v0.7.25 HUD layout: ' + name)
        if flatout_up_release:
            for relative, marker in (('runtime/host/main.cpp', b'case SDLK_PAGEDOWN: return 0xd1;'),
                                     ('runtime/guest/guest_window.inc', b'case 0xd1:key=0x22;break;')):
                source = (build_dir / 'staged-port' / relative).read_bytes()
                if state_files.get(relative) != hashlib.sha256(source).hexdigest() or marker not in source:
                    raise ValueError('Engine is missing the Page Down mapping: ' + relative)
        if career_corners_release:
            relative = 'runtime/guest/guest_files.inc'
            source = (build_dir / 'staged-port' / relative).read_bytes()
            if (state_files.get(relative) != hashlib.sha256(source).hexdigest()
                    or b'getenv("FO2_CAREER_ARCHIVE")' not in source
                    or b'FO2_CAREER_ARCHIVE\0' not in dex
                    or b'career/patch1.bfs\0' not in dex):
                raise ValueError('Engine and activity must support the derived career archive')
        if expanded_economy_release:
            for relative, marker in (
                ('runtime/guest/guest_runtime.cpp', b'if(va==0x00518A00u)return fo2SaveDevicePoll;'),
                ('runtime/guest/guest_window.inc', b'case 0xd3:key=0x2e;break;'),
                ('runtime/host/main.cpp', b'case SDLK_DELETE: return 0xd3;'),
            ):
                source = (build_dir / 'staged-port' / relative).read_bytes()
                if state_files.get(relative) != hashlib.sha256(source).hexdigest() or marker not in source:
                    raise ValueError('Engine is missing profile deletion support: ' + relative)
            if (b'nativeProfileDeleteKey\0' not in dex
                    or 'Удалить профиль (Del)'.encode() + b'\0' not in dex):
                raise ValueError('Activity is missing the profile Delete button')
    with args.engine.open('rb') as engine_file:
        magic = engine_file.read(4)
        if expanded_economy_release:
            with mmap.mmap(engine_file.fileno(), 0, access=mmap.ACCESS_READ) as image:
                if image.find(b'Java_flatout_com_GameActivity_nativeProfileDeleteKey\0') < 0:
                    raise ValueError('Engine is missing the Android profile Delete entry')
    if magic != b'\x7fELF':
        raise ValueError('Engine is not ELF')
    with tarfile.open(args.archive, 'r:') as tar:
        manifest_data = tar.extractfile('RECOVERY-MANIFEST.json').read()
        if hashlib.sha256(manifest_data).hexdigest() != RECOVERY_SHA256:
            raise ValueError('Archive recovery manifest differs from trusted copy')
        recovery = json.loads(manifest_data)
        release = recovery['releases']['FlatOut2']
        if release['certificate_sha256'] != CERT or release['package_id'] != 'flatout.com' or release['version_code'] != 17:
            raise ValueError('Unexpected baseline identity')
        members = {}
        for m in tar.getmembers():
            name = entry_name(m.name)
            if name is None:
                continue
            if not m.isfile() or not name or name in members or PurePosixPath(name).is_absolute() or '..' in PurePosixPath(name).parts or '\\' in name:
                raise ValueError('Unsafe or duplicate archive member ' + str(name))
            members[name] = m
        required = {'AndroidManifest.xml', 'classes.dex', 'resources.arsc', 'lib/arm64-v8a/libmain.so', 'assets/runtime-components.json'}
        expected_members = {name for name in recovery['members'] if entry_name(name) is not None}
        if (not required <= members.keys() or len(members) >= 65535
                or {member.name for member in members.values()} != expected_members):
            raise ValueError('Incomplete release payload')
        if sum(m.size for m in members.values()) + args.engine.stat().st_size + 32*1024*1024 >= MAX32:
            raise ValueError('ZIP32 size bound exceeded')
        if career_corners_release:
            sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'native-engine'))
            from stage_career_archive_v0728 import make_archive

            # Reuse the exact original game chunk from the handoff. It remains
            # in the APK's original bundle for compatibility and rollback.
            patch_chunk = members['assets/bundled-game/0049.bin']
            packed = tar.extractfile(patch_chunk).read()
            if recovery['members'][patch_chunk.name] != {
                'bytes': len(packed), 'sha256': hashlib.sha256(packed).hexdigest()
            }:
                raise ValueError('Baseline career archive chunk mismatch')
            career_archive, career_archive_profile = make_archive(
                zlib.decompress(packed, -15), expanded_economy=expanded_economy_release)
            career_archive_profile['asset'] = CAREER_ASSET
            members[CAREER_ASSET] = None
        rows = []
        with zipfile.ZipFile(args.output, 'x', allowZip64=False) as out:
            for name, m in members.items():
                original_hash = hashlib.sha256()
                if name == CAREER_ASSET:
                    payload, source, size = career_archive, None, len(career_archive)
                elif name == 'AndroidManifest.xml':
                    raw = tar.extractfile(m).read()
                    original_hash.update(raw)
                    payload, changes = patch_manifest(raw, args.version)
                    source = None
                    size = len(payload)
                elif name == 'assets/runtime-components.json':
                    raw = tar.extractfile(m).read()
                    original_hash.update(raw)
                    metadata = json.loads(raw)
                    if (metadata['application']['package'] != 'flatout.com'
                            or metadata['application']['versionCode'] != 17
                            or metadata['application']['versionName'] != '0.7.1'
                            or metadata['engine']['sha256'] != '83c26adac10598ea6e8565ad1b74fb0f7f7cefe9141221199c0c681d03f95db1'):
                        raise ValueError('Unexpected baseline runtime metadata')
                    metadata['status'] = {
                        '0.7.2': 'FlatOut 2 v0.7.2 contact damage candidate based on v0.7.1',
                        '0.7.3': 'FlatOut 2 v0.7.3 contact damage and nitro boost candidate based on v0.7.1',
                        '0.7.4': 'FlatOut 2 v0.7.4 contact damage, nitro boost and road pole candidate based on v0.7.1',
                        '0.7.5': 'FlatOut 2 v0.7.5 UC 3.5 adapted road weights candidate based on v0.7.1',
                        '0.7.6': 'FlatOut 2 v0.7.6 standings and wreck notification HUD',
                        '0.7.7': 'FlatOut 2 v0.7.7 live standings HUD',
                        '0.7.8': 'FlatOut 2 v0.7.8 opponent balance',
                        '0.7.9': 'FlatOut 2 v0.7.9 lighter road poles',
                        '0.7.10': 'FlatOut 2 v0.7.10 Downtown pole mass tuning',
                        '0.7.11': 'FlatOut 2 v0.7.11 Downtown pole mass and restitution gains',
                        '0.7.12': 'FlatOut 2 v0.7.12 further Downtown pole mass reduction',
                        '0.7.13': 'FlatOut 2 v0.7.13 Downtown pole mass gain halved',
                        '0.7.14': 'FlatOut 2 v0.7.14 stock Ultimate Carnage environment and AI damage',
                        '0.7.15': 'FlatOut 2 v0.7.15 Ultimate Carnage vehicles and half-strength variant 2 objects',
                        '0.7.16': 'FlatOut 2 v0.7.16 Ultimate Carnage vehicle tuning and lower impact thresholds',
                        '0.7.17': 'FlatOut 2 v0.7.17 career AI driving profiles',
                        '0.7.18': 'FlatOut 2 v0.7.18 player and opponent turbo tuning',
                        '0.7.19': 'FlatOut 2 v0.7.19 race and menu touch controls editor',
                        '0.7.20': 'FlatOut 2 v0.7.20 editor pause and smaller touch controls',
                        '0.7.21': 'FlatOut 2 v0.7.21 touch button shapes and hidden-button editing',
                        '0.7.22': 'FlatOut 2 v0.7.22 FlatOutUP race controls preset',
                        '0.7.23': 'FlatOut 2 v0.7.23 screen-aligned FlatOutUP controls',
                        '0.7.24': 'FlatOut 2 v0.7.24 amber FlatOutUP HUD and touch glyphs',
                        '0.7.25': 'FlatOut 2 v0.7.25 amber controls, event HUD, chassis and track objects',
                        '0.7.26': 'FlatOut 2 v0.7.26 Stunt HUD, durability hit grades and player turbo',
                        '0.7.27': 'FlatOut 2 v0.7.27 automatic standings, driving controls and contact damage',
                        '0.7.28': 'FlatOut 2 v0.7.28 career rewards, shop prices and driving and pause controls',
                        '0.7.29': 'FlatOut 2 v0.7.29 new career funds, individual event prizes and profile controls',
                    }[args.version]
                    metadata['application']['versionCode'] = version_code
                    metadata['application']['versionName'] = args.version
                    metadata['engine'] = {'sha256': engine_hash, 'bytes': args.engine.stat().st_size,
                                          'gameplay_tested': False,
                                          'build_fingerprint': fingerprint,
                                          'generated_manifest_sha256': sha(args.generated_manifest),
                                          'contact_damage': {'site': '0x00426F11', 'player_multiplier': 0.70,
                                                             'ai_multiplier': 1.50},
                                          'scope': 'Native code candidate; installed gameplay and lifecycle not newly tested'}
                    if version_code >= 19:
                        metadata['engine']['nitro_boost'] = {'site': '0x0042B371', 'local_player_multiplier': 1.3,
                                                              'occurrences': 2}
                    if args.version == '0.7.4':
                        metadata['engine']['road_poles'] = {
                            'mass_site': '0x0059110B', 'mass_multiplier': 1.3,
                            'accepted_vehicle_damage_site': '0x00426F11',
                            'accepted_vehicle_damage_multiplier': 1.3,
                            'scope': 'Selected dynamic road poles'}
                    if version_code >= 21 and not uc_release:
                        metadata['engine']['road_poles'] = {
                            'mass_site': '0x0059110B',
                            'fallback_mass_multiplier': 1.3,
                            'accepted_vehicle_damage_site': '0x00426F11',
                            'accepted_vehicle_damage_multiplier': 1.3,
                            'scope': 'Selected dynamic road poles'}
                        metadata['engine']['uc35_object_weights'] = uc35_profile
                        if tuning_operations:
                            metadata['engine']['road_poles'].update(tuning_profile)
                        if mass_operations:
                            metadata['engine']['road_poles']['downtown_mass'] = mass_profile
                    if uc_release:
                        metadata['engine']['contact_damage'] = contact_profile
                        metadata['engine']['stock_uc_physics'] = uc_profile
                    if automatic_standings_release:
                        metadata['engine']['race_ai_contact_damage'] = race_contact_profile
                        metadata['engine']['auto_standings'] = standings_profile
                        metadata['engine']['career_contact_credits'] = credits_profile
                    if career_corners_release:
                        metadata['engine']['career_event_awards'] = event_award_profile
                        metadata['engine']['career_cup_prizes'] = cup_prize_profile
                        metadata['career_archive'] = career_archive_profile
                    if uc_vehicle_release:
                        metadata['engine']['stock_uc_vehicles'] = uc_vehicle_profile
                    if race_hud_chassis_release:
                        metadata['engine']['vehicle_chassis'] = chassis_profile
                        metadata['engine']['track_object_adjustment'] = object_profile
                    if stunt_impact_release:
                        metadata['engine']['hit_grades'] = hit_grade_profile
                    if uc_tuning_release:
                        metadata['engine']['stock_uc_tuning'] = uc_tuning_profile
                    if hud_release:
                        metadata['engine']['race_hud'] = hud_profile
                    if ai_profile:
                        metadata['engine']['opponent_balance'] = ai_profile
                    if ai_driving_release:
                        metadata['engine']['ai_driving'] = driving_profile
                    if turbo_release:
                        metadata['engine']['turbo_tuning'] = turbo_profile
                    payload = (json.dumps(metadata, indent=2) + '\n').encode()
                    source = None
                    size = len(payload)
                elif name == 'classes.dex' and hud_release:
                    original_hash.update(tar.extractfile(m).read())
                    payload, source, size = dex, None, len(dex)
                elif name == 'lib/arm64-v8a/libmain.so':
                    with tar.extractfile(m) as old:
                        while block := old.read(CHUNK): original_hash.update(block)
                    source = args.engine.open('rb')
                    size = args.engine.stat().st_size
                else:
                    source = tar.extractfile(m)
                    size = m.size
                info = zipfile.ZipInfo(name, (2026, 11, 22, 0, 0, 0))
                info.file_size = size
                alignment = 16384 if name.startswith('lib/') else 4
                offset = out.fp.tell() + 30 + len(name.encode('utf-8'))
                if alignment > 4 or offset % alignment:
                    pad = (-(offset+6)) % alignment
                    info.extra = struct.pack('<HHH', 0xd935, pad + 2, alignment) + bytes(pad)
                digest = hashlib.sha256()
                with out.open(info, 'w') as target:
                    if source is None:
                        target.write(payload); digest.update(payload)
                    else:
                        with source:
                            while block := source.read(CHUNK):
                                target.write(block); digest.update(block)
                                if name != 'lib/arm64-v8a/libmain.so': original_hash.update(block)
                if name == 'lib/arm64-v8a/libmain.so' and digest.hexdigest() != engine_hash:
                    raise ValueError('Engine changed during packaging')
                baseline_sha256 = None
                if m is not None:
                    expected = recovery['members'][m.name]
                    if expected != {'bytes': m.size, 'sha256': original_hash.hexdigest()}:
                        raise ValueError('Baseline payload mismatch: ' + name)
                    baseline_sha256 = expected['sha256']
                rows.append({'name': name, 'bytes': size, 'sha256': digest.hexdigest(),
                             'baseline_sha256': baseline_sha256})
        with zipfile.ZipFile(args.output) as apk, args.output.open('rb') as f:
            for row in rows:
                info = apk.getinfo(row['name'])
                f.seek(info.header_offset); h = f.read(30)
                n, extra = struct.unpack_from('<HH', h, 26)
                alignment = 16384 if row['name'].startswith('lib/') else 4
                if (info.header_offset + 30+n+extra) % alignment:
                    raise ValueError('Alignment failed: ' + row['name'])
                d = hashlib.sha256()
                with apk.open(info) as src:
                    while block := src.read(CHUNK): d.update(block)
                if d.hexdigest() != row['sha256']:
                    raise ValueError('Output hash failed: ' + row['name'])
                row['crc32'] = '%08x' % info.CRC
        report = {'unsigned_apk': str(args.output), 'sha256': sha(args.output), 'bytes': args.output.stat().st_size,
                  'package': 'flatout.com', 'version_name': args.version, 'version_code': version_code,
                  'expected_certificate_sha256': CERT, 'signed': False, 'installed': False,
                  'engine_receipt_sha256': sha(args.engine_receipt), 'engine_sha256': engine_hash,
                  'generated_manifest_sha256': sha(args.generated_manifest), 'build_fingerprint': fingerprint,
                  'baseline_recovery_manifest_sha256': RECOVERY_SHA256,
                  'manifest_changed_byte_offsets': changes, 'entries_crc_and_sha256_verified': True,
                  'native_alignment': 16384, 'entries': rows}
        if args.version == '0.7.4':
            report['road_poles'] = {'scope': 'Selected dynamic road poles', 'mass_multiplier': 1.3,
                                    'accepted_vehicle_damage_multiplier': 1.3}
        if version_code >= 21 and not uc_release:
            report['road_poles'] = {'scope': 'Selected dynamic road poles',
                                    'fallback_mass_multiplier': 1.3,
                                    'accepted_vehicle_damage_multiplier': 1.3}
            report['uc35_object_weights'] = uc35_profile
            if tuning_operations:
                report['road_poles'].update(tuning_profile)
            if mass_operations:
                report['road_poles']['downtown_mass'] = mass_profile
        if uc_release:
            report['stock_uc_physics'] = uc_profile
        if automatic_standings_release:
            report['contact_damage'] = contact_profile
            report['race_ai_contact_damage'] = race_contact_profile
            report['auto_standings'] = standings_profile
            report['career_contact_credits'] = credits_profile
        if career_corners_release:
            report['career_event_awards'] = event_award_profile
            report['career_cup_prizes'] = cup_prize_profile
            report['career_archive'] = career_archive_profile
        if uc_vehicle_release:
            report['stock_uc_vehicles'] = uc_vehicle_profile
        if race_hud_chassis_release:
            report['vehicle_chassis'] = chassis_profile
            report['track_object_adjustment'] = object_profile
        if stunt_impact_release:
            report['hit_grades'] = hit_grade_profile
        if uc_tuning_release:
            report['stock_uc_tuning'] = uc_tuning_profile
        if hud_release:
            report['race_hud'] = hud_profile
        if ai_profile:
            report['opponent_balance'] = ai_profile
        if ai_driving_release:
            report['ai_driving'] = driving_profile
        if turbo_release:
            report['turbo_tuning'] = turbo_profile
        args.receipt.write_text(json.dumps(report, indent=2) + '\n')
        print(json.dumps({k: report[k] for k in ('unsigned_apk', 'sha256', 'bytes')}))


if __name__ == '__main__':
    main()

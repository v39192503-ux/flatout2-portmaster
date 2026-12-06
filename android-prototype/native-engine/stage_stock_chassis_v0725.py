"""Restore FO2 vehicle center of mass and suspension, retaining UC mass."""
import argparse
import hashlib
import json
import re
from pathlib import Path

from contact_damage import PROJECT
from stage_uc_physics import stage_sources
import uc_vehicle_mass as mass
import uc_vehicle_suspension as suspension

BASE_MANIFEST_SHA256 = '3b85b4abb8ea8f0d2eeae4696f0611f1da91dc6a489cc1580e0b8fa21f85c406'
STOCK_BLOCK_SHA256 = '6ec2915fc72fc8d0635c5e35b00f86f02c49f7933783aeba605e774dc5da453f'
OPERATION = 'restore-stock-fo2-com-suspension-preserve-uc-mass-v0725'


def restore_center_of_mass(source):
    block = mass.injection_code()
    if source.count(block + mass.ANCHOR) != 1:
        raise ValueError('Unexpected mass/center-of-mass injection')
    pattern = r'^ +MEM32\(edi \+ 0x(?:0|4|8)\) = 0x[0-9A-F]{8}u;\n'
    retained, count = re.subn(pattern, '', block, flags=re.M)
    expected = sum(3 * (int(player is not None) + int(ai is not None))
                   for _, _, player, ai in mass.RECORDS.values())
    if count != expected or count != 213:
        raise ValueError('Unexpected center-of-mass assignment count')
    retained = retained.replace('Select stock UC mass and center of mass before FO2 interpolation.',
                                'Select stock UC mass; retain FO2 center of mass.', 1)
    return source.replace(block + mass.ANCHOR, retained + mass.ANCHOR, 1)


def remove_suspension(source):
    prefix = suspension.START + suspension.injection_code()
    if source.count(prefix) != 1:
        raise ValueError('Unexpected suspension injection')
    start = source.index(prefix) + len(prefix)
    marker = '    fp_push(suspension[29].f); /* 0x0043A036: fld dword ptr [eax + 0x74] */\n    }\n'
    if source.count(marker) != 1:
        raise ValueError('Unexpected suspension consumer end')
    end = source.index(marker, start) + len(marker)
    consumer = source[start:end - len('    }\n')]
    def revert(match):
        index = int(match.group(1))
        kind = match.group(2)
        if index >= 32:
            raise ValueError('Invalid suspension index')
        address = 'eax + 0x%X' % (index * 4)
        if kind == 'u':
            return 'MEM32(%s)' % address
        if index in (11, 12, 13, 27, 28, 29):
            return '*(float*)&MEM32(%s)' % address
        return '*(float*)ADDR(%s)' % address
    stock, count = re.subn(r'suspension\[(\d+)\]\.(f|u)', revert, consumer)
    if count != 30 or hashlib.sha256(stock.encode()).hexdigest() != STOCK_BLOCK_SHA256:
        raise ValueError('Restored suspension consumer differs from verified FO2 source')
    return source[:source.index(prefix) + len(suspension.START)] + stock + source[end:]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', type=Path)
    parser.add_argument('--backup', type=Path, required=True)
    args = parser.parse_args()
    build = PROJECT / 'android-prototype/build'
    stage, backup = args.stage.resolve(), args.backup.resolve()
    if any(path == build or not path.is_relative_to(build) for path in (stage, backup)):
        parser.error('stage and new backup must be below android-prototype/build')
    baseline = (build / 'v072-damage/source-v072').resolve()
    recovery = (build / 'v0725-race-hud/recovery-v0724/source-v072').resolve()
    if stage in (baseline, recovery) or backup == stage or backup.is_relative_to(stage):
        parser.error('use a separate stage and backup outside the stage')
    edits = stage_sources(stage, backup, {
        'recomp_0076.c': restore_center_of_mass,
        'recomp_0077.c': remove_suspension,
    }, {'restored': ['center of mass', 'suspension'],
        'roles': ['player', 'AI'], 'source': 'FO2 stock loader and upgrade interpolation',
        'preserved': ['UC vehicle mass', 'powertrain', 'brakes', 'tires', 'nitro', 'durability',
                      'collision thresholds', 'track objects', 'AI profiles']},
        operation=OPERATION, baseline='v072-damage', base_manifest_sha256=BASE_MANIFEST_SHA256)
    print(json.dumps(edits, indent=2))


if __name__ == '__main__':
    main()

"""Reduce active Variant 2 object mass and restitution once."""
import argparse
import hashlib
import json
import struct
from pathlib import Path

from contact_damage import PROJECT
from stage_uc_physics import stage_sources
import uc_environment_variant2 as variant
import uc_stock_environment as stock

BASE_MANIFEST_SHA256 = 'a78d1864474ebfc6796ca30ef4a832a0b0d9322b887c1ce1d9f5b9756f81e13e'
SOURCE_SHA256 = '194ecfcfc1a206824fe0825b47e196eaf943e940b0d6ad38998879ba1919f8bd'
OPERATION = 'object-mass-minus-15-restitution-minus-7-v0725'
UC_TYPES = {'metal_gate_180', 'plastic_obstacle', 'plastic_medium', 'plastic_heavy',
            'metal_oiltank', 'rac_boulder', 'rac_boulder_medium', 'rac_boulder_small', 'racing_crane'}


def f32(value):
    return struct.unpack('<f', struct.pack('<f', value))[0]


def word(value):
    return '0x%08X' % struct.unpack('<I', struct.pack('<f', value))[0]


def replacements(records=variant.MASS, factor=0.85):
    rows = []
    for name, base, target in records:
        effective = variant.blend(base, target)
        old = f32(effective)
        new = f32(old * factor)
        before = f'        {{"{name}", {variant.float_literal(base)}, {variant.float_literal(effective)}}},'
        after = f'        {{"{name}", {variant.float_literal(base)}, {variant.float_literal(new)}}},'
        rows.append((before, after, {'type': name, 'previous_float32': word(old), 'new_float32': word(new)}))
    names = [x[2]['type'] for x in rows]
    if len(set(names)) != len(names):
        raise ValueError('Duplicate object profiles')
    if records is variant.MASS and (len(rows) != 170 or not UC_TYPES.issubset(names)):
        raise ValueError('Unexpected effective object mass profiles')
    if records is variant.RESTITUTION and len(rows) != 24:
        raise ValueError('Unexpected effective restitution profiles')
    return rows


def transform(source):
    if hashlib.sha256(source.encode()).hexdigest() != SOURCE_SHA256:
        raise ValueError('Unexpected source unit')
    original_helper = variant.helper()
    if source.count(original_helper) != 1 or source.count(stock.HELPER) != 1:
        raise ValueError('Unexpected object physics helpers')
    altered = original_helper
    for before, after, _ in replacements() + replacements(variant.RESTITUTION, 0.93):
        if altered.count(before) != 1:
            raise ValueError('Unexpected object mass row: ' + before)
        altered = altered.replace(before, after, 1)
    return source.replace(original_helper, altered, 1)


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
    if stage == baseline or backup == stage or backup.is_relative_to(stage):
        parser.error('use a separate stage and backup outside the stage')
    profile = {'mass_factor': 0.85, 'restitution_factor': 0.93,
               'rounding': 'previous effective float32 times factor, rounded to float32',
               'mass_rows': [r[2] for r in replacements()],
               'restitution_rows': [r[2] for r in replacements(variant.RESTITUTION, 0.93)],
               'uc_overlap_types': sorted(UC_TYPES),
               'scope': 'only the 170 mass and 24 restitution entries changed by v0.7.15; other object physics unchanged'}
    edits = stage_sources(stage, backup, {'recomp_0708.c': transform}, profile,
                          operation=OPERATION, baseline='v0725 canonical',
                          base_manifest_sha256=BASE_MANIFEST_SHA256)
    print(json.dumps(edits, indent=2))


if __name__ == '__main__':
    main()

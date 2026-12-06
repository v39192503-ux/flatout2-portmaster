"""Change career event award values while retaining stock settlement accounting."""
import argparse
import json
from pathlib import Path

from contact_damage import PROJECT
from stage_hit_grade_credits_v0727 import AWARD_INIT, DERBY_PAY
from stage_uc_physics import stage_sources

BASE_MANIFEST_SHA256 = '62b344377f63f1d18dbf99123d1df454ee678ba33f4a9109fb1799a1c3bd80ce'
UNIT = 'recomp_0123.c'
OPERATION = 'career-event-awards-v0728'
PROFILE = {
    'event_types': [0, 3],
    'per_award': {'SuperFlip': 350, 'Whammo': 300, 'PowerHit': 500,
                  'BlastOut': 700, 'Wrecked': 1500, 'Ragdolled': 550},
    'category': {'BestWrecker': 1000, 'BlastMaster': 600,
                 'FastestLap': 300, 'DareDevil': 500},
    'arena': 'six specified counters paid once via existing v0.7.27 wallet branch',
    'unchanged': ['BigAir', 'event counts', 'points', 'placement and other payouts'],
}
NEW_AWARD_INIT = '''    /* Career race and Derby share these event-local result and wallet values. */
    if (eax == 0u || eax == 3u) {
        MEM32(ebp + 0x8B4u) = 350u;  /* SuperFlip */
        MEM32(ebp + 0x8B8u) = 300u;  /* Whammo */
        MEM32(ebp + 0x8BCu) = 500u;  /* Power Hit */
        MEM32(ebp + 0x8C0u) = 700u;  /* Blast Out */
        MEM32(ebp + 0x8C4u) = 1500u; /* Wrecked */
        MEM32(ebp + 0x8C8u) = 550u;  /* Ragdolled */
        MEM32(ebp + 0x8ECu) = 1000u; /* BestWrecker */
        MEM32(ebp + 0x8F0u) = 600u;  /* BlastMaster */
        MEM32(ebp + 0x8F4u) = 300u;  /* FastestLap */
        MEM32(ebp + 0x8F8u) = 500u;  /* DareDevil */
    }
'''
NEW_DERBY_PAY = DERBY_PAY.replace(
    '/* Career Derby: pay only the four specified per-contact awards. */',
    '/* Career Derby: pay these six awards once; leave BigAir and points alone. */').replace(
    'const uint32_t awards = edi * MEM32(ebp + 0x8B8u) + ebx * MEM32(ebp + 0x8BCu) +',
    'const uint32_t awards = esi * MEM32(ebp + 0x8B4u) +\n            MEM32(esp + 0x28u) * MEM32(ebp + 0x8C8u) +\n            edi * MEM32(ebp + 0x8B8u) + ebx * MEM32(ebp + 0x8BCu) +')

def update_unit(name, source):
    if name != UNIT:
        raise ValueError('unexpected unit')
    for old, new in ((AWARD_INIT, NEW_AWARD_INIT), (DERBY_PAY, NEW_DERBY_PAY)):
        if source.count(old) != 1 or new in source:
            raise ValueError('career award anchor mismatch or already applied')
        source = source.replace(old, new, 1)
    return source


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', type=Path)
    parser.add_argument('--backup', type=Path, required=True)
    args = parser.parse_args()
    build = (PROJECT / 'android-prototype/build').resolve()
    stage, backup = args.stage.resolve(), args.backup.resolve()
    canonical = build / 'v072-damage/source-v072'
    if (any(not p.is_relative_to(build) or p.is_relative_to(canonical) or canonical.is_relative_to(p)
            for p in (stage, backup)) or backup.is_relative_to(stage) or stage.is_relative_to(backup)):
        parser.error('use separate stage and backup paths beneath build outside the canonical source')
    edits = stage_sources(stage, backup, {UNIT: lambda text: update_unit(UNIT, text)}, PROFILE,
                          operation=OPERATION, baseline='v0.7.27', base_manifest_sha256=BASE_MANIFEST_SHA256)
    print(json.dumps(edits, indent=2))


if __name__ == '__main__':
    main()

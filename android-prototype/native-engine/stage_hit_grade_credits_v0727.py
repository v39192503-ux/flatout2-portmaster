"""Adjust hit and wreck career credit payouts for races and Derby."""
import argparse
import json
from pathlib import Path
from contact_damage import PROJECT
from stage_uc_physics import stage_sources

BASE_MANIFEST_SHA256 = '149c6aa3343ed18233dfbcd2374c29f2808dd1ee677306d11e16d81445418ba0'
OPERATION = 'hit-grade-and-race-wreck-credits-v0727'
PROFILE = {'site': '0x0045ED44, 0x0045ED56', 'unit': 'recomp_0123.c',
           'hit_grade_credits': {'Whammo': 400, 'PowerHit': 600, 'BlastOut': 800},
           'race_and_derby_wreck_credits': 5000, 'derby_event': 3,
           'race_event': 0, 'event_source': 'payout object +0x4AC (stock event gate)',
           'preserved': ['other awards', 'event counts', 'points Derby', 'damage']}
EVENT_LOAD = '    eax = MEM32(ebp + 0x4AC); /* 0x0045ED44: mov eax, dword ptr [ebp + 0x4ac] */\n'
AWARD_INIT = '''    /* Use the same event-local awards in the wallet and the results menu. */
    if (eax == 0u || eax == 3u) {
        MEM32(ebp + 0x8B8u) = 400u;  /* Whammo */
        MEM32(ebp + 0x8BCu) = 600u;  /* Power Hit */
        MEM32(ebp + 0x8C0u) = 800u;  /* Blast Out */
        MEM32(ebp + 0x8C4u) = 5000u; /* Wrecked */
    }
'''

DERBY_BRANCH = '    if (CMP_EQ(_flag_a, _flag_b)) goto L_0045EE28; /* 0x0045ED56: je 0x45ee28 */\n'
DERBY_PAY = '''    if (CMP_EQ(_flag_a, _flag_b)) {
        /* Career Derby: pay only the four specified per-contact awards. */
        const uint32_t awards = edi * MEM32(ebp + 0x8B8u) + ebx * MEM32(ebp + 0x8BCu) +
            MEM32(esp + 0x3Cu) * MEM32(ebp + 0x8C0u) + MEM32(esp + 0x14u) * MEM32(ebp + 0x8C4u);
        if (awards) {
            MEM32(ebp + 0x8B0u) += awards;
            const uint32_t saved_eax = eax, saved_ecx = ecx, saved_edx = edx;
            eax = ebp + 0xFE0u;
            ecx = awards;
            RECOMP_CALL(sub_00477160);
            RECOMP_FLAGS_IN();
            eax = saved_eax; ecx = saved_ecx; edx = saved_edx;
        }
        goto L_0045EE28;
    }
'''


def credit_source(source):
    if source.count(EVENT_LOAD) != 1 or AWARD_INIT in source:
        raise ValueError('Unexpected career results event anchor')
    source = source.replace(EVENT_LOAD, EVENT_LOAD + AWARD_INIT, 1)
    if source.count(DERBY_BRANCH) != 1 or DERBY_PAY in source:
        raise ValueError('Unexpected career Derby payout branch')
    return source.replace(DERBY_BRANCH, DERBY_PAY, 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', type=Path)
    parser.add_argument('--backup', required=True, type=Path)
    args = parser.parse_args()
    build = (PROJECT / 'android-prototype/build').resolve()
    stage, backup = args.stage.resolve(), args.backup.resolve()
    protected = [(build / 'v072-damage/source-v072').resolve(),
                 (build / 'v0727-rivals/source-v0727').resolve(),
                 (build / 'v0727-rivals/source-player').resolve()]
    if (any(path == build or not path.is_relative_to(build) for path in (stage, backup))
            or any(path == base or path.is_relative_to(base) or base.is_relative_to(path)
                   for path in (stage, backup) for base in protected)
            or stage == backup or stage.is_relative_to(backup) or backup.is_relative_to(stage)):
        parser.error('use separate stage and backup paths outside protected source trees')
    edits = stage_sources(stage, backup, {'recomp_0123.c': credit_source}, PROFILE,
                          operation=OPERATION, baseline='v0.7.27 player damage stage',
                          base_manifest_sha256=BASE_MANIFEST_SHA256)
    print(json.dumps(edits, indent=2))


if __name__ == '__main__':
    main()

"""Triple career cup podium prizes as they are freshly loaded from Lua."""
import argparse
import json
from pathlib import Path
from contact_damage import PROJECT
from stage_uc_physics import stage_sources

BASE_MANIFEST_SHA256 = '62b344377f63f1d18dbf99123d1df454ee678ba33f4a9109fb1799a1c3bd80ce'
OPERATION = 'career-cup-podium-prizes-v0728'
PROFILE = {'site': '0x0045EB08', 'unit': 'recomp_0123.c',
           'input': 'fresh Lua CupWinnings value', 'multiplier': 3,
           'activation': 'derived career archive opened by the runtime',
           'scope': {'career_mode': 1, 'class_cup_limits': [8, 9, 10, 3], 'positions': [1, 2, 3]},
           'preserved': ['individual events', 'race winnings', 'Grand Final', 'positions 4-8'],
           'preview': 'same multiplier in the derived career archive'}
ANCHOR = '    MEM32(ebp) = eax; /* 0x0045EB08: mov dword ptr [ebp], eax */\n'
HEADER = 'extern int fo2_career_archive_active(void);\n'
INJECT = '''    /* Freshly loaded cup award: results display and wallet use this same field. */
    {
        const uint32_t cls = MEM32(ebx + 0x470u);
        const uint32_t cup = MEM32(ebx + 0x474u);
        const uint32_t limit = cls == 1u ? 8u : cls == 2u ? 9u :
                               cls == 3u ? 10u : cls == 4u ? 3u : 0u;
        if (MEM32(ebx + 0x464u) == 1u && cup >= 1u && cup <= limit && edi <= 3u
                && fo2_career_archive_active())
            eax *= 3u;
    }
'''


def prize_source(source):
    includes = '#include "recomp_funcs.h"\n'
    if source.count(ANCHOR) != 1 or source.count(includes) != 1 or HEADER in source:
        raise ValueError('Unexpected career cup winnings loader anchor')
    return source.replace(includes, includes + HEADER, 1).replace(ANCHOR, INJECT + ANCHOR, 1)


update_unit = prize_source


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', type=Path)
    parser.add_argument('--backup', required=True, type=Path)
    parser.add_argument('--base-manifest-sha256', default=BASE_MANIFEST_SHA256,
                        help='exact manifest hash after any earlier stages')
    args = parser.parse_args()
    build = (PROJECT / 'android-prototype/build').resolve()
    stage, backup = args.stage.resolve(), args.backup.resolve()
    protected = [(build / 'v072-damage/source-v072').resolve(),
                 (build / 'v0727-rivals/source-v0727').resolve(),
                 (build / 'v0727-rivals/source-player').resolve()]
    paths = (stage, backup)
    if (any(path == build or not path.is_relative_to(build) for path in paths)
            or any(path == base or path.is_relative_to(base) or base.is_relative_to(path)
                   for path in paths for base in protected)
            or stage == backup or stage.is_relative_to(backup) or backup.is_relative_to(stage)):
        parser.error('use separate stage and backup paths outside protected source trees')
    edits = stage_sources(stage, backup, {'recomp_0123.c': prize_source}, PROFILE,
                          operation=OPERATION, baseline='selected staged source',
                          base_manifest_sha256=args.base_manifest_sha256)
    print(json.dumps(edits, indent=2))


if __name__ == '__main__':
    main()

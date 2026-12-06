"""Halve the existing player contact-damage protection in the v0.7.27 source."""
import argparse
import json
from pathlib import Path

from contact_damage import PROJECT
from stage_uc_physics import stage_sources

BASE_MANIFEST_SHA256 = 'fbc65c311df0e90ad4903fd2b66e87a19656ee8fe28480fbd1f1791387e2716b'
OPERATION = 'player-contact-damage-v0727'
PROFILE = {'site': '0x00426F11', 'positive_player_contact_delta_multiplier': 0.85,
           'previous_multiplier': 0.70, 'modes': 'existing player contact path',
           'preserved': ['race AI-to-AI multiplier 0.90', 'grade', 'ejection', 'wreck']}
ANCHOR = '''    /* Scale the accepted contact's delta before accumulation and the stock clamp. */
    if (_st[0] > 0.0) {
        const uint32_t owner = MEM32(ebp + 0x463C);
        const int local_player = owner && MEM32(owner + 0x36C) == 1 && MEM32(owner + 0x33C) == ebp;
        if (local_player) _st[0] *= 0.7;
    }
'''


def damage_source(source):
    if source.count(ANCHOR) != 1:
        raise ValueError('Unexpected player contact-damage guard')
    return source.replace(ANCHOR, ANCHOR.replace(' *= 0.7;', ' *= 0.85;'), 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', type=Path)
    parser.add_argument('--backup', required=True, type=Path)
    args = parser.parse_args()
    build = (PROJECT / 'android-prototype/build').resolve()
    stage, backup = args.stage.resolve(), args.backup.resolve()
    protected = [(build / 'v072-damage/source-v072').resolve(),
                 (build / 'v0727-rivals/source-v0727').resolve()]
    paths = (stage, backup)
    if (any(path == build or not path.is_relative_to(build) for path in paths)
            or any(path == base or path.is_relative_to(base) or base.is_relative_to(path)
                   for path in paths for base in protected)
            or stage == backup or stage.is_relative_to(backup) or backup.is_relative_to(stage)):
        parser.error('use separate stage and backup paths outside protected source trees')
    edits = stage_sources(stage, backup, {'recomp_0043.c': damage_source}, PROFILE,
                          operation=OPERATION, baseline='v0.7.27 race AI and standings',
                          base_manifest_sha256=BASE_MANIFEST_SHA256)
    print(json.dumps(edits, indent=2))


if __name__ == '__main__':
    main()

"""Stage the ordinary-race AI-to-AI accepted contact damage adjustment."""
import argparse
import json
from pathlib import Path

from contact_damage import PROJECT
from stage_uc_physics import stage_sources

BASE_MANIFEST_SHA256 = '7e77b8cb79e1316fc06336886d713d8bf945c1ec3a185cc85996a0a9a8e2d663'
OPERATION = 'race-ai-contact-damage-v0727'
PROFILE = {
    'site': '0x00426F11', 'event': 0, 'classes': 'all',
    'contact': 'distinct AI vehicles with valid participant IDs and backlinks',
    'positive_delta_multiplier': 0.90,
    'preserved': ['player multiplier 0.70', 'grade mechanics', 'ejection mechanics', 'wreck mechanics'],
}
ANCHOR = '''    _st[0] += (double)*(float*)ADDR(ebp + 0x6AA0); /* 0x00426F11: fadd dword ptr [ebp + 0x6aa0] */
'''
INJECTION = '''    /* Ordinary race: reduce accepted positive AI-to-AI vehicle damage by 10%. */
    if (_st[0] > 0.0) {
        const uint32_t flow = MEM32(0x8E8410u);
        const uint32_t victim = MEM32(ebp + 0x463Cu);
        const uint32_t body = MEM32(ebx + 0x34u);
        if (flow && MEM32(flow + 0x4ACu) == 0u && victim &&
            MEM32(victim + 0x36Cu) == 4u && MEM32(victim + 0x33Cu) == ebp &&
            MEM32(victim + 0x368u) >= 1u && MEM32(victim + 0x368u) <= 8u &&
            body && MEM32(body + 0xA0u) == 4u) {
            const uint32_t other_car = MEM32(body + 0x144u);
            const uint32_t other = other_car ? MEM32(other_car + 0x463Cu) : 0u;
            if (other && other_car != ebp && MEM32(other + 0x33Cu) == other_car &&
                MEM32(other + 0x36Cu) == 4u && MEM32(other + 0x368u) >= 1u &&
                MEM32(other + 0x368u) <= 8u &&
                MEM32(other + 0x368u) != MEM32(victim + 0x368u))
                _st[0] *= 0.90;
        }
    }
'''


def damage_source(source):
    if source.count(ANCHOR) != 1 or INJECTION in source:
        raise ValueError('Unexpected accepted-damage accumulation anchor')
    return source.replace(ANCHOR, INJECTION + ANCHOR, 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', type=Path)
    parser.add_argument('--backup', required=True, type=Path)
    args = parser.parse_args()
    build = (PROJECT / 'android-prototype/build').resolve()
    stage, backup = args.stage.resolve(), args.backup.resolve()
    canonical = (build / 'v072-damage/source-v072').resolve()
    if (any(path == build or not path.is_relative_to(build) for path in (stage, backup))
            or stage == canonical or stage.is_relative_to(canonical) or canonical.is_relative_to(stage)
            or backup == canonical or backup.is_relative_to(canonical)
            or stage == backup or backup.is_relative_to(stage) or stage.is_relative_to(backup)):
        parser.error('use separate stage and recovery paths beneath build, outside the canonical source')
    edits = stage_sources(stage, backup, {'recomp_0043.c': damage_source}, PROFILE,
                          operation=OPERATION, baseline='v0.7.26',
                          base_manifest_sha256=BASE_MANIFEST_SHA256)
    print(json.dumps(edits, indent=2))


if __name__ == '__main__':
    main()

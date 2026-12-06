"""Award local-player hit grades from credited post-cap durability loss."""

import argparse
import json
from pathlib import Path

from contact_damage import PROJECT
from stage_uc_physics import stage_sources

BASE_MANIFEST_SHA256 = "4b5789d7196381fe784751b7e4debbf603ff1e3f57941e1e2f75649eda5e3885"
OPERATION = "durability-hit-grades-v0726"
PROFILE = {"basis": "credited post-cap durability reduction per victim contact batch",
           "threshold_percentage_points": [4, 8, 16], "scope": "local player against other cars",
           "unchanged": ["damage", "ejection", "wreck events", "Points Derby conversion"]}

CLASSIFIER = '''static uint32_t fo2_credited_hit_grade(float loss) {
    if (loss >= 0.16f) return 0x177Eu;
    if (loss >= 0.08f) return 0x177Du;
    if (loss >= 0.04f) return 0x177Cu;
    return 0;
}
'''

ACCUMULATE = '''    /* Same positive, capped delta already attributed by the stock damage event. */
    if (ecx && ecx <= 8u && MEM32(eax + 0x36Cu) == 1u &&
        ecx != MEM32(edx + 0x368u)) {
        credited_loss[ecx] += *(float*)ADDR(esp + 0xCCu);
    }
'''

DISPATCH = '''    /* One stock grade event per local attacker after all contacts for this car. */
    for (uint32_t attacker = 1; attacker <= 8; ++attacker) {
        const uint32_t grade = fo2_credited_hit_grade(credited_loss[attacker]);
        if (!grade) continue;
        const uint32_t manager = MEM32(0x8E8414u);
        const uint32_t victim = MEM32(ebp + 0x463Cu);
        if (!manager || !victim) continue;
        const uint32_t saved_a = eax, saved_c = ecx, saved_d = edx;
        const uint32_t packet = esp + 0xBCu;
        const uint32_t words[9] = {grade, 0, attacker, 0xFFFFu, MEM32(victim + 0x368u)};
        memcpy((void*)ADDR(packet), words, sizeof(words));
        eax = manager;
        edx = packet;
        PUSH32(esp, 0);
        RECOMP_CALL(sub_00457F00);
        eax = saved_a;
        ecx = saved_c;
        edx = saved_d;
    }
'''


def replace(source, anchor, updated, count=1):
    if source.count(anchor) != count:
        raise ValueError(f"Expected {count} matches for {anchor.strip()}")
    return source.replace(anchor, updated)


def damage_source(source):
    anchor = "void sub_00426670(void) {\n"
    source = replace(source, anchor, CLASSIFIER + "\n" + anchor + "    float credited_loss[9] = {0};\n")
    anchor = "    { float _v = (float)fp_pop(); *(float*)ADDR(esp + 0xCC) = _v; } /* 0x004271D5: fstp dword ptr [esp + 0xcc] */\n"
    source = replace(source, anchor, anchor + ACCUMULATE)
    anchor = "L_0042744C:\n"
    return replace(source, anchor, anchor + DISPATCH)


def grade_source(source):
    anchor = "    RECOMP_CALL(sub_00457F00); /* 0x0046DF7A: call 0x457f00 */\n    RECOMP_FLAGS_IN();\n"
    updated = '''    if (MEM32(edi + 0x36Cu) == 1u) {
        esp += 4u; /* Drop the original queue argument; this player grades by damage. */
    } else {
        RECOMP_CALL(sub_00457F00); /* 0x0046DF7A: call 0x457f00 */
        RECOMP_FLAGS_IN();
    }
'''
    return replace(source, anchor, updated, 7)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", type=Path)
    parser.add_argument("--backup", required=True, type=Path)
    args = parser.parse_args()
    build = (PROJECT / "android-prototype/build").resolve()
    stage, backup = args.stage.resolve(), args.backup.resolve()
    if any(path == build or not path.is_relative_to(build) for path in (stage, backup)):
        parser.error("stage and backup must be below android-prototype/build")
    if stage == build / "v072-damage/source-v072" or backup.is_relative_to(stage):
        parser.error("use a separate stage and recovery directory")
    edits = stage_sources(stage, backup, {"recomp_0043.c": damage_source, "recomp_0149.c": grade_source},
                          PROFILE, operation=OPERATION, baseline="v0.7.25",
                          base_manifest_sha256=BASE_MANIFEST_SHA256)
    print(json.dumps(edits, indent=2))


if __name__ == "__main__":
    main()

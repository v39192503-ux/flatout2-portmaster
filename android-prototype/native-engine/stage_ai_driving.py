"""Apply the approved career AI driving profiles on the v0.7.16 stage."""

import argparse
import json
from pathlib import Path
import struct

from contact_damage import PROJECT
from opponent_balance import SITE, UNIT
from stage_uc_physics import stage_sources


OPERATION = "ai-driving-v0717"
BASE_MANIFEST_SHA256 = "0cd705f07b01a3cafd83fc87c4e25173cc51c6f21ef3ffabec84dd4ab6107747"
OFFSETS = {
    "OvertakeAggression": 0x74C,
    "DefaultTurbo": 0x7D8,
    "LookAheadMax": 0x784,
}
CHANGES = {
    2: ("OvertakeAggression", ((0.75, 0.85), (0.75, 0.85), (0.75, 0.85), (1.0, 1.0))),
    4: ("DefaultTurbo", ((0.0, 0.04), (-0.04, 0.0), (0.0, 0.04), (0.0, 0.04))),
    5: ("LookAheadMax", ((60, 80), (60, 80), (60, 80), (11, 31))),
    6: ("LookAheadMax", ((20, 50), (20, 50), (20, 50), (20, 50))),
    7: ("LookAheadMax", ((50, 65), (50, 65), (50, 65), (10, 25))),
}
PROFILE = {
    "site": SITE,
    "classes": [0, 1, 2, 3],
    "changes": {
        str(driver): {"field": name, "by_class": values}
        for driver, (name, values) in CHANGES.items()
    },
}
ANCHOR = "    ebx = MEM32(esi + 0x7C0); /* 0x004092AB: mov ebx, dword ptr [esi + 0x7c0] */\n"


def word(value):
    return struct.unpack("<I", struct.pack("<f", value))[0]


def driving_code():
    lines = [
        "    { /* Apply the class tune after the base named-driver balance. */",
        "        static const struct { uint32_t driver, field, stock[4], tuned[4]; } rows[] = {",
    ]
    for driver, (name, values) in CHANGES.items():
        stock = ", ".join(f"0x{word(before):08X}u" for before, _ in values)
        tuned = ", ".join(f"0x{word(after):08X}u" for _, after in values)
        lines.append(f"            {{{driver}u, 0x{OFFSETS[name]:X}u, "
                     f"{{{stock}}}, {{{tuned}}}}}, /* {name} */")
    lines.extend("""\
        };
        const uint32_t ai_class = MEM32(esi + 0x97Cu);
        const uint32_t driver = MEM32(esi + 0x978u);
        if (ai_class < 4u) {
            for (unsigned i = 0; i < sizeof(rows) / sizeof(rows[0]); ++i) {
                if (rows[i].driver != driver)
                    continue;
                const uint32_t field = esi + rows[i].field;
                const uint32_t stock = rows[i].stock[ai_class];
                const uint32_t tuned = rows[i].tuned[ai_class];
                if (stock != tuned && MEM32(field) == stock)
                    MEM32(field) = tuned;
                break;
            }
        }
    }""".splitlines())
    return "\n".join(lines) + "\n"


def update_profile_loader(source):
    if source.count(ANCHOR) != 1:
        raise ValueError("Expected a single opponent profile loader tail")
    return source.replace(ANCHOR, driving_code() + ANCHOR, 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", type=Path)
    parser.add_argument("--backup", type=Path, required=True)
    args = parser.parse_args()
    build = PROJECT / "android-prototype/build"
    stage, backup = args.stage.resolve(), args.backup.resolve()
    if any(path == build or not path.is_relative_to(build) for path in (stage, backup)):
        parser.error("stage and new backup must be below android-prototype/build")
    edits = stage_sources(stage, backup, {UNIT: update_profile_loader}, PROFILE,
                          operation=OPERATION, baseline="v0.7.16",
                          base_manifest_sha256=BASE_MANIFEST_SHA256)
    print(json.dumps(edits, indent=2))


if __name__ == "__main__":
    main()

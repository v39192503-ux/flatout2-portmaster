"""Stage the approved FlatOut 2 named-driver balance on the v0.7.7 engine."""

import argparse
import json
from pathlib import Path
import struct

from contact_damage import PROJECT, sha
from nitro_boost import replace_file
from verify_generated import EXE_SHA

UNIT = "recomp_0010.c"
BASELINE_SHA = "64569270248e7ebea2dbd386f2d2e658397373a0efeb547e4d95f1084168c577"
SITE = "0x004092AB"
ANCHOR = "L_004092AB:\n    ebx = MEM32(esi + 0x7C0);"
FIELD_OFFSETS = {
    "Aggression": 0x740,
    "BumpAggression": 0x744,
    "BlockAggression": 0x748,
    "OvertakeAggression": 0x74C,
    "DerbyTargetPlayer": 0x7D0,
}
CHANGES = {
    "2": {"OvertakeAggression": 0.75},
    "4": {"Aggression": 0.45, "BumpAggression": 0.35, "BlockAggression": 0.40,
          "OvertakeAggression": 0.65},
    "5": {"BumpAggression": 0.85, "DerbyTargetPlayer": 0.40},
    "6": {"Aggression": 0.30, "BumpAggression": 0.20, "BlockAggression": 0.30,
          "OvertakeAggression": 0.50},
    "7": {"Aggression": 0.70, "BumpAggression": 0.50, "BlockAggression": 0.90,
          "OvertakeAggression": 0.60},
}


def balance_code():
    lines = [
        "    /* Tune the named profile after the stock loader populates all three profiles. */",
        "    if (MEM32(esi + 0x97C) < 3u) {",
        "        switch (MEM32(esi + 0x978)) {",
    ]
    for driver, fields in CHANGES.items():
        lines.append(f"        case {driver}:")
        for name, value in fields.items():
            bits, = struct.unpack("<I", struct.pack("<f", value))
            lines.append(f"            MEM32(esi + 0x{FIELD_OFFSETS[name]:X}) = "
                         f"0x{bits:08X}u; /* {name} = {value:.2f} */")
        lines.append("            break;")
    lines += ["        }", "    }"]
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", type=Path)
    parser.add_argument("--backup", type=Path, required=True)
    args = parser.parse_args()
    stage = args.stage.resolve()
    build = PROJECT / "android-prototype/build"
    if not stage.is_relative_to(build) or stage == build:
        raise ValueError("Expected a generated source stage below android-prototype/build")

    manifest = stage / "generated-manifest.json"
    unit = stage / "generated" / UNIT
    if manifest.resolve() != manifest or unit.resolve() != unit:
        raise ValueError("The generated stage must contain regular paths")
    manifest_bytes = manifest.read_bytes()
    data = json.loads(manifest_bytes)
    if (data["exe"]["sha256"] != EXE_SHA
            or sum(row["operation"] == "live-standings-v077" for row in data["postprocessing"]) != 1):
        raise ValueError("Expected the FlatOut 2 v0.7.7 source stage")
    original = unit.read_bytes()
    row, = (entry for entry in data["files"] if entry["path"] == UNIT)
    if sha(original) != BASELINE_SHA or row["sha256"] != BASELINE_SHA or row["bytes"] != len(original):
        raise ValueError("Unexpected opponent profile loader unit")
    source = original.decode()
    if source.count(ANCHOR) != 1:
        raise ValueError("Expected one completed profile loader path")
    changed = source.replace(ANCHOR, "L_004092AB:\n" + balance_code() + ANCHOR.split("\n")[1]).encode()

    args.backup.mkdir(parents=True)
    (args.backup / manifest.name).write_bytes(manifest_bytes)
    (args.backup / UNIT).write_bytes(original)
    row.update(sha256=sha(changed), bytes=len(changed))
    data["postprocessing"].append({
        "operation": "opponent-balance-v078",
        "unit": UNIT,
        "before_sha256": BASELINE_SHA,
        "after_sha256": sha(changed),
        "site": SITE,
        "classes": [0, 1, 2],
        "changes": CHANGES,
    })
    replace_file(unit, changed)
    replace_file(manifest, (json.dumps(data, indent=2) + "\n").encode())
    print("Staged the named-driver balance in one stock profile loader")


if __name__ == "__main__":
    main()

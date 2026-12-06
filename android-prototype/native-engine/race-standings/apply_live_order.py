"""Keep the four-column roster in the game's live standings order."""

import argparse
import json
from pathlib import Path

from apply import EXE_SHA, ROOT, sha

BASELINES = {
    "recomp_0365.c": ("777a3d8164f51f0190fb007d88d4db073f0b1a8c290eab342c4969e9d9d72a42", 2),
    "recomp_0366.c": ("6585909be3c3c4ec5781ebb1ab5705cb3647be119a8baf1b921dd87eb940a27f", 11),
    "recomp_0367.c": ("a785b50e2d994f05c6780f25c613fa1aef65c899b9e4b4c62c6c35c5d11d6060", 8),
}


def update_draw(original):
    continuation = " \\" + "\n"
    original = original.replace(
        "        *(float*)ADDR(esp + 4) = cell.left + 3.f * cell.unit;" + continuation
        + "        *(float*)ADDR(esp + 8) = cell.top;" + continuation,
        "        break;" + continuation,
        1,
    )
    original = original.replace(
        "    const uint32_t rank = MEM32(esp + 0x24);" + continuation,
        "    unsigned number;" + continuation
        + "    const unsigned slot = fo2_roster_live_cell(ebx, MEM32(esp + 0x24), &number);" + continuation,
    ).replace("0xD8), rank, &cell)", "0xD8), slot, &cell)")
    start = original.index("        /* Derby skips")
    end = original.index("        const uint32_t old_scale", start)
    rank_draw = original[start:end].splitlines(keepends=True)[2:-1]
    original = (original[:start] + "".join(line[4:] for line in rank_draw).replace("rank + 1u", "number")
                + original[end:])
    return original.replace(
        "    if (fo2_roster_guest_cell(hud, MEM32(esp + 0x20), &cell)) {" + continuation,
        "    unsigned number;" + continuation
        + "    const unsigned slot = fo2_roster_live_cell(ebx, MEM32(esp + 0x20), &number);" + continuation
        + "    if (fo2_roster_guest_cell(hud, slot, &cell)) {" + continuation,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", type=Path)
    parser.add_argument("--backup", type=Path, required=True)
    args = parser.parse_args()
    stage = args.stage.resolve()
    manifest = stage / "generated-manifest.json"
    receipt = manifest.read_bytes()
    data = json.loads(receipt)
    if data["exe"]["sha256"] != EXE_SHA:
        raise ValueError("Unexpected FlatOut 2 executable")
    original_draw = (ROOT / "draw.inc").read_text()
    updated_draw = (ROOT / "live_order.h").read_text() + "\n" + update_draw(original_draw)
    planned = []
    for name, (identity, copies) in BASELINES.items():
        path = stage / "generated" / name
        row, = (item for item in data["files"] if item["path"] == name)
        original = path.read_bytes()
        if (path.resolve() != path or sha(original) != identity or row["sha256"] != identity
                or row["bytes"] != len(original)):
            raise ValueError(f"Unexpected v0.7.6 unit {name}")
        body = original.decode()
        if body.count(original_draw) != 1 or any(
            body.count(f"FO2_ROSTER_{kind}();") != copies for kind in ("NUMBER", "NAME", "VOICE")
        ):
            raise ValueError(f"Unexpected standings draw scope in {name}")
        updated = body.replace(original_draw, updated_draw, 1).encode()
        planned.append((path, row, original, updated))

    args.backup.mkdir(parents=True)
    (args.backup / manifest.name).write_bytes(receipt)
    edits = []
    for path, row, original, updated in planned:
        (args.backup / path.name).write_bytes(original)
        path.write_bytes(updated)
        row.update(sha256=sha(updated), bytes=len(updated))
        edits.append({"path": path.name, "before": sha(original), "after": sha(updated)})
    data["postprocessing"].append({
        "operation": "live-standings-v077", "files": edits, "copies": [21, 21, 21],
        "order": "stock-standings",
    })
    manifest.write_text(json.dumps(data, indent=2) + "\n")
    print("Staged live order in 21 standings draw paths")


if __name__ == "__main__":
    main()

"""Lay out the native FlatOut 2 standings in four columns of two."""

import argparse
import hashlib
import json
from pathlib import Path

EXE_SHA = "612c6c45d6e675b11751fedb3a11d7674fa381cda1921ec852073464c3d5ba20"
ROOT = Path(__file__).resolve().parent
INCLUDE = '#include "recomp_funcs.h"\n'
BASELINES = {
    "recomp_0365.c": ("c4e773ba67530aa09ddc4b857cf51b9a6f5742e423106087eb8be78dcead8f43", (2, 2, 2, 2)),
    "recomp_0366.c": ("581c555038ea7cd407d3526621c7ecf60fa34f9bb56d3047d40eb77654f24e6b", (9, 11, 11, 11)),
    "recomp_0367.c": ("ff8c80222d67b22a659738fb38671fc8900b2a666930da38959788126e2fa587", (0, 8, 8, 8)),
}
SITES = (
    ("004BDAE1", "004B4C50", "esp += 12; /* Omit the standings panel; stock callee pops three arguments. */"),
    ("004BDBB0", "0054E820", "FO2_ROSTER_NUMBER();"),
    ("004BDE09", "0054E820", "FO2_ROSTER_NAME();"),
    ("004BDDBC", "004B4C50", "FO2_ROSTER_VOICE();"),
)


def sha(payload):
    return hashlib.sha256(payload).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", type=Path)
    parser.add_argument("--backup", type=Path, required=True)
    args = parser.parse_args()
    stage = args.stage.resolve()
    manifest = stage / "generated-manifest.json"
    data = json.loads(manifest.read_text())
    if data["exe"]["sha256"] != EXE_SHA:
        raise ValueError("Unexpected FlatOut 2 executable")
    helpers = "\n" + (ROOT / "layout.h").read_text() + "\n" + (ROOT / "draw.inc").read_text() + "\n"
    planned = []
    for name, (identity, counts) in BASELINES.items():
        path = stage / "generated" / name
        original = path.read_bytes()
        row, = (item for item in data["files"] if item["path"] == name)
        if path.resolve() != path or sha(original) != identity or row["sha256"] != identity or row["bytes"] != len(original):
            raise ValueError(f"Unexpected original unit {name}")
        changed = original.decode()
        if changed.count(INCLUDE) != 1:
            raise ValueError(f"Missing function declarations in {name}")
        for (address, target, text), count in zip(SITES, counts):
            anchor = f"    RECOMP_CALL(sub_{target}); /* 0x{address}: call {int(target, 16):#x} */"
            if changed.count(anchor) != count:
                raise ValueError(f"Unexpected copies of {address} in {name}")
            changed = changed.replace(anchor, f"    {text} /* 0x{address} */")
        changed = changed.replace(INCLUDE, INCLUDE + helpers, 1).encode()
        planned.append((path, row, original, changed))

    args.backup.mkdir(parents=True)
    (args.backup / manifest.name).write_bytes(manifest.read_bytes())
    edits = []
    for path, row, original, updated in planned:
        (args.backup / path.name).write_bytes(original)
        path.write_bytes(updated)
        row.update(sha256=sha(updated), bytes=len(updated))
        edits.append({"path": path.name, "before": sha(original), "after": sha(updated)})
    data["postprocessing"].append({
        "operation": "race-standings-v076", "files": edits,
        "copies": [sum(counts[i] for _, counts in BASELINES.values()) for i in range(len(SITES))],
        "columns": 4, "rows": 2, "order": "column-major", "background": False,
    })
    manifest.write_text(json.dumps(data, indent=2) + "\n")
    print("Staged 21 standings draw paths and omitted 11 dark panel draws")


if __name__ == "__main__":
    main()

"""Stage the exact FlatOut 2 guest with boosted contact damage and a local-player discount."""

import argparse
import hashlib
import json
import shutil
from pathlib import Path

from verify_generated import EXE_SHA

PROJECT = Path(__file__).resolve().parents[2]
BASE = PROJECT / "android-prototype/variant-build/local-split-generated"
UNIT = "recomp_0043.c"
BASELINE_SHA = "2f6a135f1ed2b78bb721769dc9a1169543d9ae53c82ff06139e627efc41de6bb"
ADD_DAMAGE = "    _st[0] += (double)*(float*)ADDR(ebp + 0x6AA0); /* 0x00426F11: fadd dword ptr [ebp + 0x6aa0] */\n"
SCALE_DAMAGE = """    /* Scale the accepted contact's delta before accumulation and the stock clamp. */
    if (_st[0] > 0.0) {
        const uint32_t owner = MEM32(ebp + 0x463C);
        const int local_player = owner && MEM32(owner + 0x36C) == 1 && MEM32(owner + 0x33C) == ebp;
        _st[0] *= local_player ? 0.7 : 1.5;
    }
"""


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    build = PROJECT / "android-prototype/build"
    if output == build or not output.is_relative_to(build):
        parser.error("output must be a new directory below android-prototype/build")

    manifest = json.loads((BASE / "generated-manifest.json").read_text())
    if manifest["exe"]["sha256"] != EXE_SHA or sha((PROJECT / "Files/FlatOut2.exe").read_bytes()) != EXE_SHA:
        raise ValueError("Unexpected FlatOut 2 executable identity")
    row, = (entry for entry in manifest["files"] if entry["path"] == UNIT)
    original = (BASE / "generated" / UNIT).read_bytes()
    if sha(original) != BASELINE_SHA or row["sha256"] != BASELINE_SHA or row["bytes"] != len(original):
        raise ValueError("The pinned v0.7.1 damage unit does not match its manifest")
    source = original.decode()
    if source.count(ADD_DAMAGE) != 1 or not (
        source.index("void sub_00426670(void)") < source.index(ADD_DAMAGE) < source.index("void sub_00427470(void)")
    ):
        raise ValueError("The contact damage accumulation moved")
    changed = source.replace(ADD_DAMAGE, SCALE_DAMAGE + ADD_DAMAGE, 1).encode()

    generated = output / "generated"
    output.mkdir()
    generated.mkdir()
    for entry in manifest["files"]:
        name = entry["path"]
        if Path(name).name != name or name in {"", ".", ".."}:
            raise ValueError(f"Invalid generated filename {name!r}")
        if name == UNIT:
            (generated / name).write_bytes(changed)
        else:
            shutil.copyfile(BASE / "generated" / name, generated / name)
    row.update(sha256=sha(changed), bytes=len(changed))
    manifest.setdefault("postprocessing", []).append({
        "operation": "contact-damage-v072",
        "unit": UNIT,
        "before_sha256": BASELINE_SHA,
        "after_sha256": row["sha256"],
        "guest_accumulation": "0x00426F11",
        "positive_delta_multiplier": 1.5,
        "local_player_positive_delta_multiplier": 0.7,
    })
    (output / "generated-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    main()

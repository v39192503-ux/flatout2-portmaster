"""Add the local-player nitro propulsion multiplier to a verified damage stage."""

import argparse
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

from contact_damage import BASE, PROJECT, sha
from verify_generated import EXE_SHA

UNIT = "recomp_0050.c"
BASELINE_SHA = "9a4d07b3bf2a3fb33eb4780261e92d1b6b7d20d1b0132d6458441d1b17bc716e"
ADD_PROPULSION = "    _st[0] += (double)*(float*)ADDR(esp + 0x2C); /* 0x0042B371: fadd dword ptr [esp + 0x2c] */\n"
BOOST = """    /* Scale the active nitro contribution before adding ordinary propulsion. */
    {
        const uint32_t owner = MEM32(edi + 0x463C);
        if (owner && MEM32(owner + 0x36C) == 1 && MEM32(owner + 0x33C) == edi) {
            _st[0] *= 1.3;
        }
    }
"""


def replace_file(path, data):
    with NamedTemporaryFile(dir=path.parent, delete=False) as output:
        temporary = Path(output.name)
        try:
            output.write(data)
            output.close()
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", type=Path)
    stage = parser.parse_args().stage.resolve()
    build = PROJECT / "android-prototype/build"
    if stage == build or not stage.is_relative_to(build):
        parser.error("stage must be an existing generated source stage below android-prototype/build")

    manifest_path = stage / "generated-manifest.json"
    unit_path = stage / "generated" / UNIT
    if manifest_path.is_symlink() or unit_path.resolve() != unit_path:
        raise ValueError("The generated stage must contain regular paths")
    manifest = json.loads(manifest_path.read_text())
    if manifest["exe"]["sha256"] != EXE_SHA:
        raise ValueError("Unexpected FlatOut 2 executable identity")
    operations = manifest["postprocessing"]
    nitro_operations = [row for row in operations if row["operation"] == "nitro-boost-v073"]
    damage, = (row for row in operations if row["operation"] == "contact-damage-v072")
    if (damage["unit"] != "recomp_0043.c"
            or damage["after_sha256"] != sha((stage / "generated" / "recomp_0043.c").read_bytes())):
        raise ValueError("Unexpected contact damage source stage")

    original = (BASE / "generated" / UNIT).read_bytes()
    if sha(original) != BASELINE_SHA:
        raise ValueError("Unexpected stock nitro unit")
    source = original.decode()
    if source.count(ADD_PROPULSION) != 2:
        raise ValueError("Expected both copies of the nitro propulsion addition")
    changed = source.replace(ADD_PROPULSION, BOOST + ADD_PROPULSION).encode()
    operation = {
        "operation": "nitro-boost-v073",
        "unit": UNIT,
        "before_sha256": BASELINE_SHA,
        "after_sha256": sha(changed),
        "guest_addition": "0x0042B371",
        "local_player_multiplier": 1.3,
        "occurrences": 2,
    }
    row, = (entry for entry in manifest["files"] if entry["path"] == UNIT)
    current = unit_path.read_bytes()
    if nitro_operations:
        if (nitro_operations != [operation] or current != changed
                or row["sha256"] != operation["after_sha256"] or row["bytes"] != len(changed)):
            raise ValueError("Staged nitro source does not match its manifest")
        print(f"Already staged {UNIT} at both nitro propulsion sites")
        return
    if row["sha256"] != BASELINE_SHA or row["bytes"] != len(original):
        raise ValueError("Unexpected pre-nitro manifest")
    if current not in (original, changed):
        raise ValueError("Unexpected pre-nitro source")
    if current == original:
        replace_file(unit_path, changed)
    row.update(sha256=operation["after_sha256"], bytes=len(changed))
    operations.append(operation)
    replace_file(manifest_path, (json.dumps(manifest, indent=2) + "\n").encode())
    print(f"Staged {UNIT} at both nitro propulsion sites")


if __name__ == "__main__":
    main()

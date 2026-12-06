"""Stage the selected Ultimate Carnage 3.5 body values on the v0.7.4 engine."""

import argparse
import json
from pathlib import Path

from contact_damage import PROJECT, sha
from nitro_boost import replace_file
from road_poles import INCLUDES, insert_once
from verify_generated import EXE_SHA

UNIT = "recomp_0708.c"
V074_SHA = "a2433f3ca90a60b09678a8bf359a9356ee14f555ed4db06f2334c8ae81527629"
MOD_SHA = "f2103e1e2b8af1b78aca0b3a0a3bce5ef135558cadc9ef8ff4d40bf30d112211"
HELPER = Path(__file__).with_suffix(".c")
STORE_RESTITUTION = "    { float _v = (float)fp_pop(); *(float*)ADDR(esp + 0x44) = _v; } /* 0x00591119: fstp dword ptr [esp + 0x44] */\n"
TUNE_BODY = """    {
        const uint32_t type_name = MEM32(esp + 0x3C);
        const uint32_t model_name = MEM32(esp + 0x50);
        _st[0] = apply_uc35_weight(ebp + 0x30, type_name ? (const char*)ADDR(type_name) : NULL,
                                   model_name ? (const char*)ADDR(model_name) : NULL,
                                   (float*)ADDR(esp + 0x54), _st[0]);
    }
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", type=Path)
    stage = parser.parse_args().stage.resolve()
    build = PROJECT / "android-prototype/build"
    if stage == build or not stage.is_relative_to(build):
        parser.error("stage must be a generated source stage below android-prototype/build")

    manifest_path = stage / "generated-manifest.json"
    unit_path = stage / "generated" / UNIT
    if manifest_path.is_symlink() or unit_path.resolve() != unit_path:
        raise ValueError("The generated stage must contain regular paths")
    manifest = json.loads(manifest_path.read_text())
    if manifest["exe"]["sha256"] != EXE_SHA:
        raise ValueError("Unexpected FlatOut 2 executable identity")
    operations = manifest["postprocessing"]
    poles, = (row for row in operations if row["operation"] == "road-poles-v074")
    pole_unit, = (row for row in poles["units"] if row["unit"] == UNIT)
    if pole_unit["after_sha256"] != V074_SHA:
        raise ValueError("Unexpected v0.7.4 pole initializer")
    previous = [row for row in operations if row["operation"] == "road-weights-uc35-v075"]

    source = unit_path.read_text()
    helper = "\n" + HELPER.read_text()
    helper_anchor = '#include <math.h>\n#include <string.h>\n'
    # The v0.7.4 registry is defined before the original generated includes.
    if source.count(helper) == source.count(TUNE_BODY) == 1:
        stock = source.replace(helper, "", 1).replace(TUNE_BODY, "", 1)
    else:
        stock = source
    if sha(stock.encode()) != V074_SHA or stock.count(INCLUDES) != 1:
        raise ValueError("The supplied initializer data differs from v0.7.4")
    updated = insert_once(stock, helper_anchor, helper)
    updated = insert_once(updated, STORE_RESTITUTION, TUNE_BODY, before=True)
    payload = updated.encode()
    operation = {
        "operation": "road-weights-uc35-v075",
        "unit": UNIT,
        "before_sha256": V074_SHA,
        "after_sha256": sha(payload),
        "guest_restitution": "0x00591119",
        "source_mod_sha256": MOD_SHA,
    }
    row, = (entry for entry in manifest["files"] if entry["path"] == UNIT)
    if previous:
        if previous != [operation] or source != updated or row["sha256"] != sha(payload) or row["bytes"] != len(payload):
            raise ValueError("Staged UC 3.5 initializer differs from its manifest")
    else:
        if row["sha256"] != V074_SHA or row["bytes"] != len(stock.encode()) or source not in (stock, updated):
            raise ValueError("Unexpected pre-UC 3.5 initializer stage")
        if source == stock:
            replace_file(unit_path, payload)
        row.update(sha256=sha(payload), bytes=len(payload))
        operations.append(operation)
        replace_file(manifest_path, (json.dumps(manifest, indent=2) + "\n").encode())
    print("Verified selected UC 3.5 body parameters at the FlatOut 2 initializer")


if __name__ == "__main__":
    main()

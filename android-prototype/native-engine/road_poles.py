"""Stage scoped dynamic road-pole mass and accepted contact damage tuning."""

import argparse
import json
from pathlib import Path

from contact_damage import ADD_DAMAGE, BASE, PROJECT, SCALE_DAMAGE, sha
from nitro_boost import replace_file
from verify_generated import EXE_SHA

HELPER = Path(__file__).with_suffix(".c")
MASS = "    { float _v = (float)fp_pop(); *(float*)ADDR(esp + 0x54) = _v; } /* 0x0059110B: fstp dword ptr [esp + 0x54] */\n"
SCALE_MASS = """    {
        const uint32_t type_name = MEM32(esp + 0x3C);
        const uint32_t model_name = MEM32(esp + 0x50);
        _st[0] = road_pole_mass(ebp + 0x30, type_name ? (const char*)ADDR(type_name) : NULL,
                                model_name ? (const char*)ADDR(model_name) : NULL, _st[0]);
    }
"""
BASE_DESTRUCTION = "    MEM32(esi) = 0x0067CD8Cu; /* 0x00590FA6: mov dword ptr [esi], 0x67cd8c */\n"
HINGE_DESTRUCTION = "    MEM32(esi) = 0x0067CD8Cu; /* 0x005A3560: mov dword ptr [esi], 0x67cd8c */\n"
JOINT_DESTRUCTION = "    MEM32(esi) = 0x0067CD8Cu; /* 0x005A3B6F: mov dword ptr [esi], 0x67cd8c */\n"
FORGET_BODY = "    forget_road_pole_body(esi + 0x30);\n"
ROLE_DAMAGE = "        _st[0] *= local_player ? 0.7 : 1.5;\n"
SCALE_POLE_DAMAGE = """        if (is_road_pole_body(MEM32(ebx + 0x34))) {
            _st[0] *= 1.3;
        }
"""
INCLUDES = '#include "recomp_funcs.h"\n'
EXPECTED = {
    "recomp_0043.c": "a5b461c04cad5e529f5938aa75f910e1a265010e3196a9bc5a27f8f18d132aca",
    "recomp_0708.c": "ed439ae698eb6fb260551c0061538efe3de616781c8d40596e5387ca11387ea2",
    "recomp_0724.c": "c22eabcd41e01db87aa82623872db8e97e2901f49c470e0b4a6c6309a75c9932",
}


def insert_once(source, anchor, insertion, *, before=False):
    if source.count(anchor) != 1:
        raise ValueError(f"Road pole source anchor moved: {anchor.strip()}")
    replacement = insertion + anchor if before else anchor + insertion
    return source.replace(anchor, replacement, 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", type=Path)
    stage = parser.parse_args().stage.resolve()
    build = PROJECT / "android-prototype/build"
    if stage == build or not stage.is_relative_to(build):
        parser.error("stage must be an existing generated source stage below android-prototype/build")

    manifest_path = stage / "generated-manifest.json"
    if manifest_path.is_symlink():
        raise ValueError("The generated manifest must be a regular path")
    manifest = json.loads(manifest_path.read_text())
    if manifest["exe"]["sha256"] != EXE_SHA:
        raise ValueError("Unexpected FlatOut 2 executable identity")
    operations = manifest["postprocessing"]
    poles = [row for row in operations if row["operation"] == "road-poles-v074"]
    nitro, = (row for row in operations if row["operation"] == "nitro-boost-v073")
    if nitro["after_sha256"] != sha((stage / "generated" / "recomp_0050.c").read_bytes()):
        raise ValueError("Unexpected v0.7.3 nitro stage")
    damage, = (row for row in operations if row["operation"] == "contact-damage-v072")
    if damage["after_sha256"] != EXPECTED["recomp_0043.c"]:
        raise ValueError("Unexpected v0.7.2 contact damage stage")

    stock = {name: (BASE / "generated" / name).read_text() for name in EXPECTED}
    stock["recomp_0043.c"] = insert_once(stock["recomp_0043.c"], ADD_DAMAGE, SCALE_DAMAGE, before=True)
    for name, expected in EXPECTED.items():
        if sha(stock[name].encode()) != expected:
            raise ValueError(f"Unexpected baseline generated unit: {name}")
    changed = dict(stock)
    changed["recomp_0043.c"] = insert_once(changed["recomp_0043.c"], ROLE_DAMAGE, SCALE_POLE_DAMAGE)
    changed["recomp_0043.c"] = insert_once(changed["recomp_0043.c"], INCLUDES,
                                              "\nextern int is_road_pole_body(uint32_t body);\n")
    changed["recomp_0708.c"] = insert_once(changed["recomp_0708.c"], MASS, SCALE_MASS, before=True)
    changed["recomp_0708.c"] = insert_once(changed["recomp_0708.c"], BASE_DESTRUCTION, FORGET_BODY, before=True)
    changed["recomp_0708.c"] = insert_once(changed["recomp_0708.c"], INCLUDES, "\n" + HELPER.read_text())
    for anchor in (HINGE_DESTRUCTION, JOINT_DESTRUCTION):
        changed["recomp_0724.c"] = insert_once(changed["recomp_0724.c"], anchor, FORGET_BODY, before=True)
    changed["recomp_0724.c"] = insert_once(changed["recomp_0724.c"], INCLUDES,
                                              "\nextern void forget_road_pole_body(uint32_t body);\n")
    operation = {
        "operation": "road-poles-v074",
        "units": [{"unit": name, "before_sha256": EXPECTED[name], "after_sha256": sha(source.encode())}
                  for name, source in changed.items()],
        "guest_mass": "0x0059110B",
        "guest_damage": "0x00426F11",
        "mass_multiplier": 1.3,
        "positive_delta_multiplier": 1.3,
    }
    if poles and poles != [operation]:
        raise ValueError("Unexpected existing road pole operation")

    updates = []
    for edit in operation["units"]:
        name = edit["unit"]
        path = stage / "generated" / name
        row, = (entry for entry in manifest["files"] if entry["path"] == name)
        original, updated = stock[name].encode(), changed[name].encode()
        current = path.read_bytes()
        recorded = updated if poles else original
        accepted = (updated,) if poles else (original, updated)
        if (path.resolve() != path or current not in accepted or row["sha256"] != sha(recorded)
                or row["bytes"] != len(recorded)):
            raise ValueError(f"Unexpected generated source stage: {name}")
        if current != updated:
            updates.append((path, updated))
        row.update(sha256=edit["after_sha256"], bytes=len(updated))
    if not poles:
        for path, payload in updates:
            replace_file(path, payload)
        operations.append(operation)
        replace_file(manifest_path, (json.dumps(manifest, indent=2) + "\n").encode())
    print("Verified road pole edits for mass, contact damage and all three destructors")


if __name__ == "__main__":
    main()

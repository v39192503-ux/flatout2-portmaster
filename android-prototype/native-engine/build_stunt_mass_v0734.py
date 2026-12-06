#!/usr/bin/env python3
"""Relink v0.7.33 with original track-object masses in stunt events."""

import argparse
import json
import os
from pathlib import Path
import subprocess

from build_graphics_v0732 import BUILD, PROJECT, digest, write_json


BASE = BUILD / "v0732-graphics-final"
STOCK = BUILD / "v072-damage"
UNIT = "recomp_0708.c"
SOURCE_SHA = "cad7a1e685eb39f89fa15f96603b16c384cf289a84bd1bb22e2f8e7cb22749cf"
OBJECT_SHA = "6a805ce6e04164829a53767bb0d2a2f248bc12352baf95eeb097a1ee9651765a"
TYPE = "(MEM32(esp + 0x3C) ? (const char*)ADDR(MEM32(esp + 0x3C)) : NULL)"
OLD = f"    _st[0] = uc_object_mass({TYPE}, _st[0]);\n    _st[0] = uc_variant2_mass({TYPE}, _st[0]);"


def transform(source, trace):
    if source.count(OLD) != 1:
        raise ValueError("Expected the two mass overrides at the stock Mass store")
    guard = "!stunt"
    before = after = ""
    if trace:
        guard += ' || getenv("FO2_TEST_TUNED_STUNT_MASS")'
        before = """        const double original = _st[0];
        const double tuned = uc_variant2_mass(type, uc_object_mass(type, original));
"""
        after = """        if (original != tuned) {
            fprintf(stderr, "STUNT_MASS event=%u subtype=%u track_flag=%u type=%s original=%g configured=%g applied=%g\\n",
                    flow ? MEM32(flow + 0x4ACu) : 255u, flow ? MEM32(flow + 0x4B0u) : 255u,
                    (unsigned)MEM8(0x8DA516u), type, original, tuned, (double)_st[0]);
        }
"""
        source = source.replace("#include <string.h>", "#include <string.h>\n#include <stdio.h>\n#include <stdlib.h>", 1)
    new = f"""    {{
        const uint32_t flow = MEM32(0x8E8410u);
        const int stunt = flow && MEM32(flow + 0x4ACu) == 2u;
        const char* type = {TYPE};
{before}        if ({guard}) {{
            _st[0] = uc_object_mass(type, _st[0]);
            _st[0] = uc_variant2_mass(type, _st[0]);
        }}
{after}    }}"""
    return source.replace(OLD, new)


def build(out, trace=False):
    if out.parent != BUILD or out.exists():
        raise ValueError("Choose a new directory under android-prototype/build")
    base = json.loads((BASE / "graphics-link.json").read_text())
    release = json.loads((PROJECT / "releases/v0.7.33/release.json").read_text())
    if digest(BASE / "libmain.so") != release["engine_sha256"] or base["engine_sha256"] != release["engine_sha256"]:
        raise ValueError("Retained engine does not match v0.7.33")
    recipes = json.loads((STOCK / "native/compile_commands.json").read_text())
    recipe, = (row for row in recipes if Path(row["file"]).name == UNIT)
    original = Path(recipe["file"])
    old_object = Path(recipe["output"])
    link = base["link_command"][:]
    if digest(original) != SOURCE_SHA or digest(old_object) != OBJECT_SHA or link.count(str(old_object)) != 1:
        raise ValueError("Track-object source or linked object does not match the baseline")

    out.mkdir()
    staged = out / UNIT
    staged.write_text(transform(original.read_text(), trace))
    obj = out / old_object.name
    command = recipe["arguments"][:]
    for flag, value in {"-c": staged, "-o": obj, "-MT": obj, "-MF": obj.with_suffix(".d")}.items():
        command[command.index(flag) + 1] = str(value)
    library = Path(command[0]).parent.parent / "lib"
    env = dict(os.environ, LD_LIBRARY_PATH=str(library), TMPDIR=str(out))
    subprocess.run(command, cwd=PROJECT, env=env, check=True)
    link[link.index(str(old_object))] = str(obj)
    engine = out / "libmain.so"
    link[link.index("-o") + 1] = str(engine)
    subprocess.run(link, cwd=PROJECT, env=env, check=True)
    write_json(out / "link.json", {
        "baseline_engine_sha256": release["engine_sha256"],
        "base_source_sha256": SOURCE_SHA,
        "base_object_sha256": OBJECT_SHA,
        "source_sha256": digest(staged),
        "object_sha256": digest(obj),
        "engine_sha256": digest(engine),
        "diagnostic": trace,
        "link_command": link,
    })
    print(digest(engine), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--trace", action="store_true")
    args = parser.parse_args()
    build(args.output.resolve(), args.trace)

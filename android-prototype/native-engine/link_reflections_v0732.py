#!/usr/bin/env python3
"""Add the optional body and tire reflection override to the v0.7.32 engine."""

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess


PROJECT = Path(__file__).resolve().parents[2]
BUILD = PROJECT / "android-prototype/build"
STOCK = BUILD / "v072-damage"
BASE = BUILD / "v0732-graphics-base"
OUT = BUILD / "v0732-graphics-final"
UNIT = "recomp_0734.c"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")


def main():
    link = json.loads((BASE / "graphics-link.json").read_text())
    release = json.loads((PROJECT / "releases/v0.7.31/release.json").read_text())
    if link["base_engine_sha256"] != release["engine_sha256"] or digest(BASE / "libmain.so") != link["engine_sha256"]:
        raise ValueError("Track-detail build does not match its release and link receipts")
    source = STOCK / "source-v072/generated" / UNIT
    source_sha = digest(source)
    if source_sha != "8382229093c792c070b4589e42d666274a37dade3d9bac034a799f1748d91300":
        raise ValueError("Unexpected original material loader source")
    recipes = json.loads((STOCK / "native/compile_commands.json").read_text())
    recipe, = [row for row in recipes if Path(row["file"]).name == UNIT]
    old_object = Path(recipe["output"])
    old_digest = digest(old_object)
    if old_digest != "a3fc42f94a2c38577851d6f098d794022e986cfd3f8d9b2db8105444ae4e0302":
        raise ValueError("Unexpected original material loader object")

    OUT.mkdir(exist_ok=True)
    changed_source = OUT / UNIT
    header = Path(__file__).with_name("car_reflections.h")
    shutil.copyfile(header, OUT / header.name)
    text = source.read_text()
    call = "    RECOMP_CALL(sub_005FFA92); /* 0x005AC497: call 0x5ffa92 */"
    if text.count(call) != 3 or text.count('#include <string.h>') != 1:
        raise ValueError("Expected three lifted copies of D3DXCreateEffect")
    text = text.replace('#include <string.h>', '#include <string.h>\n#include "car_reflections.h"')
    text = text.replace(call, "    fo2_disable_material_reflection((char *)ADDR(ebx),edi);\n" + call)
    changed_source.write_text(text)

    obj = OUT / old_object.name
    command = recipe["arguments"][:]
    for flag, value in {"-c":changed_source,"-o":obj,"-MT":obj,"-MF":obj.with_suffix(".d")}.items():
        command[command.index(flag) + 1] = str(value)
    clang = Path(command[0]).parent.parent
    env = dict(os.environ, LD_LIBRARY_PATH=str(clang / "lib"), TMPDIR=str(OUT))
    subprocess.run(command, cwd=PROJECT, env=env, check=True)
    linker = link["link_command"][:]
    linker[linker.index(str(old_object))] = str(obj)
    linker[linker.index("-o") + 1] = str(OUT / "libmain.so")
    subprocess.run(linker, cwd=PROJECT, env=env, check=True)

    link["changed_objects"][str(old_object)] = {"old_sha256":old_digest,"path":str(obj),"sha256":digest(obj),"command":command}
    previous_delta = Path(link["generated_source_delta_manifest"])
    if digest(previous_delta) != link["generated_source_delta_manifest_sha256"]:
        raise ValueError("Track-detail source delta was changed")
    delta = OUT / "generated-source-delta.json"
    write_json(delta, {
        "schema":"flatout-generated-source-delta-v2",
        "base_engine_sha256":release["engine_sha256"],
        "base_build_generated_manifest_sha256":release["base_generated_manifest_sha256"],
        "base_release_generated_source_delta_sha256":release["generated_source_delta_manifest_sha256"],
        "track_detail":json.loads(previous_delta.read_text()),
        "material_reflections":{
            "source":UNIT,"base_source_sha256":source_sha,"modified_source_sha256":digest(changed_source),
            "modified_object_sha256":digest(obj),"helper_sha256":digest(header),
        },
    })
    link.update(engine_sha256=digest(OUT / "libmain.so"),link_command=linker,
                base_build_generated_manifest_sha256=release["base_generated_manifest_sha256"],
                generated_source_delta_manifest=str(delta),generated_source_delta_manifest_sha256=digest(delta))
    write_json(OUT / "graphics-link.json", link)
    print(link["engine_sha256"])


if __name__ == "__main__":
    main()

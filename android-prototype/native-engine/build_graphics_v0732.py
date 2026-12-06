#!/usr/bin/env python3
"""Relink the exact v0.7.31 engine with the new graphics startup options."""

import hashlib
import json
import os
from pathlib import Path
import subprocess


PROJECT = Path(__file__).resolve().parents[2]
BUILD = PROJECT / "android-prototype/build"
BASE = BUILD / "v0731-graphics-final"
OUT = BUILD / "v0732-graphics-base"
GUEST_OBJECT = "generated_guest_objects-recomp_0100-89b3e689aa.o"
ENTRY_OBJECT = "host_objects-android_entry-c8460acb35.o"


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")


def inject_after(source, anchor, addition):
    if source.count(anchor) != 1:
        raise ValueError(f"Expected one track-detail injection anchor: {anchor}")
    return source.replace(anchor, anchor + "\n" + addition)


def main():
    base = json.loads((BASE / "graphics-link.json").read_text())
    release = json.loads((PROJECT / "releases/v0.7.31/release.json").read_text())
    baseline_digest = release["engine_sha256"]
    delta_digest = release["generated_source_delta_manifest_sha256"]
    if (base["engine_sha256"] != baseline_digest or digest(BASE / "libmain.so") != baseline_digest
            or base["generated_source_delta_manifest_sha256"] != delta_digest
            or digest(base["generated_source_delta_manifest"]) != delta_digest):
        raise ValueError("Retained v0.7.31 engine and source receipt must match the release")

    OUT.mkdir(exist_ok=True)
    library_path = PROJECT / "android-prototype/local-toolchain/handoff/toolchain/clang/lib"
    env = dict(os.environ, LD_LIBRARY_PATH=f"{library_path}:{os.environ.get('LD_LIBRARY_PATH', '')}")
    link = base["link_command"][:]
    link[-1] = str(OUT / "baseline.so")
    subprocess.run(link, cwd=PROJECT, env=env, check=True)
    if digest(OUT / "baseline.so") != baseline_digest:
        raise ValueError("Baseline relink differs from v0.7.31")

    source = Path(base["generated_source"])
    source_digest = digest(source)
    if source_digest != base["generated_source_sha256"]:
        raise ValueError("Unexpected retained track graphics source")
    generated = inject_after(
        source.read_text(),
        "extern int fo2_android_view_distance(void);",
        "extern int fo2_android_track_detail(void);",
    )
    generated = inject_after(
        generated,
        "    { int v = fo2_android_view_distance(); if (v >= 0) MEM32(0x69C2EC) = (uint32_t)v; }",
        "    { int v = fo2_android_track_detail(); if (v >= 0) MEM32(0x69C2E4) = (uint32_t)v; }",
    )
    staged = OUT / "recomp_0100.c"
    staged.write_text(generated)

    changed = {}
    for name in (GUEST_OBJECT, ENTRY_OBJECT):
        original = str(BASE / name)
        recipe = next(row for row in base["changed_objects"].values() if row["path"] == original)
        object_digest = digest(original)
        if object_digest != recipe["sha256"]:
            raise ValueError(f"Retained baseline object differs: {name}")
        command = recipe["command"][:]
        output = OUT / name
        for flag, value in (("-MF", str(output) + ".d"), ("-MT", str(output)), ("-o", str(output))):
            command[command.index(flag) + 1] = value
        if name == GUEST_OBJECT:
            command[command.index("-c") + 1] = str(staged)
        subprocess.run(command, cwd=PROJECT, env=env, check=True)
        changed[original] = {
            "old_sha256": object_digest,
            "path": str(output),
            "sha256": digest(output),
            "command": command,
        }
        link[link.index(original)] = str(output)

    link[-1] = str(OUT / "libmain.so")
    subprocess.run(link, cwd=PROJECT, env=env, check=True)
    delta = OUT / "generated-source-delta.json"
    write_json(delta, {
        "schema": "flatout-generated-source-delta-v1",
        "base_release_engine_sha256": baseline_digest,
        "base_release_generated_source_delta_sha256": delta_digest,
        "source": "recomp_0100.c",
        "base_source_sha256": source_digest,
        "modified_source_sha256": digest(staged),
        "modified_object_sha256": changed[str(BASE / GUEST_OBJECT)]["sha256"],
    })
    receipt = {
        "base_engine_sha256": baseline_digest,
        "baseline_relink_sha256": digest(OUT / "baseline.so"),
        "engine_sha256": digest(OUT / "libmain.so"),
        "base_release_generated_manifest_sha256": release["base_generated_manifest_sha256"],
        "base_release_generated_source_delta_manifest_sha256": delta_digest,
        "generated_source_delta_manifest": str(delta),
        "generated_source_delta_manifest_sha256": digest(delta),
        "generated_source": str(staged),
        "generated_source_sha256": digest(staged),
        "changed_objects": changed,
        "link_command": link,
        "gameplay_tested": False,
    }
    write_json(OUT / "graphics-link.json", receipt)
    print("engine", receipt["engine_sha256"])
    print("delta", receipt["generated_source_delta_manifest_sha256"])


if __name__ == "__main__":
    main()

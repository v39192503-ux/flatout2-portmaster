#!/usr/bin/env python3
"""Apply linked launcher resources and optional verified code to a FlatOut 2 APK."""

import argparse
import hashlib
import io
import json
from pathlib import Path
import shutil
import struct
import zipfile


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def repack(base_path, resources_path, output_path, version, version_code, *, dex=None, engine=None, link=None, base_release=None):
    metadata_path = "assets/runtime-components.json"
    engine_path = "lib/arm64-v8a/libmain.so"
    code = {}
    dex_digest = None
    if dex is not None:
        if not dex.is_file():
            raise ValueError("Missing replacement Android DEX")
        code["classes.dex"] = dex
        dex_digest = sha256(dex)
    if engine is not None:
        if dex is None or link is None or base_release is None:
            raise ValueError("Replacing the engine requires matching DEX and build receipts")
        base_identity = json.loads(base_release.read_text())
        engine_identity = json.loads(link.read_text())
        base_manifest = base_identity.get("base_generated_manifest_sha256", base_identity.get("generated_manifest_sha256"))
        base_delta = base_identity.get("generated_source_delta_manifest_sha256")
        if (sha256(base_path) != base_identity["sha256"]
                or engine_identity["base_engine_sha256"] != base_identity["engine_sha256"]
                or sha256(engine) != engine_identity["engine_sha256"]):
            raise ValueError("APK or engine differs from its build receipt")
        delta = Path(engine_identity["generated_source_delta_manifest"])
        if (engine_identity["base_release_generated_manifest_sha256"] != base_manifest
                or engine_identity.get("base_release_generated_source_delta_manifest_sha256") != base_delta
                or sha256(delta) != engine_identity["generated_source_delta_manifest_sha256"]
                or json.loads(delta.read_text())["base_build_generated_manifest_sha256"] != engine_identity["base_build_generated_manifest_sha256"]):
            raise ValueError("Generated source delta differs from its build receipt")
        code[engine_path] = engine
    linked_names = {"AndroidManifest.xml", "resources.arsc"}
    zipfile.ZIP64_LIMIT = 0xffffffff
    with zipfile.ZipFile(base_path) as base, zipfile.ZipFile(resources_path) as resources:
        metadata = json.loads(base.read(metadata_path))
        application = metadata["application"]
        if application["package"] != "flatout.com" or version_code <= application["versionCode"]:
            raise ValueError("Expected a FlatOut 2 APK with an earlier version code")
        application.update(versionName=version, versionCode=version_code)
        metadata["status"] = f"FlatOut 2 v{version} launcher update" if code else f"FlatOut 2 v{version} launcher icon update"
        if engine is not None:
            original_engine = metadata["engine"]
            original_manifest = original_engine.get("base_generated_manifest_sha256", original_engine.get("generated_manifest_sha256"))
            if (original_engine["sha256"] != engine_identity["base_engine_sha256"]
                    or original_manifest != engine_identity["base_build_generated_manifest_sha256"]
                    or original_engine.get("generated_source_delta_manifest_sha256") != base_delta):
                raise ValueError("Baseline APK metadata differs from the engine link receipt")
            original_engine.update(sha256=engine_identity["engine_sha256"], bytes=engine.stat().st_size,
                                   gameplay_tested=False)
            original_engine["build_fingerprint"] = sha256(link)
            original_engine.pop("generated_manifest_sha256", None)
            original_engine["base_generated_manifest_sha256"] = engine_identity["base_build_generated_manifest_sha256"]
            original_engine["base_release_record_generated_manifest_sha256"] = base_identity.get(
                "base_release_record_generated_manifest_sha256", base_manifest)
            if base_delta is not None:
                original_engine["base_release_generated_source_delta_manifest_sha256"] = base_delta
            original_engine["generated_source_delta_manifest_sha256"] = engine_identity["generated_source_delta_manifest_sha256"]
            metadata["launcher_graphics"] = {"base_engine_sha256": engine_identity["base_engine_sha256"],
                                             "link_receipt_sha256": sha256(link)}
        if dex_digest is not None and "race_hud" in metadata["engine"]:
            metadata["engine"]["race_hud"]["controls_dex_sha256"] = dex_digest
        metadata_bytes = (json.dumps(metadata, indent=2) + "\n").encode()

        if not linked_names <= set(resources.namelist()) or any(
                name not in linked_names and not name.startswith("res/") for name in resources.namelist()):
            raise ValueError("Expected aapt2-linked Android resources")
        entries = [(base, entry) for entry in base.infolist() if entry.filename not in linked_names
                   and not entry.filename.startswith(("res/", "META-INF/"))]
        entries.extend((resources, entry) for entry in resources.infolist())
        if len({entry.filename for _, entry in entries}) != len(entries):
            raise ValueError("Duplicate APK entry")

        with zipfile.ZipFile(output_path, "x", allowZip64=False) as output:
            for archive, entry in entries:
                name = entry.filename
                info = zipfile.ZipInfo(name, entry.date_time)
                info.compress_type = entry.compress_type
                info.external_attr = entry.external_attr
                replacement = code.get(name)
                info.file_size = (replacement.stat().st_size if replacement else
                                  len(metadata_bytes) if name == metadata_path else entry.file_size)
                if info.compress_type == zipfile.ZIP_STORED:
                    alignment = 16384 if name.startswith("lib/") and name.endswith(".so") else 4
                    padding = (-(output.fp.tell() + 30 + len(name.encode()) + 4)) % alignment
                    info.extra = struct.pack("<HH", 0xd935, padding) + bytes(padding)
                source = (replacement.open("rb") if replacement else
                          io.BytesIO(metadata_bytes) if name == metadata_path else archive.open(entry))
                with source, output.open(info, "w") as destination:
                    shutil.copyfileobj(source, destination, 1024 * 1024)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("resources", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--version", required=True)
    parser.add_argument("--version-code", type=int, required=True)
    parser.add_argument("--dex", type=Path)
    parser.add_argument("--engine", type=Path)
    parser.add_argument("--engine-link", type=Path)
    parser.add_argument("--base-release", type=Path)
    args = parser.parse_args()
    repack(args.base, args.resources, args.output, args.version, args.version_code, dex=args.dex,
           engine=args.engine, link=args.engine_link, base_release=args.base_release)

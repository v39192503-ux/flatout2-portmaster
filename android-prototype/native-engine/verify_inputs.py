"""Verify pinned source bytes and genuine SDL2 headers; never alter inputs."""
import argparse
import hashlib
import json
from pathlib import Path
import tarfile

SDL_SHA256 = "5f5993c530f084535c65a6879e9b26ad441169b3e25d789d83287040a9ca5165"

def sha256(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", required=True, type=Path)
    parser.add_argument("--sdl", required=True, type=Path)
    parser.add_argument("--sdl-archive", required=True, type=Path)
    parser.add_argument("--record", required=True, type=Path)
    args = parser.parse_args()
    inventory_path = Path(__file__).with_name("runtime-source-inventory.json")
    inventory = json.loads(inventory_path.read_text())
    for entry in inventory["inputs"]:
        source = args.port / entry["path"]
        if not source.is_file() or source.stat().st_size != entry["bytes"]:
            raise ValueError(f"Missing/size-mismatched pinned input: {entry['path']}")
        if sha256(source) != entry["sha256"]:
            raise ValueError(f"Modified pinned input: {entry['path']}")
    if sha256(args.sdl_archive) != SDL_SHA256:
        raise ValueError("SDL2 archive SHA-256 does not match the retained source download")
    headers = []
    with tarfile.open(args.sdl_archive, "r:gz") as archive:
        for member in sorted(archive.getmembers(), key=lambda item: item.name):
            prefix = "SDL2-2.32.10/include/"
            if not member.name.startswith(prefix) or not member.name.endswith(".h"):
                continue
            if not member.isfile():
                raise ValueError(f"Unexpected SDL header entry type: {member.name}")
            relative = Path(member.name).relative_to("SDL2-2.32.10")
            if ".." in relative.parts:
                raise ValueError("Unsafe SDL header path")
            with archive.extractfile(member) as source:
                expected = hashlib.file_digest(source, "sha256").hexdigest()
            actual_path = args.sdl / relative
            if not actual_path.is_file() or sha256(actual_path) != expected:
                raise ValueError(f"SDL header differs from pinned source archive: {relative}")
            headers.append({"path": relative.as_posix(), "sha256": expected})
    if len(headers) < 50 or not any(e["path"] == "include/SDL_config_android.h" for e in headers):
        raise ValueError("Expected SDL2 Android header set is missing")
    record = {"port_commit": inventory["port_commit"],
              "source_inventory_sha256": sha256(inventory_path),
              "verified_port_files": len(inventory["inputs"]),
              "sdl_archive_sha256": SDL_SHA256, "sdl_headers": headers}
    args.record.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
    print(f"Verified {len(inventory['inputs'])} pinned port files and {len(headers)} SDL2 headers")

if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Fail-closed source-tree checks for the GitHub-hosted launcher validation job."""
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
APP = ROOT / "android-prototype" / "app"
PROTECTED_SUFFIXES = {
    ".bfs", ".exe", ".dll", ".o", ".so", ".apk", ".aab",
    ".p12", ".jks", ".keystore", ".zip", ".7z", ".rar",
    ".tar", ".gz", ".xz", ".bz2", ".zst", ".enc", ".gpg", ".age", ".aes",
}
PROTECTED_NAMES = {"flatout2.exe", "d3dx9_30.dll"}
PROTECTED_PATH_PARTS = {"work", "recovery", "generated-guest"}

def fail(message: str) -> None:
    print(f"FAIL: {message}", file=sys.stderr)
    raise SystemExit(1)

try:
    raw = subprocess.check_output(
        ["git", "ls-files", "-z"], cwd=ROOT
    )
except subprocess.CalledProcessError as exc:
    fail(f"git ls-files failed: {exc}")

tracked = [Path(p.decode("utf-8")) for p in raw.split(b"\0") if p]
violations = []
for path in tracked:
    parts = {part.lower() for part in path.parts}
    if path.suffix.lower() in PROTECTED_SUFFIXES:
        violations.append(f"protected extension: {path.as_posix()}")
    if path.name.lower() in PROTECTED_NAMES:
        violations.append(f"protected game input: {path.as_posix()}")
    if parts & PROTECTED_PATH_PARTS:
        violations.append(f"protected/generated directory: {path.as_posix()}")

if violations:
    fail("tracked tree contains protected files:\n  " + "\n  ".join(violations))

if not APP.is_dir():
    fail(f"Android app directory missing: {APP}")

xml_files = [APP / "AndroidManifest.xml", *sorted((APP / "res").rglob("*.xml"))]
for xml_path in xml_files:
    try:
        ET.parse(xml_path)
    except (ET.ParseError, OSError) as exc:
        fail(f"invalid XML {xml_path.relative_to(ROOT)}: {exc}")

print(f"PASS: {len(tracked)} tracked files checked; no protected binaries or generated work directories.")
print(f"PASS: {len(xml_files)} Android XML files parsed.")

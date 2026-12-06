"""Small isolated tests for the Most Wanted shared workspace integration."""

import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import test_workspace as pool


class MostWantedPoolTest(unittest.TestCase):
    @unittest.skipIf(sys.version_info < (3, 13), "requires mmap without a retained descriptor")
    def test_detects_a_live_mapping_without_an_open_file(self):
        with tempfile.TemporaryDirectory() as temp:
            slot = Path(temp) / "slot"
            slot.mkdir()
            mapped = slot / "resource"
            mapped.write_bytes(b"fixture")
            script = """import mmap, sys
with open(sys.stdin.readline().strip(), 'rb') as stream:
    mapped = mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ, trackfd=False)
print('ready', flush=True)
sys.stdin.readline()
"""
            with subprocess.Popen([sys.executable, "-c", script], stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, text=True) as child:
                try:
                    child.stdin.write(str(mapped) + "\n")
                    child.stdin.flush()
                    self.assertEqual(child.stdout.readline().strip(), "ready")
                    self.assertTrue(pool.has_workspace_user(slot))
                finally:
                    child.stdin.close()
                    self.assertEqual(child.wait(timeout=10), 0)

    def test_reuse_archive_and_previous_project_compatibility(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            project = root / "old-project"
            evidence = project / "old-evidence"
            evidence.mkdir(parents=True)
            mw = root / "NFSMW"
            original = mw / "Files/Need for Speed Most Wanted/MEMCARD"
            original.mkdir(parents=True)
            (original / "LOCALE_RUSSIAN.loc").write_bytes(b"locale")
            manifest = mw / "build/pc-input-manifest.json"
            manifest.parent.mkdir(parents=True)
            manifest.write_text(json.dumps({"files": [{"path": "MEMCARD/LOCALE_RUSSIAN.loc",
                "bytes": 6, "sha256": hashlib.sha256(b"locale").hexdigest()}]}))
            shared = root / "pool"
            shared.mkdir()
            old_slot = shared / "slot-0"
            (old_slot / "work").mkdir(parents=True)
            (old_slot / "work/old.log").write_text("old")
            pool.atomic_json(old_slot / "previous.json", {"evidence": str(evidence)})
            with patch.multiple(pool, PROJECT=project, MW_PROJECT=mw,
                                MW_EVIDENCE=mw / "build/test-evidence", POOL=shared,
                                MW_MANIFEST_SHA256=pool.sha256(manifest)):
                with pool.acquire("nfsmw", "first") as lease:
                    game = lease.prepare_most_wanted()
                    inode = (game / "MEMCARD/LOCALE_RUSSIAN.loc").stat().st_ino
                    self.assertFalse((game / "MEMCARD/LOCALE_RUSSIAN.loc").stat().st_mode & 0o222)
                    (lease.path / "Documents").mkdir()
                    (lease.path / "Documents/save.dat").write_text("save")
                    (game / "android_registry.dat").write_text("registry")
                    first_evidence = lease.evidence
                self.assertEqual((evidence / "workspace/old.log").read_text(), "old")
                self.assertEqual((first_evidence / "workspace/Documents/save.dat").read_text(), "save")
                self.assertEqual((first_evidence / "workspace/game/android_registry.dat").read_text(), "registry")
                self.assertFalse((first_evidence / "workspace/game/MEMCARD/LOCALE_RUSSIAN.loc").exists())
                with pool.acquire("nfsmw", "second") as lease:
                    game = lease.prepare_most_wanted()
                    self.assertEqual(inode, (game / "MEMCARD/LOCALE_RUSSIAN.loc").stat().st_ino)
                    self.assertFalse((lease.path / "Documents").exists())

    def test_manifest_traversal_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            slot = root / "slot"
            (slot / "work").mkdir(parents=True)
            original = root / "original"
            original.mkdir()
            manifest = root / "manifest.json"
            manifest.write_text(json.dumps({"files": [{"path": "../escape", "bytes": 0, "sha256": ""}]}))
            lease = pool.Lease(slot, None, root)
            with self.assertRaises(ValueError):
                lease.prepare_game(manifest, original, immutable_memcard=True)


if __name__ == "__main__":
    unittest.main()

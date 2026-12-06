"""Exercise the shared workspace protocol using real Android processes and test data."""

import argparse
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

import test_workspace
from test_workspace import POOL, PROJECT, acquire, atomic_json, sha256


def wait_for(predicate, seconds=90):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if predicate():
            return
        time.sleep(0.05)
    raise RuntimeError("Timed out waiting for the workspace check")


def measure():
    slots = sorted(p for p in POOL.glob("slot-*") if p.is_dir())
    seen = set()
    allocated = 0
    for slot in slots:
        for parent, children, files in os.walk(slot, followlinks=False):
            paths = [Path(parent), *(Path(parent) / name for name in files)]
            paths.extend(Path(parent) / name for name in children if (Path(parent) / name).is_symlink())
            for path in paths:
                info = path.lstat()
                inode = (info.st_dev, info.st_ino)
                if inode not in seen:
                    seen.add(inode)
                    allocated += info.st_blocks * 512
    return {"folders": len(slots), "allocated_bytes": allocated}


def check_idle_budget():
    """Use tiny synthetic retained assets without evicting real game resources."""
    with acquire("flatout2", "pool-check-idle-budget") as lease:
        with tempfile.TemporaryDirectory(dir=lease.path) as fixture:
            pool = Path(fixture)
            for number in range(2):
                slot = pool / f"slot-{number}"
                (slot / "assets").mkdir(parents=True)
                with (slot / "assets/resource.bin").open("wb") as resource:
                    resource.write(os.urandom(128 * 1024))
                    resource.flush()
                    os.fsync(resource.fileno())
                atomic_json(slot / "assets.json", {"manifest": "fixture", "files": ["resource.bin"]})
                os.utime(slot / "assets", (1000 + number, 1000 + number))
            first = pool / "slot-0"
            second = pool / "slot-1"
            old_pool, old_limit = test_workspace.POOL, test_workspace.IDLE_CACHE_LIMIT_BYTES
            test_workspace.POOL = pool
            test_workspace.IDLE_CACHE_LIMIT_BYTES = max(
                test_workspace.retained_bytes(slot) for slot in (first, second)
            ) + 32 * 1024
            try:
                active = test_workspace.open_slot_lock(second)
                assert active is not None
                try:
                    test_workspace.recycle_idle_slots()
                    assert (first / "assets").is_dir() and (second / "assets").is_dir()
                finally:
                    os.close(active)
                test_workspace.recycle_idle_slots()
                assert not (first / "assets").exists() and (second / "assets").is_dir()
                used = sum(test_workspace.retained_bytes(slot) for slot in (first, second))
                assert used <= test_workspace.IDLE_CACHE_LIMIT_BYTES
            finally:
                test_workspace.POOL = old_pool
                test_workspace.IDLE_CACHE_LIMIT_BYTES = old_limit
    assert not lease.path.exists()
    return {"active_not_counted_or_evicted": True, "oldest_idle_assets_evicted": True,
            "scratch_recycled_on_release": True}


def worker(args):
    label = args.label
    with acquire(args.project, f"pool-check-{label}") as lease:
        data = lease.path / "game"
        assert not data.exists()
        if args.assets:
            data = lease.prepare_game(PROJECT / "NFSU2/android-prototype/assets/game-manifest.json",
                                      PROJECT / "NFSU2/files")
            asset = data / "CARS/240SX/GEOMETRY.BIN"
            asset_info = {"inode": asset.stat().st_ino, "sha256": sha256(asset)}
        else:
            data.mkdir()
            asset_info = None
        state = (data / "AppData/profile.dat", data / "memcard/save.dat",
                 data / ".nfsu2-registry-v1.bin", data / "shadercache/local.bin")
        for file in state:
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(label)
        (data / "capture.ppm").write_bytes(b"P6\n1 1\n255\n" + bytes([29, 60, 100]))
        (data / "test.log").write_text(f"unique log {label}\n")
        atomic_json(args.output / f"{label}.json", {
            "path": str(lease.path), "evidence": str(lease.evidence), "asset": asset_info,
        })
        if args.hold:
            wait_for(lambda: (args.output / f"{label}.go").is_file())
            assert all(file.read_text() == label for file in state)
        if args.abandon:
            os._exit(23)
        if args.orphan:
            cmd = [sys.executable, str(Path(__file__).resolve()), "--orphan-child",
                   str(args.output), str(lease.path)]
            subprocess.Popen(cmd, pass_fds=lease.pass_fds)
            os._exit(23)


def check(output):
    output.mkdir(exist_ok=False, parents=True)
    processes = {}
    streams = {}

    def launch(label, project, *options):
        command = [sys.executable, str(Path(__file__).resolve()), "--worker", project, label, str(output), *options]
        streams[label] = (output / f"{label}.log").open("w")
        processes[label] = subprocess.Popen(command, stdout=streams[label], stderr=subprocess.STDOUT)

    def ready(label):
        path = output / f"{label}.json"
        wait_for(lambda: path.is_file() or processes[label].poll() is not None)
        if not path.is_file():
            raise RuntimeError(f"Worker {label} stopped before acquisition. See {output}")
        return json.loads(path.read_text())

    def done(label, status=0):
        assert processes[label].wait(timeout=100) == status, label

    def release(label):
        (output / f"{label}.go").touch()

    try:
        before = measure()
        launch("first", "nfsu2", "--assets")
        first = ready("first")
        done("first")
        one = measure()
        launch("second", "nfsu2", "--assets")
        second = ready("second")
        done("second")
        repeated = measure()
        assert first["path"] == second["path"] and first["asset"] == second["asset"]
        assert one["folders"] == repeated["folders"]
        archived = Path(first["evidence"]) / "workspace/game"
        assert (archived / "AppData/profile.dat").read_text() == "first"
        assert (archived / ".nfsu2-registry-v1.bin").read_text() == "first"
        assert (archived / "capture.ppm").is_file()
        assert (archived / "test.log").read_text() == "unique log first\n"

        launch("driver-a", "nfsu2", "--assets", "--hold")
        a = ready("driver-a")
        launch("driver-b", "flatout2", "--hold")
        b = ready("driver-b")
        assert a["path"] != b["path"]
        two = measure()
        launch("queued", "nfsu2", "--hold")
        wait_for(lambda: "waiting for an available slot" in (output / "queued.log").read_text())
        assert processes["queued"].poll() is None
        assert not (output / "queued.json").exists()
        blocked = measure()
        assert blocked == two and blocked["folders"] == 2
        release("driver-a")
        done("driver-a")
        queued = ready("queued")
        assert queued["path"] == a["path"]
        release("queued")
        release("driver-b")
        done("queued")
        done("driver-b")
        finished = measure()

        launch("orphan", "nfsu2", "--orphan")
        orphan = ready("orphan")
        done("orphan", 23)
        wait_for(lambda: (output / "orphan-child.ready").is_file())
        lock = Path(orphan["path"]).parent.with_suffix(".lock")
        with lock.open("rb") as file:
            try:
                fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                pass
            else:
                raise AssertionError("Child must retain its crashed parent's lock")
        launch("survivor", "flatout2", "--hold")
        other = ready("survivor")
        assert other["path"] != orphan["path"]
        release("orphan-child")
        launch("after-orphan", "nfsu2")
        recovered = ready("after-orphan")
        done("after-orphan")
        release("survivor")
        done("survivor")
        assert recovered["path"] == orphan["path"]
        assert (Path(orphan["evidence"]) / "workspace/game/test.log").is_file()
        launch("pinned-first", "flatout2", "--hold")
        pinned = ready("pinned-first")
        launch("abandoned-second", "nfsu2", "--abandon")
        abandoned = ready("abandoned-second")
        done("abandoned-second", 23)
        assert Path(abandoned["path"]).exists()
        release("pinned-first")
        done("pinned-first")
        launch("after-abandon", "nfsu2")
        assert ready("after-abandon")["path"] == pinned["path"]
        done("after-abandon")
        assert not Path(abandoned["path"]).exists()
        assert (Path(abandoned["evidence"]) / "workspace/game/test.log").is_file()
        atomic_json(output / "results.json", {
            "scope": "Android process-level workspace integration with real NFSU2 immutable assets "
                     "and synthetic mutable state. No installed-game acceptance.",
            "before": before, "first": one, "sequential_repeat": repeated, "parallel": two,
            "third_waiting": blocked, "after_parallel": finished,
            "sequential_reused_slot_and_asset_inode": True,
            "parallel_state_isolated": True, "third_waited": True,
            "crashed_parent_child_retained_lock": True,
            "evidence_archived_before_reset": True,
            "abandoned_other_slot_recycled": True,
            "idle_budget": check_idle_budget(),
        })
    finally:
        for label in processes:
            release(label)
        release("orphan-child")
        for stdout in streams.values():
            stdout.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--worker", nargs=3, metavar=("PROJECT", "LABEL", "OUTPUT"))
    parser.add_argument("--orphan-child", nargs=2, metavar=("OUTPUT", "WORKSPACE"))
    parser.add_argument("--assets", action="store_true")
    parser.add_argument("--hold", action="store_true")
    parser.add_argument("--orphan", action="store_true")
    parser.add_argument("--abandon", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.orphan_child:
        directory, workspace = map(Path, args.orphan_child)
        os.chdir(workspace)
        (directory / "orphan-child.ready").touch()
        wait_for(lambda: (directory / "orphan-child.go").is_file())
    elif args.worker:
        args.project, args.label, directory = args.worker
        args.output = Path(directory)
        worker(args)
    elif args.output:
        check(args.output.resolve())
    else:
        parser.error("--output is required")

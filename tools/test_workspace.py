"""One phone-wide workspace pool for the game projects' owned tests."""

import atexit
import errno
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import time
from uuid import uuid4


PROJECT = Path(__file__).resolve().parent.parent
CACHE = Path("/data/user/0/io.hezeai.devkitjobs.preview/cache")
LOCAL_CACHE = PROJECT / "android-prototype/build"
POOL = (CACHE if CACHE.is_dir() and os.access(CACHE, os.W_OK | os.X_OK)
        else LOCAL_CACHE) / "flatout2-nfsu2-test-workspaces"
EVIDENCE = PROJECT / "android-prototype/build/test-evidence"
NFS_EVIDENCE = PROJECT / "NFSU2/build/test-evidence"
MW_PROJECT = PROJECT.parent / "NFSMW"
MW_EVIDENCE = MW_PROJECT / "build/test-evidence"
MW_MANIFEST_SHA256 = "e4fc91c8d710aab7f82249e87ed053b825ebc43e35448443d059153db4a3b455"
SLOTS = 2
IDLE_CACHE_LIMIT_BYTES = 30_000_000_000
CAPTURE_SUFFIXES = {
    ".log", ".txt", ".ppm", ".png", ".jpg", ".jpeg", ".webp", ".bmp", ".rgba",
    ".trace", ".dmp", ".json", ".csv", ".tsv", ".ini", ".cfg", ".xml", ".yaml",
}
LABEL = re.compile(r"[a-z0-9][a-z0-9_-]{0,79}")


def sha256(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def owned_dir(path):
    path.mkdir(exist_ok=True)
    info = path.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid():
        raise RuntimeError(f"Unsafe test workspace directory: {path}")


def atomic_json(path, value):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(value, indent=2) + "\n")
    temporary.replace(path)


def remove_owned_work(path):
    if path.is_symlink():
        raise RuntimeError(f"Unexpected symlink at workspace root: {path}")
    if path.exists():
        if path.stat().st_uid != os.getuid():
            raise RuntimeError(f"Workspace owner mismatch: {path}")
        shutil.rmtree(path)


def failed_walk(error):
    raise error


def archive_work(work, evidence, immutable):
    if not work.is_dir():
        return
    if work.is_symlink():
        raise RuntimeError(f"Unexpected symlink at workspace root: {work}")
    for parent, dirs, files in os.walk(work, followlinks=False, onerror=failed_walk):
        root = Path(parent)
        for name in files:
            source = root / name
            relative = source.relative_to(work)
            parts = {part.lower() for part in relative.parts}
            keep = (source.suffix.lower() in CAPTURE_SUFFIXES or
                    name.startswith(".nfsu2-registry-") or name == "android_registry.dat" or
                    bool(parts & {"appdata", "memcard", "savegame", "shadercache", "shader-cache", "profile", "documents"}))
            info = source.lstat()
            if keep and relative not in immutable and stat.S_ISREG(info.st_mode):
                target = evidence / "workspace" / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, target)


def park_game(slot, resources):
    game = slot / "work/game"
    assets = slot / "assets"
    if game.exists():
        if game.is_symlink() or assets.exists():
            raise RuntimeError(f"Unexpected duplicate test resources in {slot}")
        for parent, dirs, files in os.walk(game, topdown=False, followlinks=False):
            root = Path(parent)
            for name in files + dirs:
                item = root / name
                if item.relative_to(game) in resources and not item.is_symlink() and item.is_file():
                    continue
                if not item.is_symlink() and item.is_dir():
                    if not any(item.iterdir()):
                        item.rmdir()
                else:
                    item.unlink()
        # Rename on the same filesystem without creating a second game copy.
        game.rename(assets)
    (slot / "game-active").unlink()


def archive_previous(slot):
    marker = slot / "previous.json"
    if not marker.exists():
        if (slot / "work").exists():
            raise RuntimeError(f"Test workspace has no recovery record: {slot}")
        return
    if marker.is_symlink():
        raise RuntimeError(f"Unsafe test workspace record: {marker}")
    record = json.loads(marker.read_text())
    evidence = Path(record["evidence"])
    if not evidence.is_dir() or not any(evidence.resolve().is_relative_to(root.resolve()) for root in (PROJECT, MW_EVIDENCE)):
        raise RuntimeError(f"Previous test evidence is unavailable: {evidence}")
    active_game = (slot / "game-active").exists()
    resources = set()
    if active_game:
        resources = {Path(p) for p in json.loads((slot / "assets.json").read_text())["files"]}
    archive_work(slot / "work", evidence, {Path("game") / p for p in resources})
    if active_game:
        park_game(slot, resources)
    remove_owned_work(slot / "work")
    marker.unlink()


def has_workspace_user(slot):
    aliases = {str(slot), str(slot).replace("/data/user/0/", "/data/data/")}

    def belongs(path):
        # PRoot can leave the physical path in /proc maps and fd targets.
        return any(path == alias or path.startswith(alias + "/") or
                   path.endswith("/rootfs" + alias) or "/rootfs" + alias + "/" in path
                   for alias in aliases)

    for process in Path("/proc").iterdir():
        if not process.name.isdecimal() or int(process.name) == os.getpid():
            continue
        try:
            if process.stat().st_uid != os.getuid():
                continue
        except OSError:
            continue
        paths = []
        for entry in ("cwd", "exe"):
            try:
                paths.append(os.readlink(process / entry))
            except OSError:
                pass
        try:
            for entry in (process / "fd").iterdir():
                try:
                    paths.append(os.readlink(entry))
                except OSError:
                    pass
        except OSError:
            pass
        try:
            paths.extend((process / "cmdline").read_bytes().decode(errors="replace").split("\0"))
        except OSError:
            pass
        try:
            paths.extend(line.split(maxsplit=5)[-1] for line in
                         (process / "maps").read_text(errors="replace").splitlines() if line)
        except OSError:
            # Android can hide process details. The inherited kernel lock
            # remains the ownership authority for children launched by tests.
            pass
        if any(belongs(path) for path in paths):
            return True
    return False


def open_slot_lock(path, *, blocking=False):
    fd = os.open(path.with_suffix(".lock"), os.O_CREAT | os.O_RDWR | os.O_CLOEXEC | os.O_NOFOLLOW, 0o600)
    try:
        mode = fcntl.LOCK_EX if blocking else fcntl.LOCK_EX | fcntl.LOCK_NB
        fcntl.flock(fd, mode)
    except BlockingIOError:
        os.close(fd)
        return None
    except BaseException:
        os.close(fd)
        raise
    return fd


def retained_bytes(directory):
    """Charge at least the logical file size, including before delayed allocation."""
    total = 0
    seen = set()
    for parent, dirs, files in os.walk(directory, followlinks=False, onerror=failed_walk):
        root = Path(parent)
        entries = [root, *(root / name for name in files)]
        entries.extend(root / name for name in dirs if (root / name).is_symlink())
        for path in entries:
            info = path.lstat()
            identity = (info.st_dev, info.st_ino)
            if identity not in seen:
                seen.add(identity)
                size = info.st_size if stat.S_ISREG(info.st_mode) else 0
                total += max(info.st_blocks * 512, size)
    return total


def recycle_idle_slots(*, blocking=False):
    """Archive finished runs and cap retained resource copies, never live work."""
    try:
        cleanup = open_slot_lock(POOL / "idle-cleanup", blocking=blocking)
    except OSError as error:
        print(f"Idle cache cleanup postponed: {error}", flush=True)
        return
    if cleanup is None:
        return
    held = []
    idle = []
    try:
        for number in range(SLOTS):
            slot = POOL / f"slot-{number}"
            if not slot.is_dir() or slot.is_symlink():
                continue
            fd = open_slot_lock(slot)
            if fd is None:
                continue
            held.append(fd)
            if slot.stat().st_uid != os.getuid() or has_workspace_user(slot):
                continue
            try:
                archive_previous(slot)
                idle.append(slot)
            except (OSError, RuntimeError, ValueError, KeyError) as error:
                print(f"Kept {slot.name}; could not archive its evidence: {error}", flush=True)
        used = sum(retained_bytes(slot) for slot in idle)
        if used <= IDLE_CACHE_LIMIT_BYTES:
            return
        assets = [slot / "assets" for slot in idle if (slot / "assets.json").is_file()
                  and (slot / "assets").is_dir() and not (slot / "assets").is_symlink()]
        for path in sorted(assets, key=lambda item: item.stat().st_mtime_ns):
            remove_owned_work(path)
            used = sum(retained_bytes(slot) for slot in idle)
            if used <= IDLE_CACHE_LIMIT_BYTES:
                break
        if used > IDLE_CACHE_LIMIT_BYTES:
            print(f"Kept {used} idle cache bytes; no rebuildable resources remain to evict", flush=True)
    except (OSError, RuntimeError) as error:
        print(f"Idle cache cleanup postponed: {error}", flush=True)
    finally:
        for fd in held:
            os.close(fd)
        os.close(cleanup)


class Lease:
    def __init__(self, slot, fd, evidence):
        self.slot = slot
        self.path = slot / "work"
        self.evidence = evidence
        self._fd = fd
        self._output_fds = []
        atexit.register(self.close)

    @property
    def pass_fds(self):
        if self._fd is None:
            raise RuntimeError("The test workspace lease has ended")
        return (self._fd, *self._output_fds)

    def claim_output(self, path):
        """Keep a caller-selected, possibly pre-staged output exclusive."""
        digest = hashlib.sha256(os.fsencode(Path(path).resolve())).hexdigest()
        fd = os.open(POOL / f"output-{digest}.lock",
                     os.O_CREAT | os.O_RDWR | os.O_CLOEXEC | os.O_NOFOLLOW, 0o600)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BaseException:
            os.close(fd)
            raise
        self._output_fds.append(fd)

    def run(self, command, **kwargs):
        inherited = tuple(kwargs.pop("pass_fds", ()))
        return subprocess.run(command, pass_fds=(*inherited, *self.pass_fds), **kwargs)

    def close(self):
        if self._fd is not None:
            # Do not unlock explicitly. A child surviving this process still owns
            # the same open file description and prevents another lease.
            os.close(self._fd)
            self._fd = None
            for fd in self._output_fds:
                os.close(fd)
            self._output_fds.clear()
            recycle_idle_slots(blocking=True)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def prepare_game(self, manifest, originals, *, immutable_memcard=False):
        """Reuse one verified asset tree. Use a fresh writable directory per run."""
        manifest = Path(manifest)
        originals = Path(originals).resolve(strict=True)
        assets = self.slot / "assets"
        identity = self.slot / "assets.json"
        manifest_hash = sha256(manifest)
        if identity.exists() and json.loads(identity.read_text())["manifest"] != manifest_hash:
            remove_owned_work(assets)
        game = self.path / "game"
        rows = json.loads(manifest.read_text())["files"]
        wanted = set()
        for row in rows:
            rel = Path(row["path"])
            if (not rel.parts or rel.is_absolute() or ".." in rel.parts or rel in wanted or
                any(part.lower() in {"savegame", "appdata", "shadercache", "plugins"}
                    or (part.lower() == "memcard" and not immutable_memcard)
                    or part.startswith(".") for part in rel.parts)):
                raise ValueError(f"Unsafe or duplicate game manifest path: {rel}")
            wanted.add(rel)
        atomic_json(identity, {"manifest": manifest_hash, "files": sorted(map(str, wanted))})
        (self.slot / "game-active").touch(exist_ok=False)
        if assets.exists():
            if assets.is_symlink() or not assets.is_dir():
                raise RuntimeError(f"Unsafe cached resource tree: {assets}")
            assets.rename(game)
        else:
            owned_dir(game)
        for row in rows:
            rel = Path(row["path"])
            original = originals / rel
            if not original.resolve(strict=True).is_relative_to(originals):
                raise ValueError(f"Game resource escapes originals: {original}")
            stored = game / rel
            stored.parent.mkdir(parents=True, exist_ok=True)
            if not stored.parent.resolve().is_relative_to(game):
                raise RuntimeError(f"Unsafe cached resource parent: {stored.parent}")
            if not stored.exists():
                if stored.is_symlink():
                    raise RuntimeError(f"Unsafe cached resource: {stored}")
                partial = stored.with_name(stored.name + ".partial")
                if partial.is_symlink():
                    raise RuntimeError(f"Unsafe partial resource: {partial}")
                with original.open("rb") as source, partial.open("wb") as output:
                    shutil.copyfileobj(source, output, 1024 * 1024)
                if partial.stat().st_size != row["bytes"] or sha256(partial) != row["sha256"]:
                    raise RuntimeError(f"Game resource does not match manifest: {original}")
                partial.chmod(0o444)
                partial.replace(stored)
                # PRoot can lose emulated mode bits across rename.
                stored.chmod(0o444)
            if (stored.is_symlink() or not stored.is_file() or stored.stat().st_mode & 0o222
                or stored.stat().st_size != row["bytes"] or sha256(stored) != row["sha256"]):
                raise RuntimeError(f"Cached game resource changed: {stored}")
        if not immutable_memcard:
            (game / "memcard").mkdir()
        return game

    def prepare_most_wanted(self):
        manifest = MW_PROJECT / "build/pc-input-manifest.json"
        if sha256(manifest) != MW_MANIFEST_SHA256:
            raise ValueError("Unexpected Most Wanted input manifest")
        return self.prepare_game(manifest, MW_PROJECT / "Files/Need for Speed Most Wanted",
                                 immutable_memcard=True)

    def prepare_nfsu2(self):
        nfs = PROJECT / "NFSU2"
        game = self.prepare_game(nfs / "android-prototype/assets/game-manifest.json", nfs / "files")
        locale = nfs / "files/memcard/LOCALE_ENGLISH.loc"
        if sha256(locale) != "e01bc87220b5a1bfa4b56b629ce9275e7cdcc33b3d0374b4c187dd36219f1083":
            raise RuntimeError("NFSU2 diagnostic locale seed does not match its verified input")
        shutil.copyfile(locale, game / "memcard" / locale.name)
        return game

    def save_shader_cache(self, working_cache, evidence, requested, *, publish):
        """Save the test's private cache and publish a new requested seed once."""
        if evidence.exists():
            evidence = self.evidence / "shader-cache"
        shutil.copytree(working_cache, evidence, symlinks=True)
        if not publish or (requested.is_dir() and any(requested.iterdir())):
            return
        temporary = requested.with_name(f".{requested.name}-{uuid4().hex}.tmp")
        requested.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(working_cache, temporary, symlinks=True)
        try:
            # Linux rename refuses to replace a populated destination. Two
            # simultaneous producers preserve their results independently.
            temporary.rename(requested)
        except OSError as error:
            if error.errno not in (errno.EEXIST, errno.ENOTEMPTY) or not requested.is_dir():
                raise
        finally:
            if temporary.exists():
                shutil.rmtree(temporary)


def acquire(project, label, *, fresh_game=False):
    """Wait for a slot before staging any working data, including a full game."""
    if project not in {"flatout2", "nfsu2", "nfsmw"} or not LABEL.fullmatch(label):
        raise ValueError("Invalid test workspace project or label")
    if POOL.parent == LOCAL_CACHE:
        owned_dir(LOCAL_CACHE)
    owned_dir(POOL)
    recycle_idle_slots()
    waiting = False
    while True:
        for number in range(SLOTS):
            slot = POOL / f"slot-{number}"
            fd = open_slot_lock(slot)
            if fd is None:
                continue
            try:
                owned_dir(slot)
                if has_workspace_user(slot):
                    os.close(fd)
                    continue
                archive_previous(slot)
                if fresh_game:
                    remove_owned_work(slot / "assets")
                receipt_id = f"{time.time_ns()}-{project}-{label}-{uuid4().hex[:8]}"
                evidence_root = {"nfsu2": NFS_EVIDENCE, "nfsmw": MW_EVIDENCE, "flatout2": EVIDENCE}[project]
                evidence = evidence_root / receipt_id
                evidence.mkdir(parents=True, exist_ok=False)
                record = {"project": project, "test": label, "slot": number,
                          "evidence": str(evidence), "pid": os.getpid()}
                atomic_json(evidence / "lease.json", record)
                atomic_json(slot / "previous.json", record)
                (slot / "work").mkdir()
                print(f"Test {project}/{label} acquired slot {number}", flush=True)
                return Lease(slot, fd, evidence)
            except BaseException:
                os.close(fd)
                raise
        if not waiting:
            print(f"Test {project}/{label} waiting for an available slot", flush=True)
            waiting = True
        time.sleep(0.25)

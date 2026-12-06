"""Build the genuine FlatOut2 Android engine on this phone with native Clang.

CMake/Ninja are unavailable in the native DevKit environment. This driver uses
explicit subprocess argument lists and the same verified source/flags as CMake.
It never runs a server command, game binary, package installer or fake engine.
"""
import argparse
import atexit
import errno
import concurrent.futures
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import resource
import shutil
import signal
import struct
import subprocess
import sys
import threading
import time

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
GIB = 1024**3
EXPECTED_RUNTIME = {
    'recomp_types.h': '2e1383dd4e67b0d192959ab20ecd48d281a71a9055fc96b11c37d491e1122d79',
    'recomp_simd.h': '3b893409363bd897aab32947a35330c1aa8fc6f1531bbc9e445c6578e2e31726',
}
SDL_LIBRARY_SHA = '50a9142f9652c791c8021af803dea1f64dcb1d58ae262a58caa089d281af9ece'
PROFILE = ['SUPPORT_PROFILE_ARB1=0', 'SUPPORT_PROFILE_ARB1_NV=0',
           'SUPPORT_PROFILE_HLSL=0', 'SUPPORT_PROFILE_METAL=0',
           'SUPPORT_PROFILE_D3D=0', 'SUPPORT_PROFILE_BYTECODE=0',
           'SUPPORT_PROFILE_SPIRV=0', 'SUPPORT_PROFILE_GLSPIRV=0',
           'MOJOSHADER_DEPTH_CLIPPING', 'MOJOSHADER_FLIP_RENDERTARGET']
RUNTIME = ['RECOMP_TLS=__thread', 'RECOMP_TLS_STRUCT', 'NFS_PARALLEL_GUEST',
           'NFS_FIXED_GUEST_BASE=0x1000000000ULL', 'NFS_R36S', 'NFS_GLES',
           'NFS_D3D9_BACKEND', 'NFS_SDL_AUDIO', 'FO2_ANDROID_SDL',
           'FO2_ANDROID_SDL_AUDIO', 'RECOMP_STRICT_ICALL', 'RECOMP_X87_WINDOW',
           'FO2_D3DX_LIFTED', 'NDEBUG']
CANCEL = threading.Event()
ACTIVE = {}
ACTIVE_LOCK = threading.Lock()
PRINT_LOCK = threading.Lock()
BUDGET_FAILURE = threading.Event()
BUDGET_REASON = {}
BUDGET_LOCK = threading.Lock()
STOP_LOCK = threading.Lock()
STOP_AUDIT_LOCK = threading.Lock()
STOP_AUDIT = []
STOP_AUDIT_PATH = None
MEMORY_RESERVE = 3 * GIB
MONITOR_INTERVAL = 0.25


def report(text):
    with PRINT_LOCK:
        print(text, flush=True)


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def atomic_json(path, value):
    path = Path(path)
    temporary = path.with_name(path.name + '.writing')
    temporary.write_text(json.dumps(value, indent=2, sort_keys=True) + '\n')
    temporary.replace(path)


def project_output(path):
    path = Path(path).resolve()
    if PROJECT not in path.parents:
        raise ValueError(f'Build output must stay inside project: {path}')
    return path


def process_info(pid):
    try:
        root = Path('/proc') / str(pid)
        text = (root / 'stat').read_text()
        fields = text[text.rfind(')') + 2:].split()
        return {'pid': pid, 'uid': root.stat().st_uid, 'starttime': fields[19],
                'ppid': int(fields[1]), 'state': fields[0]}
    except (FileNotFoundError, ProcessLookupError, PermissionError, IndexError, ValueError):
        return None


def birth_identity(info):
    return {key: info[key] for key in ('pid', 'uid', 'starttime')} if info else None


def process_identity(pid):
    return birth_identity(process_info(pid))


def ppid_children(pid):
    # Android kernels may omit task/PID/children. Read only process metadata;
    # ancestry, UID and birth identity are still verified before every signal.
    children = []
    try:
        with os.scandir('/proc') as entries:
            for entry in entries:
                if not entry.name.isdecimal():
                    continue
                candidate = int(entry.name)
                info = process_info(candidate)
                if info is not None and info['ppid'] == pid:
                    children.append(candidate)
        return children
    except OSError:
        return None


def process_children(pid):
    try:
        text = (Path('/proc') / str(pid) / 'task' / str(pid) / 'children').read_text()
        return [int(word) for word in text.split()]
    except (OSError, ValueError):
        return ppid_children(pid)


def audit_stop(row):
    with STOP_AUDIT_LOCK:
        STOP_AUDIT.append({'time_unix': time.time(), **row})
        if STOP_AUDIT_PATH is not None:
            try:
                atomic_json(STOP_AUDIT_PATH, {'events': STOP_AUDIT})
            except OSError as error:
                # A full disk must not prevent stopping already verified children.
                STOP_AUDIT.append({'action': 'audit_write_failed', 'error': str(error)})
                report('STOP_AUDIT_WRITE_FAILED: ' + str(error))


def live_identity(info, identity):
    return (identity is not None and identity.get('uid') == os.getuid()
            and birth_identity(info) == identity and info['state'] not in ('Z', 'X'))


def owned_tree(process, identity):
    """Observe descendants only through a still-live Popen root and exact parents."""
    if process.returncode is not None or not live_identity(process_info(process.pid), identity):
        return []
    root = {'identity': identity, 'chain': (identity,), 'root_process': process}
    out, queue, seen = [root], [root], {process.pid}
    while queue:
        parent = queue.pop()
        parent_id = parent['identity']
        if not live_identity(process_info(parent_id['pid']), parent_id):
            continue
        children = process_children(parent_id['pid'])
        for pid in children or ():
            if pid in seen:
                continue
            seen.add(pid)
            info = process_info(pid)
            if not info or info['uid'] != os.getuid() or info['ppid'] != parent_id['pid'] or info['state'] in ('Z', 'X'):
                continue
            child_id = birth_identity(info)
            child = {'identity': child_id, 'chain': (*parent['chain'], child_id),
                     'root_process': process}
            out.append(child)
            queue.append(child)
    return out


def verify_chain(record):
    chain = record['chain']
    if record['root_process'].returncode is not None:
        return False, 'Popen root already reaped'
    for index, identity in enumerate(chain):
        info = process_info(identity['pid'])
        if not live_identity(info, identity):
            return False, 'Missing, exited, foreign UID or reused birth identity'
        if index and info['ppid'] != chain[index - 1]['pid']:
            return False, 'Current ancestry no longer matches the observed Popen tree'
    return True, ''


def live_children(pid):
    children = process_children(pid)
    if children is None:
        return None
    # Unreadable/foreign children block a parent stop; never orphan an unverified
    # child merely because this driver cannot inspect or signal it.
    return [child for child in children
            if (info := process_info(child)) is None or info['state'] not in ('Z', 'X')]


def signal_owned_leaf(record, number):
    ok, reason = verify_chain(record)
    identity = record['identity']
    if ok and live_children(identity['pid']) != []:
        ok, reason = False, 'Live or unreadable descendants remain; parent stop deferred'
    row = {'target': identity, 'ancestry': list(record['chain']), 'signal': int(number)}
    if not ok:
        audit_stop({**row, 'action': 'skipped', 'reason': reason})
        return False
    # Recheck birth/ancestry after child enumeration, immediately before signaling.
    ok, reason = verify_chain(record)
    if not ok:
        audit_stop({**row, 'action': 'skipped', 'reason': reason})
        return False
    try:
        os.kill(identity['pid'], number)
        audit_stop({**row, 'action': 'sent'})
        return True
    except (ProcessLookupError, PermissionError) as error:
        audit_stop({**row, 'action': 'skipped', 'reason': type(error).__name__})
        return False


def stop_owned_children(timeout=8.0, grace=1.0, poll_interval=0.05):
    """Stop verified leaf waves before their parents, including clang cc1/lld."""
    if not STOP_LOCK.acquire(blocking=False):
        return
    try:
        terms, kills = {}, set()
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            with ACTIVE_LOCK:
                roots = list(ACTIVE.values())
            records = []
            for process, identity in roots:
                tree = owned_tree(process, identity)
                if tree:
                    records.extend(tree)
                elif identity and process_info(process.pid) is not None:
                    audit_stop({'action': 'root_skipped', 'target': identity,
                                'reason': 'Popen root exited or birth/UID no longer matches'})
            if not records:
                return
            for record in sorted(records, key=lambda row: len(row['chain']), reverse=True):
                identity = record['identity']
                key = (identity['pid'], identity['starttime'])
                if live_children(identity['pid']) != []:
                    continue
                if key not in terms:
                    if signal_owned_leaf(record, signal.SIGTERM):
                        terms[key] = time.monotonic()
                elif key not in kills and time.monotonic() - terms[key] >= grace:
                    if signal_owned_leaf(record, signal.SIGKILL):
                        kills.add(key)
            time.sleep(poll_interval)
        with ACTIVE_LOCK:
            remaining = list(ACTIVE.values())
        for process, identity in remaining:
            if live_identity(process_info(process.pid), identity):
                audit_stop({'action': 'stop_incomplete', 'target': identity,
                            'reason': 'Deadline reached; no unverified or non-leaf process was signaled'})
    finally:
        STOP_LOCK.release()


def request_budget_stop(reason, available=None):
    with BUDGET_LOCK:
        if not BUDGET_FAILURE.is_set():
            BUDGET_REASON.update({'reason': reason, 'available_bytes': available,
                                  'reserve_bytes': MEMORY_RESERVE})
            BUDGET_FAILURE.set()
            report('MEMORY_BUDGET_ABORT: ' + reason + '; checkpoint and logs retained')
    CANCEL.set()


def guarded_memory_sample():
    try:
        available = memory_available()
    except (OSError, RuntimeError, ValueError) as error:
        request_budget_stop('Cannot verify MemAvailable: ' + str(error))
        return None
    if available < MEMORY_RESERVE:
        request_budget_stop('MemAvailable fell below the 3GiB live reserve', available)
    return available


def on_signal(number, frame):
    CANCEL.set()


def acquire_build_lock(output):
    handle = (output / 'build.lock').open('a')
    try:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return handle
    except OSError as error:
        if error.errno not in (errno.ENOSYS, errno.EOPNOTSUPP, errno.ENOTSUP):
            raise
    # Android emulated storage can reject flock. mkdir remains atomic there.
    directory = output / 'active-build-lock'
    try:
        directory.mkdir()
    except FileExistsError:
        raise RuntimeError(f'Build lock already exists: {directory}; inspect its task owner before retrying')
    identity = directory.stat()
    atomic_json(output/'active-build-owner.json', {'identity': process_identity(os.getpid()),
                                                  'lock_inode': identity.st_ino})
    def release():
        try:
            current = directory.stat()
            if (current.st_dev, current.st_ino) == (identity.st_dev, identity.st_ino):
                directory.rmdir()  # Only the exact empty lock directory this invocation created.
        except (FileNotFoundError, OSError):
            pass
    atexit.register(release)
    return handle


def run_logged(command, log, env, cwd, guard_memory=False, *, pass_fds=()):
    minimum, samples = None, 0
    if guard_memory and not CANCEL.is_set():
        minimum = guarded_memory_sample()
        samples += 1
    if CANCEL.is_set():
        return {'exit': 75 if BUDGET_FAILURE.is_set() else 130,
                'cancelled_before_start': True, 'rss_bytes': 0, 'seconds': 0,
                'budget_failure': BUDGET_FAILURE.is_set(), 'budget_reason': dict(BUDGET_REASON)}
    start = time.monotonic()
    usage, process_error = None, None
    with Path(log).open('wb') as output:
        process = subprocess.Popen(command, cwd=cwd, env=env, stdout=output,
                                   stderr=subprocess.STDOUT, pass_fds=pass_fds)
        identity = process_identity(process.pid)
        with ACTIVE_LOCK:
            ACTIVE[process.pid] = (process, identity)
        try:
            while True:
                try:
                    waited, status, child_usage = os.wait4(process.pid, os.WNOHANG)
                except InterruptedError:
                    continue
                except ChildProcessError:
                    process_error = 'Task-owned Popen root was unexpectedly reaped elsewhere'
                    process.returncode = 70
                    break
                if waited == process.pid:
                    usage = child_usage
                    process.returncode = os.waitstatus_to_exitcode(status)
                    break
                if guard_memory and not CANCEL.is_set():
                    available = guarded_memory_sample()
                    samples += 1
                    if available is not None:
                        minimum = available if minimum is None else min(minimum, available)
                if CANCEL.is_set():
                    stop_owned_children()
                time.sleep(MONITOR_INTERVAL)
        finally:
            with ACTIVE_LOCK:
                ACTIVE.pop(process.pid, None)
    actual_exit = process.returncode
    result = {'exit': 75 if BUDGET_FAILURE.is_set() else (130 if CANCEL.is_set() else actual_exit),
              'process_exit': actual_exit, 'identity': identity,
              'rss_bytes': int(usage.ru_maxrss) * 1024 if usage else 0,
              'seconds': round(time.monotonic() - start, 3),
              'budget_failure': BUDGET_FAILURE.is_set(), 'budget_reason': dict(BUDGET_REASON),
              'memory_guard': {'enabled': guard_memory, 'poll_seconds': MONITOR_INTERVAL,
                               'reserve_bytes': MEMORY_RESERVE, 'samples': samples,
                               'minimum_available_bytes': minimum}}
    if process_error:
        result['error'] = process_error
    return result


def checked_helper(arguments, log, env):
    result = run_logged([sys.executable, *map(str, arguments)], log, env, PROJECT)
    if result['exit']:
        raise RuntimeError(f'Input/staging helper failed ({result["exit"]}): {log}')


def memory_available():
    for line in Path('/proc/meminfo').read_text().splitlines():
        if line.startswith('MemAvailable:'):
            return int(line.split()[1]) * 1024
    raise RuntimeError('MemAvailable unavailable; cannot choose memory-safe parallelism')


def worker_budget(rss_bytes, cpu_cap):
    available = memory_available()
    reserve = max(3 * GIB, available // 4 + 2 * GIB)
    estimate = max(256 * 1024**2, int(rss_bytes * 1.35))
    return max(0, min(cpu_cap, (available - reserve) // estimate)), available, reserve, estimate


def elf_kind(path, expected):
    with Path(path).open('rb') as stream:
        header = stream.read(20)
    return (len(header) == 20 and header[:6] == b'\x7fELF\x02\x01'
            and struct.unpack_from('<HH', header, 16) == (expected, 183))


def dep_paths(path):
    # Clang -MD Make-style escapes: consume whitespace/backslash escapes, not a shell parser.
    text = Path(path).read_text().replace('\\\n', '')
    colon = text.find(':')
    if colon < 0:
        raise ValueError(f'Malformed compiler depfile: {path}')
    words, current, escaped = [], [], False
    for character in text[colon + 1:]:
        if escaped:
            current.append(character)
            escaped = False
        elif character == '\\':
            escaped = True
        elif character.isspace():
            if current:
                words.append(''.join(current))
                current = []
        else:
            current.append(character)
    if current:
        words.append(''.join(current))
    return sorted(set(str(Path(word).resolve()) for word in words))


def dependency_hashes(depfile):
    return {name: sha(name) for name in dep_paths(depfile)}


# Only source/staging verification digests may differ for opt-in cache reuse.
SOURCE_FINGERPRINT_KEYS = frozenset({'verified_inputs', 'staged_patches', 'generated_manifest_sha256'})
TOOL_FINGERPRINT_KEYS = frozenset({'clang_sha256', 'clang_version', 'linker_sha256',
                                 'sysroot', 'resource_dir', 'runtime_headers'})


def input_fingerprint(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def previous_reuse_fingerprint(previous, current, paths_before, paths_after):
    # Missing/unknown fields are not silently treated as compatible tool identity.
    required = SOURCE_FINGERPRINT_KEYS | TOOL_FINGERPRINT_KEYS
    if (not isinstance(previous, dict) or set(previous) != required or set(current) != required
            or not paths_before or paths_before != paths_after):
        return None
    if any(previous[key] != current[key] for key in TOOL_FINGERPRINT_KEYS):
        return None
    return input_fingerprint(previous)


def staged_paths(root):
    # Header additions/removals can shadow an unchanged dependency. Do not admit
    # cross-fingerprint reuse when staging changes its include-file namespace.
    return sorted(str(path.relative_to(root)) for path in root.rglob('*') if path.is_file())


def previous_reuse_attestations(previous, previous_fp):
    # Only the immediately preceding completed successful full link can attest
    # an older receipt that it actually checked. Never search build history or
    # rewrite an old compilation receipt to pretend it was compiled again.
    if (not previous_fp or not isinstance(previous, dict)
            or previous.get('completed') is not True or previous.get('exit') != 0
            or previous.get('cancelled') is not False or previous.get('pending_units') != 0):
        return {}, set()
    link = previous.get('link')
    if not isinstance(link, dict) or link.get('exit') != 0 or not isinstance(link.get('command'), list):
        return {}, set()
    rows = previous.get('reused')
    if not isinstance(rows, list):
        return {}, set()
    admitted, duplicate = {}, set()
    for row in rows:
        if (not isinstance(row, dict) or row.get('current_fingerprint') != previous_fp
                or not all(isinstance(row.get(key), str) and row[key] for key in
                           ('target', 'source', 'object_sha256', 'reused_from_fingerprint'))):
            continue
        key = (row['target'], row['source'])
        if key in admitted or key in duplicate:
            admitted.pop(key, None)
            duplicate.add(key)
        else:
            admitted[key] = row
    return admitted, set(link['command'])


def receipt_attested(job, receipt):
    row = job.get('reuse_completed_attestation')
    return (isinstance(row, dict)
            and row.get('target') == job['target'] and row.get('source') == str(job['source'])
            and row.get('current_fingerprint') == job.get('reuse_previous_fingerprint')
            and row.get('reused_from_fingerprint') == receipt.get('fingerprint')
            and row.get('object_sha256') == receipt.get('object_sha256'))


def cached(job):
    if not job['receipt'].is_file():
        if job['object'].exists():
            raise RuntimeError(f'Object exists without driver ownership receipt: {job["object"]}')
        return False
    receipt = json.loads(job['receipt'].read_text())
    receipt_fp = receipt.get('fingerprint')
    prior_fp = job.get('reuse_previous_fingerprint')
    cross_fingerprint = receipt_fp != job['fingerprint']
    if (receipt.get('command') != job['command']
            or (cross_fingerprint and (not prior_fp or
                (receipt_fp != prior_fp and not receipt_attested(job, receipt))))
            or not job['object'].is_file() or not elf_kind(job['object'], 1)
            or receipt.get('object_sha256') != sha(job['object'])):
        return False
    dependencies = receipt.get('dependencies', {})
    if not dependencies:
        return False
    if cross_fingerprint and str(job['source'].resolve()) not in dependencies:
        return False
    return all(Path(name).is_file() and sha(name) == expected for name, expected in dependencies.items())


def archive_previous_results(output):
    results_path = output / 'build-results.json'
    if not results_path.is_file():
        return
    history = output / 'history'
    history.mkdir(exist_ok=True)
    def retain(source, label):
        data = source.read_bytes()
        name = label + '-' + hashlib.sha256(data).hexdigest()[:20] + source.suffix
        destination = history / name
        if destination.exists():
            if destination.read_bytes() != data:
                raise RuntimeError(f'Unknown history collision: {destination}')
        else:
            destination.write_bytes(data)
    retain(results_path, 'build-results')
    previous = json.loads(results_path.read_text())
    for row in previous.get('compiled', []):
        if row.get('exit') and row.get('log'):
            source = Path(row['log']).resolve()
            if source.parent == (output/'logs').resolve() and source.is_file():
                retain(source, source.stem)


def compile_one(job, env, output):
    result = run_logged(job['command'], job['log'], env, PROJECT, guard_memory=True)
    row = {'target': job['target'], 'source': str(job['source']), 'command': job['command'],
           'log': str(job['log']), **result}
    if not result['exit']:
        if not job['temporary'].is_file() or not elf_kind(job['temporary'], 1):
            row['exit'] = 65
            row['error'] = 'Compiler did not produce an AArch64 relocatable ELF'
        else:
            job['temporary'].replace(job['object'])
            receipt = {'command': job['command'], 'fingerprint': job['fingerprint'],
                       'dependencies': dependency_hashes(job['depfile']),
                       'object_sha256': sha(job['object']), 'measurement': result}
            atomic_json(job['receipt'], receipt)
    report(f'{"OK" if row["exit"] == 0 else "FAILED"} {job["target"]} {job["source"].name} '
           f'exit={row["exit"]} seconds={row["seconds"]} peak_RSS_MiB={row["rss_bytes"] // 1024**2}')
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool-cache', type=Path, help='Existing native clang component root; not installed or changed')
    parser.add_argument('--clang', type=Path)
    parser.add_argument('--ld-path', type=Path)
    parser.add_argument('--sysroot', type=Path)
    parser.add_argument('--resource-dir', type=Path)
    parser.add_argument('--port', required=True, type=Path)
    parser.add_argument('--runtime-dir', required=True, type=Path)
    parser.add_argument('--sdl-source', required=True, type=Path)
    parser.add_argument('--sdl-archive', required=True, type=Path)
    parser.add_argument('--sdl-library', type=Path)
    parser.add_argument('--generated', type=Path)
    parser.add_argument('--generated-manifest', type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--objects-only', action='store_true', help='Default mode; never link an engine')
    parser.add_argument('--full', action='store_true', help='Require genuine generated code and link libmain.so')
    parser.add_argument('--only', action='append', default=[], help='Object target subset; may be repeated')
    parser.add_argument('--jobs', type=int, help='Optional CPU/worker cap; measured memory budget still applies')
    parser.add_argument('--extra-flag', action='append', default=[], help='Additional common compiler/driver flag; use = for leading dash')
    parser.add_argument('--extra-link-flag', action='append', default=[])
    parser.add_argument('--reuse-matching-toolchain', action='store_true',
                        help='Opt in to prior-fingerprint/completed-link-attested reuse with identical tools, stage paths, command, object and all source/dependency hashes')
    parser.add_argument('--verify-only', action='store_true', help='Validate/stage/write actual command plan without compiling')
    args = parser.parse_args()
    if args.full and (args.objects_only or args.only):
        parser.error('--full cannot be combined with --objects-only or --only')
    if args.jobs is not None and args.jobs < 1:
        parser.error('--jobs must be positive')
    for flag in [*args.extra_flag, *args.extra_link_flag]:
        if any(word in flag for word in ['allow-shlib-undefined', 'ignore-all', 'ignore-in-object', 'ignore-in-shared',
                                        'warn-unresolved-symbols', 'noinhibit-exec', '-z,undefs', '-z,nodefs']):
            parser.error('Permissive unresolved-symbol flags are forbidden')
    if not hasattr(os, 'wait4'):
        raise RuntimeError('Native Python wait4 is required for per-child RSS and owned-child accounting')
    for name in ['port', 'runtime_dir', 'sdl_source', 'sdl_archive', 'sdl_library', 'generated', 'generated_manifest']:
        if getattr(args, name):
            setattr(args, name, getattr(args, name).resolve())
    if args.tool_cache:
        args.tool_cache = args.tool_cache.resolve()
    defaults = {
        'clang': args.tool_cache / 'bin/clang' if args.tool_cache else Path(shutil.which('clang') or ''),
        'ld_path': args.tool_cache / 'bin/ld.lld' if args.tool_cache else None,
        'sysroot': args.tool_cache / 'runtime/sysroot' if args.tool_cache else None,
        'resource_dir': args.tool_cache / 'runtime/clang' if args.tool_cache else None,
    }
    for name, default in defaults.items():
        value = getattr(args, name) or default
        if not value or not Path(value).exists():
            parser.error(f'Provide an existing --{name.replace("_", "-")}')
        setattr(args, name, Path(value).resolve())
    if not (args.resource_dir / 'include/stdarg.h').is_file():
        raise ValueError('Explicit resource directory lacks Clang builtin headers')
    for name, expected in EXPECTED_RUNTIME.items():
        if sha(args.runtime_dir / name) != expected:
            raise ValueError(f'Incompatible runtime header: {name}')
    if args.full:
        for name in ['generated', 'generated_manifest', 'sdl_library']:
            if not getattr(args, name) or not getattr(args, name).exists():
                parser.error(f'--full requires --{name.replace("_", "-")}')
        if sha(args.sdl_library) != SDL_LIBRARY_SHA:
            raise ValueError('Prepared genuine Android SDL2 library hash mismatch')
    output = project_output(args.output)
    output.mkdir(parents=True, exist_ok=True)
    marker = output / 'build-local-owner.json'
    if not marker.exists():
        if any(output.iterdir()):
            raise ValueError('Use a new empty output directory; do not overwrite unknown build files')
        atomic_json(marker, {'tool': 'flatout2-native-phone-build', 'schema': 1, 'project': str(PROJECT)})
    else:
        ownership = json.loads(marker.read_text())
        if ownership.get('tool') != 'flatout2-native-phone-build' or ownership.get('project') != str(PROJECT):
            raise ValueError('Output directory belongs to another task/project')
    lock = acquire_build_lock(output)
    global STOP_AUDIT_PATH
    STOP_AUDIT_PATH = output/'process-stop-audit.json'
    previous_results_path = output/'build-results.json'
    previous_results = (json.loads(previous_results_path.read_text())
                        if args.reuse_matching_toolchain and previous_results_path.is_file() else None)
    archive_previous_results(output)
    # Capture before verification/staging rewrites the previous identity records.
    previous_inputs_path = output/'tool-inputs.json'
    previous_inputs = (json.loads(previous_inputs_path.read_text())
                       if args.reuse_matching_toolchain and previous_inputs_path.is_file() else None)
    previous_stage_paths = staged_paths(output/'staged-port') if args.reuse_matching_toolchain else []
    for folder in ['logs', 'objects', 'receipts']:
        (output / folder).mkdir(exist_ok=True)
    env = os.environ.copy()
    task_tmp = output/'tmp'
    task_tmp.mkdir(exist_ok=True)
    # Keep compiler/linker scratch in this owned build output, including when
    # the application supplied a shared generic TMPDIR in its environment.
    env['TMPDIR'] = str(task_tmp)
    if args.tool_cache and (args.tool_cache / 'lib').is_dir():
        existing = env.get('LD_LIBRARY_PATH', '')
        env['LD_LIBRARY_PATH'] = str(args.tool_cache / 'lib') + (':' + existing if existing else '')
    checked_helper([HERE/'verify_inputs.py', '--port', args.port, '--sdl', args.sdl_source,
                    '--sdl-archive', args.sdl_archive, '--record', output/'verified-inputs.json'],
                   output/'logs/verify-inputs.log', env)
    staged = output / 'staged-port'
    checked_helper([HERE/'stage_integration.py', '--port', args.port, '--destination', staged,
                    '--record', output/'staged-patches.json'], output/'logs/stage-integration.log', env)
    # Shared storage cannot host symlinks. A real build-local header layout is necessary.
    sdl_layout = output / 'sdl-include'
    for header in sorted((args.sdl_source/'include').glob('*.h')):
        target = sdl_layout / 'SDL2' / header.name
        target.parent.mkdir(parents=True, exist_ok=True)
        data = header.read_bytes()
        if not target.is_file() or target.read_bytes() != data:
            target.write_bytes(data)
    generated_sources = []
    if args.full:
        checked_helper([HERE/'verify_generated.py', '--generated', args.generated, '--manifest', args.generated_manifest,
                        '--cmake-output', output/'generated-sources.cmake', '--record', output/'verified-generated.json'],
                       output/'logs/verify-generated.log', env)
        manifest = json.loads(args.generated_manifest.read_text())
        generated_sources = [args.generated/item['path'] for item in manifest['files']
                             if re.fullmatch(r'(?:d3dx_)?recomp_.*\.c', item['path'])]
    runtime = staged/'runtime'
    mojo = args.port.resolve()/'third_party/mojoshader'
    includes = [args.runtime_dir.resolve(), sdl_layout, runtime/'guest', runtime/'native', runtime/'host',
                runtime/'d3d9_gles', runtime/'sdk/include/win32hle', runtime/'sdk/include/dxvk',
                runtime/'sdk/include/dxvk/native', runtime/'sdk/include/dxvk/native/windows',
                runtime/'sdk/include/dxvk/native/directx']
    target_sources = {
        'runtime_guest_objects': [runtime/'guest/guest_runtime.cpp'],
        'bridge_objects': [runtime/'guest/d3d9_bridge.cpp'],
        'native_audio_objects': [runtime/'native/as2_native.c'],
        'native_video_objects': [runtime/'native/fo2_video.c'],
        'host_objects': [runtime/'host/main.cpp', HERE/'android_entry.cpp'],
        'renderer_objects': [runtime/'d3d9_gles/d3d9_gles.cpp'],
        'mojoshader_objects': [mojo/'mojoshader.c', mojo/'mojoshader_common.c',
                               mojo/'profiles/mojoshader_profile_common.c', mojo/'profiles/mojoshader_profile_glsl.c'],
    }
    if args.full:
        target_sources['generated_guest_objects'] = sorted(generated_sources)
    selected = set(args.only) if args.only else set(target_sources)
    unknown = selected - target_sources.keys()
    if unknown:
        parser.error(f'Unknown/unavailable object target(s): {sorted(unknown)}')
    compiler_version = subprocess.run([str(args.clang), '--version'], env=env, capture_output=True, text=True, check=True).stdout
    fingerprint_data = {'verified_inputs': sha(output/'verified-inputs.json'),
                        'staged_patches': sha(output/'staged-patches.json'),
                        'clang_sha256': sha(args.clang), 'clang_version': compiler_version,
                        'linker_sha256': sha(args.ld_path), 'sysroot': str(args.sysroot),
                        'resource_dir': str(args.resource_dir),
                        'runtime_headers': EXPECTED_RUNTIME,
                        'generated_manifest_sha256': sha(args.generated_manifest) if args.full else None}
    fingerprint = input_fingerprint(fingerprint_data)
    reuse_previous = previous_reuse_fingerprint(previous_inputs, fingerprint_data,
        previous_stage_paths, staged_paths(staged)) if args.reuse_matching_toolchain else None
    if args.reuse_matching_toolchain:
        report('INCREMENTAL_PREVIOUS_FINGERPRINT ' + (reuse_previous or 'unavailable; strict cache checks retained'))
    previous_attestations, previously_linked = previous_reuse_attestations(previous_results, reuse_previous)
    atomic_json(output/'tool-inputs.json', fingerprint_data)
    common = ['--target=aarch64-linux-android29', '--sysroot='+str(args.sysroot),
              '-resource-dir', str(args.resource_dir), '-fPIC', *args.extra_flag]
    if (args.sysroot/'usr/include/aarch64-linux-android').is_dir():
        common += ['-isystem', str(args.sysroot/'usr/include/aarch64-linux-android')]
    cxx_headers = args.sysroot/'usr/include/c++/v1'
    if not cxx_headers.is_dir():
        raise ValueError('Selected Android sysroot lacks genuine libc++ headers at usr/include/c++/v1')
    jobs, commands = [], []
    for target, sources in target_sources.items():
        if target not in selected:
            continue
        for source in sources:
            source = source.resolve()
            identity = target + '-' + source.stem + '-' + hashlib.sha256(str(source).encode()).hexdigest()[:10]
            obj, temporary = output/'objects'/(identity+'.o'), output/'objects'/(identity+'.o.tmp')
            depfile, receipt = output/'objects'/(identity+'.d'), output/'receipts'/(identity+'.json')
            command = [str(args.clang)]
            cxx = source.suffix == '.cpp'
            if cxx:
                command += ['--driver-mode=g++', '-stdlib=libc++']
            command += common
            command += ['-x', 'c++' if cxx else 'c', '-std=c++17' if cxx else '-std=gnu11']
            if cxx:
                command += ['-nostdinc++', '-isystem', str(cxx_headers)]
            command += ['-O2', '-g0' if target == 'generated_guest_objects' else '-g',
                        '-fno-strict-aliasing', '-ffp-contract=off']
            unit_includes = [mojo] if target == 'mojoshader_objects' else list(includes)
            if target == 'host_objects':
                # sdl_gamepad.h includes <SDL.h>; use genuine SDL source headers.
                unit_includes += [args.sdl_source/'include']
            definitions = ['NFS_R36S', 'NFS_GLES', *PROFILE, 'NDEBUG'] if target == 'mojoshader_objects' else list(RUNTIME)
            if target == 'renderer_objects':
                definitions = ['NFS_R36S', 'NFS_GLES', 'FO2_ANDROID_SDL', *PROFILE, 'NDEBUG']
                unit_includes += [mojo]
            if target == 'generated_guest_objects':
                definitions += ['RECOMP_LOCAL_REGS', 'RECOMP_MEM_QUAL=', 'NFS_X87_LOCAL', 'NFS_X87_LW']
                unit_includes += [args.generated.resolve()]
                command += ['-fwrapv', '-fexceptions', '-fno-math-errno', '-include', str(runtime/'guest/arm64_guest.h')]
            command += ['-D'+name for name in definitions]
            for include in unit_includes:
                command += ['-I', str(include)]
            command += ['-MD', '-MF', str(depfile), '-MT', str(obj), '-c', str(source), '-o', str(temporary)]
            job = {'target': target, 'source': source, 'object': obj, 'temporary': temporary,
                   'depfile': depfile, 'receipt': receipt, 'log': output/'logs'/(identity+'.log'),
                   'command': command, 'fingerprint': fingerprint,
                   'reuse_previous_fingerprint': reuse_previous}
            if str(obj) in previously_linked:
                job['reuse_completed_attestation'] = previous_attestations.get((target, str(source)))
            jobs.append(job)
            commands.append({'directory': str(PROJECT), 'file': str(source), 'output': str(obj), 'arguments': command})
    atomic_json(output/'compile_commands.json', commands)
    link = None
    if args.full:
        link = [str(args.clang), '--driver-mode=g++', '-stdlib=libc++', *common, '--ld-path='+str(args.ld_path), '-shared']
        link += [str(job['object']) for job in jobs]
        for directory in [args.sysroot/'usr/lib/aarch64-linux-android/29', args.sysroot/'usr/lib/aarch64-linux-android']:
            if directory.is_dir():
                link += ['-L', str(directory)]
        if args.tool_cache and (args.tool_cache/'runtime/sysroot/usr/lib').is_dir():
            link += ['-L', str(args.tool_cache/'runtime/sysroot/usr/lib')]
        link += [str(args.sdl_library.resolve()), '-lGLESv2', '-lEGL', '-landroid', '-llog', '-ldl', '-lm',
                 *args.extra_link_flag, '-Wl,-z,defs', '-Wl,-z,max-page-size=16384',
                 '-Wl,-soname,libmain.so', '-o', str(output/'libmain.so.tmp')]
    atomic_json(output/'build-plan.json', {'mode': 'full' if args.full else 'objects-only',
                                         'selected_targets': sorted(selected), 'link': link,
                                         'fingerprint': fingerprint, 'compilation_executed': False,
                                         'reuse_previous_fingerprint': reuse_previous})
    if args.verify_only:
        report(f'INPUTS_VERIFIED / COMMANDS_PREPARED: {len(jobs)} genuine units; no compilation or link executed')
        return 0
    signal.signal(signal.SIGINT, on_signal)
    signal.signal(signal.SIGTERM, on_signal)
    canceller = threading.Thread(target=lambda: (CANCEL.wait(), stop_owned_children()), daemon=True)
    canceller.start()
    pending, rows, reused = [], [], []
    for job in jobs:
        if cached(job):
            receipt_fp = json.loads(job['receipt'].read_text())['fingerprint']
            reused.append({'target': job['target'], 'source': str(job['source']),
                           'object_sha256': sha(job['object']), 'reused_from_fingerprint': receipt_fp,
                           'current_fingerprint': fingerprint})
        else:
            pending.append(job)
    cpu_count = len(os.sched_getaffinity(0)) if hasattr(os, 'sched_getaffinity') else (os.cpu_count() or 1)
    cpu_cap = min(cpu_count, args.jobs or cpu_count)
    observed_rss = 0
    if pending:
        available = memory_available()
        # Compile the largest selected real unit once, then reuse that exact required object.
        representative = max(pending, key=lambda job: job['source'].stat().st_size)
        pending.remove(representative)
        report(f'WARMUP {representative["target"]} {representative["source"].name}; available_MiB={available//1024**2}')
        row = compile_one(representative, env, output)
        row['representative_measurement'] = True
        rows.append(row)
        observed_rss = row['rss_bytes']
        atomic_json(output/'build-results.json', {'compiled': rows, 'reused': reused, 'completed': False})
        if row['exit']:
            return row['exit'] if row['exit'] > 0 else 1
    for job in jobs:
        if job['receipt'].is_file():
            measurement = json.loads(job['receipt'].read_text()).get('measurement', {})
            observed_rss = max(observed_rss, measurement.get('rss_bytes', 0))
    failure = None
    with concurrent.futures.ThreadPoolExecutor(max_workers=cpu_cap) as executor:
        running = {}
        while pending or running:
            slots, available, reserve, estimate = worker_budget(observed_rss, cpu_cap)
            # Charge every running job its full measured estimate, including allocations it
            # has not reached yet. This conservatively prevents repeated scheduling from
            # overcommitting during compiler startup; reevaluate after each completed job.
            new_slots = max(0, min(cpu_cap, slots)-len(running))
            if not CANCEL.is_set() and failure is None:
                for _ in range(min(new_slots, len(pending))):
                    job = pending.pop(0)
                    future = executor.submit(compile_one, job, env, output)
                    running[future] = job
            if not running:
                if CANCEL.is_set() or failure is not None or not pending:
                    break
                report(f'MEMORY_BUDGET_PAUSE available_MiB={available//1024**2} reserve_MiB={reserve//1024**2} '
                       f'estimated_per_worker_MiB={estimate//1024**2}; checkpoint retained')
                failure = 75
                break
            done, _ = concurrent.futures.wait(running, timeout=1, return_when=concurrent.futures.FIRST_COMPLETED)
            for future in done:
                job = running.pop(future)
                try:
                    row = future.result()
                except Exception as error:
                    row = {'target': job['target'], 'source': str(job['source']), 'exit': 70, 'error': str(error)}
                rows.append(row)
                observed_rss = max(observed_rss, row.get('rss_bytes', 0))
                if row['exit']:
                    failure = row['exit'] if row['exit'] > 0 else 1
                atomic_json(output/'build-results.json', {'compiled': rows, 'reused': reused, 'completed': False})
    result = {'compiled': rows, 'reused': reused, 'completed': False,
              'cancelled': CANCEL.is_set(), 'pending_units': len(pending),
              'peak_observed_RSS_bytes': observed_rss, 'link': None}
    if CANCEL.is_set() or failure is not None or pending:
        result['exit'] = 75 if BUDGET_FAILURE.is_set() else (130 if CANCEL.is_set() else (failure or 1))
        result['budget_failure'] = BUDGET_FAILURE.is_set()
        result['budget_reason'] = dict(BUDGET_REASON)
        atomic_json(output/'build-results.json', result)
        return result['exit']
    if args.full:
        final = output/'libmain.so'
        if final.exists() and not (output/'engine-artifact.json').exists():
            raise RuntimeError('Unknown pre-existing libmain.so; refusing overwrite')
        row = run_logged(link, output/'logs/link-main.log', env, PROJECT, guard_memory=True)
        result['link'] = {'command': link, **row}
        if row['exit'] or not elf_kind(output/'libmain.so.tmp', 3):
            result['exit'] = row['exit'] or 65
            atomic_json(output/'build-results.json', result)
            return result['exit'] if result['exit'] > 0 else 1
        (output/'libmain.so.tmp').replace(final)
        atomic_json(output/'engine-artifact.json', {'path': str(final), 'sha256': sha(final),
                                                   'bytes': final.stat().st_size, 'command': link,
                                                   'fingerprint': fingerprint, 'gameplay_tested': False})
        report(f'LINKED genuine libmain.so SHA256={sha(final)}; gameplay/lifecycle remain untested')
    result['completed'] = True
    result['exit'] = 0
    atomic_json(output/'build-results.json', result)
    report(f'BUILD_COMPLETED new_compiles={len(rows)} reused_objects={len(reused)} mode={"full" if args.full else "objects-only"}')
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (ValueError, RuntimeError, OSError, subprocess.SubprocessError) as error:
        report('BUILD_ERROR: ' + str(error))
        raise SystemExit(1)

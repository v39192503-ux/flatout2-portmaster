# Phone test workspaces

FlatOut 2, NFSU2 and Most Wanted share one pool. It uses DevKit's private
cache when available and `android-prototype/build/flatout2-nfsu2-test-workspaces`
in the current phone workspace otherwise. Use `tools/test_workspace.py` in
first-party test launchers before preparing writable state or extracting
game data. Build-only scripts and read-only analysis use their documented
input and output paths.

`acquire(game, label)` waits for one of two kernel-locked slots. Start owned
subprocesses with `lease.run` or pass `lease.pass_fds` to the existing
process guard. Children inherit the lock. The next lease checks for live
workspace references and archives evidence before resetting writable files.
A sequential run prefers the first slot. The second slot is created when the
first is occupied. The third run waits.

The 30 GB combined limit (30,000,000,000 bytes) applies to the managed idle
cache. It counts toward the [50 GB project budget](../../AGENTS.md#storage-and-test-workspaces).
The idle cache limit does not apply to active leases. After release, the pool
archives evidence and removes disposable scratch as soon as it can acquire
the slot lock safely. It also recovers an abandoned idle slot on a later
acquisition. A shared cleanup lock serializes the combined idle measurement.
If the total exceeds the limit, the pool evicts the oldest rebuildable parked
resource copies. Reports and historical directories outside the pool stay
outside this cleanup.

NFSU2 verifies immutable resources against its game manifest and reuses the
same files within each slot. The test data root contains regular files. The
pool parks that directory with a same-filesystem rename between runs. The
locale fixture, profile, registry, saves and shader cache are per run.
FlatOut extraction tests request `fresh_game=True` to start from an empty
destination inside one slot. This is required to exercise first extraction.
Most Wanted's [full-guest replay](../../NFSMW/tools/replay_full_guest.py) and
[Evolved fixture launcher](../../NFSMW/tools/run_evolved_probe.py) reuse assets
from its verified PC manifest. Each run has separate writable settings and saves.
The [startup probe](../../NFSMW/native-engine/startup/run.py) also acquires a
slot and compiles its small probe inside the working directory.

Save logs, frames and reproduction inputs in `lease.evidence`. New results
live under `android-prototype/build/test-evidence/`, `NFSU2/build/test-evidence/`
or `NFSMW/build/test-evidence/` in the corresponding project. Named Career output directories can contain
staged inputs and are locked against concurrent writes. Keep finished labels
as evidence and choose a fresh label for a run. New shader output can fill
an empty requested cache. Later runs use that input read-only and save their
private cache beside the run logs.

Runtime-smoke, Camera and eDisplay diagnostics keep their native probe outputs
under the lease evidence directory. To use a new camera build, set
`NFS_EDISPLAY_CAMERA_BUILD` to its evidence directory before running eDisplay.
The graphics comparison scripts accept corresponding project build locations
via `NFS_CONTRAST_PROBE_BUILD`, `NFS_MIXED_SHADER_PROBE_BUILD`,
`NFS_LEGACY_PROJECTION_PROBE_BUILD` and `NFS_PROJECTED_VS_PROBE_BUILD`.
Those paths are read-only inputs to the comparison. The old receipts and
runtime directories remain available as historical evidence.

On Android, run `python3 tools/check_test_workspace.py --output <new-build-directory>`
with no concurrent diagnostics to check sequential reuse, two-process write
isolation, waiting, and recovery from a crashed parent with a surviving child.
The check uses real NFSU2 resource bytes and synthetic mutable state. Runtime
coverage requires running the affected game diagnostics separately.

The pool recycles only its own newly created work directories. Audit and
obtain approval for removal of the existing legacy cache separately.

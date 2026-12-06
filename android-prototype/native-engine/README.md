# Current release: FlatOut 2 0.7.0

Read ../reports/v070/REPORT.md and ../../releases/v0.7.0/README.md before rebuilds.
The last explicitly user-accepted stable baseline remains v0.6.8. The new release
retains native ARM64 static recompilation/SDL2/system GLES, with application-owned
logging, profiling and diagnostic probes disabled by release_diagnostics.py in
the staged sources. No Wine/Box64/Winlator/DXVK/Turnip is added. Actual swap FPS,
functional barriers, renderer, HLE, game input checks and save isolation remain.
Strict phone build and scoped component checks are distinct from installed
menu/race/Home/exit acceptance. Do not reapply existing guest/HUD/particle patches.
Historical notes below retain their original date/scope and are superseded here
for release naming and diagnostic policy. Preserve every original source tag.

# Current v0.6.8 HUD candidate

Read [current report](../reports/v068/REPORT.md) and
[release/source record](../../releases/v0.6.8/README.md) before rebuild/testing.
v0.6.7 is the explicitly user-selected stable baseline; keep its tag/APK/key.
This candidate moves derby map and stunt charge/gauge parents, scales impact
awards0.8 and charge0.95, nudges audited blocks by actual Android dp, and grows
opponent/own health labels1.05/1.10relative to stable. Fresh defaults1600x720,
20:9/60FPS; persisted choices preserved. Component/source checks passed;
installed multi-subtype layout and lifecycle remain phone gates.
Restore matching v067-tagged generated inputs, then apply stunt-charge-scale,
impact-scale and health-percent/role_v068.py sequentially with guarded receipts.
Do not reapply completed changes. No shared reciprocal constant writes, relift,
particle/physics change or original PE/BFS/save mutation.

# Historical v0.6.7 integration

Read [current report](../reports/v067/REPORT.md) and
[release/source record](../../releases/v0.6.7/README.md) before rebuild/testing.
User reports v066 HUD works but oversized sparks remain; stable baseline is still
v061. This candidate corrects ordered REP MOVSD at one ribbon-tail instruction
(59F86D) and enlarges health labels10%relative to v066. Spark size/color/config,
renderer workaround, timer and controls stay unchanged. Whole-function ARM64 and
real GLES reproductions pass; installed candidate race/derby remains a user gate.
Restore matching v066 inputs with v066-tagged helpers, then apply
particle-copy/apply.py and health-percent/enlarge_v067.py once, retaining receipts.
No relift or original PE/BFS mutation; do not reapply completed patches.

# Historical v0.6.6 integration

Read [current report](../reports/v066/REPORT.md) and
[release/source record](../../releases/v0.6.6/README.md) before rebuilding/testing.
v0.6.1 remains the user-selected stable baseline. Current health text uses native
font scale/padding for centering and exactly1.4 times v065 size. Derby timer moves
right2Android dp through actual density/presenter fit. Own-derby0.75 scaling now
uses scoped UI operand reads instead of shared PE reciprocal writes. Spark cause
remains unconfirmed; actual collision appearance is an installed-phone gate.
Restore generated v065 inputs, apply health-percent/revise_v066.py and
derby-scale/scoped_v066.py with guarded receipts; no relift or original data change.

# Historical v0.6.3 integration

Read [v0.6 report](../reports/v06/REPORT.md) and [release record](../../releases/v0.6/README.md)
before rebuilding/testing. v0.6.1 is the user-selected stable baseline; v0.4 is historical recovery.
Current stage adds seven local game-state/HUD/lifecycle/intro files after138
pinned originals. Countdown7 bypasses the physics guard; position text retains
right-anchor semantics. Owner-thread guest snapshots remain separate from GL.

The GL worker detaches/parks before SDL Surface release and rebinds its original
context on resume; require NFSU2_RENDER_THREAD=1. Genuine context loss, timeout
and suspended shutdown use a logged abort without save-completion guarantee.
This is partial lifecycle support pending installed Home/return tests. Off/FXAA
uses the final scaler; no MSAA route is implemented. All1562 native units compiled
and linked locally. Personal bundled startup uses standard Java/Android stream
APIs and preserves internal files/game; no native game/SDL library regeneration.
New v0.6.3 details: read [candidate report](../reports/v063/REPORT.md).
Opponent/crash anchors move together using audited signed defaults. The applied
music override changes only two common scale stores in recomp_0125.c (0.8);
its generated manifest and recovery receipt must match. Do not reapply it.
FO2_SKIP_INTRO=1 skips only audited boot cinematics; menu/race video stays on.
CPU policy is Auto by default (Android affinity unchanged), or an explicit
validated per-core mask. The old mandatory0..5 restriction is removed by request.

For source/stage-only followup rebuilds, optional --reuse-matching-toolchain
admits the exact previous fingerprint only with unchanged tool identity/stage
namespace, identical command/object and all dependency hashes. Strict default
remains.16 native-object cache and14 intercepted-signal safety tests are in
reports/v063/incremental. Do not run verify-only before such a rebuild: it
replaces the immediately previous tool-inputs record. Historical sections below
retain original scope and are superseded here.

# Native Android engine integration

## v0.5 controls and HUD candidate

Read [current report](../reports/minimal-controls/REPORT.md) before testing.
New local game-state and hud-layout header/inc files are staged after source
verification; actual guest reads/writes occur at owner-thread Present before
asynchronous dispatch. JNI polls atomics only. Completed renderer swaps feed
the FPS meter. Native bounds accept validated landscape custom/physical modes
up to4096×2160/8Mi pixels and --cap100. The existing generated aspect override
uses effective dimensions; Java fits chosen exact aspect inside requested bounds.
No PE/generated-code or system-driver change is used for HUD relocation.
Installed v0.5 visual/input/lifecycle acceptance remains pending.

## v0.4 buffer repair (2026-11-16)

The user reports v0.3 repeated settings/race stalls and stale audio. Read
[the current investigation](../reports/stalls-20261116/REPORT.md) before testing.
The staged integration now applies `persistent-buffer/patch.json` after AF and
labels presenting-worker CPU correctly. Dynamic VB/IB use feature-checked
GL_EXT_buffer_storage coherent persistent maps, with conservative completion
barriers before hazardous writes and an original mutable fallback. Full1562-unit
phone compilation/link succeeded. Exact helper/pbuffer tests passed; installed
v0.4 game performance/lifecycle remain pending. Implementation and evidence:
[persistent-buffer/README.md](persistent-buffer/README.md).

## Current v0.3 delta (2026-11-16)

The user confirmed v0.2 menu/race; installed v0.3 tests remain pending. Read
[the current report](../reports/phone-run-20261116/REPORT.md) before testing.
Historical baseline details below are superseded where explicitly noted here.
The final build includes SDL fullscreen, actual GLES AF, FFmpeg7.1.1 VP3 decoding,
CPU0-5 affinity for own process threads and validated launch-setting arguments.
Package SDL2, SDLhidcompat, avutil, avcodec, main and libc++_shared. The wrapper
sets FO2_VIDEOS from the validated checkbox (default1), FO2_VIDEO_THREADS=1,
FO2_RENDER, FO2_AF and passes --cap30/--cap60. FO2_CPU_ALL=1 only bypasses the
old RK3326 CPU1-3 restriction; the explicit Android0-5 policy now applies.

`apply_aspect.py` changes compiled recomp_0100.c aspect immediates and call sites
for the exact current EXE, updates its manifest and fails closed on mismatches.
It was applied once; do not rerun on the completed tree. Backups/proof are under
reports/phone-run-20261116/aspect-patch. Original EXE/source Files remain unchanged.
The baseline whole-function split equivalence proof predates this intentional
aspect override. No regeneration or wholesale splitting is needed for a retest.
See video-runtime/README.md for decoder provenance/build and licenses.


Status: actual build preparation. The native phone driver compiles the genuine runtime/renderer/host and can link `libmain.so` only with hash-verified generated code from the exact current EXE and D3DX. Per the latest user instruction, all generation, compilation and APK builds must run on the phone. Remote storage may supply downloads and transfers only. No mock engine, empty dispatcher or permissive unresolved-symbol link is provided. No working-game or safe-lifecycle claim follows from these files.

## Inputs and identity

- Port source: `309425a70954afb27c2fb39958369b51b924bfbe`, unchanged originals. `runtime-source-inventory.json` pins 138 source/header/license inputs. The parent separately owns the executable-address audit and generation.
- Current EXE: 2,990,080 bytes; MD5 `40078c35de1366488d7c3dc761008cd4`; SHA-256 `612c6c45d6e675b11751fedb3a11d7674fa381cda1921ec852073464c3d5ba20`.
- Original D3DX SHA-256: `5edeed79f2359527a55b8189cfa8b9b121cd608d44eead905a0f3436938ad532`. The analysis/lift DLL is relocated to guest base `0xA00000` by upstream preparation; original and relocated hashes are different concepts.
- Compatible generator: pcrecomp baseline `35548b8d0fd8aa853da67edcf7cd6134f6b9cdc7` plus fourteen NFS patches, yielding pre-overlay tree `eb0a063ca15066f003c3d4be20a8ce0233c48896`, then the genuine recomp32 SDK overlay from NFS commit `50a2fe4b8037719c8ce577fbb4a471d5f2084d6b`. Parent reports reconstruction completed before the later phone-only constraint; local phone generation uses the retained compatible source. Local genuine SDK headers were independently read and hash-checked. See `../runtime-header-research/REPORT.md` for provenance.
- Compatible `recomp_types.h`: `2e1383dd4e67b0d192959ab20ecd48d281a71a9055fc96b11c37d491e1122d79`; `recomp_simd.h`: `3b893409363bd897aab32947a35330c1aa8fc6f1531bbc9e445c6578e2e31726`.
- SDL2: exact 2.32.10 source headers authenticated against retained archive SHA-256 `5f5993c530f084535c65a6879e9b26ad441169b3e25d789d83287040a9ca5165`; actual prepared Android library SHA-256 `50a9142f9652c791c8021af803dea1f64dcb1d58ae262a58caa089d281af9ece`.
- NDK `29.0.14206865`, Android API 29, arm64-v8a, c++_shared. NDK revision is read from its `source.properties`; selected API is read from `ANDROID_PLATFORM_LEVEL`, preserving fixes established by earlier real configure attempts.

Latest upstream pcrecomp `837e037f...` is not a compatible runtime substitute: the inspected genuine header has non-TLS globals and lacks the required RecompCpu/x87 sliding-window API and separate SIMD header. The compatible SDK supplies real implementations of these facilities. Do not rename `.orig-nfsu2` backups or fabricate header types.

## Build on the phone with native DevKit

`build_local.py` is the active build path. Native CMake/Ninja/Make are absent, so direct Python subprocess orchestration is necessary. The preserved CMakeLists.txt remains an implementation reference; its Linux-host commands are superseded by the user's phone-only requirement. Do not restart generation or compilation on a remote server.

The parent independently verified native C and C++ compile/link probes. Its native tool cache is `/data/user/0/io.hezeai.devkitjobs.preview/cache/flatout2-local-toolchain-20261115`. The cache supplies Android ARM64 Clang21.1.8 and ld.lld from the exact catalog component archive, without modifying the shared registry. The NDK29 target sysroot is under the project. No x86_64 NDK host executable may run.

From the project root:

```sh
FO2_TOOLS=/data/user/0/io.hezeai.devkitjobs.preview/cache/flatout2-local-toolchain-20261115
python3 android-prototype/native-engine/build_local.py \
  --tool-cache "$FO2_TOOLS" \
  --sysroot "$PWD/android-prototype/local-toolchain/ndk29-target/sysroot" \
  --port "$PWD/research/native-alternative/flatout2-portmaster-309425a70954afb27c2fb39958369b51b924bfbe" \
  --runtime-dir "$PWD/android-prototype/dependencies/pcrecomp-compatible/runtime/recomp32" \
  --sdl-source "$PWD/android-prototype/local-toolchain/SDL2-2.32.10" \
  --sdl-archive "$PWD/android-prototype/local-toolchain/SDL2-2.32.10.tar.gz" \
  --output "$PWD/android-prototype/build-phone-objects" \
  --objects-only --only renderer_objects --only host_objects
```

Omit `--only` to compile all handwritten components. Available individual targets: `renderer_objects`, `host_objects`, `runtime_guest_objects`, `bridge_objects`, `native_audio_objects`, `native_video_objects`, `mojoshader_objects`. Repeat `--only` to select a subset. `--objects-only` is the default. `--verify-only` runs genuine input verification/staging and records actual command arguments without compiling or linking. It reads the compiler version for provenance.

For the actual engine, use a separate output directory, replace object selection with `--full`, and supply `--generated /actual/generated --generated-manifest /actual/manifest.json --sdl-library /actual/libSDL2.so`. The same genuine generated-input verifier described below applies. Only a successful complete build produces that output directory's `libmain.so` and `engine-artifact.json`. This does not build or install an APK. Package the matching `libc++_shared.so` alongside SDL2/main when preparing the APK; inspect final dependencies, signature and page alignment independently.

The driver accepts explicit `--clang`, `--ld-path`, `--sysroot` and `--resource-dir` overrides. This avoids relying on the builtin APK Clang's nonexistent default resource directory. It uses `--driver-mode=g++ -stdlib=libc++` for C++ without requiring a clang++ executable, `--target=aarch64-linux-android29`, the explicit target sysroot and builtin resource directory. It sets the selected cache's `lib` directory in the child environment only. The final link also searches the selected cache's `runtime/sysroot/usr/lib`, which the parent's real probe required for libunwind. `--extra-flag=FLAG` and `--extra-link-flag=FLAG` accept recorded additional target/runtime flags when justified by actual diagnostics; permissive unresolved-symbol options are rejected.

All source snapshots, objects, compiler depfiles and logs remain in the project. The real SDL include tree is copied into an output-local `SDL2/` header layout because Android shared storage lacks symlinks. Source headers are verified before copying. `build-plan.json`, `compile_commands.json`, `tool-inputs.json`, per-object receipts and `build-results.json` distinguish prepared commands, newly compiled units and reused objects. Reuse requires matching compiler command/fingerprint, object SHA and the current content hashes of all compiler-recorded dependencies, including system headers. It does not rely on timestamps.

The first uncached largest selected translation unit is compiled once as a real required object, measuring wall time and its child's peak RSS using wait4. Remaining parallel workers adapt to current MemAvailable and the largest measured peak, with 35% per-worker headroom and reserve `max(3GiB, 25% of MemAvailable + 2GiB)`. CPU affinity provides the default cap; `--jobs` can lower it. Running jobs are charged their full estimate to avoid startup overcommit. If no worker fits, the driver retains the checkpoint and exits75 rather than guessing success. This is an adaptive policy, not a fixed one-worker build.

The driver holds an output lock. Shared storage returned flock ENOSYS in actual verification, so it uses an atomic empty-directory lock fallback there. Normal exit removes only the exact empty lock directory that invocation created. A stale lock causes an explicit error for owner inspection. SIGINT/SIGTERM handling stops new work and signals only tracked compiler/linker children whose PID, UID and /proc starttime still match. The implementation agent has not exercised signal cancellation during a real compiler run.

The full target keeps actual EXE/DLL C sources, force-includes real arm64_guest.h, preserves TLS struct/local-register/x87 settings and wrapping/aliasing/FP semantics, and uses PIC with shared-library-compatible TLS. It links Android GLESv2/EGL/android/log/dl/m and SDL2 with `-z defs` and 16-KiB maximum page size. Linux glibc loaders, desktop GLES stubs, local-exec TLS and fabricated symbols are absent.

## Generated manifest contract

`verify_generated.py` requires the following fields in the parent's actual generation manifest:

- `exe`: `md5`, `sha256`, `bytes`, matching the exact identity above.
- `dll`: `sha256`, identifying the original authorized DLL.
- `generator`: `baseline_commit`, `patched_tree`, `sdk_commit`, matching the provenance above. Additional actual generator/dependency fields may be retained.
- `files`: actual entries `{ "path": "relative-generated-name", "sha256": "actual digest", "bytes": actual_integer }` for all generated files used by the engine.

Required files are `recomp_funcs.h`, `recomp_dispatch.c`, `recomp_imports.c`, their `d3dx_` counterparts, both lift-stat JSON files, `nfs_lw.h`, `nfs_lw_info.json`, and real numbered EXE/DLL C units. The EXE dispatch must contain entry `0x602638`. Lift function counts must be positive and `lift_failures` must be zero. All C units must be listed; stale/unlisted generated C is rejected. `unimplemented_total` is recorded rather than hidden; any unsupported operation reached during execution remains a hard runtime failure to diagnose.

The upstream `run_lift.py` docstring mentions `recomp_variant.c`, but its implementation does not emit it. This target does not require that nonexistent artifact. The separate manifest supplies exact source identity. The original loader size/PE/entry checks stay in the staged runtime, and the Java importer must retain exact EXE MD5 verification. Updating variant size metadata is not a substitute for regeneration or hook audit.

## Staged implementation

`stage_integration.py` verifies all original hashes and writes only into a build-local `staged-port/`. It checks every replacement's expected original text. `staged-patches.json` contains complete edit text, original/new hashes, source identity and MIT license text. Original source files and MojoShader are untouched. MojoShader's contribution restriction is respected by compiling its original source without edits or upstream submissions.

The nine changed files implement:

1. Correct the existing invalid relative MojoShader include and include real SDL headers in the Android renderer header.
2. Select SDL window/context creation, swap, drawable-size lookup and context destruction through explicit `FO2_ANDROID_SDL`. `Fo2HostWindow` is a typed SDL_Window on this route; no SDL_Window is cast to ANativeWindow. The `NFS_R36S` render worker remains enabled. All Linux presenter/shared-context/hidden-window code stays disabled on Android.
3. Guard Linux presenter telemetry on Android and show `GPU n/a`; measured frame timings remain real.
4. Select the existing genuine PCM mixer/SDL output with explicit `FO2_ANDROID_SDL_AUDIO`. Defining `NFS_SDL_AUDIO` alone would still select AAudio under the original `__ANDROID__` precedence; both relevant guards are staged deliberately. No AAudio stub is supplied.
5. Rename the real host function to `fo2_game_main`, pass its actual SDL_Window through the typed bridge, and identify the host banner accurately. Stage EXE metadata ID `fo2-local-40078c`, size 2,990,080, without altering the loader's checks or active hook addresses.

`android_entry.cpp` exports SDL_main, checks the agreed `gamePath --log-dir logsPath` argument layout, opens an append-only private log with mode0600 and no symlink following, redirects stdout/stderr, selects the private working directory, and calls the real `fo2_game_main` with unchanged arguments. Parent's Java `GameActivity extends SDLActivity` must live in private `:game`, load `SDL2`/`main`, and pass private imported paths. It must never pass original `Files/` as a writable working directory.

## Unresolved execution gates

This is an experimental engine build, not completed Android lifecycle support. The inherited host does not yet serialize guest/render/audio work with full Android pause/resume and Surface recreation. SDL's Android backend ownership is coherent, but Surface loss, context loss, resource recreation and audio focus/reconnect still require real device testing and potentially further integration. `setGuestPaused` exists but merely setting it would not prove rendering/audio quiescence. No lifecycle shim is invented here.

Normal host exit still quiesces files then uses process-wide `_Exit`; the dedicated `:game` process contains that exit. The inherited signal-handler path is separate and not proof of safe save completion. Validate normal quit, background destruction, interrupted save, failed startup, crash/restart, and owned-process exit before claiming safe shutdown. Keep original saves intact. No broad process killing is part of this implementation.

The separate current-EXE audit corroborates selected active hook contexts; it explicitly leaves semantic/CFG/global-state assumptions and optional camera/audio/physics changes to validate. For the first run, disable optional camera/half-rate physics/native video enhancements through their existing supported settings, then validate incrementally. Compilation and genuine translation do not establish archive compatibility, menu/race rendering, sound, saves or performance.

## Checks performed here

New local checks: 138 pinned original input hashes/sizes; 91 genuine SDL2 header hashes against the retained source archive; compatible runtime header hashes; Python helper syntax; successful staging with nine changed files and exact patch records. Actual SDL source headers were recovered from the existing project source-material archive solely for this local validation. No game assets or saves were used. No CMake configure, NDK compile, native engine link, installation or phone UI test was performed by this implementation agent. The parent owns subsequent actual phone builds and retains their independent results. Earlier remote probe/reconstruction evidence is historical and does not authorize further remote compute.

New phone driver checks: Python syntax and `--help` passed. A real `--verify-only` run passed exit0 with the actual native tool cache, extracted NDK29 target sysroot, compatible runtime and SDL source. It recorded one renderer command in `validation/local-driver-plan/`; no source compilation or engine link ran in that check. Its first attempt exposed unsupported flock on shared storage; the verified retry used the atomic directory-lock fallback. The parent separately owns actual compilation and its diagnostics.

## Android first-run baseline

The SDL_main wrapper explicitly sets existing upstream options FO2_CAM4=0,
FO2_PHYSICS_HALF=0, FO2_VIDEOS=0, FO2_SKIP_LOGO=1 and FO2_CPU_ALL=1 before host
startup. No FFmpeg dependency is packaged, so video playback is disabled through
the existing no-video game path. Camera/physics enhancements remain off for
current-variant diagnosis. CPU_ALL avoids the upstream __linux__ block applying
RK3326 CPU1..3 pinning to Android; Android schedules normal game threads. These
are fixed test settings, not UI options or measured performance improvements.

## Exported Android runtime diagnostics

The later dual-logger integration adds a tenth staged file, `runtime/guest/runtime_log.h`; it supersedes the earlier nine-file staging count. The existing 138-input source lock already includes the original header. The other nine staged files retain their prior hashes, and original source remains unchanged.

With `__ANDROID__` and `FO2_ANDROID_SDL`, `NFS_RUNTIME_LOG` now calls the real `__android_log_vprint` using a copied va_list and writes the same formatted message to a tagged stderr line. flockfile/funlockfile protect the complete stderr line against interleaving and fflush makes it available promptly in the wrapper's private `native-engine.log`. Without the SDL integration flag, the original Android logcat-only macro stays in place. The original non-Android implementation is unchanged. This covers the existing runtime/bridge/host messages using NFS_RUNTIME_LOG; it does not intercept unrelated direct Android logging calls.

A small actual phone C++/Android-log probe passed in `validation/logger-probe/`: exact mixed integer/string/floating-point/64-bit formatting, four threads each emitting fifty complete tagged lines, and 201 exported stderr lines in total. The same actual header compiled without FO2_ANDROID_SDL produced zero stderr lines, preserving the original Android route. `results.json`, `stderr-dual.log` and compiler logs retain execution evidence. A first staging-string newline-escape error was detected by the probe compiler and corrected; its failed compiler log is retained separately. The final probes compiled and executed successfully. No full engine build or app UI test was performed for this change.

The change requires rebuilding affected native header consumers before packaging. The current build driver's global staged-record fingerprint also changes, so it may rebuild more objects than only those header consumers. The next actual build must use the new stage record; prior successful objects do not establish inclusion of this logger.

## Smaller genuine generated translation units

The original phone compiler aborted while generating IR for the 33-MiB EXE `recomp_0008.c`; the parent retained that failure and its measured approximately7.5-GiB RSS in the original build logs. `split_generated.py` now repartitions the **already annotated** source at complete external `sub_XXXXXXXX` definitions. It does not relift, recatalog, alter instructions, move local static caches outside their functions, or lower optimization.

Completed output is `../variant-build/local-split-generated/generated/`, with sibling `generated-manifest.json`, `split-report.json` and `function-map.json`. There are 1,547 numbered translation units instead of54, targeting at most512KiB and16 functions per unit. All20,906 definitions are unique:16,034 EXE and4,872 DLL. The independently reparsed multiset of exact function-body bytes, complete function segments and incoming preprocessor-macro context matches before and after. The digest is `53bfe0bcd9c4eadb04608879f4de05b78da59e6298714045684c0f5390f36833`.

The splitter replays the effective annotation macro state at every new unit start, preserving the original includes and the x87float/local-window context. This avoids silently compiling a formerly float-annotated function as double after a file boundary. Dispatch/import units, declaration headers, nfs_lw metadata and both historical lift-stat files are byte-identical copies. Their original `files` statistics remain historical; the new manifest separately records postprocessing, splitter hash, original manifest hash and the function mapping hash. The existing genuine-generation verifier passed on the completed split directory, exit0.

Three whole functions exceed the requested512-KiB budget and remain intact: `d3dx_recomp_0060.c` contains `sub_00A7D98B` and is3,819,027 bytes; `0061.c` is889,287 bytes; `0126.c` is706,937 bytes. The largest individual body is3,818,740 bytes, above2MiB. Measure that unit independently before choosing parallel compile limits. No native compilation of the new units was performed by the splitting task. Original generated sources and the original OOM evidence remain available.

To reconstruct into a new project directory:

```sh
python3 android-prototype/native-engine/split_generated.py \
  --source android-prototype/variant-build/local-x87/generated \
  --manifest android-prototype/variant-build/local-x87/generated-manifest.json \
  --output android-prototype/variant-build/NEW-split-generated
```

Existing completed output is never overwritten. A first splitter pass correctly stopped on a legitimate top-level native-override comment; comment-aware validation was added and the owned incomplete output was resumed with `--resume-incomplete`, validating matching original-manifest identity and unchanged partial files. Complete equivalence and generation verification passed on the resulting output before handoff.

## Standalone final link with the pinned native compiler

The catalog’s native Clang is derived from the Termux driver and adds a sysroot
RUNPATH by default. For this standalone APK, pass these link-only driver options:
`--extra-link-flag=-fno-termux-rpath --extra-link-flag=-fno-rtlib-add-rpath`.
The actual final relink reused all1562 object files and has no RUNPATH/RPATH.
The release verifier rejects project/private runtime search paths. Package only
SDL2, main and NDK libc++_shared alongside the Java host; OS graphics/audio
libraries remain system dependencies. No global tool or driver settings changed.

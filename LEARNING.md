# Confirmed project lessons

## 2026-12-03 — FlatOut 2 stunt object and driver mass

Stunt track objects get their mass at `0x59110B`. The game resolves the
rules into `GameFlow + 0x4AC` before object construction. `GR_STUNT` covers
the original stunt levels reached through either Career or Single Stunt.
Read `GameFlow + 0x4B0` for the stunt subtype. The adjacent `+0x4B4` field
describes Derby instead.

A driver's mass comes from the eleven `Segments.*.Mass` values in the
archived driver model INI. Both models total 466 game units. `0x59C254`
stores the resolved mass in the model descriptor and `0x57BCA6` copies it
into the live body. The object loader can change a target such as a bowling
pin independently of that path. [Comparison](reports/stunt-mass/ASSESSMENT.md).

## 2026-12-02 — Underground 2 free-roam car capacity

The city car list and the six-entry race participant list are independent. Increasing only the city list loses high-index components and can overrun stock participant records during Outrun. Expand the city manager and its six component arrays together, provide a unique descriptor and model-load handle per persistent rival, and keep the original survivor scan scoped to original opponents. A real roster check needs stable car pointers, active physics and individual horizontal displacement in the same game session. Stock model resources may be shared across cars. A mesh pointer or a submitted draw by itself cannot establish what appeared on the screen. [Runtime and fixture evidence](NFSU2/releases/v0.7.63/README.md)

## 2026-11-29 — SDL shutdown and private save access

The v0.7.32 engine accepted SDL_QUIT both in the frontend and in an in-race
pause on the Android offscreen fixture. Both processes exited with code 0
without returning through the Java SDL call. A confirmed exit therefore
persists a per-launch UUID marker before queuing quit. The launcher consumes
it when the game activity is gone. The game and save-transfer worker use
the same private cross-process lock. Interrupted import recovery runs under
this lock before native startup or any new transfer.
[Verification](releases/v0.7.33/README.md#verification).

## 2026-11-29 — startup texture quality and draw distance

The stock PC options bind draw distance to `Visual.Visibility` (0–100).
`TrackDetail` is a separate stock value. Texture quality uses five levels
and is read before the renderer chooses eligible texture sizes. The Android
startup override takes effect after the game's settings load. A race replay
confirmed both values and left `TrackDetail` at its stock level.
[Graphics release and replay](releases/v0.7.31/README.md).

## 2026-11-29 — vehicle reflection materials and track detail

The stock body and tire effects separate the environment RGB blend from
specular lighting. Both effect sources can be identified exactly at
`D3DXCreateEffect`. The glass material has a separate transparency path.
In the offscreen v0.7.32 replay, both selected materials were patched
before the first menu readback. `TrackDetail=0` was also present in the
menu and a driven race. This verifies settings application on the bundled
assets. It provides no frame-rate comparison.
[Replay and release notes](releases/v0.7.32/README.md#verification).

## 2026-11-28 — Redmi app dark mode and touch overlay colors

The user confirmed that turning off per-app dark mode on the Redmi with
Dimensity 920 restored the intended touch-control colors. This is a
user-reported device check. The reported symptom covered FlatOut 2 and
NFSU2. In the FlatOut screenshot, outlines and vector glyphs darkened
while `NITRO` and `Up` stayed light. Both touch overlays draw with Android
Canvas above the game surface. Use the per-app dark-mode toggle as the
first diagnostic for this symptom. An APK-level Force Dark opt-out still
needs a device check. [Redmi dark-mode settings](https://www.mi.com/my/support/faq/details/KA-497573/).

## 2026-11-28 — FlatOut launcher resource packaging

The historical handoff APK updater sources compiled resources from the old
archive. For a resource update, relink the current app resources and manifest
with the existing resource IDs, then replace the APK's resource entries
together. The rest of the payload can be checked byte for byte. The phone's
relocated `aapt2` requests `libexpat_1.so`. The task-local alias to the
matching Termux `libexpat.so.1.13.1` resolved it without changing the shared
toolchain. [Verified rebuild](releases/v0.7.30/README.md#rebuild).

## 2026-11-15 — native port generator/runtime are a coupled custom source set

For PortMaster source309425a, official pcrecomp HEAD837e headers do not supply
RecompCpu/TLS/x87-window API used by the host runtime. The genuine parent recipe
is pcrecomp35548b8 +14 patches +SDK overlay from NFS parent50a2fe4. Header layout
matches this FlatOut runtime and a real Android NDK/API29 declaration probe passes.
Keep generator, patched tree and SDK header hashes together; do not rename the
old .orig-nfsu2 backups or assume an unpatched new pcrecomp is compatible.
Evidence: [header provenance](android-prototype/runtime-header-research/REPORT.md),
[recipe execution](android-prototype/reports/server-compatible-generator.log),
[NDK probe](android-prototype/reports/runtime-api-probe-ndk.log).

## 2026-11-15 — extraction and CMake details on this task's Selectel toolchain

Python zipfile.extractall did not preserve the NDK ZIP's Unix symlinks: clang
became a text file containing clang-21 and failed as a compiler. Restoring only
verified archive symlink entries repaired the toolchain and SDL2 built. For the
legacy NDK29 CMake toolchain, verify API through ANDROID_PLATFORM_LEVEL and the
revision through selected NDK/source.properties, not CMAKE_SYSTEM_VERSION or an
assumed CMAKE_ANDROID_NDK_VERSION. Task-uploaded probe tar timestamps also caused
Ninja regeneration loops; normalize staged task-file mtimes on the server while
retaining byte hashes, never alter the server clock or general configuration.
Evidence: [original SDL failure](android-prototype/reports/server-sdl-build.log),
[successful retry](android-prototype/reports/server-sdl-build-retry.log),
[Ninja diagnosis](android-prototype/reports/renderer-ninja-diagnosis.log).

## 2026-11-15 — existing D3DX already matches the official Microsoft DLL

The original Files/d3dx9_30.dll SHA2565edeed79f2359527a55b8189cfa8b9b121cd608d44eead905a0f3436938ad532
matches the x86 DLL extracted from Microsoft's DirectX June2010 redistributable.
Do not replace it merely because the current EXE differs from the original port's
GOG input. Source executables remain separate variants requiring genuine generation.
Evidence: [official identity](android-prototype/reports/d3dx9_30-official-provenance.json).

## 2026-11-15 — native phone compiler and Python path probes

DevKit native Clang/LLD21-r2 is usable task-locally without shared installation.
Explicit NDK29 target sysroot, Clang resource-dir and native ld-path are necessary;
link also needs the native package runtime/sysroot/usr/lib for libunwind.a.
Actual C compile/link/run and C++containers shared-library -zdefs/dlopen passed.
All11 native engine object units then compiled; host alone needed the genuine
SDLsource include root for its bare SDL.h include. Nine unaffected objects reused.
Evidence: [native probes](android-prototype/local-toolchain/native-probes.json),
[successful object retry](android-prototype/reports/native-local-build-retry.log).

For this project's variant-analysis CLI, inspect.py shadows Python's stdlib
inspect when the script directory enters sys.path, breaking argparse/dataclasses.
`python3 -P android-prototype/variant-analysis/check_catalog.py` passed. Do not
use `-I` with this relocated native Python: it ignores required PYTHONHOME and
fails to find encodings. This is a tool invocation issue, not a game mismatch.
Evidence: [catalog pass1 audit](android-prototype/reports/current-catalog-pass1-address-audit.json).

## 2026-11-15 — whole-TU memory and Android process traversal

A genuine33MiB generatedC TU exhausted nativeClang memory at7696MiB before
optimization/link completed. Repartitioning alreadyannotated code at wholefunction
boundaries (preserving exactbody and x87float macrocontext multiset) avoided
regenerating catalogs or deletinginstructions. The largest remaining3.64MiB
wholeDLLfunction compiled successfully with355MiB peakRSS. Full link/game not
proven by this focused compile. See [split proof](android-prototype/variant-build/local-split-generated/split-report.json)
and [compile log](android-prototype/reports/native-full-split-local-build.log).

In this phone’s DevKit context, /proc/PID/task/PID/children is unavailable even for owned tasks.
UID/starttime/PPID metadata is readable; verifiedPPID-scan ancestry fallback
passed an actual3level task-owned stop probe with no survivors. Memoryguard
now applies during warmup/compiles/link and retains3GiBheadroom. Fake signal
tests intercept actualos.kill. See [safety tests](android-prototype/reports/build-local-safety-validation.json).

## 2026-11-16 — SDL HIDAPI=OFF can break Java Activity startup

The pinned SDL2 2.32.10 CMake build with SDL_HIDAPI=OFF omitted hid.cpp entirely,
including eight official disabled-HID JNI entrypoints. Genuine SDLActivity still
acquires HIDDeviceManager unconditionally; its constructor invokes the missing
HIDDeviceRegisterCallback outside library-load error handling. SDL version/dlopen
probes alone did not cover this Activity contract. User v0.1 log contained only
importsuccess and the screenshot showed immediate processfailure; the exactphone
exception was not captured. Native symbolabsence and unconditionalJava call are
confirmed. A separatelycompiled unchanged SDLdisabled-HID branch restored52/52
Java-to-native exportcoverage; User subsequently confirmed v0.2 menu and real racing through screenshots and native logs on2026-11-16 (secondhand device test); v0.3 changes require new testing.
Evidence: [crash repair report](android-prototype/reports/phone-crash-20261116/REPORT.md),
[packaged coverage](android-prototype/reports/phone-crash-20261116/packaged-sdl-jni.json).

## 2026-11-16 — menu animation, CPU topology and compiled aspect

The v0.2 black menu background corresponds to disabled VP3 video, not a missing
live 3D scene: the user's fo2b.bfs contains data/video/bg_main.avi (VP31).
A phone-built LGPL FFmpeg7.1.1 VP3-only backend decoded601 consecutive frames
with599 distinct output hashes. Full game video integration still needs a v0.3
installed-app check. See [decode evidence](android-prototype/video-runtime/reports/vp3-decode-probe.json)
and [current report](android-prototype/reports/phone-run-20261116/REPORT.md).

On this NX789J, sysfs reports CPU0-5 capacity792/max3532800kHz and CPU6-7
capacity1024/max4320000kHz. Applying affinity to all existing own-process threads
also constrains future native threads by inheritance in an actual isolated probe.
This allows six cores; it does not make serial game code parallel or prove faster
execution. See [thread probe](android-prototype/build/cpu-policy/result.json).

For this static-recompilation route, patching original PE instruction bytes in RAM
cannot change baked C immediate operands. Current-EXE aspect selection needed an
audited generated-C override at its stores and aspect-call aliases, with manifest
update and original backup. See [aspect proof](android-prototype/reports/phone-run-20261116/aspect-patch/proof.json).

## 2026-11-16 — Adreno small-buffer-update stalls and CPU metric attribution

User v0.3 export flatout2-logs (2).zip appends old sessions. Use the latest SDL_main
PID23263 section; the old PID929 section is v0.2. Settings-like stalls150-176ms
have zero shader compile/link activity, large presenting-worker CPU and minor
faults proportional to whole buffer extents. Sound stale-granule replay reaches
72.4%; zero sound-machine waits do not cover serialized producers.

An actual GLES microbenchmark reproduced about140ms/frame for160 small writes
into a1MiB buffer, with roughly38k minor faults. Both range mapping and plain
SubData were slow: substituting SubData alone is ineffective. Persistent-coherent
storage gave3.0-3.4ms with correct GPU pixels in the same synthetic test. This is
component evidence, not game FPS. The exact helper separately passed overlap,
frame-reuse, vertex/index, partial/READONLY/DISCARD and failure-fallback tests.
Conservative GPU completion is required before hazardous CPU writes; coherence
alone cannot prevent overwrite of data still being read by the GPU.

The old PERF label "game-thread CPU" sampled the presenting worker. Attribute
cost using the thread table rather than that label. v0.4 changes the label.
Evidence: [investigation](android-prototype/reports/stalls-20261116/REPORT.md),
[microprobe](android-prototype/reports/stalls-20261116/buffer-probe-persistent.json),
[exact helper](android-prototype/native-engine/persistent-buffer/system-gles-probe.json).

## 2026-11-16 — user-validated v0.4 baseline

The user explicitly confirmed v0.4 works in their phone gameplay test. This is
secondhand, limited execution evidence; do not extrapolate exhaustive sound,
save,gamepad,lifecycle or other-device acceptance. Preserve the exact APK/source
association in [release evidence](releases/v0.4/README.md) and keep the dedicated
signing key outside Git. The root repository starts here, not with fabricated
commits for prior versions.

## 2026-11-16 — technology export and PC/Xbox NFS boundaries

The v0.4 Git bundle restored offline with1009 matching source hashes. That proves
source recovery, not a clean full Android rebuild. Export classifications mark
mixed runtime/renderer code for audit; FlatOut libmain is not a generic launcher.
The user's latest decision defers NFS implementation until FlatOut2 is finished.

Pinned NFS PC and Xbox projects require different inputs/lifters. Regional labels
conflict for the same PC EXE hash, so use whole-file hashes instead of EU/US names.
The R36S build can synthesize dummy guest code/link-only stubs: reject both as
gameplay evidence. Current Talha code has restricted licensing and is not included
in the technology bundle. Evidence: [assessment](research/nfs-underground2-assessment/ASSESSMENT.md),
[licenses](research/nfs-underground2-assessment/LICENSE_REVIEW.md).

## 2026-11-16 — owner-thread state, HUD properties and aspect fitting

For this pinned FlatOut runtime, generic device Present can execute on the GL
worker or bypass its generic dispatch entirely. Guest state/HUD snapshots belong
in owner d3dDispatch before async dispatch, not d3d9_device_methods.inc. JNI reads
one atomic snapshot,not guest memory. Existing NFS action-map flags are not an
audited FlatOut menu gate; current-EXE GameFlow/player/menu/physics data need
separate validation. Component fixtures are not an installed-game transition test.

Current EXE Settings.HUD properties expose actual meter/map/position coordinates.
The gauge children share MeterOffset anchor,so moving that field carries needle,
numerals and nitro together. Exact addresses,source byte audits and bounded
write/revert tests are in native-engine/hud-layout/. Lap/background geometry and
visual matching remain unconfirmed; do not infer all-track pixel equivalence.

A separate aspect selector fits a reduced integer-ratio backbuffer inside the
requested bounds; its camera and presenter use that effective ratio. For example
1280×720 with20:9 resolves1280×576. This avoids stretching a fixed-aspect picture.
Reference: [v0.5 report](android-prototype/reports/minimal-controls/REPORT.md).

## 2026-11-16 — right-aligned position text and Android GL owner

For this exact EXE, position text alignment2 subtracts measured text width from
its X anchor; laps use left alignment0. Position X must shift from its original
right endpoint, not be replaced with the desired left margin. Current native
audit and real-header fixtures confirm source behavior, not installed visuals.
Evidence: [HUD audit](android-prototype/native-engine/hud-layout/README.md).

Pinned SDL2 Android context backup/restore occurs on the event-pumping thread.
This runtime creates its GL context on a separate render worker. The v0.5 source
therefore leaves that worker bound to the old surface; black return is consistent
with the user's screenshot and continuing metrics, but no EGL failure log was
captured. A worker detach/park/rebind integration and real EGL20-cycle preservation
probe are separate from pending installed Home/return tests. SDL's internal
SwapWindowWithResult is hidden; public void SwapWindow preserves thread-local
SDL errors and the new meter checks them. See [lifecycle](android-prototype/native-engine/lifecycle/README.md).

The user authorized a private combined game APK and requested loading artwork
for both extraction and settings. The existing internal files/game location is
retained to preserve updates. ZIP32 may exceed2GiB; actual2.312GB native-phone
signing/read checks passed. Avoid Python's conservative ZIP64 threshold and
whole-APK reads. OEM installation/AssetManager extraction are separate gates.
Evidence: [packaging probe](android-prototype/reports/v06/packagingprobe/README.md).

## 2026-11-16 — normalize the trusted private parent before child validation

The user fresh-installed v0.6 after removing the old app and encountered the
bundled importer canonical-vs-absolute path exception (secondhand installed
report; exact path not captured). The previous JVM fixture used an unaliased
root and missed a real parent-symlink rejection. Canonicalizing the trusted
parent first while checking exact child canonical equality preserves child-link
rejection and accepts parent aliases. The production fix passed47 regression
assertions and real Android ART/platform AssetManager extraction of the actual
52 chunks/3.07GB APK payload through a parent alias; all identities and existing
synthetic-save retention passed. That confirms the mechanism, not the installed
Activity's precise path. Keep startup path logging and preparation-error log
export available. Evidence: [hotfix report](android-prototype/reports/v061/REPORT.md),
[actual platform probe](android-prototype/reports/v061/art-extraction/README.md).

## 2026-11-16 — historical v0.6.1 baseline selection

The user explicitly selected v0.6.1 as their most stable tested version and
replaced v0.4 as the current baseline. This is secondhand user validation with
limited scenario coverage. Preserve both release tags/artifacts; do not retag
new work as v0.6.1. See [confirmation](releases/v0.6.1/USER_VALIDATION.md).

Superseded by the later explicit v0.6.7 stable selection below.

## 2026-11-16 — combined-only delivery and installed size

User requests main bundled APK only and states they always clean-install. Do not
offer a lightweight update as their preferred delivery. Verified APK2.830GB +
working game3.073GB + extracted native libraries0.101GB explains the reported
6.01GB App Info total even after a clean install. This is size accounting, not
private-directory inspection. See [accounting](android-prototype/reports/v062/storage-accounting.json).

## 2026-11-16 — signed HUD originals and boot intro selection

Actual bundled flatout2.db defaults DamageOffset.X=-5 and CrashOffset.X=80;
portrait/hit-group originals must permit signed X, with final target bounds
validated independently. The initial unsigned guard was caught before v0.6.3
release and fixed; actual fixtures now map to190/275. See [HUD evidence](android-prototype/reports/v063/hud/REPORT.md).

FO2_SKIP_LOGO only skipped NVIDIA, not all boot cinematics. RECOMP_CALL uses a
dummy return address, so filtering callers from the guest stack is invalid here.
Current EXE boot filenames are audited; exact bounded selection preserves menu/
race video. See [intro evidence](android-prototype/native-engine/intro-skip/README.md).

The user changed the requested default CPU policy to Auto (normal Android
affinity), with manual checkboxes disabling Auto and Auto clearing them. Do not
restore the earlier0..5 lock by default. SM8750 has Performance/Prime Oryon tiers;
do not label the lower tier Efficiency. [CPU source/tests](android-prototype/native-engine/cpu-policy/README.md).

## 2026-11-16 — derby event and per-object cache attestations

Audited GameFlow+4AC==3 selects derby HUD; +464==10 selects split-screen offsets.
Do not remove the split-screen guard to fix derby. New opponent gate is event0|3,
ordinary meter/map remains0, and separate derby parent geometry must account for
speed child Y=-42 to avoid the timer. [Evidence](android-prototype/reports/v064/derby/REPORT.md).

Preserving original compilation receipts means older objects can span several
source fingerprints. Opt-in reuse now admits the immediate prior completed
link's exact per-object reused-row attestation, with tool/namespace/command/ELF/
object/all-dependency checks repeated.26 cache and14 intercepted-signal checks
passed. No arbitrary history search or receipt relabeling. [Evidence](android-prototype/reports/v064/cache/README.md).

## 2026-11-16 — inner HUD backgrounds are separate from common borders

User v0.6.4 screenshots show persistent opponent/own derby shading despite common
HUD_border removal. Exact separate sprite draws were found in0368/0369; functional
bar fills and names/portraits must stay. Do not treat common-border suppression
as proof that every HUD background is gone. See [source evidence](android-prototype/reports/v065/backgrounds/REPORT.md).

## 2026-11-16 — road objects are individually configured (research only)

Read-only source/BFS evidence found dynamic_objects.bed pertype Mass/Inertia and
activation/joint break force/torque parameters. Do not use GlobalCarMassFudgeFactor
or generic material/global multipliers to tune fences/poles; umbrellas/chairs/
hay/boxes/cars are excluded by user scope. Track-instance mapping and collision
behavior still need working-copy tests. No physics changed.
[Assessment](reports/road-object-physics-assessment/ASSESSMENT.md).

## 2026-11-16 — native font scale and padding affect HUD centering

User v0.6.5 screenshots show tiny labels above bar center. Actual native glyph
height includes runtime GlobalFontScale (local fonts.bed selects0.5), and Y adds
font top padding. Center using both; do not equate nominal font height with final
pixels. Current FontMedium digits/% have symmetric8texel alpha margins in44high
quads. Exact1.4scale enlargement preserves the requested change, while correcting
Y independently. [Evidence](android-prototype/reports/v066/health-geometry/REPORT.md).

## 2026-11-16 — ordered overlapping REP is not memmove

The generated particle ribbon tail at59F86D uses source=dest-48bytes and relies
on forward REP MOVSD propagating a seeded two-vertex pair through its fixed14-
vertex slot. The inherited lift32 memmove lowering preserves old tail contents
and leaves origin/stale vertices. Exact ARM64 whole-function and real GLES
reproductions distinguish the bad/correct cases. Fix the one audited instruction
with ordered dword loads/stores; do not globally clamp spark sizes or replace all
REP sites without review. [Evidence](android-prototype/reports/v067/guest-sparks/REPORT.md).
The same faulty0723 source/object is present in retained v063..v066; latest HUD
work did not change that site. [APK comparison](android-prototype/reports/v067/apk-comparison/README.md).

## 2026-11-16 — historical v0.6.7 stable selection

The user explicitly accepted v0.6.7 as stable after phone testing and selected it
as the new baseline. This supersedes v0.6.1 as current baseline, preserving all
historical versions/tags/artifacts. It is secondhand user gameplay confirmation,
not exhaustive lifecycle/gamepad/device acceptance. Keep the exact source/APK/key
association; new HUD work is a separate candidate.
[Confirmation and identities](releases/v0.6.7/USER_VALIDATION.md).

## 2026-11-16 — stunt speedometer shares ordinary meter offsets

Actual PE draw operands confirm stunt event2 uses ordinary Meter494/498; the
694/698 fields encountered nearby belong to PlayerList, not the speedometer.
Stunt charge uses5BC/5C0 as a left/bottom parent, while derby map uses67C/680.
Do not choose these addresses by adjacent descriptor-string guesses. Source
origin/child transforms and event/subtype dispatch are the authoritative audit;
target coordinates must account for bottom-relative Y. [Evidence](android-prototype/reports/v068/layout/REPORT.md).

## 2026-11-16 — historical v0.6.8 stable selection

User explicitly accepted v0.6.8 and finalized this checkpoint after phone testing.
Secondhand validation does not establish every scenario/lifecycle/device. Original
release tag/source/APK/key remain. User separately authorized removing older APKs;
31verified APKs were removed, retaining source history/manifests/recovery and the
current build. This was one bounded cleanup, not automatic future deletion.
[Validation and ledger](releases/v0.6.8/USER_VALIDATION.md).
User declined the researched direct-APK BFS storage change; current extraction
scheme stays unchanged. Research is retained without production implementation.

## 2026-11-18 — controller-aware touch visibility

User requested keeping menu navigation visible with a gamepad, while driving
controls start hidden and a local toggle beside Pause controls their visibility.
Use the existing native driving/menu snapshot; retain the manual choice through
pause menus. Visibility must use one policy for drawing, hits and accessibility.
Actual pure Java checks cover key release and pointer quarantine during toggle,
connection and mode transitions. Physical controller delivery and installed UI
remain unverified for the new candidate.
[Scope and checks](android-prototype/reports/v069/controls/README.md).

## 2026-11-18 — release diagnostics and fresh Java outputs

User requested release0.7.0 without Journal/ZIP or app-owned diagnostic collection.
Keep actual rendered FPS, visible errors and functional caches/synchronization.
Inherited NFSU2 log labels identify the shared HLE/renderer lineage, not execution
of NFS, Wine or a custom Vulkan driver. Source provenance must stay accurate.

The current devkit-build-apk builder reuses build/classes and does not remove a
class when its Java source is deleted. For removal of CrashDiagnostics, the old
app/build was moved to ignored build/v070-app-build-recovery before a fresh build.
Verify the final DEX has no deleted collector or exporter; do not assume source
removal proves the packaged bytecode was removed. Retain recovery, not automatic
cleanup. [Release checks](android-prototype/reports/v070/REPORT.md).

## 2026-11-18 — release exports need explicit scope

Exporting every tracked root file also included obsolete initial research and
unrelated NFS assessment. User requested removing unused history from the active
FlatOut tree/source export, while NFS must stay read-only. Use the release source
export policy; retain the actual SDK/headers and licenses, including Wine-derived
Direct3D declarations. Runtime absence is not absence of upstream-derived headers.
[Bounded cleanup](reports/history-cleanup-20261118/removed.json).

## 2026-11-21 — gamepad touch visibility applies across modes

The user extended the v0.6.9 policy to hide touch navigation in menus after
controller connection. The same toggle geometry and manual choice apply in
races and both menu modes. Keep the original Pause visibility policy. The
shared ControlsLayout filter keeps drawn, touchable and accessible controls
in sync. Production-class fixtures cover the menu policy and held-key release.
Physical controller behavior still needs an installed check.
[Evidence](releases/v0.7.1/README.md).

## 2026-11-26 — touch editor modal and SDL focus

The user requires the gear in Race and Menu even when gamepad policy hides
the touch overlay. Keep its hit area fixed so any layout is recoverable.
SDLActivity's normal Android API 24+ focus loss sends a focus event without
pausing. The editor uses the existing SDL pause transition for its modal
focus loss. The pinned Android SDL event pump defaults to blocking on pause,
and the recompiled host handles the paired Android app lifecycle events.
The user reported an audible interruption at both transitions in v0.7.19.
SDL's blocking Android event pump suspends the audio device as part of
that path. In v0.7.20 known menus keep it active and the editor waits for
the native `ingamemenu` snapshot when requesting the game's race pause.
The normal Home/surface lifecycle continues to use SDL background events.
[Implementation and verification scope](releases/v0.7.20/README.md).

## 2026-11-26 — hidden touch controls in the editor

The v0.7.20 preview drew hidden controls but excluded them when selecting
an unselected control by touch. Use the preview's editable-control hit
policy for selection and the visibility-filtered hit policy for gameplay.
Provide a complete picker for overlapping or tiny hidden controls. The
v2 layout reader accepts v1 positions, scale and visibility unchanged.
[Shape and hidden-selection fixture](releases/v0.7.21/ControlsShapeTest.java).

## 2026-11-26 — FlatOutUP geometry and Page Down

The user selected FlatOutUP as an optional race preset, with the standard
menu controls, no duplicate Enter, Esc for pause and L for the opponents.
Measure the original 2688 x 1216 attachment instead of the reduced chat
preview. Four grayscale thresholds from 8 through 30 produced the same
key bounds. Page Down requires both SDL-to-DirectInput scan 0xD1 and
scan-to-Windows VK_NEXT 0x22 to reach the guest keyboard. The game action
depends on its key assignment.
[Preset and checks](releases/v0.7.22/README.md).

## 2026-11-26 — FlatOutUP overlay coordinates

On the user's 2688 x 1216 screenshots, FlatOutUP Left moved about 80
pixels right while L moved about 3. This fits an inferred left inset of
about 89 pixels with the remaining width compressed. v0.7.22 explicitly
used Android's safe cutout viewport for FlatOutUP. Its Java touch layout
does not consume the selected 1600 x 720 native render target. v0.7.23
uses the full View for FlatOutUP and keeps the standard safe area. Keep
preview, drawing, live touch and accessibility in the same View space.
[Comparison and checks](releases/v0.7.23/README.md).

## 2026-11-26 — FlatOutUP amber HUD

The user selected the amber mockup and requested a dark pressed face.
Use the same live and preview renderer, and draw the tinted outline
inside the existing button bounds. A focused isolated Android Bitmap
probe can load the packaged DEX to check the geometry and pressed
pixels without launching an Activity. In this environment, ordinary
View construction and isolated Typeface initialization stopped with
SIGKILL. The focused probe supplies renderer fields directly and
excludes text rendering.
[Release scope and evidence](releases/v0.7.24/README.md).

## 2026-11-22 — restoring the v0.7.1 release APK

Packaging the retained signed v0.7.1 base and bundled-assets-v06 with the
dedicated FlatOut signer reproduced the original full APK and v4 sidecar
byte-for-byte on the phone. Use the [release identity](releases/v0.7.1/release.json)
to verify the restored APK before treating it as that release.

## 2026-11-22 — reusing native diagnostic game data

NFSU2's guest file boundary rejects symlinks that resolve outside the game
root. DevKit also rejected a hardlink inside its private cache. Parking and
restoring the ordinary resource directory by same-filesystem rename retained
asset inodes and supported a complete 1600×720 configured GLES probe. The
shared workspace archives test state before recycling under the slot lock.
See [phone test workspaces](tools/test_workspace.md).

## 2026-11-24 — stable v0.7.1 and the contact-damage path

The user selected v0.7.1 as stable in place of the historical v0.6.8
checkpoint. [User confirmation](releases/v0.7.1/USER_VALIDATION.md).

The live collision accumulator is vehicle `+0x6AA0` at guest `0x426F11`.
The per-car HUD record receives a later copy of that value. Impact tiers
derive from the contact-velocity calculation and its own thresholds.
Apply each role's multiplier to the accepted contact delta before the
stock accumulation and cap. In the exact vehicle constructor, `+0x463C`
is the participant and the participant's `+0x33C` points back to the car.
Participant type 1 at `+0x36C` identifies the local human.
[Damage release](releases/v0.7.2/README.md).

## 2026-11-24 — scope of the local nitro propulsion term

At guest `0x42B371`, FlatOut 2 adds the product of nitro input and the
current nitro power coefficient to ordinary propulsion. The generated
unit has two copies of the same tail because it exposes an alternate
entry point. To adjust propulsion while keeping the stock power levels
and charge logic, scale that product at both entries. The stock fuel
gate uses vehicle `+0x5CC` and the drain at `0x4297FE`–`0x42982E` is
separate. [Rebuild and verification](releases/v0.7.3/README.md).

## 2026-11-24 — dynamic pole mass and contact identity

The road object factory at `0x59A110` supplies the config type name and
mesh model as virtual initialization arguments 1 and 6. Some city, desert
and derby pole meshes use generic physics types, which require matching
both names to avoid changing unrelated props. The common initializer at
`0x590FD0` reads `Mass` at `0x591106` and stores mass and inverse mass at
`0x5914C3` and `0x5914CD`. Its body starts 0x30 bytes into the object.
Vehicle contact records use the other body's address in `+0x34`.
Track the selected body addresses through base and derived destruction so
that a reused address cannot carry forward the prior type. Mass changes
can alter the contact strength that feeds the durability calculation.
[Road-pole release](releases/v0.7.4/README.md).

The supplied Ultimate Carnage weight mod v3.5 uses the same BED path and
all 173 FlatOut 2 object type names. Compared with FlatOut 2 stock, the
file has `ParticleCollision` and different mass, restitution and some
nitro bonus values. The two supplied `1.bfs` files contain older v3.1
configs. Use the
[comparison](reports/road-object-physics-assessment/ASSESSMENT.md#2026-11-24--ultimate-carnage-object-weight-mod-comparison)
when selecting specific values for a FlatOut 2 preset.

The v0.7.5 initializer writes the selected final mass at guest `0x591119`
while replacing body restitution. The mass still feeds the original inverse
mass calculation. Applying the profile after the v0.7.4 mass store preserves
pole tracking and avoids compounding its 1.30 fallback. The two `metal_light`
records in the reference conflict, so that shared type keeps its fallback.
[Weight release](releases/v0.7.5/README.md).

## 2026-11-25 — standings and race messages

The game toggles the standings on L key-down. They stay visible on release.
The linked normal race and Derby paths share the HUD roster draw. In Derby,
the stock draw skips some ordinal labels when its per-rank race slot is zero;
v0.7.6 filled missing ordinals after resolving an occupied name. The translated
roster has 21 text draw copies and 11 copies of the panel call. The opponent
wreck notification uses locale entry `0x847` and a scaled font tween. Its
final vertical placement must include the active glyph height. The lap-time
label/value pair has separate calls and draws the `0x2CC` time label in normal
racing. [Release and checks](releases/v0.7.6/README.md).

## 2026-11-25 — live driver order in the rivals grid

The stock standings match participant ID at `+0x368` with record ID at
`+4` plus one. The sorter at `0x47A0F0` assigns the competition rank
at record `+8` and the unique name-animation target at `+0xC`. v0.7.6
replaced animated coordinates with the static driver-loop index and lost
live name movement. Map the unique target to a grid cell for the resolved
driver. Draw the label with that driver's name and stock color. In a race,
the label uses the competition rank, including ties. In Derby, it uses
the distinct slot number. The Derby manager's dirty update at `0x47B47F`
uses the same sorter with a subtype-specific comparator. Derby detection
uses GameFlow `+0x4AC == 3`.
[Release and check evidence](releases/v0.7.7/README.md).

## 2026-11-25 — opponent aggression profiles

The stock database `data/database/flatout2.db` is in `fo2a.bfs`. The
handoff database SHA-256 is
`8cb91fd5f709aa082847e5821b239648ef636aea7805cb5cc897db71dbd503d2`.
Its profile descriptors include `Aggression`, `BumpAggression`,
`BlockAggression`, `OvertakeAggression`, and `DerbyTargetPlayer`.
The profiled loader formats `FlatOut2.Profiles.Profile[%d].Class[%d]`
and passes separate float destinations to its database field reader at
`0x409285`. The aggression destinations are profile offsets `+0x30`,
`+0x34`, `+0x38`, and `+0x3C`, in the order listed above. Normalize
descriptor stack offsets across the `ESP += 0x10` at `0x408D43`.
Derby targeting is at profile `+0xC0`. Treat the profile settings
and the existing contact damage multipliers as separate controls.
[Translated profile loader](android-prototype/build/v072-damage/source-v072/generated/recomp_0010.c).

The first seven entries of PDB array `FlatOut2.Profiles.Profile` refer to
the driver nodes `Data.Profile.AI1_*` through `AI7_*` in order. The name resolver at `0x45C4B0`
uses English localization IDs `0x42F` through `0x435` in that order.
Use these display names when researching profiles with obsolete internal
names, such as `AI3_ValerioVega` for Sofia Martinez. In the exact v0.7.7
payload, the five aggression and Derby targeting values agree across
`Class[0]`, `Class[1]`, and `Class[2]` for each driver. Several fields
differ in `Class[3]`.
[Stock values and APK byte comparison](android-prototype/build/stock-ai-profiles/verification.txt).

Apply approved named-driver tuning at the loader tail `0x4092AB`.
There, ESI is the driver object, the named profile starts at `+0x710`,
and `+0x978` and `+0x97C` hold the one-based driver ID and class.
The other DB reads in the loop populate the CatchUp and Handicap presets
for the same class. Compare running values with the exact previous
engine and sample the neighboring magnet fields when testing an update.
[Opponent balance release](releases/v0.7.8/README.md).

The stock career menu assigns IDs 1 through 4 to Derby, Race, Street and
Grand Finals. It hides the fourth entry while it is locked and writes
the selected ID to `GameFlow.PreRace.Class` when starting a career event.
The driver creation path subtracts one at `0x45DDC0` before the profile
lookup. The v0.7.8 patch covers all three regular divisions. The fourth
entry corresponds to `Class[3]`, which retains its stock profile.
[Career script and driver index audit](android-prototype/build/stock-ai-profiles/career-class-audit.txt).

The AI constructor subtracts one from the selected profile's `CarNum`
at `0x408A54`–`0x408A57`, then stores the model index at participant
`+0x340`. Base career assignments for Benton are Banger, Fortune,
Sunray and Malice across Class[0]–[3]. Martinez uses Chili, CTR, Canyon
and Malice. Both drivers' named profiles use `ThrottleLimit = 1` in
every class. The named-profile `DefaultTurbo` is at participant `+0x7D8`.
The AI adds it to the vehicle value at `0x47354C`–`0x473558`. The
vehicle reads the result at `0x42B32D` and includes it in the drive
contribution. Treat it as a tuning coefficient rather than a measured
percentage increase in acceleration. The v0.7.16 bundled database was
decoded again and matched the stock database hash.
Carter's base assignments are Malice, Ventura, Scorpion and Malice.
His `LookAheadMax` is 20 and `NitroUsage` is 0.25 in every class.
His `CatchUpRacing` is 0.91 in Derby, 0.98 in Race and Street, and
1 in Grand Finals. Use the named profile and the assigned vehicle
separately when investigating race pace.
[Career assignments and field values](android-prototype/build/ai-driving-v0716/verification.txt),
[all 28 configured driver and class records](android-prototype/build/ai-driving-v0716/profiles.tsv).

The v0.7.17 driving tune runs after the earlier aggression block.
`LookAheadMax` is at participant `+0x784`. The named `DefaultTurbo`
word at `+0x7D8` is initialized to positive zero at `0x408BF9`,
including when the field is absent from the Grand Finals database
record. The new loader validates these original words before tuning
the named profiles in each of the four classes.
[v0.7.17 fields and checks](releases/v0.7.17/README.md).

`UseAltRoute` is at profile `+0x7C`, or participant `+0x78C`
for the named profile. The path selector at `0x40CDBA` checks for
an eligible alternate link. Its branches at `0x40CE79` and
`0x40CF44` compare a random draw and the profile value with the
link's stored value. Increasing `UseAltRoute` can favor an
eligible alternate link. Route data and further gates affect the
result, so the coefficient alone does not give the selection rate.
[Path selector](android-prototype/build/v072-damage/source-v072/generated/recomp_0014.c).

Vehicle `TurboAcceleration` resolves through the engine upgrade fraction
and is stored at `0x44184F`, engine `+0x27C` or vehicle `+0x5C4`.
The initializer has the participant in ESI. Type 1 identifies the player.
Apply a player-only change after that store so a repeated initialization
starts from the newly resolved engine coefficient. Named AI
`DefaultTurbo` and active nitro retain their own fields.
[v0.7.18 implementation and checks](releases/v0.7.18/README.md).

Shared race preparation can replace the menu class at GameFlow
`+0x470` from the selected player car ID at `+0x614` and the table
pointer at `+0x13BC`. The AI constructor then subtracts one for the
profile array. A natural quick circuit with Chili verified class 1
and AI Class[0]. Forced Class[3] readbacks establish that profile's
values. They do not establish the class selected after natural Finals
menu and race transitions.
[Class selection evidence](reports/grand-finals-ai/ASSESSMENT.md).

## 2026-11-25 — opponent damage meter target and hold

The portrait/name/health meter uses the spatial opponent scan at
`0x4BFFB0`. It compares participant vehicle positions and the player's
vehicle orientation, with a close-distance exception to the angle check.
The ordinary race HUD stores the candidate at `0x4B9CC3` and throttles
target changes at `0x4B9CAB`. The stock `Settings.HUD` database sets
`DamageMinTime` to 2000 ms, `DamageFadeTime` to 750 ms,
`DamageScanDist` to 60 and `DamageScanCloseDist` to 5.5.
When no candidate qualifies, the transition can fade out the old portrait.
Treat these settings as separate from contact damage and hit awards.
[Candidate scan](android-prototype/build/v072-damage/source-v072/generated/recomp_0368.c#L5102),
[HUD transition](android-prototype/build/v072-damage/source-v072/generated/recomp_0349.c#L1845).

A v0.7.8 race probe read the live HUD via local participant `+0x2D8`.
Slots `+0x178` and `+0x198` hold the settled and incoming participants.
Decode participant `+0x3B0` and HUD `+0x1D8` as signed milliseconds
across the pre-start countdown. In the isolated run, the player's car
stopped while the field moved away. The old portrait cleared by the
first sample 790 ms after fade start, then stayed hidden after all
opponents exceeded the scan radius. The user's exact race was outside
this coverage. [Live probe](android-prototype/build/opponent-meter-hold/verification.txt).

Career circuit races share the single-player opponent-meter path. The
skip flag at `0x4B9C67` comes from the split-screen check at `0x4B891D`.
The stock PE compares new scan results to the settled target at
`0x4B9C8F`, even while a different incoming target is fading in. If that
incoming target becomes invalid during the fade, the fade can still
commit it at `0x4B9D5E`. The two-second switch interval can then delay
its removal. This is a bounded possibility in the source, not a
confirmed cause of the user's repeated Career symptom.

## 2026-11-25 — pole impact and driver launch

The race collision branch at `0x426B11` scores non-car dynamic contacts
with `ObjRagdollDamageScale` and the durability term before it applies
front and side launch tolerances. A qualifying contact can queue driver
ejection at `0x426C58`. The later accepted durability adjustment at
`0x426F11` is a separate calculation. Derby loads a distinct configuration
and sets the object ragdoll damage factor to zero.

The v0.7.9 update adjusts the actual selected mass at the end of the
UC 3.5 helper, before the inverse-mass store. Compare the UC 3.5 and original
restitution at float precision before lowering a previous override. This
keeps already-stock streetlight, traffic-light and fallback restitution.
The isolated Timberlands comparison confirmed the live body values. It
did not capture matched pole impacts.
[Rebuild and check evidence](releases/v0.7.9/README.md).

Downtown 2 maps to `City/City2/B`. The same numbered pole model can use
different physics types on other tracks. For example, `dyn_lightpoleb_`
uses `wood_heavy` in Downtown and `wood_electricpole_new` in Water Canal.
Match the verified pairs to cover reused models without changing other
props of shared types. The v0.7.10 input named “before the weight mod”
is v0.7.4, whose effective tracked mass is 1.30 times the stock BED.
The user chose 80% of the gain from that baseline and kept the ejection
logic from v0.7.9. [Mass comparison and scope](releases/v0.7.10/README.md).

For v0.7.11 the user selected 70% of the original UC 3.5 increase over
v0.7.4 for both body mass and restitution. In the seven matched model
variants, only the `wood_electricpole_new` Water Canal poles have a
restitution increase in the mod. The stock and mod restitution of
`metal_lightpole` is 0.003. `lightpole_metal` and `racing_streetlight`
are separate profiles outside this model scope. The user separately set
`racing_streetlight` restitution to 0.66.
[Profile and checks](releases/v0.7.11/README.md).

The v0.7.12 follow-up applies a further 30% reduction to the mass gain
only. This leaves 49% of the original UC 3.5 increase above v0.7.4.
The Water Canal and `racing_streetlight` restitution values retain their
v0.7.11 settings. [Mass update](releases/v0.7.12/README.md).

The v0.7.13 follow-up halves the mass gain relative to v0.7.12,
leaving 24.5% of the original increase. The same two restitution
values carry forward. [Mass update](releases/v0.7.13/README.md).

The user selected v0.7.13 as the stable baseline during the cleanup
of previous build artifacts. [Baseline selection](releases/v0.7.13/USER_VALIDATION.md).
On November 27 the user chose to keep only the latest local APK. Old
signed APKs were in per-version FlatOut build directories even though
`releases/` held only v0.7.29. The v0.7.13 tag and release records survive
the removal of its APK. [Cleanup evidence](reports/storage-cleanup-20261127-flatout/README.md).

The supplied Ultimate Carnage PC archives give the ordinary streetlight
the same 500 mass and 0.003 restitution as stock FlatOut 2. The 15,000
mass comes from the separate 3.5 mod. The two supplied Ultimate Carnage
database copies differ in one engine sound field. Their physics and AI
values agree. All 34 matched player cars have different resolved tire,
engine, gearbox and suspension settings. Version 0.7.13 retains its
model-scoped pole overrides for historical comparisons and rollback.
[Stock comparison](reports/uc-stock-comparison/ASSESSMENT.md).

## 2026-11-25 — stock UC opponent durability and object settings

The vehicle initializer interpolates the pair at descriptor offsets
`0x74/0x78` through `0x455E50` and stores the result at vehicle `+0x1D04`.
During first construction, the car already has its owner pointer at `+0x463C`.
The participant's vehicle backlink is assigned after that initializer returns.
Use participant type 4 and the stock-matching pair before interpolation.
Car indexes come from `FlatOut2.Cars.Car`; Beginner, Amateur and Professional
indexes have different UC durability changes. The collision calculation
uses the resulting value in both the threshold and the accepted damage weight.
The UC deformation coefficients also participate in a later normalization,
so the visual factor has no direct correspondence to wreck time.
[Implementation and evidence](releases/v0.7.14/README.md).

The role comparison of mass and suspension uses 34 shared player models
and 31 shared AI models. UC separates player and AI values for the same
car, so choose the record using the participant role. All 32 FO2 suspension
fields have matching names and storage types. UC adds three fields absent
as executable keys in FO2. The data comparison establishes a migration
scope; use the live loader to verify behavior.
[Role comparison](reports/uc-stock-comparison/ASSESSMENT.md#mass-and-suspension-by-driver-role).

The v0.7.15 vehicle comparison includes six matching Bonus cars and five
matching Stunt cars in addition to the normal player models. The Stunt body
and suspension values already match. All 45 player durability pairs agree.
The shared endpoint input spans a guest call that can yield or unwind.
Resolve the suspension in a private record after the stock call and use
its original upgrade factors. The current players and AI tests read those
values directly from the initialized vehicles.

The variant 2 BED repeats five object names with differing values. With
hash comments normalized, the isolated Lua 5.1 test shows the later
top-level assignment replaces the entire earlier table. The final
`racing_streetlight` still declares `OBJECT_DEFAULT`. That initializer
skips a missing `WakeupVelocity` and starts with 1.25. Its stock UC value is
10, giving a midpoint of 5.625 in the requested half-strength mix.
[Checks and rebuild](releases/v0.7.15/README.md).

## 2026-11-26 — separate vehicle mass and track-object factors

The active UC mass and center-of-mass writes are separate stores in the
same guarded vehicle loader. Preserving the mass stores and removing the
three center-of-mass stores per player or AI record keeps UC mass with
the stock FO2 center of mass. The stock suspension consumer is separate
from the later powertrain-loader wrapper, which must retain both endpoints.

The active Variant 2 object helper follows the nine stock UC mass overrides
and guards each entry by object type and input value. All nine types also
appear in the 170 effective Variant 2 mass rows. To scale those effective
values once, change the Variant 2 outputs and leave the earlier UC guard
inputs in place. The 24 changed restitution outputs are independent.
[Source stages and evidence](releases/v0.7.25/README.md).

## 2026-11-26 — career cup display and shop balances

The selection map reads `Classes[].Cups[].CupWinnings` directly from Lua.
The native loader at `0x0045EB08` copies the same base amounts into the
GameFlow fields used by results and balance settlement. A change to the
loader also needs the matching presentation change in
`careerracemapmenu.bed`. The packaged stock patch archive contains that
script and the four shop scripts. The archive builder appends new zlib
streams, updates the five verified directory rows and uses the complement
of CRC32 for their checksums.

Car purchase display, affordability and debit are separate script calls.
Upgrade price markup belongs in the debit while the nominal upgrade value is
still recorded in the car. Garage sale uses that stored value and the car's
base value. Its confirmed credit and displayed total now use the same
whole-credit calculation. [Release notes and checks](releases/v0.7.28/README.md).

The individual event preview and native prize loader both read
`Classes[].Events[].CupWinnings`. Some event entries share a table with
regular cups. Copy each event's table before changing its podium amounts.
The event path sets PreRace.Cup to zero and bypasses the regular cup
multiplier. The new-profile script calls StartCareer before the first
ProfileSave. SetMoney at that point affects the balance before car selection
while the stock ProfileLoad branch keeps the saved balance.
[Release notes and checks](releases/v0.7.29/README.md).

The profile picker can publish a valid slot before its transition can
accept input. Gate the Delete overlay on the profile menu's update and
animation state. Send PC scan `0xd3` through the guarded Android input
entry. The stock confirmation opens after the picker settles, and the
overlay flag clears for the dialog and returns after cancellation.
[Ready-state runtime trace](android-prototype/build/v0729-career-capital/runtime/release-career-ready/profile.log).

## 2026-11-25 — contact grade, Derby score and career credits

The points Derby conversion is the same in both inspected executables.
Qualifying post-cap durability loss accumulates for the attacker and
`Settings.Derbies.CausedDamagePercentPerPoint` is 3 in both games. The
integer conversion uses a one-percentage-point offset. Wrecks add five
points in this mode. Star grades use separate directional contact
thresholds, so a damage increment does not guarantee a new star or an
immediate integer point. Classic career credits multiply the category
counts by a separate `CrashBonuses` table. Only the Wrecked value differs
between the shared default tables, 2,000 in FO2 and 1,000 in UC. UC Carnage
Race has a separate event table and position multipliers.
The isolated v0.7.15 Points Derby probe captured the Whammo star after
the animation advanced. Its first capture at activation had no visible
star, so sample inside the display window when confirming presentation.
[Executable and data audit](reports/uc-stock-comparison/ASSESSMENT.md#impact-grades-damage-points-and-career-rewards).

The `0x1786` damage event already carries the attributed, positive
post-cap durability delta, but has no victim ID. Read that ID while the
victim owner is still in the collision handler. One `0x426670` invocation
can accept several contacts for that victim. Accumulate those deltas per
credited attacker before selecting a single grade via the stock queue.
Keep the physical impulse work after the old grade enqueue and the
separate `0x178C` wreck event. [Implementation](releases/v0.7.26/README.md).

Career settlement at `0x45EC30` reads the finished event type and the
local player's stock award counters. Races use the same event-local cash
award fields as the results menu. The stock arena branch bypasses those
contact bonuses. A selective arena payout through `0x477160` increases
the wallet at GameFlow `+0x1E38` separately from Derby points. Settlement
stores the wallet's change in `TotalCashAwarded` at `+0x8FC`. The reward
menu temporarily rewinds that change for its animation, then restores
the settled balance. [Release and tests](releases/v0.7.27/README.md).

## 2026-11-25 — remaining UC vehicle tuning

The resolved engine, gearing, steering, tire mass and pneumatic trail
fields differ for all 34 matched normal player cars and 31 AI cars.
Chili changes its driven axle. For any future transplant, resolve the
player and AI parts separately and compare differential contents using
their target records. Archive-local reference indexes cannot identify
tuning changes. Check `NitroAcceleration` separately from
`TurboAcceleration`. The active nitro field changes for only three player
models and two AI models, while the turbo field changes for every match.
The shared engine, gearbox, tire, body and differential curve fields
have matching packed layouts. UC's three additional body multipliers
have no exact field key in the pinned FlatOut 2 executable. The UC
per-car steering reference also needs separate handling because FlatOut
2 uses platform steering records.
[Part comparison](reports/uc-stock-comparison/ASSESSMENT.md#engine-transmission-and-handling).

## 2026-11-25 — vehicle tuning in the stock loader

The stock loader at `0x454C60` repopulates the raw chassis, tire, engine,
gearbox and differential scratch records on every call. Seven live
vehicle setup calls can provide the participant directly. The three
index-only calls retain their stock entry. Apply the stock-checked
selection after the final loader checkpoint. The subsequent stock
interpolation derives the torque curve from the selected endpoints.
Each differential uses resolved throttle, brake and speed arrays at
offsets `0x08`, `0x34` and `0x60`, with lengths 11, 11 and 21.

The ARM64 lightweight x87 call macro token-pastes an `NFS_FPD_` constant
for the function token. A wrapper for a lifted call must alias that
constant to the original callee's verified stack effect. Omitting the
alias caused a compiler error in the first v0.7.16 build.
[Implementation and checks](releases/v0.7.16/README.md).

## 2026-12-01 — NFSU2 Career city cars and the loader's session heap

In the v0.7.62 stage-four Android test, a moving supplemental model required
both a real on-road vehicle and the stock Cars session heap. Counting free
car descriptor slots alone did not guarantee texture memory. Keeping all
three original vehicles, extending Cars through its original owner and
waiting for the individual resource handle enabled repeated model swaps
during one trip. Preserve the stock allocation path for unrelated groups.
[Fault and recovery evidence](NFSU2/research/career-rival-fleet-evidence.md).

## 2026-12-02 — NFSU2 composite textures and the native JDLZ decoder

For additional Career cars, validate new compressed texture blocks against the game's instruction order. Its decoder reads a new flag byte before testing the end of the last group. A length-based Python round trip accepted malformed blocks that crashed the original decoder at city entry. The repaired pair passes all 180 supplemental blocks and loads in the [stage-five release-engine replay](NFSU2/build/career-fleet-map-replay/stage5-065-exact/result.json). See [graphics resource evidence](NFSU2/research/career-fleet-skin-and-map.md).

## 2026-12-03 — NFSU2 Garage touch and camera orbit

The exact NFSU2 frontend polls window-normalized absolute cursor positions for
the preview camera. Its stock orbit uses the third DirectInput mouse button;
a right-button press in the Career crib instead opened the game's Back
confirmation. Give the pointer one poll at its origin, then publish movement
with the orbit button held. Keep synthetic left taps out of an active orbit.

The return-to-city prompt uses `GenericDialog_SMALL.fng`. Use the live dialog
page and ID for the touch generation, so a press started in the Garage cannot
activate the new popup. The release replay observed the title, a camera angle
change, stale input rejection and dismissal by a fresh click on the shared
native harness. [Garage replay](NFSU2/build/workshop-orbit068/release-garage/run.log).

## 2026-12-03 — NFSU2 Outrun motion and payout

In the v0.7.68-based Outrun test, two cars held about 10 m/s despite stock
action-4 goal requests of 22 and 30 m/s. The lifted arbitration at 0x41C944
and 0x41C955 applied the separate road limit. The regular stock type-6 escape
and type-5 chase goals produced a real lead change and separation on the
handset harness. The escape route helper at 0x413FC1 assumes a player race
roster. Use the actual reciprocal physical peer for an owned free-roam
pair and keep the original lookup in player races.
[Goal and route trace](NFSU2/build/career-npc-race-test/stage5-native-goals-069/run.log).

The stock type-5 chase callback at 0x420910 admits race kind 7 only. For
free roam, admit its peer-route search when the active follower still owns
the exact goal target in a reciprocal supplemental pair. This guard opts
the follower into native route planning when the goal requests it. On road
209, the previous leader invoked the search after being overtaken. Other
pairs can still pick different directions. [Pursuit trace](NFSU2/build/career-npc-race-test/stage5-pursuit-070/run.log).

The win formatter at 0x4C81AC formerly passed the stock stage value from
0x500C60. The wallet commits the custom stage/class result separately at
0x54137C. Preserve the stock formatting and give it the shared amount
before settlement or the actual, session-scoped wallet delta afterward.
[Staged physical win probe](NFSU2/build/career-fleet-world-replay/payout-banner-stage4-069r2/run.log).

Physical residency alone does not establish legal roads. Older stage-five
trace samples reached 46 km from the world origin even with valid model
instances. Validate the live mover's position against connected road
segments before projecting the marker. When recovering an owned car, reset
the sampled anchor on graph rebuild, deactivation or guest restart.
[Recovery observations](NFSU2/build/career-rivals069/native-roads.json).

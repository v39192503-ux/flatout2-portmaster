# Current release: FlatOut 2 0.7.1

`ControlsLayout` applies the same gamepad visibility policy to menus and races.
Read ../../releases/v0.7.1/README.md for the behavior and device checks.

## Native and application baseline: FlatOut 2 0.7.0

Read ../reports/v070/REPORT.md and ../../releases/v0.7.0/README.md before building
or changing the release. VersionName0.7.0/code16 has no prototype suffix and no
Journal/ZIP/export or application-owned crash/exit collection. GameData.log is
an inert compatibility shim; standard Android error handling is retained.
The native release policy also disables private logging/profiling. Original game,
saves and prior diagnostic evidence are not deleted. FPS and controller-aware
controls remain. Older host notes below describe historical prototype behavior
and do not authorize re-enabling diagnostic collection in this release.

# Android Java host

This is experimental source for package `flatout.com`, minimum API 29. It does
not establish that the native engine runs this EXE or renders a game.

## Native contract

`GameActivity` extends the unmodified upstream SDLActivity. SDL loads `libSDL2.so`
then genuine `libmain.so`, invokes exported `SDL_main`, and provides arguments
`{privateGamePath, "--log-dir", privateLogsPath}` after argv[0]. The first argument
is positional. Native startup must chdir to the game path and redirect logs to the
provided log directory before running game code. The official SDL disabled-HID JNI branch is supplied by libSDLhidcompat.so because the HIDAPI=OFF build omitted its required entrypoints.

GameActivity validates private data before calling SDLActivity.onCreate. Its
loadLibraries override refuses to load any native libraries unless that validation
succeeded. Upstream SDL catches that exception, sets mBrokenLibraries, and returns
before JNI setup or surface construction; later lifecycle callbacks retain SDL
error guards. The subclass always calls the required superclass lifecycle and
finishes the rejected launch, returning its Russian error to the launcher. The
activity uses singleTop, allowing Activity result delivery in the normal app task.
The private activity runs in `:game`; an engine `_Exit` must affect that process
only. Java does not signal or kill processes. SDL owns native lifecycle and gamepad
input. The missing-library path reports SDL's real error; no fallback simulates a
game. The launcher also checks extracted `libmain.so` exists before launching.

Touch controls call upstream static JNI `SDLActivity.onNativeKeyDown(int)` and
`onNativeKeyUp(int)` with Android KeyEvent codes. They provide arrows, Enter,
Escape, left Control (nitro), Space (brake), and R. Pointer sets support chords,
sliding, and multiple fingers on the same key. Pause, focus loss, cancellation,
and destruction release all touch-held keys. Hardware/gamepad handling remains
with SDL. The overlay consumes screen touch; it is a keyboard controller, not a
mouse surface.

## Import and storage

The SAF tree is opened with read permission only. Root files are allowlisted:
all `.bfs`, exact `FlatOut2.exe`, exact `d3dx9_30.dll`, `filesystem`, and `patch`.
Required archives are fo2a/b/c and patch1. No BAT, installer, ASI, DLL proxy,
source save, or subdirectory is copied. EXE MD5 must be
`40078c35de1366488d7c3dc761008cd4` at 2,990,080 bytes; DLL SHA-256 must be
`5edeed79f2359527a55b8189cfa8b9b121cd608d44eead905a0f3436938ad532`
at 2,388,176 bytes. Both are checked before large archive I/O and in private
storage before launch. Other EXE variants are rejected.

Import uses private task-owned `import-UUID` staging. Complete files are reused
when source document ID, size, modification timestamp and destination size match.
A partial file restarts on retry; cancellation retains completed files. Reuse is
metadata-based for BFS archives; it does not cryptographically prove unchanged
BFS bytes when a provider fails to update its metadata. Executable/DLL hashes are
always checked. Final commit renames staging to `files/game`, creates fresh
`Savegame`, and does not replace an existing game/save directory. Available space
is checked before import and during writes. Failure never deletes user data.
Changing the selected tree retains its earlier staging directory; there is no
automatic cleanup. A process death may interrupt copying; select the same tree to
resume. Import runs only while the app process lives; it is not a background
service. Logs are under `files/logs`; view shows tails, export uses CREATE_DOCUMENT
and a ZIP containing only that directory's regular files.

## Validation limits

On 2026-11-15 all host and upstream SDL Java sources compiled successfully with
the installed API 35 android.jar, Java source/target 8, exit code 0. Diagnostics
are retained in `../host-check/javac.txt` (obsolete source/target and deprecated
Android API warnings only). Manifest XML parsing and package/process declarations
were checked. After Russian UI translation and the startup preflight gate, all
Java sources were compiled again with the same SDK/settings; exit code 0.
Diagnostics are in `../host-check/javac-russian-preflight.txt`. The fail-closed
path was reviewed against upstream SDLActivity: loadLibraries exception handling
precedes SDL.setupJNI, SDL.initialize, surface creation and SDLMain startup. Source review covers
library and argument declarations, SAF read-only usage, import identities, and
lifecycle releases. No APK installation, phone UI, SAF provider, physical gamepad,
rendering/audio, race, background/return, process-exit, or save/relaunch test has
been performed by the host author. These require the user-installed real APK.

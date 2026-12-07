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
`{externalGamePath, "--log-dir", privateLogsPath}` after argv[0]. The first argument
is positional. Native startup must chdir to the game path and redirect logs to the
provided log directory before running game code. The official SDL disabled-HID JNI branch is supplied by libSDLhidcompat.so because the HIDAPI=OFF build omitted its required entrypoints.

GameActivity validates the user-selected external Zoom Platform folder before
calling SDLActivity.onCreate. Android 11+ requires MANAGE_EXTERNAL_STORAGE; the
launcher opens the system all-files-access settings and then ACTION_OPEN_DOCUMENT_TREE.
Only direct shared-storage paths (primary or removable volume) are accepted because
the native engine requires POSIX filesystem access. SAF cloud/document providers
without a direct mounted path are rejected. The selected canonical path is persisted;
the game is neither copied into app-private storage nor packaged in the APK. Upstream SDL catches that exception, sets mBrokenLibraries, and returns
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

## External game folder

The launcher selects the user's existing Zoom Platform folder. It validates
FlatOut2.exe (3,004,832 bytes, MD5
1f8cae2b47276ca134750ba438aa35ca), d3dx9_30.dll (2,388,176 bytes, SHA-256
5edeed79f2359527a55b8189cfa8b9b121cd608d44eead905a0f3436938ad532),
data.bfs, langpack.bfs, zoom_platform.bfs, and filesystem. BFS files are
checked by exact size; EXE and DLL are hashed. A Savegame directory is created
in the selected folder. The launcher stores only its canonical path; it does not
copy game data. Native argv[1] is this external POSIX path and the native host
changes working directory to it. App-private files/logs remain a separate
optional log path. APK assets contain no .bfs or game data.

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
library and argument declarations, direct SAF path mapping, all-files permission,
Zoom executable identities, and lifecycle releases. No APK installation, phone UI, SAF provider, physical gamepad,
rendering/audio, race, background/return, process-exit, or save/relaunch test has
been performed by the host author. These require the user-installed real APK.

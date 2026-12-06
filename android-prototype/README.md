# Native Android preparation — not a playable APK

Package identity: `flatout.com`. Authorized target: Android ARM64, NDK, SDL2,
system GLES. Factory implementation/runtime is excluded. Files/ and Savegame
are read-only originals.

## Current gate

Signed genuine-engine test APK is available at the project root:
`FlatOut2-native-arm64-test-v0.2.apk` (flatout.com, arm64-v8a).
Version0.2 fixes missing SDL HID JNI entrypoints after the reported v0.1 crash.
See reports/phone-crash-20261116/REPORT.md; update without clearing app data.
All new generation, native compilation/link and packaging ran on the phone.
Native loading/error probes and package/signature/integrity checks passed.
Actual menu, race, audio, controls, saves and lifecycle await user testing.

Read [the build report](reports/BUILD_REPORT.md) for precise checks/limits and
[the phone checklist](PHONE_TEST.md) before installation. No installation was
performed by the assistant. Current EXE is a genuinely regenerated experimental
variant, MD5 40078c35de1366488d7c3dc761008cd4, not the upstream GOG hash.
Do not remove input checks or present compilation as gameplay verification.

## Files and when to read them

- Read `reports/authorized-sources-review.md` before obtaining or rechecking
  executable inputs. `source-research/` holds the public US patch and static
  carve results; `downloads/playground-flatout2_patch_1.2.zip` is the EU patch.
- Read `reports/android-build-review.md` before engine/surface/audio integration.
- Read `compile-probe/README.md` before compiling real renderer/MojoShader
  objects. The opt-in header fix is build-local and explicit; original inputs
  remain pinned. An object file is not a complete engine.
- `app/src/` and `app/jniLibs/arm64-v8a/libSDL2.so` contain genuine upstream
  SDL Android Java and the cross-compiled SDL library. They are build inputs,
  part of the signed experimental application.
- `reports/sdl-native-load.json` records actual Android dlopen/version/platform
  calls. No SDL video/audio initialization or game UI was tested there.
- `reports/materials-transfer.json` and `reports/materials-integrity.json`
  record the main Selectel-to-phone copy and nested archive integrity checks.
  The large `downloads/selectel-materials.tar` retains downloaded build inputs
  once, without extracting another whole SDK on the phone. These host tools
  are Linux x86_64 server binaries, not registered/native DevKit tools.
- Read the separate cleanup receipt in `reports/` before assuming that a server
  directory was removed. Transfer success alone is not cleanup evidence.
- `tools/server-*.sh` retain historical commands only. Do not run remote
  generation or compilation. Use native-engine/build_local.py when available.

## Pinned platform inputs

- SDL2 2.32.10 source archive SHA-256:
  `5f5993c530f084535c65a6879e9b26ad441169b3e25d789d83287040a9ca5165`.
- Android NDK r29 / revision 29.0.14206865, Android API29, arm64-v8a.
- Local native Clang/LLD21.1.8 (DevKit catalog21-r2), explicit NDK29 target sysroot.
  Historical Linuxx86 CMake/Ninja downloads are unused for local builds.
- Port source commit 309425a70954afb27c2fb39958369b51b924bfbe.
- Exact download URLs, SHA-256 and available authoritative checksums are in
  retained manifests. The compatible generator reconstruction and SDK are
  recorded in reports/local-generator-reconstruction.json.

## Future device acceptance checklist

A signed experimental APK now exists. The user installs it and performs these
checks; every actual phone/game result remains pending:

1. Select compatible input files through Android's picker; verify progress,
   MD5/size rejection, available space and clear errors. Import into a separate
   private working copy with fresh saves, not the originals.
2. Reach the actual game menu, then load a race; inspect the rendered scene.
3. Verify music, player engine and collision sounds; hold steering and throttle
   simultaneously and test gamepad input/hotplug without stuck buttons.
4. Create progress, quit, relaunch and verify saves survived.
5. Press Home and return; test Surface recreation and audio interruption.
6. Exit normally and recover from a failed start/engine crash. Confirm only
   the owned game process exits, the launcher remains usable and saves remain.

Capture logs and visible behavior separately from compiler/signature checks.
No game/menu/race/performance result is implied by this source preparation.

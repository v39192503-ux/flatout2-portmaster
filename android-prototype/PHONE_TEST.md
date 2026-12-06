# Experimental phone acceptance test

Status: signed APK produced and verified. Installation and every actual
Activity/game check below are pending. A signed or successfully linked binary
alone does not prove menu, race, sound, controls or lifecycle behavior.

Package flatout.com, version0.1-prototype/code1, arm64-v8a. No separateWinlator.
This current-input native variant uses SDL2 and systemGLES. It is not the original
upstream GOG input. Use the existing exact Files/ EXE/D3DX; no purchase/login is
required to test this authorized experimental variant. No3GB game archives are
bundled; import needs approximately3.1GB extra private storage. OriginalSavegame
is excluded and a fresh privateSavegame is created. WindowsZPatch/ASI/proxyDLLs
are not executed on this native path. No languageBAT is run.

1. Install the delivered signed APK yourself. Open it and select the project
   Files directory through Android's picker using «Выбрать папку игры / продолжить
   копирование». Confirm EXE/DLL checks and copying progress. Originals remain
   untouched. Test cancel/resume while copying if desired; retained completed
   stage files are private. Denied picker access should return a clear error.
2. Press «Играть». Confirm an actual game menu appears, not only the launcher
   or a blank surface. Record the last visible screen and startup delay.
3. Start a single-player race and wait for the car and track to render. Check
   colors, textures, HUD and camera. Intro/cutscene video is deliberately disabled
   for this first diagnostic build; missing FFmpeg is not represented as working.
4. Verify music, engine and collision audio. Test arrows plus throttle together,
   Nitro (leftCtrl), brake/handbrake (Space), resetR, Enter/Esc menus. Test a real
   gamepad if available, including hotplug and release after leaving the app.
5. Create progress, quit through the game menu, reopen and verify private saves
   persist. Do not clear application data to diagnose an issue once progress
   exists; that would delete these new private saves.
6. Press Home, return, lock/unlock if desired, then exit normally. Check for
   frozen/black surface, stuck keys, continued sound, save loss or inability to
   launch again. Full Android surface/context/audio-focus recovery remains an
   unverified engineering gate, not a promised completed feature.

If startup fails, return to the launcher and use «Посмотреть журнал» or
«Сохранить журналы в файл». Export the ZIP, note the exact step and visible error.
Native stdout/stderr and critical runtime logs are mirrored to native-engine.log.
The launcher and game use separate processes; do not assume the owned game
process stopped just because its window disappeared. That requires phone testing.

Checked programmatically will be listed in the final build report separately:
source/input hashes, native compilation/link, real Bionic library/error probes,
APK identity/ABI/signature/integrity and systemGLES offscreen probe. None of those
substitutes for the six phone steps above. No APK is installed by the assistant.

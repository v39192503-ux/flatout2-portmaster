# Boot cinematic skip for v0.6.3

Apply `patch.json` in Android staging and stage `intro_skip.h` beside
`runtime/guest/guest_runtime.cpp`. Set `FO2_SKIP_INTRO=1` before entering the host.
Keep `FO2_VIDEOS=1`: the change does not disable the video system or its VP3
backend. Existing `FO2_SKIP_LOGO` behavior remains when the new option is off.

The pinned runtime's existing `FO2_SKIP_LOGO=1` skips only
`data/video/nvidia.avi`. It does not skip the Empire/Bugbear logos or the intro
cinematic. Current EXE boot routine `0x520BB0` opens those three fixed paths,
then formats `data/video/intro%c%c%c.avi`. Its actual character arguments are
`g` or `i`, then `n`, then `l`; therefore the exact current-EXE paths are
`intrognl.avi` and `introinl.avi`. The helper permits only those five filenames.
The new path requires the complete maximum24-byte name window to be readable
before matching; comparisons include the terminating NUL. Menu `bg_main.avi`, race/track videos, other intro filenames, prefixes, suffixes
and arbitrary paths remain eligible for normal playback.

This reuses the existing skippable hook at AVI open `0x4C8F00`. Returning zero
uses each boot caller's existing missing/disabled-movie branch; generated code
performs the real `ret 0xC` equivalent, adjusting ESP by16 including the dummy
return address. Do not filter by PE return addresses: `RECOMP_CALL` deliberately
pushes `RECOMP_RETADDR`, not the original x86 caller PC. No original or generated
file needs modification and no new game-state address is written.

Run `python3 android-prototype/native-engine/intro-skip/audit.py` from the project.
It requires the exact current EXE hash and checks15 actual PE strings/opcode
sequences, generated skip-stack behavior, current SDK dummy-call convention and
unique staging replacement anchors. The checked evidence is
`../../reports/v063/intro/audit.json`.

`test_intro_skip.cpp` exercises the actual header with five accepted and twelve
rejected paths, including animated menu and track videos. Compile/execute results
are under `../../reports/v063/intro/test-results.json`. Native component checks
are separate from the pending installed-game test. The copyright/title path
`0x521360` remains intact. This change skips the opening cinematic sequence;
it does not automate title/profile/menu input or hide loading work.

New helper, test and audit source are MIT. The existing upstream guest hook and
native VP3 backend retain their original licensing/provenance records.

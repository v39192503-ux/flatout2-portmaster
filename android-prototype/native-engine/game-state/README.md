# Owner-thread control mode snapshot

This component exposes `static native int nativeControlSnapshot()` on
`flatout.com.GameActivity`. Its low two bits encode the control mode: 0 means
transition/results/unknown, 1 means
race input (countdown or driving), 2 means positively identified front-end
menu, and since v0.7.20, 3 means the `ingamemenu` callback is registered
under GameFlow state 2. Mode 3 includes the race start prompt and the stock
pause menu. Hide Pause only for 2.
Bit 2 identifies Stunt using `GameFlow+0x4AC == 2` while GameFlow is in an event.
The driving overlay in v0.7.27 omits the opponents button in every event.
Uninitialized, stale, malformed or unreadable snapshots fall back to menu controls with Pause.
`fo2ControlMode()` and the existing `nativeControlMode()` JNI export keep
their mode-only return values for existing probes.

Stage `control_state.h` and `control_state.inc` next to guest_runtime.cpp, then
apply the exact replacements in patch.json. The snapshot runs at the **guest
owner** `d3dDispatch()` Present token before asynchronous dispatch, not inside
`d3d9_device_methods.inc` (which may run on the rendering worker). The include
and forward declaration are intentionally separate because d3dDispatch precedes
the hook definition. The established current-EXE physics hook increments a
separate monotonically increasing atomic; the diagnostic physicsSteps counter
can be reset and is unsuitable.

All guest reads happen on the same owner thread that dispatches game code. The
UI loads one atomic packed timestamp, mode and event flag and never accesses guest memory.
During race state8, two presented frames without a physics step suppress race controls.
State7 keeps race input available before physics advances; a snapshot
older than 500 ms also fails to menu. A pause can therefore take up to two frames
to settle if its UI callback is not present. No button toggles state. Resuming
requires valid guest race state and, for state8, new physics progress.

Positive race mode requires current-EXE GameFlow state2 and race state7 or8, a local
human player with input enabled, and no active ingamemenu callback. The player
search covers up to 16 entries for stunt modes, whose ordinary local-player
list is empty. All unrecognized, malformed, missing or unreadable race data fails
closed for race controls. Pre-start/loading states0–6, race results, stunt run over, pause, race exit,
long stalls and uninitialized runtime return menu controls. This is source and
component evidence; installed game transitions still need phone testing.

Current-EXE code at45B25A enables player input, then45B2B4 selects state7.
State8 is entered at45B2F8. The earlier state6 is selected at45BA00 and
processed separately at45BC4A; it is not included in the countdown exception.
No guest input or timing flag is modified. A state7 pause callback or disabled
player input still hides race controls immediately. The exact source/binary
audit and new component execution are in
[the v0.6 controls report](../../reports/v06/controls/REPORT.md).

The native ARM64 component test passed on this phone. It covers the state gate,
menu despite continuing physics, results, player input-off, stunt lookup,
pause/resume, exit, bounds/unreadable memory, stale observations and concurrent
atomic polling. The injected reader test models guest values; it does not
execute FlatOut or establish UI/device acceptance. See test-results.json and
audit.json. The full engine build must additionally check export/link inclusion.

## Default controls

Pinned runtime/host/sdl_gamepad.h's reachable FlatOut mapping uses arrow Up/Down
for throttle/brake, Left/Right for steering, Left Ctrl for nitro, Space for
handbrake, R for reset, C for camera, A/Z for gears, Enter for selection, Escape
for pause/back. The later NFS Left Alt comment is unreachable code and does not
apply. These are the port's assumed PC defaults; existing user remapping may
change their meaning.

## HUD scope

`nfs_widescreen_set_minimap_offset` and the other widescreen HUD methods in the
pinned FlatOut native/as2_native.c are no-op compatibility stubs. They cannot
move the actual minimap or tachometer. Moving complete HUD groups needs current
EXE draw/property hooks and visual tests, including separate needles, numerals,
flare, backgrounds and clipping. No guessed HUD patch is supplied here.

## v0.6.4 front-end distinction

`frontEnd` reads the actual GameFlow pointer at0x8E8410 and requires
GameFlow+0x458==1, the current EXE's explicit front-end initialization and
frame-dispatch branch. Transition0 and race2 retain Pause independently of
race type, player presence or physics progress. This covers derby and in-game
menus through race2, without treating last Escape/Enter presses as game state.

The callback array at GameFlow+0 (count+4, stride20, function+0, name+12) must
be readable and bounded to128 entries. Any function0x4955F0 or name0x66FF40
(`ingamemenu`) rejects front-end classification. The former fixture callback
0x495620/name0x66FF28 is `Race countdown`, not a main-menu registration; it is
never used as positive menu evidence. Main-menu classification uses state1.
The snapshot packs timestamp and the two mode bits in one atomic. The500ms
expiry and state7 countdown exception remain in force.

See [v0.6.4 audit and native execution](../../reports/v064/menu-state/REPORT.md).
No database enum, game input or HUD property is modified. Installed menu/race/
derby/pause transitions still require user testing of the completed APK.

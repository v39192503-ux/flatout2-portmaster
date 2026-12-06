# Real game HUD coordinate layout

## Stunt Throw/Nudge prompt centering

The Throw/Nudge keycap and caption use separate X offsets at `0x8DC65C`
and `0x8DC654`, respectively, in the `0x4BF40B`–`0x4BF54D` draw path.
The helper shifts both by -205 virtual units only during single-view Stunt.
It keeps their spacing and the v0.7.25 Y offsets, and restores its values
on exit unless another writer has replaced them. It validates both fields
before writing either. Other Stunt controls, including Aftertouch, are not
translated by this change.

The shift is a visual estimate from the supplied 2688-pixel-wide v0.7.25
Russian screenshot: the keycap and caption together occupy approximately
x=2000–2407, with center 2203.5; the frame center is 1344. This corresponds
to about -205 units on the 640-wide HUD canvas. This fixed shift preserves
the original layout but does not measure localized text width; longer or
shorter captions can move the combined center. Device verification should
check Throw before launch and Nudge after launch, the vertical band and
other Stunt HUD elements. Native component tests do not establish phone UI
appearance.

This patch moves the game's existing ordinary-race gauge group toward the upper
right, raises its existing minimap and shifts position title/numerals together.
It changes four loaded `Settings.HUD`
coordinate floats in guest memory on the guest owner Present path. It neither
replaces pixels nor draws imitation instruments. Original `Files/` stay read-only.

## Integration

Stage `hud_layout.h` and `hud_layout.inc` alongside `guest_runtime.cpp`. Apply
`patch.json` after `game-state/patch.json`: its exact Present replacement expects
the control snapshot call already present. Call `fo2HudLayoutSnapshot()` before
the control snapshot in the owner-thread `d3dDispatch` Present token. Do not call
it from Android UI polling or the asynchronous renderer worker. The include
must follow the existing read/write helpers. No generated-code edit is needed.

The adapter is active only with `__ANDROID__` and `FO2_ANDROID_SDL`. Set
`FO2_TOUCH_HUD=0` to retain original game coordinates. Enablement requires the
actual loaded-settings flag, readable GameFlow state 2, ordinary event type 0,
non-splitscreen mode and writable coordinate fields. Original Y values must be finite and between -480 and -20. Position X
values and their computed targets must be finite and between 0 and 640. All
four fields are read and validated before any write. Unexpected values fail without writes.

`MeterOffset[1]` at `0x8DC498` and `RaceMapOffset[1]` at `0x8DC668` change.
Targets are -386 and -380 respectively. Their bottom-relative anchors therefore
become 94/480 and 100/480 of height. These values derive from the supplied mock;
the minimap target applies to its canvas, whose actual track geometry varies.
Gauge/map X coordinates, sizes, child offsets and race simulation remain
unchanged. `RacePositionTitleOffset[0]` at `0x8DC710` and
`RacePositionOffset[0]` at `0x8DC718` each move right by `640*56/932`
(38.455 virtual units) from their original loaded coordinates. The position
text uses right alignment. Its original right anchor contains the space needed
for the localized title; replacing that anchor with 38.455 caused v0.5 clipping.
The paired delta retains original text-width allowance and relative alignment.
Position Y remains original. This is a margin increase relative to the original
layout, not a claim of an exact left-edge pixel coordinate across languages.
Original values are restored outside an ordinary single-view race, provided no
other component replaced them. Logs record original and target values on apply.

## Exact current EXE audit

Run `python3 android-prototype/native-engine/hud-layout/audit.py` from the project.
It reads the current original EXE, requires its exact SHA-256 and size, maps PE32
sections, checks real opcode/call and text-alignment sequences and checks virtual canvas scale
constants. Results are in `audit.json`. The 640x480 canvas follows constructor
`0x4B8000`: width times float `1/640` at `0x67DBE4` becomes HUD+0xE00; height times
`1/480` at `0x67DBE0` becomes HUD+0xE04. This is independent of the scene aspect
patch and is not inferred from upstream screenshots.

Current generated source `recomp_0343.c` Settings.HUD descriptors map
`MeterOffset` to `0x8DC494` and `RaceMapOffset` to `0x8DC664` (float2 pairs).
The actual HUD at `0x4B9B1E` and `0x4B9B2C` adds those meter coordinates to the
viewport right/bottom anchor, then calls the complete gauge routine `0x4BDEA0`
at `0x4B9B41`. That routine draws the original background, needle relative to
`MeterCenterOffset`, speed digits, gear and units from the received anchor.
Its call at `0x4BDFC4` passes the same resulting center to nitro routine
`0x4BE2C0`; that routine emits the real nitro particles through `0x4C4D80` at
`0x4BE638`. Moving the common parent preserves those relationships.

The map reads its actual X/Y fields at `0x4B9BB0` and `0x4B9BCE`, adds viewport
origin/bottom and passes the resulting position to `0x4C5AE0` at `0x4B9BEB`.
This keeps original geometry, map size, icons and rotation together. Changing
individual render vertices, sprite bounding boxes or global viewports is
unnecessary.

## Checks and limits

A fresh Android ARM64 shared component build and private-cache execution passed
exit 0; see `test-build.json`, `compile.log` and `test-results.json`. The test
executes the actual header and covers parent/child translation, unchanged
gauge/map X/size/internal fields, paired position X translation, repeated-frame idempotence, menu restoration, later
external writes, NaN/infinity/range rejection and unreadable data. Fixture
baseline values are illustrative; the live game supplies its actual baselines.
This component test is not FlatOut phone UI testing.

Lap coordinates and top background bars remain unchanged. Position title and
numerals force alignment mode 2 at `0x4B9F0E` and `0x4BA042`. Lap title and
numerals clear the low two mode bits at `0x4B9FAB` and `0x4BA18E` (mode 0).
The common text draw path masks those bits at `0x54F2D7`; mode 2 subtracts
measured string width from the received X at `0x54F326`–`0x54F333`.
Thus position X is a right endpoint, while lap X is a left endpoint. The earlier
left-edge interpretation was incorrect. Source audit now checks those exact
current-EXE bytes. The viewport-origin addition and HUD scale remain original;
no text flag, viewport or generated-code changes are required.

Latest v0.5 native-engine.log records actual loaded titleX=115 and valueX=124
(at lines5127/8671), meterY=-140, mapY=-205. v0.6 therefore targets
153.455 and162.455 respectively, preserving the9-unit difference.

v0.6 component compile and actual ARM64 execution pass the updated helper tests;
`audit.json` separately proves the opcode interpretation. The user screenshot
confirms v0.5 clipping and gauge/map appearance, not the v0.6 result. Installed
v0.6 race/pause/result screenshots and localized string bounds remain pending.

The helper and tests are MIT. Upstream reference snapshots and their licenses
are retained under `../../reports/minimal-controls/research/`; their immutable
URLs and hashes are in `upstream-hud-state-manifest.json`. No proprietary assets
are copied into this component.

## v0.6.3 opponent/hit and music candidate

The separate `OpponentState` moves `Settings.HUD.DamageOffset[0]` (`0x8DC55C`)
to 190 virtual units. The portrait, localized name, background and health bar
receive the same resulting parent X in both calls to `0x4BF570` (`0x4B9DED`,
`0x4B9E03`). Its original Y at `0x8DC560` remains bottom-relative. The supplied
1344x605 race screenshot has an approximately 255-unit-wide opponent block;
placing that block at X190 leaves space between the steering and pedal areas.
This sizing is a screenshot-based placement estimate, not installed v0.6.3 proof.

Hit/crash awards use the separate `Settings.HUD.CrashOffset` pair. Its X at
`0x8DC5B0` receives exactly the same translation as DamageOffset.X. This preserves
relative placement when the loaded original X values differ. Its bottom-relative
Y remains original. `0x4B9E30` and `0x4B9E42` load that anchor and `0x4B9E62`
passes it to `0x4C0FC0`. Original X values must be finite within -640..640, and the computed crash
target must be finite within 0..640 before either write. The actual bundled
PDB settings contain DamageOffset=(-5,-51) and CrashOffset=(80,-100), so the
resulting X values are190 and275. The earlier unsigned original-X check
rejected -5 and was corrected before packaging; position-text guards stay0..640. The existing owner-thread and race gates apply.
The independent group state restores only fields still equal to its own targets.
All previous meter/map/position choices remain unchanged.

Music has no audited persistent Settings.HUD group scale. Its dedicated draw
function `0x460390` computes width/640 and height/480 at `0x46040D`/`0x460420`
and stores them to local stack floats at `0x460418`/`0x460426`. Text sizing through
`0x462D30`, the musicbar sprite and its six animated draw branches all consume
these local scales. `apply_music_scale.py` multiplies those two stored values by
0.8 after their original single `fp_pop`, leaving the x87 stack consumption intact.
This also scales the virtual banner margins from the top-left viewport origin.
It does not alter global canvas constants, the renderer viewport or other HUDs.

Run the helper with explicit `--generated`, `--manifest`, `--report` paths. Its
default is a dry run. `--apply` requires exact current EXE identity, current
per-file manifest SHA, unique original store text and a complete alias-address
search showing one copy of each instruction. It updates the generated manifest
and retains exact old/new strings plus hashes in the report. Preserve the original
generated file before applying. This is an intentional compiled override, not
an original-EXE patch. A second application fails closed.

Fresh component execution, focused PE disassembly and dry-run output are under
`../../reports/v063/hud/`. They do not establish installed game visuals, localized
name bounds, transient hit-star appearance or whole-game execution acceptance.

## v0.6.4 derby correction

The existing `GameFlow+0x464 != 10` guard is retained: mode10 selects the
`SSMeterOffset`/`SSSpeedOffset` route and excludes split-screen. Derby is instead
`GameFlow+0x4AC == 3`. Opponent/hit translation now accepts event0 or3; all other
events restore their original values. The original meter/map/position helper
continues to accept only event0.

The independent `DerbyState` translates only `DerbyMeterOffset.Y` at `0x8DC764`
from its actual database default -53 to -340. Its original right-relative X=-220
stays unchanged. The complete routine0x4C0B20 receives this parent and draws the
original background, own-health bar, nitro and speed children. Their child
coordinates stay original, so the health bar moves together with its group.
At640x480 the parent becomes(420,140), health anchor(420,161), nitro(420,140),
speed(594,98), background(615,141). These are audited anchors, not verified pixel
extents. Exact current-EXE byte checks, actual bundled DB defaults and fresh
ARM64 component execution are under `../../reports/v064/derby/`.

This preserves the previous non-splitscreen mode guard, with no newly inferred
mode whitelist. Unknown event types are excluded. Installed derby, transient
stars and localized text bounds still require user testing.

Derby parent Y140 is46 units below the ordinary gauge parent Y94. Its speed
child is42 units above its parent, unlike the ordinary gauge. This places
speed atY98 and health atY161, keeping the group in the gauge region while
leaving the top timer area clear at the anchor level. Exact installed pixel
separation remains a visual acceptance gate.

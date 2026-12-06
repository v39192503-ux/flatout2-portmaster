# Changelog

## v0.7.34 — Original object mass in stunt events

- Use original scene-object masses in Career and Single Stunt events.
  [Release and checks](releases/v0.7.34/README.md).

## v0.7.33 — exit confirmation and save management

- Add an exit control to the frontend and the in-race pause menu. A
  confirmed exit requests the native SDL shutdown and closes the launcher
  when the game process finishes.
- Open the private Savegame directory from the startup settings. Copy or
  move selected entries with the Android document picker, and delete local
  entries after confirmation. Transfers verify copies before source removal.
- Change draw distance to 50 for Performance and 80 for Balance. Existing
  named profiles pick up these values on upgrade.

## v0.7.32 — track detail and vehicle reflections

- Place Graphics Settings below the frame-rate limit and label the stock
  preset Default.
- Add track detail and body and tire reflections to the graphics dialog.
  The lowest preset uses minimum track detail and disables the environment
  color blend on the body and tire materials. Existing named presets pick
  up the new fields on upgrade. Custom choices retain their prior behavior.

## v0.7.31 — launcher graphics settings

- Add a graphics dialog to the startup settings. It groups FXAA, anisotropic
  filtering, texture quality and draw distance with editable presets.
- Apply explicit texture quality and visibility values to the original game
  settings before renderer startup. The “По игре” choice follows the game.
- Offer experimental original postprocessing as an opt-in setting, disabled
  on each preset. Update `flatout.com` to versionCode 47.

## v0.7.30 — Android launcher icon

- Apply the supplied FlatOut adaptive and density-specific launcher artwork.
- Use the v0.7.29 DEX, native libraries and bundled game payload.
  [Release verification](releases/v0.7.30/README.md).

## v0.7.29 — career budget, individual events and profile controls

- Start a new career with 7,000 CR before the first car purchase.
- Double the first three cash prizes in the 27 individual career events.
  Read the new values from the same data for the preview and settlement.
- Add a fixed Delete button above Enter and Down in the profile picker.
  It sends the game's normal Del input and opens the standard confirmation.

## v0.7.28 — career economy and driving controls

- Pay 300, 500 and 700 CR for the three hit grades. Pay 1,500 CR for a
  credited wreck, 350 CR for a flip and 550 CR for an ejection in career
  track races and Derby arenas. Pay 1,000, 600, 300 and 500 CR for
  Best Wrecker, Blast Master, Fastest Lap and Bulldozer.
- Triple the first three cup prizes in the regular classes and their
  discipline finals. Show the same prizes on the cup selection screen.
- Increase the purchase price of upgrades by 15% and cars by 10%.
  Halve the proceeds when selling a car, including its installed upgrades.
- Mirror the Reset margin against Pause and put the camera button in the
  bottom-left corner at gear size. Match Pause and gear between driving
  and the in-game menu.

## v0.7.27 — automatic standings, controls and competition balance

- Open opponent standings when the native HUD starts in track races and
  Derby. Put Pause in the old standings slot and a circular R in the old
  Pause slot.
- Apply a 0.90 durability damage multiplier only to AI-to-AI vehicle
  contacts in track races, and change the player contact multiplier to 0.85.
- Award 400, 600 and 800 credits for the three hit grades and 5,000 for a
  credited wreck in track races and Derby career settlement.

## v0.7.26 — Stunt HUD, hit grades and player turbo

- Center the Stunt Throw/Nudge prompt at its previous height and hide the
  touch opponents button during Stunt events.
- Award the local player one, two or three hit stars at 4, 8 and 16
  percentage points of credited durability lost by the other car.
- Set the player-only `TurboAcceleration` addition to 0.03.

## v0.7.25 — amber controls, event HUD and physics

- Use one editable amber layout in races, Derby and Stunts. Center
  NITRO above the steering buttons and put a full-size Up beside Brake.
  Extend the amber treatment to the menu controls.
- Move the Stunt round/height block clear of Pause and lower the Throw
  prompt. Shrink the Derby timer by 10% and the minimap by 5%, and
  reposition both.
- Restore FlatOut 2 center of mass and suspension for player and AI
  vehicles, with the existing Ultimate Carnage mass.
- Reduce 170 existing Variant 2 object mass values by 15% and 24
  restitution values by 7% from the applied v0.7.15 blend.

## v0.7.24 — amber FlatOutUP controls

- Use the selected amber HUD treatment with cream glyphs, yellow NITRO
  and a dark face while a button is held.
- Show glyphs for pause, rivals, steering, brake, handbrake, mirror and
  camera. Replace A and Z with a Reset capsule and lower the mirror.

## v0.7.23 — FlatOutUP screen coordinates

- Anchor FlatOutUP to the full Android overlay so its reference geometry
  does not inherit the display cutout's safe inset. Keep the standard
  layout in its previous safe area.
- Use the same coordinates for the live controls, editor and accessibility.

## v0.7.22 — FlatOutUP race preset

- Add the optional FlatOutUP race layout. Keep the standard race and menu
  layouts and their edits. Restore any race preset independently.
- Match the 13 measured touch button bounds from the supplied landscape
  reference. Use Esc for the stock pause screen and L for the opponents
  list. Forward PgDn to the guest keyboard.

## v0.7.21 — editable touch button shapes

- Let hidden controls be selected on the preview or from the always
  available picker, with their hidden status shown in both places.
- Add original, circle, oval, square and rectangle styles. Oval and
  rectangle have an independent width-to-height adjustment.

## v0.7.20 — keep editor audio active and allow smaller controls

- Keep SDL audio active while editing in the main menu or a confirmed
  in-game menu. Use the game's own pause and resume in an active race.
- Lower the minimum touch button size from 55% to 5% in both layouts.

## v0.7.19 — touch controls editor

- Add a gear in races and menus. Move the race standings button left.
- Drag, resize or hide buttons in separate Race and Menu layouts. Save the
  layouts on the device or reset either one to its defaults.
- Keep the gear available with a gamepad or a fully hidden layout.

## v0.7.18 — player and opponent turbo coefficients

- Set named AI base turbo to 0.15 for Ray Carter and 0.40 for Frank
  Malcov in Derby, Race and Street profile classes.
- Add 0.05 to the player's resolved vehicle turbo coefficient for every
  model. Retain the 1.30 multiplier on active player nitro.

## v0.7.17 — career opponent driving profiles

- Adjust five named opponents across the four career classes for 19
  class-specific changes. Katie overtakes more assertively in the three
  regular classes. Sally receives a small turbo coefficient increase.
  Jason, Ray and Frank use higher look-ahead limits.
- Retain the existing profiles for Benton and Martinez, and the existing
  CatchUp and Handicap presets.

## v0.7.16 — Ultimate Carnage vehicle tuning and impact thresholds

- Transfer shared engine, transmission, drivetrain, differential, brake,
  tire and wheel-angle values for matched player and AI models. Preserve
  the Android 1.30 player nitro multiplier.
- Lower the three hit-grade thresholds and Points Derby damage thresholds
  by 1.5 percent. Reward amounts and accepted damage calculations retain
  their previous values.

## v0.7.15 — Ultimate Carnage cars and half-strength variant 2 objects

- Use stock Ultimate Carnage mass, center of mass and shared suspension
  settings for the corresponding player and AI models. Include the six
  matching Bonus cars. The five Stunt models already have matching values.
- Apply the Ultimate Carnage Race and Derby deformation coefficients to
  the player. Keep the 0.70 player contact damage multiplier.
- Apply half the effective variant 2 change from stock Ultimate Carnage
  to matched track object mass, restitution and racing streetlight wakeup.

## v0.7.14 — stock Ultimate Carnage physics candidate

- Replace the UC 3.5 and Downtown object overrides with stock values for
  the matching Ultimate Carnage object definitions, including mass,
  restitution, and the compatible gate and explosion settings.
- Match the durability pairs of the 31 shared AI cars. Twenty pairs change.
  Use UC deformation settings in race and Derby for AI cars.
- Remove the added opponent and pole contact multipliers. Keep the
  player's existing damage and active nitro settings.

## v0.7.13 — half the v0.7.12 pole mass gain

- Selected by the user as the stable FlatOut 2 release.
- Use 24.5% of the original UC 3.5 mass increase for the same Downtown
  pole models. Restitution retains the Water Canal and racing settings.

## v0.7.12 — lighter Downtown poles

- Reduce the v0.7.11 mass increase by another 30% for the same pole
  models. The final mass uses 49% of the original UC 3.5 increase.
- Retain restitution 0.696 for the Water Canal variant and 0.66 for
  `racing_streetlight`.

## v0.7.11 — Downtown pole profile gains

- Apply 70% of the original UC 3.5 mass and restitution increases over
  v0.7.4 to the same Downtown 2 pole model variants.
- Set body restitution to 0.66 for `racing_streetlight`.

## v0.7.10 — Downtown pole masses

- Apply 80% of the Ultimate Carnage 3.5 mass increase over v0.7.4 to
  four Downtown 2 pole model families wherever those models are reused.
- Use the v0.7.9 restitution, vehicle-damage and driver-ejection logic.

## v0.7.9 — lighter roadside poles

- Set standard streetlights to 12,000 and wooden utility poles to 15,000.
- Reduce the other tracked road pole masses, prior restitution overrides,
  and pole-specific accepted damage factor by 10%.

## v0.7.8 — opponent behavior balance

- Tune contact, blocking and overtaking coefficients in five named
  opponent profiles for classes 0 through 2.
- Reduce Jason Walker's Derby player targeting coefficient to 0.40.

## v0.7.7 — live standings in the rivals grid

- Place every driver in the cell assigned by the stock live standings.
- Draw the position label with its driver name and stock color.
- Follow the active Derby subtype's stock ordering and retain distinct
  slot labels for tied scores.

## v0.7.6 — rivals controls and standings

- Add the rivals touch icon opposite the camera control with the same
  `L` toggle used by the game.
- Draw standings in two rows across the top of the viewport and remove
  the dark panel. Show the roster ordinals alongside occupied Derby cells.
- Move the opponent wreck notification to the viewport center.
- Display the completed-lap label and time at 70% size below the standings.

## v0.7.5 — Ultimate Carnage 3.5 object-weight test

- Adapt selected mass and body restitution values for poles, fences, rocks,
  water tanks and tires from the supplied Ultimate Carnage v3.5 config.
- Match shared pole types by the established model filter and use the prior
  values for ambiguous `metal_light` definitions.

## v0.7.4 — road-pole impacts

- Raise the physics mass of selected dynamic street lights, traffic signal poles,
  and electric-line poles by 30%.
- Multiply the durability loss from accepted contacts with those bodies by 1.30.

## v0.7.3 — player nitro propulsion

- Increase the local player's nitro propulsion contribution by 30% at every upgrade level.
- Keep the stock charge, consumption, and ordinary propulsion calculations.

## v0.7.2 — collision damage balance

- Apply 70% of stock collision damage to local human cars and 150% to rivals.
- Preserve the contact-based thresholds that select the impact award tier.

## v0.7.1 — gamepad touch controls in menus

- Hide navigation touch controls when a gamepad connects.
- Use the race show/hide button in the main menu and pause menus at the same position.
- Keep the manual show/hide choice across modes and restore touch controls on disconnect.

## Release source cleanup — 2026-11-18

- Remove unused initial compatibility metadata, downloads and early probes.
- Keep actual native dependency/SDK/licenses, old Git tags, game/saves and NFS unchanged.
- Export current FlatOut sources with an explicit selection policy; APK unchanged.

## v0.7.0 — release packaging without application diagnostics

- Use versionName0.7.0 without the prototype suffix; retain FlatOut 2 label/key/package.
- Remove Journal/ZIP controls, export handlers and application crash/exit collectors.
- Disable native private logging and diagnostic profiling in the staged release runtime.
- Preserve actual rendered FPS, controller-aware touch controls and visible errors.
- Keep original inputs/saves and stable v0.6.8 recovery; installed release checks pending.

## v0.6.9 — controller-aware touch controls

- Hide driving controls by default when a physical gamepad is connected.
- Keep pause and add an outlined local show/hide toggle immediately to its left.
- Preserve all menu controls; use the existing native driving/menu snapshot.
- Release/quarantine held touches on visibility, connection and mode changes.
- Restore controls on last gamepad disconnect; ignore keyboards and virtual devices.
- Rename the visible application to FlatOut 2; retain package/key and native payload.
- Component/API/package checks are separate from pending physical controller tests.

## Separate NFSU2 v0.1-prototype experiment

- Build and sign separate nfsu2.com from exact supplied PC EXE on the phone.
- Real ARM64 startup reaches D3D9CreateDevice; menu/race acceptance pending.
- Preserve FlatOut2v0.6.8 source/tag/APK and originals; see NFSU2/REPORT.md.

## Stable checkpoint and bounded cleanup — 2026-11-16

- User accepted and finalized v0.6.8; original release tag/APK/key preserved.
- Removed31verified older APKs(23,355,902,008bytes) under explicit authorization.
- Retained source history/manifests/recovery; direct-APK storage proposal declined.

## v0.6.8-prototype — mode-specific HUD/defaults candidate

- Relocate derby map and stunt gauges using audited parent coordinate origins.
- Scale whole impact awards0.8 and stunt charge0.95 with exact scoped restoration.
- Shift stunt blocks3dp, derby remaining1dp and timer another1dp.
- Grow health labels5%opponent/10%own relative to stable v067.
- Default fresh settings to1600x720,20:9,60FPS; retain saved selections.

## Baseline selection — 2026-11-16

- User accepted v0.6.7 as the current stable baseline; old releases preserved.
- Record phone confirmation separately from original build-time checks.

## v0.6.7-prototype — collision ribbon copy repair

- Preserve ordered overlapping REP MOVSD at the audited particle-tail site.
- Confirm the same defect/source/object across actual v063..v066 APKs.
- Enlarge health labels another10%relative to v066; preserve centering.
- Keep particle settings, existing renderer workaround and v066 HUD unchanged.

## v0.6.6-prototype — health-label geometry and derby scope candidate

- Correct native font global-scale/padding centering and enlarge health labels40%.
- Shift both derby timer X fields right2Android dp through actual presentation fit.
- Replace shared reciprocal writes with scoped UI operand scaling; retain0.75group.
- Record spark investigation; cause and installed recovery remain unconfirmed.

## v0.6.5-prototype — inner HUD candidate

- Remove four remaining inner HUD background draws; retain functional content.
- Scale right derby player group0.75 with right/top anchor and exact scope restore.
- Add native white centered health percent to opponent and own health bars.
- Keep road-object physics research separate and all game data unchanged.

## v0.6.4-prototype — derby HUD/frontend candidate

- Extend opponent/star relocation to derby; move own derby health group upper-right.
- Remove decorative HUD borders via audited working-code cleanup branches.
- Hide Pause only in verified frontend state; preserve in-game menus and safe releases.
- Shift Reset right2dp; preserve v0.6.1 stable baseline and main-only delivery.

## v0.6.3-prototype — HUD/intro candidate

- Fill adaptive icon layer; move Reset after Position and Camera to old Reset slot.
- Move opponent/hit-award groups to the lower center; scale music banner by0.8.
- Skip audited boot cinematics while retaining menu/race video.
- Preserve v0.6.1 stable baseline, original game data and combined-only delivery.

## v0.6.2-prototype — presentation candidate

- Match dropdown geometry/colors to settings fields; hide VP3 control and force video on at Play.
- Keep matching artwork across preflight/SDL startup; remove Activity animation.
- Add adaptive launcher artwork icon. Native engine/game payload unchanged.
- Record compression/postprocessing research separately; no content/effect changes.

## v0.6.1-prototype — private-path hotfix, phone acceptance pending

- Normalize trusted preparation parents before strict direct-child checks.
- Retain child-symlink, file/hash/EXE identity and existing-save protections.
- Export logs from stopped preparation and record absolute/canonical paths.
- Test actual Android AssetManager/ART extraction of the complete APK payload.
- Reuse unchanged v0.6 native engine and payload; keep package/key and prior tags.

## v0.6-prototype — candidate, device acceptance pending

- Add vertical menu arrows, input-enabled countdown controls and left oval Nitro.
- Correct position text right anchors; retain existing meter/map movement.
- Park/detach/rebind the GL worker around SDL Android Surface replacement.
- Add real Off/FXAA, clean loading-art settings and first-run bundled extraction.
- Add a streaming ZIP32 personal APK builder, payload hashes and safe staged retry.
- Keep flatout.com, the dedicated signing key and existing private game/saves.
- Genuine context loss and suspended shutdown still use an explicit logged fatal
  fallback; graceful recovery/save completion on those paths remains unfinished.

## v0.5-prototype — 2026-11-16 (phone acceptance pending)

- Replace old rectangle keys with reference-based Canvas circles/pedals/icons,
  actual-state menu/race switching, shape hit tests and multitouch quarantine.
- Move real gauge/minimap/position coordinates in ordinary races; preserve
  original groups/relative children and restore outside the applicable state.
- Add actual completed-swap FPS at bottom center.
- Open black inline settings directly, Play bottom-right, missing-game folder
  dialog with vector icon; preserve importer/data identities and saves.
- Add Custom first,width×height fields,native display profile,Auto plus six
  exact aspect ratios,and30/60/100FPS ceilings with bounded native validation.
- Keep v0.4/tag/APK as the user-validated baseline. New phone UI/game checks
  and residual HUD/menu-navigation limitations are recorded in the report.

## Unreleased — technology export and NFS assessment

- Export immutable v0.4 source as a verified Git bundle with per-file hashes,
  reuse boundaries, dependency pins/licenses and restoration/process instructions.
- Restore all1009 source files in an isolated local check; retain tools/data.
- Assess PC versus Xbox NFSU2 projects, exact PC variants, runtime ancestry and
  licensing. No game acquisition or port. User deferred NFS to finish FlatOut2.
- No new APK/version/tag; working v0.4 remains unchanged.

## v0.4 — 2026-11-16

First version recorded in the root Git repository; no retroactive version history.
The user confirmed v0.4 works in their gameplay test on NX789J. This is secondhand
execution evidence limited to that test, not exhaustive acceptance of all scenarios.

- Guarded persistent-coherent GLES dynamic vertex/index buffer updates address
  the measured CPU/page-fault stall. Conservative GPU barriers protect in-flight
  reads; unsupported/failed mappings retain the mutable fallback.
- Added actual buffer wait/write diagnostics and corrected presenting-thread CPU
  attribution. CPU0-5 policy,1600x720 aspect, launch settings,AF and VP3 retained.
- Phone build, component tests, APK checks and source association are recorded in
  [the release record](releases/v0.4/README.md). Full lifecycle/gamepad/save coverage,
  shader-link limitations and clean-checkout rebuild remain separately open.

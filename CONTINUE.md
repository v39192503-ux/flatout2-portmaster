# Current state

FlatOut 2 v0.7.13/code29 is the user-selected stable baseline.
Read [user confirmation](releases/v0.7.13/USER_VALIDATION.md) and the
[release and rebuild notes](releases/v0.7.13/README.md).
The current signed release is [v0.7.34](releases/v0.7.34/README.md).
It restores original scene-object masses in stunt events. The full APK
and the compact update are retained, and v0.7.33 has a verified recovery archive.
The signed [v0.7.33 candidate](releases/v0.7.33/README.md) adds confirmed
game exit, startup save management and revised preset draw distances.
Read its release notes before changing save transfers or rebuilding it.
The [stunt mass investigation](reports/stunt-mass/ASSESSMENT.md) compares
original driver data against live v0.7.33 values.
The [v0.7.32 graphics candidate](releases/v0.7.32/README.md) added track
detail and vehicle reflections to the startup graphics dialog.
The [v0.7.31 candidate](releases/v0.7.31/README.md) introduced the dialog
and its experimental postprocessing toggle.
The signed [v0.7.30 launcher icon candidate](releases/v0.7.30/README.md)
uses the v0.7.29 game and engine. The release records from the November 27
cleanup include the v0.7.13 source tag and the v0.7.29 APK.
Older recovery paths below may contain source and receipts only because
superseded binary outputs were removed.
The November 28 cleanup retained v0.7.30 at the time.
[Cleanup record](reports/storage-cleanup-20261128/README.md).
The [v0.7.29 candidate](releases/v0.7.29/README.md) sets a new career's
starting balance to 7,000 CR, doubles individual event podium prizes and
adds the profile picker Delete control.
The [v0.7.28 candidate](releases/v0.7.28/README.md) revises career awards,
cup prizes and shop prices. It aligns the driving and pause controls and
mounts a separate read-only career archive for the verified stock inputs.
The v0.7.27 source and engine recovery are under
`android-prototype/build/v0728-career-controls/recovery-v0727/`.
The [v0.7.27 candidate](releases/v0.7.27/README.md) opens race and Derby
standings automatically, relocates Pause and Reset and revises accepted
contact damage and race/Derby cash awards. The v0.7.26 source and native
engine recovery are under `android-prototype/build/v0727-rivals/recovery-v0726/`.
The [v0.7.26 candidate](releases/v0.7.26/README.md) centers the Stunt prompt,
hides the opponents button in Stunts, bases player hit grades on credited
durability loss and sets the player turbo addition to 0.03. The exact
v0.7.25 source and native recovery are under `android-prototype/build/v0726-stunt/recovery-v0725/`.
The [v0.7.25 candidate](releases/v0.7.25/README.md) uses editable amber
controls throughout, adjusts Derby and Stunt HUD placement, restores FO2
center of mass and suspension, and reduces the existing modified track
object values. The exact v0.7.24 source and native recovery are under
`android-prototype/build/v0725-race-hud/recovery-v0724/`.
The [v0.7.24 candidate](releases/v0.7.24/README.md) gives FlatOutUP the
selected amber HUD treatment, dark touch feedback and revised controls.
The [v0.7.23 candidate](releases/v0.7.23/README.md) restores FlatOutUP
reference coordinates across the full Android view and reuses the exact
v0.7.22 engine and game payload.
The [v0.7.22 candidate](releases/v0.7.22/README.md) adds a separately saved
FlatOutUP race preset measured from the user's landscape screenshot.
The [v0.7.21 candidate](releases/v0.7.21/README.md) restores selection of
hidden buttons and adds editable button shapes and proportions.
The [v0.7.20 candidate](releases/v0.7.20/README.md) keeps SDL audio active
in the touch editor for known menus and uses the game's own pause in a
race. Both layouts now allow sizes down to 5%.
The [v0.7.19 candidate](releases/v0.7.19/README.md) adds independent Race and
Menu touch layouts, accessible through a gear in both modes. It reuses the
exact v0.7.18 native engine and game payload.
The [v0.7.18 candidate](releases/v0.7.18/README.md) adjusts Ray and Frank's
regular-class profile turbo and adds 0.05 to the player's vehicle turbo.
The exact v0.7.17 source recovery is in
`android-prototype/build/v0718-ai-turbo/final-source-v0717/`.
The [v0.7.17 candidate](releases/v0.7.17/README.md) tunes named opponent
driving profiles in all four career classes. The exact v0.7.16 source
recovery is in `android-prototype/build/v0717-race-ai/source-v0716/`.
The [v0.7.16 candidate](releases/v0.7.16/README.md) adds the shared
Ultimate Carnage powertrain, brake and tire data and lowers hit-grade
and Points Derby damage thresholds by 1.5 percent. Its exact v0.7.15
source recovery is in `android-prototype/build/v0716-uc-tuning/source-v0715/`.
The [v0.7.15 comparison candidate](releases/v0.7.15/README.md) adds the
stock Ultimate Carnage player and AI vehicle settings and applies half of
the supplied variant 2 object changes. The v0.7.14 source recovery is in
`android-prototype/build/v0715-uc-cars/source-v0714/`.
The [v0.7.14 comparison candidate](releases/v0.7.14/README.md) uses stock
Ultimate Carnage track objects and AI durability on the FlatOut 2 engine.
Its source backup preserves the exact v0.7.13 inputs for either rollback or
selective restoration of the old object tuning.
The latest authorized artifact cleanup is recorded in the
[November 27 storage report](reports/storage-cleanup-20261127-flatout/README.md).

The historical v0.6.8/code14 stable checkpoint is recorded in
releases/v0.6.8/USER_VALIDATION.md. Original tage65fcca... and APK SHA256
7ad19636efb0680ddd6c0b4c3d67c93bd3605687fdff47ae86b05b8dae4db6f4 remain,
with the separate signing key. Prior source tags/manifests/recovery remain;
31older APK files totaling23,355,902,008bytes were removed by authorized cleanup.
Ledger: reports/storage-cleanup-20261116/result.json. No automatic cleanup policy.

The v0.7.13 release halves the v0.7.12 mass gain for the Downtown pole
models and retains the two restitution values.

The preceding v0.7.12 candidate applies 49% of the original UC 3.5 mass increase to
the Downtown 2 pole models. It retains the two v0.7.11 restitution values.
See the [mass update](releases/v0.7.12/README.md) for rebuild and checks.

The preceding v0.7.11 candidate applies 70% of the original UC 3.5 mass and
restitution increases to the Downtown 2 pole models across tracks.
It also sets `racing_streetlight` restitution to 0.66.
See the [profile release](releases/v0.7.11/README.md) for verification.

The preceding v0.7.10 candidate recalculates the four Downtown 2 pole model families
from the v0.7.4 pre-mod masses and the supplied UC 3.5 values. See the
[mass release](releases/v0.7.10/README.md) before rebuilding or tuning poles.

The preceding v0.7.9 candidate tunes mass, prior restitution overrides and accepted
collision damage on identified dynamic road poles. Read the
[road-pole tuning release](releases/v0.7.9/README.md) before changing it or
rebuilding the current private APK.

The preceding v0.7.8 candidate changes the base behavior coefficients of five named AI
drivers. Read the [opponent balance release](releases/v0.7.8/README.md) before
changing the profile table or rebuilding its private APK.

The v0.7.7 update restores the stock live standings order in the top rivals
grid. The grid and race alerts build on the [v0.7.6 HUD](releases/v0.7.6/README.md).
The [v0.7.4 road-pole release](releases/v0.7.4/README.md) records the original
pole-selection change.

The historical [v0.7.1 baseline](releases/v0.7.1/README.md) introduced the
shared gamepad touch visibility toggle. Its recovery inputs are in the handoff.
The November 22 cleanup removed obsolete APKs and disposable
test outputs. The combined project footprint went from 79.70 GB to 46.16 GB,
measured with du in allocated bytes. Historical source tags, release evidence
and rebuild inputs remain available.
The underlying v0.7.0 release (code16) was requested by the user. It
removed Journal/ZIP and application-owned Java/native diagnostic collection while
preserving actual FPS, errors, gameplay and v0.6.9 controller-aware controls.
Read releases/v0.7.0/README.md and android-prototype/reports/v070/REPORT.md before
further release/runtime work. The user declined direct-from-APK BFS storage after research;
reports/direct-apk-data/ASSESSMENT.md is feasibility only. Current extraction,
working data and saves remain unchanged. Original Files/Savegame read-only.

v068 helpers charge0368/impact0370/health0368 were already applied. Do not reapply;
recovery under build/v068-{charge,impact,health}-recovery. Current native HUD and
Java defaults/source records are in reports/v068 and releases/v0.6.8. Installed
confirmation is user feedback, not exhaustive lifecycle/gamepad/device coverage.
No publication/system/shared-tool/driver/server changes; FlatOut physics deferred.
On2026-11-18 the user froze NFSU2 v0.6-prototype and returned the active project
to FlatOut2. The new FlatOut candidate builds on the preserved v0.6.8 stable baseline;
v0.7.0 changes native diagnostic code only; no guest relift or gameplay changes. NFS source release tag
nfsu2-v0.6-prototype points to5a80e01 and its release hash and evidence remain in NFSU2/.
Read NFSU2/AGENTS.md and CONTINUE.md only when resuming that experiment. Freezing
NFS is not acceptance of its remaining reflection/race/Home checks.

User-authorized history cleanup (2026-11-18): obsolete initial compatibility
metadata/downloads/probes removed; see reports/history-cleanup-20261118/removed.json.
NFSU2 and shared native dependencies stay untouched. Release-source exports must
use tools/export_release_sources.py, excluding NFS research and technology snapshots;
never export all repository history into the current release ZIP. Keep required
native SDK/license provenance even when it mentions Wine-derived definitions.
That cleanup retained the original v0.7.0 APK unchanged. Git source/release
history remains available after the November 22 artifact cleanup.

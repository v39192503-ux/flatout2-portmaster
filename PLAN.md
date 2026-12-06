# Implementation plan

## Acceptance and current state
Current authorized path (2026-11-15): native Android NDK + SDL2 + system GLES
prototype based on the inspected static recompilation port. Factory is reference
only; do not reuse its components. Unused early compatibility research was removed under user authorization.

State: v0.7.13 is the user-selected stable baseline. Keep its release identity
and recovery inputs. See [user confirmation](releases/v0.7.13/USER_VALIDATION.md).
The latest signed APK is the [v0.7.33 exit and saves candidate](releases/v0.7.33/README.md).
The November 27 cleanup retained v0.7.29 and removed the local v0.7.13 APK
with the other previous builds. See the
[cleanup report](reports/storage-cleanup-20261127-flatout/README.md).
The [v0.7.29 candidate](releases/v0.7.29/README.md) revises the new career
budget and individual event podiums and adds the fixed profile Delete control.
The [v0.7.28 candidate](releases/v0.7.28/README.md) revises career payouts and
shop purchases and sales. It adds the separate read-only career archive and
matches the corner controls between driving and the pause menu.
The [v0.7.27 candidate](releases/v0.7.27/README.md) opens standings at event
start and revises driving controls, contact damage and cash awards.
The [v0.7.26 candidate](releases/v0.7.26/README.md) centers the Stunt prompt,
uses event-aware touch visibility and updates player hit grades and turbo.
The [v0.7.25 candidate](releases/v0.7.25/README.md) consolidates the editable
amber driving controls, updates the Derby and Stunt HUD, and revises
vehicle chassis and previously modified track objects.
The [v0.7.24 candidate](releases/v0.7.24/README.md) applies the amber
FlatOutUP treatment and moves the Reset and mirror controls.
The [v0.7.23 candidate](releases/v0.7.23/README.md) anchors FlatOutUP to
the full Android overlay, independent of internal backbuffer dimensions.
The [v0.7.22 candidate](releases/v0.7.22/README.md) offers the FlatOutUP
race-only touch layout alongside the standard layouts.
The [v0.7.21 candidate](releases/v0.7.21/README.md) lets users recover
hidden touch buttons and customize their shape in each layout.
The [v0.7.20 candidate](releases/v0.7.20/README.md) uses the game's pause
for editor entry during a race and lowers the minimum touch size to 5%.
The [v0.7.19 candidate](releases/v0.7.19/README.md) adds saved touch button
positions, sizes and visibility for races and menus in the Android overlay.
The [v0.7.18 candidate](releases/v0.7.18/README.md) records the player
vehicle and named opponent turbo adjustments.
The [v0.7.17 candidate](releases/v0.7.17/README.md) records the driving
profile adjustments for all four career classes.
The [v0.7.16 candidate](releases/v0.7.16/README.md) tracks the shared
powertrain, brake and tire transfer and the 1.5 percent lower hit thresholds.
The [v0.7.15 comparison candidate](releases/v0.7.15/README.md) tracks the
player and AI vehicle transfer and the half-strength variant 2 object profile.
The [v0.7.14 comparison candidate](releases/v0.7.14/README.md) tracks the
Ultimate Carnage object and AI damage transfer and its phone test coverage.
Keep the historical v0.6.8 source and release records. 31 older APKs
were removed under explicit bounded cleanup; all historical source/manifests and
recovery remain. Direct-APK BFS storage was researched and declined; current
packaging/extraction is unchanged. Current v0.7.0 release removes app-owned diagnostics/export UI and the prototype
suffix, retaining v0.6.9 gamepad-aware touch controls. Native diagnostic changes
need strict build/runtime checks; game data and generated game code stay unchanged.
See android-prototype/reports/v070/REPORT.md for checks and pending phone gates.
Existing lifecycle and scenario coverage limits remain.

Current independent reviews and source checks are under
`android-prototype/reports/`; prior assessment is
`research/native-alternative/ASSESSMENT.md`. Preserve `Files/` and its saves.
The gate for the native engine is supported input hashes and genuine generated
EXE/D3DX code, followed by menu/race testing. Do not substitute an empty engine.

The controlled v0.7.0 checks are recorded in
releases/v0.7.0/USER_VALIDATION.md. This project no longer maintains the initial
Wine/CPU-translation fallback. Retain the actual native SDK headers, licenses,
generator patches and build provenance; remove no shared NFS dependencies.

## Constraints
Personal bundled game APK authorized on 2026-11-16; no public distribution or
Git game data. Retain existing private saves and the lightweight build path. No
dependency on separately installed Winlator.
Do not add an advertised graphics option until its whole path works.
Do not call a theoretical graphics route a verified incompatibility.

## Identity
Android application/package ID: `flatout.com` (user clarification, 2026-11-15).
Use a dedicated signing key and certificate subject CN `flatout.com`.

Read CONTINUE.md when resuming the current native variant build.

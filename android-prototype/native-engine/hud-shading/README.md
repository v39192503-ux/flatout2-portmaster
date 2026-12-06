# Decorative HUD border suppression

The exact current EXE binds six explicit decorative sprites in constructor
0x4B8000: HUD_border3_left (+0x5C), HUD_border2_left (+0x60),
HUD_border1_center (+0x64), HUD_border2_center (+0x68),
HUD_border1_right (+0x6C), HUD_border4_right (+0x70).
These names come from original EXE strings at 0x6730D0, 0x673094,
0x6730BC, 0x673080, 0x6730A8 and 0x67306C, respectively. Constructor
stack descriptors +0x254..+0x280 pair those names with these object members.
No database or atlas modification is needed.

The dedicated border assembly routines 0x4BB330, 0x4BB400 and 0x4BB500
select these six members using index 0/1. They draw caps with 0x4B4BF0
and stretched centers with 0x4B4C50. The common HUD entry 0x4B88D0
calls them at 0x4B8D90 / 0x4B8E5E / 0x4B8DE0 before event-specific
HUD content. The event switches change their geometry. Thus removal applies
to their race/derby variants without touching the later event-specific text.

`apply.py` forces each routine's existing first missing-sprite branch to its
original cleanup. This executes the same prologue/cleanup used by the real
EXE when the sprite is unavailable. It preserves ESI, pops its saved value,
adds the 16-byte locals and performs the original ret16 convention. There
are no x87 operations or draw calls on this path. Three exact branch edits
are more narrowly scoped than changing a shared sprite alpha/color routine.
The script validates original PE conditional-jump bytes, the exact EXE SHA,
the generated manifest SHA and each unique generated line. It checks the
existing music 0.8 two-store override and leaves its file untouched.

This removes the decorative border strips, including their colored edging.
It preserves separate opponent portrait/name/bar draws at 0x4BF570, player
health fills, gauges, map, hit awards, menu and music calls. It does not claim
to remove an unidentified texture inside those independent groups.

Use explicit --generated, --manifest and a new --report path. The default
is a dry run. --apply saves the affected generated file and manifest beside
the report before mutation, updates only recomp_0363.c's manifest entry,
and appends provenance. A second application fails closed. Parent integration
owns the full engine build and generated verifier.

`check.py` extracts the exact patched prologue and cleanup bodies and compiles
and executes them on Android ARM64. Twelve fixtures cover each routine,
index 0/1 and absent/present sprite pointers. All preserve ESI and advance
ESP by the original 20 bytes (return slot plus four arguments). Component
results and the exact PE audit/dry-run edits are in
../../reports/v064/shading/. This is branch/ABI evidence, not installed visual
acceptance. The original game assets, EXE and generated sources are untouched
by preparation/checks. Helpers and documentation are MIT.

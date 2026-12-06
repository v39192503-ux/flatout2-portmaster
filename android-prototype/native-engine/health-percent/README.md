# Native health percentage

This project-local generated-source override adds white native-font text inside
health bars for the exact EXE SHA256
`612c6c45d6e675b11751fedb3a11d7674fa381cda1921ec852073464c3d5ba20`.
It modifies no original game files, health values, saves or Android overlays.

## Source audit

Opponent group `0x4BF570` calls the shared health draw `0x4BF940` at `0x4BF7FD`.
Own derby group `0x4C0B20` calls it at `0x4C0BCE`. The shared function skips null,
missing-sprite and inactive-car paths before reaching the insertion at `0x4BFF91`.
At `0x4BF9C8` it subtracts resolved car `+0x30` from native constant one, storing
remaining health at its current stack `+0x14` at `0x4BF9CB`. This local is the
original function's source for the actual fill and damage animation geometry.
The label clamps this same finite value to 0..1 and rounds to the nearest integer
percent. It never reads an independently guessed player health address.

At insertion, the original function's stack offsets are record `+A0`, bar X/Y
`+A4/+A8`, reverse flag `+AC`, horizontal/vertical scale `+B0/+B4`. The filled
sprite is HUD owner `+148`; current frame byte `+1C` selects its two float dimensions
from sprite `+4`. Full bar dimensions multiply these by original scale arguments
and owner `+E00/+E04`, as the real sprite draw does. Reverse fill/UV does not alter
this full rectangle. The rectangle center stays fixed when damage shrinks the fill.

Native font lookup is the identical `0x451840` call used for opponent names:
resource manager `0x8E8434`, resource name at `0x66BDAC`. It returns zero on a
missing font; that path draws nothing and restores guest registers. `0x462D30`
saves the full native font style in a 0x38-byte guest stack structure and sets
scales, opaque white ARGB and alignment 1. v0.6.6 multiplies the v0.6.5 scale
by exactly1.4. Native glyph height includes global font scale `float[6993F8]`;
input Y also includes top padding `font+10`. Centering subtracts
`global*scaleY*(padding+nominal/2)`, using nominal `font+C`. Current FontMedium
0..9/% atlas ink has symmetric8texel top/bottom margins, so centering its quad
also centers visible ink (subject to pixel rounding). Horizontal scale preserves
the bar pixel aspect. See [geometry evidence](../../reports/v066/health-geometry/REPORT.md).
Native alignment 1 measures and subtracts half text width at `0x54F315`; alignment 2
is right alignment. `0x54E880` receives the bounded UTF16 stack string in EAX and
font/X/Y as callee-cleaned stack arguments, avoiding any formatting-vararg ABI.
`0x462CD0` restores native font style after rendering. All eight guest general
registers and caller flag snapshots are restored. The snippet makes no x87 pushes.

Own derby 75% scaling scopes owner `+E00/+E04` around the complete parent draw,
so this code automatically receives the same scale. Text uses native game drawing
and therefore shares the game's viewport/aspect/letterbox behavior.

## Integration and checks

Run `apply.py --generated PATH --manifest PATH --report PATH` first for a dry run.
Add `--apply` once to insert the text and update its generated manifest hash.
It checks input identity, current manifest SHA, unique insertion label, both original
call sites and original health-fraction instructions. It refuses repeated application
or overwriting the recovery report. Other agents' changes in this TU may precede it.

Fresh phone evidence: [health report](../../reports/v065/health/REPORT.md).
Full installed visual validation of the native font, exact glyph baseline and bar
bounds remains required. The component fixture intercepts font calls and cannot
prove actual native font pixels or full-game process safety.

## Revising the retained v0.6.5 working sources

Use `revise_v066.py` with --generated/--manifest/--report and optional --apply.
It requires the exact previous snippet SHA, manifest and EXE, saves recovery
before mutation and refuses reapplication. Do not rerun after success. The original
v0.6.5 source is retained by its release tag and parent recovery directory.
The generic apply.py inserts the current snippet when reproducing from a clean
pre-label generated input; its receipt identifies the current revision.

## v0.6.7 label size

`enlarge_v067.py` replaces the exact v066 snippet with another1.1scale factor;
centering remains based on actual global font scale/padding and symmetric ink.
The current apply.py is for fresh pre-label inputs; historical release revision
scripts must run with their matching Git-tagged draw.inc, not a later snippet.
Restore v066 with its tag before applying this guarded v067 revision. The new
nine-case native component fixture checks scales/centers and state recovery.

## v0.6.8 role-specific sizes

`role_v068.py` requires the exact v067 snippet and pins actual PE argument bytes:
4BF7E6 pushes reverse0 for opponents,4C0BAF pushes reverse1 for the own derby bar.
Only this exact EXE's two audited callers give the flag that role meaning.
Scale factors are1.05/1.10relative to v067; unexpected flag values keep v067size.
Global font scale, padding, white color and full-bar centering stay unchanged.
The thirteen-case ARM64 fragment fixture covers both roles and unknown-flag
fallback. It intercepts native font calls and does not replace installed UI checks.

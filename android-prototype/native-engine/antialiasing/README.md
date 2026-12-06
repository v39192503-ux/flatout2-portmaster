# Final-backbuffer FXAA

`patch.json` supplies three exact replacements for the pinned renderer. Apply it
with existing staged patches after source verification. `make_fragment.py` only
reads pinned upstream and writes this directory. No upstream/game file changes.
`FO2_AA=fxaa` selects FXAA at first scaleBlit; absent, `off` and unknown values
select the existing scaler. Configure before renderer startup; changing settings
requires the existing game restart. UI should label the choices **Off / FXAA**.

This is a real edge-directed FXAA filter in the existing final scaler draw, not
multisampling. It reads four diagonal luma neighbors, calculates edge direction,
compares two/two-plus-endpoint sample estimates and chooses within luma bounds.
Added low-contrast early exit avoids filtering almost-flat picture regions.
Source-texel offsets use current backbuffer dimensions, independently of the
window/letterbox/rotation. Linear texture filtering is enabled for its fractional
samples and the texture's previous min/mag filters are restored after drawing.
The existing raw-driver section and subsequent state-cache invalidation remain.
No extra render target, frame copy or draw is allocated.

Multisampling would need genuine multisample color/depth renderbuffers or
EXT_multisampled_render_to_texture, supported sample-count checks, matching
samples across attachments and resolves before readback/texture use/present.
Current D3D multisample capability declarations did not implement this path.
It must not be advertised as working MSAA.

The filter sees the complete game backbuffer, including the game's HUD and menus.
High-contrast text can soften. Android touch controls are drawn above the SDL
surface and do not pass through this shader. Do not claim sharp game text or
visual quality acceptance from the synthetic fixture. Off preserves that choice.

The caller owns the created program just as it owns the original scaler program.
Temporary shader objects and failed programs are deleted. Shader compile/link
status is checked, with the actual driver log and a visible exported stderr
`[FO2 AA] FXAA unavailable; falling back to Off scaler` line. Fallback executes
the original scaler. AA stays Off for that caller's program after failure.
The owning context must be current for initialization/draw/destruction. Existing
context recreation limitations are outside this helper and remain a device gate.

## Source and license

The algorithm is adapted from Matt DesLauriers' `glsl-fxaa/fxaa.glsl` at commit
`6cf589554e182fc50ef8ec962e4550184cf4c940`, authenticated URLs and file SHA256s
in `upstream/provenance.json`. Its own embedded BSD-3-Clause notice attributes
Armin Ronacher (2011). Preserve that notice and the repository's MIT notice for
Matt DesLauriers (2014), both retained under `upstream/`. Package both notices
with binary release licensing materials. Modifications: GLSL ES highp arithmetic;
fragment-computed neighbor UVs; u_aaStep uniform; contrast skip at max(0.0312,
0.125*lumaMax); opaque output; remove glslify pragma; explicit compile/link checks.

## Verification

Actual native Android Clang/NDK29 compile command, status and diagnostics are in
`compile.json`. Native system GLES3.2/EGL pbuffer runs through
`run_probe.py`, which loads the built probe bytes via Android's memfd linker API.
The fixture includes `probe_scaler.inc`, generated from the exact patched full
scaleBlit body, with only its external shader compiler/rotation/screenshot
symbols supplied by the harness. It does not replace the shader or GPU draws.
Probe products and limitations: `../../reports/v06/aa/REPORT.md`.

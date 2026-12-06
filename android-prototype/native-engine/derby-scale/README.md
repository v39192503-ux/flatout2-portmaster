# Derby uniform scale override

`apply.py` changes only generated `sub_004C0B20` in recomp_0369.c, guarded by
current per-file manifest hash, exact unique entry/return strings, exact EXE
identity and reciprocal constant bytes. No PE file or global renderer code changes.
The helper deliberately composes with other audited edits in this function.

The scope saves exact words for 1/640,1/480 and the owner's E00/E04 scale factors,
multiplies each by0.75, and restores them before the sole normal return. Original
x87/register/flag instructions remain. Parent X/Y arguments are compensated by
640/3 and98/3, so the result is an affine scale about virtual (640,98):
`(x,y) -> (640+.75*(x-640),98+.75*(y-98))`. The right/top region remains anchored.

The constants are temporarily changed in the loaded private guest image; this
requires the existing serialized guest owner draw. No asynchronous renderer code
reads these constants: child routines bake final screen vertices/text draw state
before queuing commands. An abnormal fatal game termination does not resume other
widgets. This is not a general renderer scaling API or concurrent guest support.

Apply after all other function edits and before the parent's single native build:

```
python3 android-prototype/native-engine/derby-scale/apply.py \
 --generated android-prototype/variant-build/local-split-generated/generated \
 --manifest android-prototype/variant-build/local-split-generated/generated-manifest.json \
 --report android-prototype/reports/v065/scale/applied.json --apply
```

Run `reports/v065/scale/run_checks.py` for actual phone ARM64 execution of the exact
inserted fragments. It verifies sprite/manual-coordinate consistency, 25 resolution
combinations, 20 calls each and exact restoration, including stack parent arguments.
Installed visual acceptance remains required.

## v0.6.6 scope hardening

The v0.6.5 implementation temporarily changed two shared PE reciprocal words.
Although it restored them and no causal spark leak was demonstrated, v0.6.6
eliminates those writes. `scoped_v066.py` requires the exact old BEGIN/END and
current generated manifest/EXE, then defines a per-thread own-widget scale.
Only six reciprocal read operands in three audited UI helpers use that scope;
all other guest constant reads retain original bytes even during this widget.
Owner scales and parent arguments retain exact save/restore and0.75geometry.
The original apply.py remains the v065 restoration step; apply scoped_v066.py
only once after it, recording recovery. The parent health-label revision touches
0368 independently. Do not run either completed override again.

[test_scoped_v066.py](test_scoped_v066.py) executes the exact new fragments on
ARM64 with the reciprocal page read-only, compares4002 old/new coefficient
products, checks nested restoration and per-thread isolation. It is not full
rendering or installed collision evidence. [Spark audit](../../reports/v066/sparks/STATE_AUDIT.md)
retains the unconfirmed cause and required matching-scene phone comparison.

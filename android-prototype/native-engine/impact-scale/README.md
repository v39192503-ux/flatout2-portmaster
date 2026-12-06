# Award group scale v0.6.8

Local MIT source override over the pinned generated current-EXE function
`sub_004C0FC0` in `recomp_0370.c`. Preserve upstream runtime/generator licenses
and provenance; this is an intentional local draw-input change, not a relift.
Read reports/v068/impact/REPORT.md before integration/testing.

Apply once before the parent's native rebuild (dry-run omits `--apply`):

```
python3 android-prototype/native-engine/impact-scale/apply.py \
 --generated android-prototype/variant-build/local-split-generated/generated \
 --manifest android-prototype/variant-build/local-split-generated/generated-manifest.json \
 --report android-prototype/reports/v068/impact/applied.json --apply
```

The script verifies original EXE identity, generated manifest entry and unique
function/call anchors. It saves original TU/manifest locally and updates their
hashes. It does not edit source PE/BFS, shared HUD files, staged runtime, spark
function or other generated TUs. An already applied function is rejected.

Run `python3 android-prototype/native-engine/impact-scale/test.py` for native
ARM64 fragment/geometry and original PE/PDB binding checks. This does not test
installed rendering, lifecycle or game process exit.

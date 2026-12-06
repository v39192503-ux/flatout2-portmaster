# Ordered particle ribbon tail copy

Read before applying or changing the v0.6.7 ribbon repair. This patch concerns
the current EXE SHA256612c6c45…ba20 only; original game files remain read-only.

`apply.py` changes one generated instruction site, guest VA0x0059F86D, in
`sub_0059F310` (`recomp_0723.c`). The PE instruction is `F3 A5` (REP MOVSD).
The generated memmove does not reproduce forward overlapping REP semantics.
Here the source and destination differ by48bytes. The original x86 instruction
repeats the freshly written two-vertex pair through the remaining ribbon slot.
Memmove instead copies old source contents into its tail.

The replacement performs a volatile dword read followed by a volatile dword
write for every guest iteration. It preserves count-zero behavior and both
direction branches; no floating point or emulated arithmetic flag operations
are introduced. Other instructions, emitters, particle settings and renderer
workarounds remain unchanged.

Use the established `--generated`, `--manifest`, `--report` arguments for a
dry-run; add `--apply` only after reviewing the report. Application validates
the exact source hash, manifest, PE hash, actual instruction bytes and unique
function/site anchor. It saves the original source and manifest beside the
receipt in `particle-copy-recovery/`, then updates the generated manifest.
It refuses duplicate application and mismatched sources.

See [guest evidence](../../reports/v067/guest-sparks/REPORT.md) for actual ARM64
full-function execution and the independent real GLES component comparison.
These are component checks; installed collision scenes remain a separate gate.

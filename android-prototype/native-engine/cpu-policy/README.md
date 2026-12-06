# Android CPU selection

Local project implementation for v0.6.3. `--cpus auto` and a missing option leave
all affinity masks unchanged. Android chooses CPUs normally. Manual input accepts
an explicit bounded comma list or ranges, rejects duplicates and unavailable CPUs,
and sets only `/proc/self/task` thread IDs. Each surviving thread's effective mask
is verified. New native threads inherit their creator's mask. Concurrent Android
thread creation remains an OS lifecycle concern; this is startup configuration,
not a permanent scheduler daemon or CPU frequency control.

The Java settings helper discovers CPU IDs from the process allowed list intersected
with online CPUs. It supports noncontiguous IDs, with a deliberate UI safety bound
of 128 IDs. Failure to read a valid list leaves Auto available. Native parsing uses
the actual `CPU_SETSIZE` (1024 in this ARM64 build). Intent, persistence and native
startup independently validate manual selections. Malformed Intent input or CPUs
that become unavailable fail rather than silently widening the requested mask.

Auto initially selects itself. Selecting a CPU clears Auto; selecting Auto clears
manual CPUs; clearing the last selected CPU restores Auto. Preferences use
`launch_settings/cpus`. Existing installations without that key use Auto.

For SM8750 with measured heterogeneous capacities, the highest capacity tier is
labelled Prime (Oryon), and lower tiers Performance (Oryon). These are not Efficiency
cores. Other chips use factual capacity/max-frequency or an unknown-type label;
relative frequency alone never establishes an Efficiency marketing role.
Qualcomm primary references:

- [SM8750 product brief](https://www.qualcomm.com/content/dam/qcomm-martech/dm-assets/documents/Snapdragon-8-Elite-SM8750-3-AB-Product-Brief.pdf)
- [Qualcomm FY2024 Q4 presentation: Oryon Prime and Performance architecture](https://s204.q4cdn.com/645488518/files/doc_financials/2024/q4/FY2024-4th-Quarter-Earnings-Presentation.pdf)

Run `python3 android-prototype/reports/v063/cpu/run.py` from the project root.
The isolated executable changes only its own process and exits normally. It never
changes a game/DevKit process affinity. See [execution evidence](../../reports/v063/cpu/execution.json).
Compilation and component probes do not prove installed settings UI or game speed.

# Inner HUD backdrops (v0.6.5)

The v0.6.4 border change only removed six HUD_border sprites. These four
additional draw calls are independent inner backgrounds, identified from the
current EXE constructor 0x4B8000 and its actual resolved string descriptors:

| member | texture | draw site |
|---|---|---|
| +0x13C | ai_damage_bar_name_bg (0x672D58) | 0x4BF7A4 |
| +0x140 | ai_damage_bar_bg (0x672D44) | 0x4BFB99 |
| +0x144 | ai_damage_bar_face_bg_flat (0x672D28) | 0x4BF7D1, 0x4C0B89 |

Constructor descriptor pairs at stack +C4/C8, +CC/D0, +D4/D8 bind those
names to object members. Opponent routine 0x4BF570 draws name and portrait
backdrops; shared health routine 0x4BF940 draws the bar backdrop. Own derby
routine 0x4C0B20 stretches the same +144 sprite with DerbyBGOffset globals
0x8DC780/784. The HUD_derby atlas load at 0x4B878E is separate. The guessed
names HUD_damagebg / HUD_derbybg are not strings in this EXE.

Suppress only these four calls. All argument preparation and x87 pops remain.
The skipped 0x4B4BF0 functions use ret20; 0x4B4C50 uses ret12. RECOMP_CALL
normally adds a dummy return address before the function's ret removes it.
Replacing the complete call macro with esp+=20/12 therefore balances only
its arguments. No x87 input is passed to either sprite helper; their internal
x87 work is balanced. Registers preserved by those callees remain unchanged.
Following instructions redefine caller-saved registers before use; the retained
FLAGS_IN is followed by fresh comparisons before any flag-dependent branch.
UV swaps and their later inverse swaps remain, including own derby's +144 swap
before/after the suppressed draw. Portrait draw0x4BF85C, text0x4BF8BE/921,
health-fill code following0x4BFB99, nitro0x4C0BF9 and speed0x4C0C22 remain.
No global renderer state, atlas, alpha, bar fill or game data is modified.

apply.py validates exact original EXE SHA, PE relative-call bytes, current
manifest file SHA and each unique original line. Default is dry run. With
--apply, it backs up affected files/manifest beside a fresh --report, updates
only affected manifest entries and appends provenance. Apply sequentially with
the separate derby-scale helper; current manifest SHA is checked at invocation.
It refuses a second application. Original Files/ remains read-only.

check.py executed four exact generated argument paths plus their replacements
on native Android ARM64. Net stack delta zero and an existing x87 sentinel
survived all four. The initial probe compile lacked its ebp fixture declaration;
that harness error was corrected and the successful compile/run retained.
Actual bounded DB audit confirms signed originals, including DamageOffset
(-5,-51), DerbyMeterOffset(-220,-53), DerbyBGOffset(195,1), and speed(174,-42).
Evidence: ../../reports/v065/backgrounds/component.json and dry-run.json.
These are component/source checks, not installed gameplay or visual acceptance.

# Original stunt charge gauge scale (MIT helper)

`apply.py` modifies only the exact generated `sub_004BEC70` body in0368.
Default is dry-run; pass explicit generated directory, manifest and new receipt.
`--apply` retains original source/manifest in receipt sibling `charge-recovery`.
The original EXE, actual function SHA and current manifest hashes are required.
Existing v066 sprite TLS operand overrides in0340/0341 and its0369 definition
are required. This helper does not change shared reciprocal memory.

The charge gauge is not the separate `004BCF00` full-width buffering panel.
Its caller at004B9C2C supplies owner, player, virtual X,Y derived from
`StuntOffset`8DC5BC/C0 (X left-relative,Y bottom-relative). The original
HUD+4E8==2 caller gate and original player/asset guards remain unchanged.
The single004BF162 return covers absent player/texture and all normal draws.
No additional subtype whitelist is introduced. All original routes reaching
this gauge receive the scale; exhaustive trial subtype enumeration is not
claimed by this component.

The scope multiplies owner E00/E04 and the existing thread-local UI operand
scale by0.95. It divides the supplied parent by0.95 so the relocated parent
stays fixed: `(parent/0.95 + child)*0.95 = parent + child*0.95`, within float
rounding. This shrinks base/arc, rotating needle, meter overlays and numeric
angle uniformly about that supplied parent. Text uses owner scales; the three
sprite helpers use TLS-scaled operands. The gauge does not call the ordinary
speedometer or derby health functions. Parent arguments, owner words and prior
TLS value restore exactly on the original single return, including early exits.
Original text state restoration remains inside the original function.

Run `audit.py` for current PE instructions and actual bundled DB bindings.
Run `test_scope.py` for native ARM64 exact scope-fragment execution. It creates
project-local reports plus a task-specific executable private-cache copy using
the existing compiler. It does not install an APK or change shared tools.
Evidence: ../../reports/v068/charge. Full compiled gauge submission, installed
visual bounds and trial transitions remain separate validation gates.

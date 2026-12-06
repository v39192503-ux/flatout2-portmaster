# Tested x87 FCOMI / FCMOV lifter overlay

Date: 2026-11-15 UTC. All preparation, decoding, compilation and semantic execution in this task ran natively on the phone. The active compatible generator was never edited. The isolated fork is `pcrecomp-patched/` beside this report.

## Result

The overlay adds genuine compare/conditional-move emission rather than suppressing unsupported instructions. Native ARM64 tests executed **11,792 semantic scenarios**, 2,948 each against the actual shared-window, local-window, local-window-analysis double, and local-window-analysis float runtime macros. All passed. Fifty-seven decoded instruction fixtures passed emission checks. Re-emitting the real function at `0x562DA0` from the exact current EXE/catalog emitted 455 C lines and removed its 48 unsupported FP instructions: 24 FCOMI, 12 FCMOVB, 12 FCMOVNB. No RECOMP_UNIMPL remains in that function. This is not gameplay or a full executable relift.

The initial EXE lift reported 84 FCOMI/FCMOV instruction instances across multiple functions and aliases. Its `unimplemented_sites` examples are truncated, so they cannot establish that all 84 belong to `0x562DA0`. The generic overlay covers these mnemonics wherever they appear; the parent must check actual full relift statistics.

## Implementation and provenance

Original compatible generator: pcrecomp baseline `35548b8d0fd8aa853da67edcf7cd6134f6b9cdc7`, fourteen NFS patches, pre-SDK tree `eb0a063ca15066f003c3d4be20a8ce0233c48896`, genuine SDK overlay from NFS commit `50a2fe4b8037719c8ce577fbb4a471d5f2084d6b`. All 179 inventoried original files were rechecked unchanged after tests. Only `tools/lift/lift32.py` differs in the fork. The genuine runtime headers and their ABI are unchanged. MIT LICENSE remains in the fork.

The compare design backports the [genuine newer pcrecomp legacy lifter](https://github.com/sp00nznet/pcrecomp/blob/837e037f4cde5f077e47033875df48d224185a01/tools/lift/lift32.py), particularly its separate FCOMI/FUCOMI/pop-alias branch and FK_EFLAGS flag-image publication. Conditional-move condition mapping follows its [CPU backend](https://github.com/sp00nznet/pcrecomp/blob/837e037f4cde5f077e47033875df48d224185a01/tools/lift/lift32_cpu.py). The local adaptation uses the compatible runtime's already implemented `simd_comi_eflags` helper, its existing lazy condition decoder, and its exact-integer shadow representation. No runtime implementation is fabricated.

Changes:

1. Support FCOMI/FUCOMI and both Capstone spellings of popping forms, FCOMPI/FUCOMPI and FCOMIP/FUCOMIP. Read the actual source register, snapshot the comparison before a pop, publish FK_EFLAGS and update `_cf` for ADC/SBB/INC consumers.
2. Update CF/PF/ZF from comparison, clear OF/SF/AF, and preserve other flags represented by this runtime, including DF and stored AC/ID. Retain x87 C0/C2/C3. For an encoded FXAM/status image, clear C1 alone. Ordinary comparison-result encoding has no separate C1 bit to clear.
3. Separate FCOMPP/FUCOMPP from the old incorrect FCOMIP branch. They write x87 comparison status and pop twice without modifying integer flags. Tests cover subsequent FNSTSW and integer condition consumers.
4. Support all eight FCMOVcc forms through existing lazy integer-flag conditions. Move the FP value and its exact fild64 shadow together, preserve integer flags and stack depth, and handle source indices including ST(0) aliasing.

The broader existing ordinary FCOM/FCOMP/FTST lazy-flag behavior is not rewritten by this overlay. It remains a separate upstream-model concern. The focused split above fixes the old grouped FCOMIP handling and FCOMPP EFLAGS side effect without changing those other branches.

Final patch SHA-256: `3a020556c72b69dc1ef7df17b26f9d00e0fd127d9a0b4e1e313f80999b869dfe`.

Final fork inventory SHA-256: `61faa2073245a48b91c108cc43fbb8a49bbddf15547a9ed6366b596d4eb03082`.

Final lifter SHA-256: see `patch-record.json` changed_files. The record retains complete original/fork inventories and before/after hashes. The canonical inventory excludes `.git`, Python caches and the self-describing `X87-LOCAL-PATCH.json` metadata file. The initial pre-C1-review patch/record is retained under `results/initial-*` for evidence and is superseded by the final patch above.

## Architectural reference and limits

Intel specifies four CF/PF/ZF outcomes: greater clears them, less sets CF, equal sets ZF, unordered sets all three. FCOMIP/FUCOMIP pop once. The compare clears OF/SF/AF and preserves C0/C2/C3; the December2024 manual specifies C1 cleared. FCMOV reads integer flags, changes only ST(0) when its condition holds and leaves integer flags unchanged. These rules were checked against [Intel SDM Volume2A, pages3-382 and3-387–388](https://cdrdv2-public.intel.com/843847/253666-sdm-vol-2a-dec-24.pdf), and its [Volume1, Tables8-5/8-7](https://cdrdv2-public.intel.com/843827/253665-sdm-vol-1-dec-24.pdf). The latter also distinguishes quiet-NaN exception behavior between ordered and unordered compares.

The tests deliberately use the inherited **masked/non-trapping x87 model**. This overlay does not add signaling-NaN/unmasked-invalid traps, exception-status IE delivery, empty-stack/tag exceptions, or true 80-bit extended precision. Quiet NaNs produce unordered flags in that model. Native ARM64 execution verifies the emitted implementation against the specified state transitions; it is not a hardware differential test on an x86 processor. The current C1 choice follows the cited Intel manual revision.

## Semantic evidence

`run_native_tests.py` decodes real machine bytes through the genuine Capstone5.0.6 binding and invokes the isolated Lifter. It compiles emitted snippets with the actual compatible `recomp_types.h`, `recomp_simd.h` and port `arm64_guest.h`; no fake CPU implementation is supplied. Small test-only local-window metadata enables the actual LW macros. The ELF is compiled with the existing native Clang21.1.8/NDK29 target sysroot and loaded with Bionic android_dlopen_ext from an anonymous memory fd. No test executable/library is installed outside the task directory.

The matrix checks less/equal/greater, both NaN operand positions, infinities, signed zero, actual source indices0/1/3/7, ST(0) alias, all eight FCMOV conditions, all sixteen integer conditional consumers, direct CF publication, ADC consumption, CF preserved through INC before FCMOV, preserved/cleared flags, zero/one/two pops, unchanged other FP registers, exact int64 shadow copying, negative FXAM/C1 followed by FCOMI and FNSTSW, and FCOMPP followed by FNSTSW.

Reports: `results/native-semantics.json`, per-mode compiler logs, generated `results/emitted_semantics.c`, and `results/emission.json`. Native compilation and execution passed in all four macro configurations. Two early test-loader attempts failed before any semantic test: Python lacks os.memfd_create, and Android dlopen rejected a proc-fd pathname. The tested implementation uses actual Bionic memfd_create and android_dlopen_ext with the NDK-declared extension struct. These were harness/environment issues, not successful test results or engine defects.

Run on the phone:

```sh
python3 android-prototype/variant-build/x87-support/test_emission.py
python3 android-prototype/variant-build/x87-support/run_native_tests.py
```

Do not rerun `prepare.py` over the existing fork. Its default rejects overwriting an existing destination. It can reconstruct into a new explicitly selected destination, preserving the current evidence.

## Local-window and float annotation

The real `scripts/lw/analyze.py` counts emitted `_st[index]` accesses and fp_pop/fp_push calls. The new compare/move emission uses those existing forms. Non-pop FCOMI and FCMOV add no stack delta; popping compares contain exactly one fp_pop; FCOMPP retains two. Source-index accesses remain visible to required-depth analysis. FCMOV's int64 shadow follows the same global/local/LW aliases as existing FSTP/FXCH operations.

The real `scripts/x87float.py` acts on generated C and the regenerated LW analysis. The new scalar helper accepts implicit float-to-double conversion for comparison, so it remains valid when the selected local stack type is float. The float-mode semantic matrix passed. Regenerate LW strip/analyze/apply/header and x87float after **each complete EXE and DLL relift**, using the same actual configuration ranges. Do not reuse previous nfs_lw.h or annotated C after changing the lifter.

## Remaining INT6 / AAM assessment

These instructions are not removed by this patch. `results/remaining-int-aam-contexts.json` retains current bytes, catalog entries and decoded contexts.

- The repeated INTs are actual `CD06` software INT6 instruction sequences in an x87 division dispatcher. At `0x613457`, verified decoding gives `sub esp,0x2C; and eax,0x3F; jmp dword ptr[eax*4+0x6841AE]`. Its table contains valid division entries and entries such as `0x61346A` (`add esp,0x2C; int6`). This supports intentional error/invalid-selector paths in arithmetic dispatch, rather than assuming protection code or random data. No direct catalog callers is not proof of unreachability, because the incoming edge is an indirect table dispatch. Prove selector constraints and semantics before replacing or supporting them. Keep the runtime trap if reached.
- The catalog entry `0x64A240` decodes AAM0x13, but the bytes also begin a structured table with DWORD `0x006613D4`, zero and repeating records immediately after import jump thunks. The pointed region contains GUID-shaped records. The sole absolute DWORD reference found is `0x6612D0`, and no direct catalog caller was recorded. This is strong evidence of a data alias, not proof that every incoming code path is impossible. Investigate its seed/source and data references before excluding it. Do not globally add an AAM no-op or label all remaining unimplemented instructions valid code.
- The video override at0x4C8890 is expected generated native-override machinery and remains separately accounted for; its presence must not be hidden as an x87 success.

The parent should relift both genuine modules using this fork, retain complete statistics, and update the actual generation manifest with the additional patch/fork hash. Catalog regeneration is unnecessary solely for this emission-only patch. Full build and game execution remain separate gates.

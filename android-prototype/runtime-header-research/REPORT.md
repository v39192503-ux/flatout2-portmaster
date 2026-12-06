# Compatible runtime header provenance

2026-11-15. Read-only upstream research, small open-source file downloads only. No server access, installation, game files or fabricated headers.

## Found genuine parent-project customization

The required runtime ABI exists in the genuine NFSU2 parent repository, not in the current official pcrecomp HEAD previously selected by the coordinating agent.

Repository: https://github.com/manuelpllull/nfsu2-recompiled-r36s
Pinned tree/commit: `50a2fe4b8037719c8ce577fbb4a471d5f2084d6b`.

| Source file under that commit | Bytes | SHA-256 |
| --- | ---: | --- |
| `ports/r36s/sdk/include/recomp32/recomp_types.h` | 54620 | `2e1383dd4e67b0d192959ab20ecd48d281a71a9055fc96b11c37d491e1122d79` |
| `ports/r36s/sdk/include/recomp32/recomp_simd.h` | 3587 | `3b893409363bd897aab32947a35330c1aa8fc6f1531bbc9e445c6578e2e31726` |

Exact HTTPS origins and SHA-256 for every downloaded file, including all fourteen patches, are in `manifest.json`. Directory hierarchy preserves upstream paths. No changes were applied to parent build files.

## Explicit upstream build contract

Parent `BUILD.md` lines 194 and 229–232 prescribe:

1. Clone https://github.com/sp00nznet/pcrecomp and checkout `35548b8`.
2. Apply `patches/pcrecomp/*.patch` using `git am --3way`.
3. Copy parent SDK `ports/r36s/sdk/include/recomp32/*.h` and `*.c` over pcrecomp's `runtime/recomp32/`.

GitHub resolves that baseline to `35548b8d0fd8aa853da67edcf7cd6134f6b9cdc7` (recorded in `baseline-commit.json`). `docs/PCRECOMP_BASELINE.md` records the baseline and selftest conditions; those historical checks are secondhand and not new tests here. Its presence does not prove current upstream `837e037f` lifter compatibility.

All fourteen parent patches were downloaded into `patches/pcrecomp/`; exact individual names and hashes are in the manifest. They cover code range selection, SIMD emitter, strict indirect calls, flag/x87 environment semantics, backedge dispatch, pre/post native call hooks, signed conditions, native range dispatch, SSE native-state preservation, memory qualifiers, hooks and x87 window. The SDK headers also contain TLS-struct changes beyond merely applying an unmodified official header. The safe combination is the documented patched baseline plus parent SDK; a different generator requires explicit output/API validation.

## Header API and CPU-state layout

The downloaded header declares `RECOMP_TLS_STRUCT`-controlled `RecompCpu` in this exact field order:

1. Eight uint32 registers: `r_eax,r_ecx,r_edx,r_ebx,r_esp,r_esi,r_edi,r_ebp`.
2. Four uint32 flags: `flag_k,flag_a,flag_b,flag_cf`.
3. Four uint32 values: `cur_func,fs_base,gs_base,icall_va`.
4. Two int values: `fp_top,fp_sp`.
5. Eight uint16 values: `fpu_cw,seg_cs,seg_ds,seg_es,seg_fs,seg_gs,seg_ss,seg_pad`.
6. `uint64_t mm[8]`, `double st_win[256]`, `int64_t st_i64_win[256]`.

`extern RECOMP_TLS RecompCpu g_cpu` has C linkage in C++. The `g_eax` through `g_ebp`, flags, segment bases, current function, fp_top/fp_sp/control word, segment selectors, MMX and x87 window names are macros into the struct. With `RECOMP_X87_WINDOW`, `RECOMP_X87_SLOTS=256`, `g_st=(g_st_win+g_fp_sp)` and `g_st_i64=(g_st_i64_win+g_fp_sp)`.

FlatOut parent `runtime/guest/guest_runtime.cpp:70–71` asserts the same x87 size and initializes 8 register zeros, 4 flag zeros, 4 context zeros, fp_top zero, fp_sp 128, and control word 0x027f. This positional initializer matches the downloaded struct's field order exactly. Runtime separately defines thread-local `V128 g_xmm[8]` and `uint32_t g_mxcsr`; `recomp_simd.h` declares those same external types. `arm64_guest.h` accesses `g_cpu.icall_va`, matching the field.

These checks resolve the observed missing declarations. They do not establish complete generator/runtime semantic compatibility or game execution.

## Dependency closure and build limits

`recomp_types.h` includes only standard C headers, MSVC-only `intrin.h`, and local `recomp_simd.h`. The latter uses only standard integer/string/math headers. Thus these two files are the direct header dependency closure for the missing API; include their directory first to avoid accidentally selecting official HEAD headers. Runtime additionally needs its existing `pe_format.h` and project/native headers, not fabricated substitutes.

Other SDK recomp32 `.h`/`.c` files were downloaded as small original sources to preserve the documented source set. Several `.c` files are Windows host loaders/crash reporters and include windows.h; they must not automatically be compiled into Android. Generated guest and host runtime translation units must agree on RECOMP_TLS, RECOMP_TLS_STRUCT, RECOMP_X87_WINDOW and relevant local-register settings.

A small `api_probe.c` was prepared. Native clang syntax checking failed before API parsing because this command's default environment lacks stdint.h; no sysroot was guessed or installed. This is an environment limitation, not a demonstrated header error. The Android NDK build agent can use its existing verified sysroot to run this probe and compile the actual runtime. No successful compilation or link is claimed here.

## License evidence

Official baseline `LICENSE` is MIT, copyright (c) 2026 sp00nz; exact original downloaded as `PCRECOMP-LICENSE`, SHA-256 `531e3081e3f5420e64ee32ab9b58b208213bda4c2b9338e1ac13692d37167c60`.

NFSU2 parent README Legal section explicitly releases all repository-authored tooling/bridge/launcher/scripts under MIT. No standalone root LICENSE was found in its pinned recursive tree; do not invent one or discard upstream copyright notices. Preserve its README license statement, official pcrecomp MIT text, parent source provenance and patch author headers. FlatOut port THIRD_PARTY_NOTICES independently identifies the NFSU2 runtime as MIT, which supports but does not replace the parent statement.

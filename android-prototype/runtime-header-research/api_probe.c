#include "recomp_types.h"
#include "recomp_simd.h"
_Static_assert(RECOMP_X87_SLOTS == 256, "x87 slot ABI");
_Static_assert(sizeof(((RecompCpu*)0)->st_win) / sizeof(double) == 256, "x87 window ABI");
_Static_assert(sizeof(((RecompCpu*)0)->st_i64_win) / sizeof(int64_t) == 256, "x87 int window ABI");
void api_probe(void) { g_eax=1; g_fp_sp=128; g_st[0]=1; g_st_i64[0]=1; g_xmm[0].u32[0]=1; g_mxcsr=0; g_cpu.icall_va=0; }

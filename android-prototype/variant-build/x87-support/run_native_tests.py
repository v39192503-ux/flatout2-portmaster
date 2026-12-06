"""Execute emitted x87 snippets against genuine shared/local/LW runtime macros."""
import ctypes as c
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import subprocess
import time

from test_emission import emit_cases, HERE, PROJECT, AP, FORK

CACHE=Path('/data/user/0/io.hezeai.devkitjobs.preview/cache/flatout2-local-toolchain-20261115')
SYSROOT=AP/'local-toolchain/ndk29-target/sysroot'
PORT=PROJECT/'research/native-alternative/flatout2-portmaster-309425a70954afb27c2fb39958369b51b924bfbe'
import sys
sys.path.insert(0,str(PROJECT/'tools'))
from test_workspace import acquire
lease=acquire('flatout2','x87-native')
RESULTS=lease.path/'results'
RESULTS.mkdir(exist_ok=True)
CASES=emit_cases()
HEADER='''#include <stdint.h>
#include <string.h>
#include <math.h>
#include "arm64_guest.h"
#ifdef TEST_LW_FLOAT
#undef NFS_LW_T
#define NFS_LW_T float
#undef _st
#define _st (l_lw + l_fp_sp)
#endif
RECOMP_TLS RecompCpu g_cpu;
typedef struct { uint32_t flags, carry; int32_t cmp, top, sp; uint32_t eax;
                 uint32_t conditions[16]; double values[8]; int64_t shadows[8]; } ProbeResult;
__attribute__((visibility("default"))) void probe(int which, double a, double b,
    uint32_t seed, int direction, int source_index, ProbeResult* out) {
    memset(&g_cpu, 0, sizeof(g_cpu));
    g_cpu.fp_sp=128; g_cpu.fp_top=5; g_cpu.fpu_cw=0x027f;
    g_cpu.flag_k=FK_EFLAGS; g_cpu.flag_a=seed; g_cpu.flag_cf=seed&1u;
    g_cpu.r_eax=7; g_cpu.r_ecx=0xffffffffu;
    for(int i=0;i<8;++i) {g_cpu.st_win[128+i]=100+i;g_cpu.st_i64_win[128+i]=9007199254740993LL+i;}
    g_cpu.st_win[128]=a;
    if(source_index)g_cpu.st_win[128+source_index]=b;
    int _fpu_cmp=0x14700; uint32_t _cf=0,_flag_k=FK_NONE,_flag_a=0,_flag_b=0;int _df=direction;
    RECOMP_REGS_LOCALS
    RECOMP_ENTER(0x00001000u);
    int pops=0;
    switch(which) {
'''
parts=[HEADER]
for i,case in enumerate(CASES):
    body='\n'.join(case['lines'])
    conditions='\n'.join(f'out->conditions[{j}]=(uint32_t)!!({expr});' for j,expr in enumerate(case['conditions']))
    parts.append(f'case {i}: {{\n{body}\n{conditions}\npops={case.get("pop",0)};break;}}\n')
parts.append('''default: return;
    }
    out->flags=recomp_eflags(_flag_k,_flag_a,_flag_b,_cf,_df);
    out->carry=_cf;out->cmp=_fpu_cmp;out->eax=eax;
    for(int i=0;i<8;++i){out->values[i]=i<8-pops?_st[i]:0;out->shadows[i]=i<8-pops?g_st_i64[i]:0;}
    RECOMP_FLAGS_OUT();RECOMP_REGS_OUT();
    out->top=g_cpu.fp_top;out->sp=g_cpu.fp_sp;
}
''')
source=RESULTS/'emitted_semantics.c';source.write_text(''.join(parts))
(RESULTS/'nfs_lw.h').write_text('#define NFS_LW_0x00001000u 1\n#define NFS_LWK_0x00001000u 8\n#define NFS_FPD_0x00001000u 0\n')

class Result(c.Structure):
    _fields_=[('flags',c.c_uint32),('carry',c.c_uint32),('cmp',c.c_int32),('top',c.c_int32),('sp',c.c_int32),('eax',c.c_uint32),
              ('conditions',c.c_uint32*16),('values',c.c_double*8),('shadows',c.c_int64*8)]


def relation(a,b):
    if math.isnan(a) or math.isnan(b):return 0x45
    if a<b:return 1
    return 0x40 if a==b else 0


def condition_vector(flags):
    cf,pf,zf,sf,of=(bool(flags&mask) for mask in [1,4,0x40,0x80,0x800])
    return list(map(int,[cf,not cf,pf,not pf,zf,not zf,sf!=of,sf==of,sf,not sf,of,not of,
                         not cf and not zf,cf or zf,not zf and sf==of,zf or sf!=of]))


def normalized(flags,direction):
    return (flags & 0x2408d5)|0x202|(0x400 if direction<0 else 0)


def same(a,b):
    return (math.isnan(a) and math.isnan(b)) or struct.pack('<d',a)==struct.pack('<d',b)


def fp_status(a):
    bits=0x100 if math.isnan(a) else 0x500 if math.isinf(a) else 0x4000 if a==0 else 0x4400 if abs(a)<2.2250738585072014e-308 else 0x400
    if math.copysign(1,a)<0:bits|=0x200
    return 0x10000|bits


def verify(probe,mode):
    comparisons=[(-2.,3.),(3.,-2.),(2.,2.),(-0.,0.),(float('inf'),float('inf')),
                 (-float('inf'),float('inf')),(float('nan'),1.),(1.,float('nan')),(float('nan'),float('nan'))]
    tests=0
    for number,case in enumerate(CASES):
        inputs=comparisons if case['kind']!='move' else [(-2.,3.),(-0.,0.),(float('nan'),1.),(1.,float('nan'))]
        seeds=[0x2408d5,0x240000] if case['kind']!='move' else [0x240890|cf|(pf<<2)|(zf<<6) for cf in [0,1] for pf in [0,1] for zf in [0,1]]
        for a,b in inputs:
            for seed in seeds:
                for direction in [1,-1]:
                    result=Result();probe(number,a,b,seed,direction,case['source'],c.byref(result))
                    conv=lambda value:c.c_float(value).value if mode=='lw-float' else value
                    values=[conv(a),*[conv(100+i) for i in range(1,8)]]
                    if case['source']:values[case['source']]=conv(b)
                    shadows=[9007199254740993+i for i in range(8)]
                    initial=list(values)
                    expected_flags=normalized(seed,direction)
                    expected_cmp=0x14700
                    expected_eax=7
                    if case['kind'] in ['compare','adc','incmove']:
                        expected_flags=(expected_flags&~0x8d5)|relation(values[0],values[case['source']])
                        expected_cmp=(fp_status(values[0]) if case.get('fxam') else 0x14700)&~0x200
                    if case['kind']=='move':
                        cf,pf,zf=bool(seed&1),bool(seed&4),bool(seed&0x40)
                        take={'b':cf,'nb':not cf,'e':zf,'ne':not zf,'be':cf or zf,'nbe':not cf and not zf,'u':pf,'nu':not pf}[case['condition']]
                        if take:values[0]=values[case['source']];shadows[0]=shadows[case['source']]
                    if case['kind']=='status':
                        cc=relation(values[0],values[1]);expected_cmp={0:1,1:-1,0x40:0,0x45:2}[cc]
                    if case['kind']=='adc':
                        expected_eax=7+int(bool(expected_flags&1))
                        # adc changes flags; the expected result is positive 7/8, carry clear.
                        parity=(bin(expected_eax&255).count('1')%2)==0
                        expected_flags=0x202|(0x400 if direction<0 else 0)|(4 if parity else 0)
                    if case['kind']=='incmove':
                        take=bool(expected_flags&1)
                        if take:values[0]=values[case['source']];shadows[0]=shadows[case['source']]
                        expected_flags=0x202|(0x400 if direction<0 else 0)|0x54|int(take)
                    pops=case.get('pop',0)
                    if pops:values=values[pops:]+[0.]*pops;shadows=shadows[pops:]+[0]*pops
                    if case.get('fnstsw'):
                        cmpflags=(expected_cmp&0x4700) if expected_cmp>=0x10000 else {1:0,-1:0x100,0:0x4000,2:0x4500}[expected_cmp]
                        expected_eax=cmpflags|((-(5-pops)&7)<<11)
                    detail={'mode':mode,'case':case['name'],'a':repr(a),'b':repr(b),'seed':hex(seed),'direction':direction}
                    assert result.flags==expected_flags,(detail,'EFLAGS',hex(result.flags),hex(expected_flags))
                    assert result.carry==(expected_flags&1),(detail,'CF',result.carry,expected_flags&1)
                    assert result.cmp==expected_cmp,(detail,'x87 status',hex(result.cmp),hex(expected_cmp))
                    assert result.top==5-pops and result.sp==128+pops,(detail,'stack',result.top,result.sp)
                    assert result.eax==expected_eax,(detail,'eax',hex(result.eax),hex(expected_eax))
                    assert list(result.conditions)==condition_vector(expected_flags),(detail,'condition consumers',list(result.conditions),condition_vector(expected_flags))
                    assert all(same(result.values[i],values[i]) for i in range(8)),(detail,'values',list(result.values),values)
                    assert list(result.shadows)==shadows,(detail,'int64 shadows',list(result.shadows),shadows)
                    tests+=1
    return tests


def main():
    env=os.environ.copy();env['LD_LIBRARY_PATH']=str(CACHE/'lib')+(':'+env['LD_LIBRARY_PATH'] if env.get('LD_LIBRARY_PATH') else '')
    common=[str(CACHE/'bin/clang'),'--target=aarch64-linux-android29','--sysroot='+str(SYSROOT),'-resource-dir='+str(CACHE/'runtime/clang'),
            '--ld-path='+str(CACHE/'bin/ld.lld'),'-L'+str(CACHE/'runtime/sysroot/usr/lib'),'-O2','-g','-fPIC','-shared','-Wl,-z,defs',
            '-fno-strict-aliasing','-ffp-contract=off','-DRECOMP_TLS=__thread','-DRECOMP_TLS_STRUCT','-DRECOMP_X87_WINDOW','-DRECOMP_LOCAL_REGS',
            '-I'+str(FORK/'runtime/recomp32'),'-I'+str(PORT/'runtime/guest'),'-I'+str(RESULTS),str(source),'-lm']
    reports=[]
    for mode,extra in [('shared-window',[]),('local-window',['-DNFS_X87_LOCAL']),('lw-double',['-DNFS_X87_LOCAL','-DNFS_X87_LW']),
                       ('lw-float',['-DNFS_X87_LOCAL','-DNFS_X87_LW','-DTEST_LW_FLOAT'])]:
        library=RESULTS/f'semantics-{mode}.so';command=common+extra+['-o',str(library)]
        start=time.monotonic();run=lease.run(command,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
        (RESULTS/f'compile-{mode}.log').write_text(run.stdout)
        report={'mode':mode,'command':command,'compile_exit':run.returncode,'compile_seconds':round(time.monotonic()-start,3)}
        reports.append(report)
        (RESULTS/'native-semantics.json').write_text(json.dumps(reports,indent=2)+'\n')
        if run.returncode:raise RuntimeError(f'Native compile failed: {mode}, see log')
        # Load the actual test ELF through an anonymous fd: shared storage is noexec.
        libc=c.CDLL(None)
        create=libc.memfd_create;create.argtypes=[c.c_char_p,c.c_uint];create.restype=c.c_int
        fd=create(('fo2-x87-'+mode).encode(),0)
        if fd<0:raise OSError('Bionic memfd_create failed')
        with os.fdopen(os.dup(fd),'wb') as stream:stream.write(library.read_bytes())
        class Ext(c.Structure):
            _fields_=[('flags',c.c_uint64),('reserved_addr',c.c_void_p),('reserved_size',c.c_size_t),
                      ('relro_fd',c.c_int),('library_fd',c.c_int),('library_fd_offset',c.c_int64),('library_namespace',c.c_void_p)]
        dl=c.CDLL('libdl.so');load=dl.android_dlopen_ext
        load.argtypes=[c.c_char_p,c.c_int,c.POINTER(Ext)];load.restype=c.c_void_p
        info=Ext(0x10,None,0,-1,fd,0,None)
        handle=load(('libfo2-x87-'+mode+'.so').encode(),2,c.byref(info))
        if not handle:
            dl.dlerror.restype=c.c_char_p
            raise OSError(dl.dlerror().decode())
        loaded=c.CDLL(None,handle=handle)
        probe=loaded.probe;probe.argtypes=[c.c_int,c.c_double,c.c_double,c.c_uint32,c.c_int,c.c_int,c.POINTER(Result)];probe.restype=None
        tests=verify(probe,mode)
        report.update({'native_execution':'passed','cases':tests,'library_sha256':hashlib.sha256(library.read_bytes()).hexdigest()})
        (RESULTS/'native-semantics.json').write_text(json.dumps(reports,indent=2)+'\n')
        print(mode,'PASS',tests,'semantic cases',flush=True)
    print('All native emitted-semantics configurations passed',sum(r['cases'] for r in reports),'cases',flush=True)


if __name__=='__main__':main()

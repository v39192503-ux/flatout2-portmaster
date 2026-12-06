#!/usr/bin/env python3
"""MIT; audit bindings and execute the exact generated cleanup paths on ARM64."""
from pathlib import Path
import json,re,hashlib,subprocess,os,ctypes,importlib.util
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[3]/'tools'))
from test_workspace import acquire
lease=acquire('flatout2','hud-shading')
R=Path(__file__).resolve().parents[3];D=lease.evidence;G=R/'android-prototype/variant-build/local-split-generated/generated'
spec=importlib.util.spec_from_file_location('apply',Path(__file__).with_name('apply.py'));a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
f,m,e,b,t,edits=a.prepare(R,G,G.parent/'generated-manifest.json')
source='''#include <stdint.h>
#include <string.h>
static uint32_t mem[16384],esp,eax,ecx,esi;
#define MEM32(a) mem[(a)/4]
#define PUSH32(s,v) (s-=4,MEM32(s)=(v))
#define POP32_VAL(s) (s+=4,MEM32(s-4))
#define CMP_B(a,b) ((a)<(b))
#define RECOMP_REGS_LOCALS
#define RECOMP_ENTER(a)
#define RECOMP_FLAGS_OUT()
#define RECOMP_RETURN() return
#define FK_NONE 0
#define FK_CMP 1
#define FK_TEST 2
#define FK_ADD 3
'''
paths=[]
for start,branch,target in [('004BB330','004BB33A','004BB3F0'),('004BB400','004BB40A','004BB4F4'),('004BB500','004BB50A','004BB5B8')]:
 full=t.split('void sub_'+start+'(void) {',1)[1].split('\n}\n',1)[0]
 prefix=full.split('    goto L_'+target+';',1)[0]
 cleanup=full.split('L_'+target+':',1)[1]
 source+='void sub_'+start+'(void) {'+prefix+'    goto L_'+target+';\nL_'+target+':'+cleanup+'\n}\n'
 paths.append({'entry':start,'branch':branch,'cleanup':target,'stack_delta':20,'sprite_calls':0,'x87_operations':0})
source+='int check(void){int failures=0; for(unsigned i=0;i<2;i++)for(unsigned index=0;index<2;index++){'
for start in ['004BB330','004BB400','004BB500']:
 source+='memset(mem,0,sizeof(mem));esp=4096;ecx=8192;eax=index;esi=0x12345678;for(unsigned k=0x5c;k<=0x70;k+=4)MEM32(ecx+k)=i?0x87654321:0;sub_'+start+'();if(esp!=4116||esi!=0x12345678)failures++;'
source+='}return failures;}\n';(D/'cleanup-probe.c').write_text(source)
cache=Path('/data/user/0/io.hezeai.devkitjobs.preview/cache/flatout2-local-toolchain-20261115');out=lease.path/'hud-shading-probe.so'
cmd=[str(cache/'bin/clang'),'--target=aarch64-linux-android29','--sysroot='+str(R/'android-prototype/local-toolchain/ndk29-target/sysroot'),'-resource-dir='+str(cache/'runtime/clang'),'--ld-path='+str(cache/'bin/ld.lld'),'-L'+str(cache/'runtime/sysroot/usr/lib'),str(D/'cleanup-probe.c'),'-shared','-fPIC','-O2','-o',str(out)]
env=dict(os.environ);env['LD_LIBRARY_PATH']=str(cache/'lib');run=lease.run(cmd,env=env,capture_output=True,text=True);(D/'compile.log').write_text(run.stdout+run.stderr);assert run.returncode==0
lib=ctypes.CDLL(str(out));assert lib.check()==0
result={'compile_command':cmd,'compile_exit':run.returncode,'actual_android_arm64_execution':True,'fixtures':12,'paths':paths,'source_sha256':hashlib.sha256(source.encode()).hexdigest(),'limit':'Exact patched branch-path extraction, not whole generated-TU compile or installed gameplay.'};(D/'component.json').write_text(json.dumps(result,indent=2)+'\n');print('PASS 12 actual ARM64 exact cleanup-path fixtures')

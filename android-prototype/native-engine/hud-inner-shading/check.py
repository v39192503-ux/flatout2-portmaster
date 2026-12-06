#!/usr/bin/env python3
"""MIT; execute exact background argument paths on Android ARM64."""
from pathlib import Path
import importlib.util,re,json,os,subprocess,ctypes,struct,zlib,hashlib
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[3]/'tools'))
from test_workspace import acquire
lease=acquire('flatout2','hud-inner-shading')
R=Path(__file__).resolve().parents[3];D=lease.evidence;G=R/'android-prototype/variant-build/local-split-generated/generated'
s=importlib.util.spec_from_file_location('inner',Path(__file__).with_name('apply.py'));a=importlib.util.module_from_spec(s);s.loader.exec_module(a)
# Accept either side of parent integration while requiring exact patch records.
patched={}
for name in ['recomp_0368.c','recomp_0369.c']:
 t=(G/name).read_text()
 for _,va,callee,pop,label in (x for x in a.SITES if x[0]==name):
  old=f'RECOMP_CALL(sub_{callee:08X}); /* 0x{va:08X}: call 0x{callee:x} */';new=f'esp += {pop}; /* FO2 inner backdrop omitted: {label}; original draw 0x{va:08X} */'
  assert t.count(old)+t.count(new)==1
  t=t.replace(old,new)
 patched[name]=t
src='''#include <stdint.h>
#include <string.h>
static unsigned char mem[0x1000000];
static uint32_t esp,eax,ebp,ebx,ecx,edx,edi,esi,_flag_a,_flag_b,_flag_k,_cf;
static double _st[8];static int top;
#define MEM32(a) (*(uint32_t*)(mem+(a)))
#define MEM8(a) mem[(a)]
#define ADDR(a) (mem+(a))
#define PUSH32(s,v) (s-=4,MEM32(s)=(v))
#define CMP_B(a,b) ((a)<(b))
#define FK_CMP 1
#define FK_ADD 2
#define FK_TEST 3
#define FK_EFLAGS 4
static void fp_push(double x){memmove(_st+1,_st,7*sizeof(double));_st[0]=x;top++;}
static double fp_pop(void){double x=_st[0];memmove(_st,_st+1,7*sizeof(double));top--;return x;}
static uint32_t recomp_flags_pack(uint32_t x,int c,int d,int e){return x;}
'''
windows=[('recomp_0368.c','    fp_push(*(float*)&MEM32(0x8DC568));',0x4bf7a4),('recomp_0368.c','    fp_push(*(float*)&MEM32(0x8DC578));',0x4bf7d1),('recomp_0368.c','L_004BFB6D:',0x4bfb99),('recomp_0369.c','    fp_push(*(float*)&MEM32(0x8DC784));',0x4c0b89)]
for i,(name,start,va) in enumerate(windows):
 t=patched[name];pos=t.index(start);end=t.index('*/',t.index('original draw 0x%08X'%va,pos))+2;snippet=t[pos:end]
 assert 'RECOMP_CALL' not in snippet and 'goto ' not in snippet
 src+=f'void path{i}(void){{\n'+snippet+'\n}\n'
src+='int check(void){int failures=0;\n'
for i in range(4):
 src+=f'''memset(mem,0,sizeof(mem));esp=4096;ebx=8192;esi=123;edi=456;top=1;_st[0]=77.0;
 MEM32(ebx+0x10)=12288;MEM32(ebx+4)=16384;MEM8(ebx+0x1c)=0;
 path{i}();if(esp!=4096||top!=1||_st[0]!=77.0)failures++;
'''
src+='return failures;}\n';(D/'argument-probe.c').write_text(src)
cache=Path('/data/user/0/io.hezeai.devkitjobs.preview/cache/flatout2-local-toolchain-20261115');out=lease.path/'hud-inner-probe.so'
cmd=[str(cache/'bin/clang'),'--target=aarch64-linux-android29','--sysroot='+str(R/'android-prototype/local-toolchain/ndk29-target/sysroot'),'-resource-dir='+str(cache/'runtime/clang'),'--ld-path='+str(cache/'bin/ld.lld'),'-L'+str(cache/'runtime/sysroot/usr/lib'),str(D/'argument-probe.c'),'-shared','-fPIC','-O2','-o',str(out)]
env=dict(os.environ);env['LD_LIBRARY_PATH']=str(cache/'lib');p=lease.run(cmd,env=env,capture_output=True,text=True);(D/'compile.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
lib=ctypes.CDLL(str(out));assert lib.check()==0
with (R/'Files/fo2a.bfs').open('rb') as f:f.seek(225928);db=zlib.decompress(f.read(92767))
assert len(db)==352332
records=[]
for name in [b'DamageOffset',b'DerbyMeterOffset',b'DerbyBGOffset',b'DerbyDamageOffset',b'DerbyNitroOffset',b'DerbySpeedOffset',b'DamageNameOffset',b'DamageFaceOffset',b'DamageBarOffset']:
 # enumerate typed float2 properties by resolved relative name, retaining signed floats
 for at in range(len(db)-20):
  rel,typ,flags=struct.unpack_from('<III',db,at)
  if typ==0x809 and flags==10 and at+rel<len(db) and db[at+rel:at+rel+len(name)+1]==name+b'\0':
   records.append(dict(name=name.decode(),offset=hex(at),signed_values=list(struct.unpack_from('<ff',db,at+12))))
result=dict(actual_android_arm64_execution=True,fixtures=4,stack_bytes_net=0,x87_sentinel_preserved=True,draw_calls=0,source_sha256=hashlib.sha256(src.encode()).hexdigest(),compile_exit=p.returncode,database_sha256=hashlib.sha256(db).hexdigest(),database_records=records,limit='Exact call argument preparation and suppression component only; no whole function or installed game execution.')
(D/'component.json').write_text(json.dumps(result,indent=2)+'\n');print('PASS four ARM64 exact argument paths: stack/x87 preserved; actual signed DB audited')

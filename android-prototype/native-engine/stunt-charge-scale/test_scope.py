import sys
sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if (p / 'tools' / 'test_workspace.py').is_file()) / 'tools'))
from test_workspace import acquire
lease = acquire('flatout2', 'native-engine-stunt-charge-scale-test-scope')
#!/usr/bin/env python3
"""Build/run bounded actual ARM64 scope component; no installed-game claim."""
from pathlib import Path
import runpy,json,subprocess,os,ctypes,shutil,hashlib
root=Path(__file__).resolve().parents[3];out=lease.evidence;scope=runpy.run_path(str(Path(__file__).with_name('apply.py')))
s='''#include <stdint.h>
#include <string.h>
#include <sys/mman.h>
#include <pthread.h>
static unsigned char *mem;
#define ADDR(a) (mem+(uint32_t)(a))
#define MEM32(a) (*(uint32_t*)ADDR(a))
__thread float fo2_derby_ui_scale_v066=1.f;
static unsigned checks;static int error;
static uint32_t bits(float f){uint32_t u;memcpy(&u,&f,4);return u;}
static void scoped(int nested){uint32_t esp=0x80000;
'''+scope['BEGIN']+'''
 if(bits(*(float*)ADDR(0x67DBE0))!=0x3b088889u||bits(*(float*)ADDR(0x67DBE4))!=0x3acccccdu)error=1;
 if(!nested)for(int axis=0;axis<2;axis++)for(int i=-1000;i<=1000;i++){
 float original=*(float*)ADDR(axis?0x67DBE0:0x67DBE4);float prior=original;prior*=.95f;
 float local=(float)(original*fo2_derby_ui_scale_v066);double old=(double)(float)(i*.25f)*(double)prior;double now=(double)(float)(i*.25f)*(double)local;
 if(memcmp(&old,&now,sizeof(old)))error=2;checks++;}
 if(!nested){for(int axis=0;axis<2;axis++)for(int i=-1000;i<=1000;i++){
 float anchor=axis?100.f:6.f;float scale=*(float*)ADDR(axis?0x10E04:0x10E00);
 float current=*(float*)ADDR(axis?esp+16:esp+12);
 double actual=(current+i*.25)*scale;double expected=2.0*(anchor+i*.25*.95);
 if(__builtin_fabs(actual-expected)>0.0001)error=7;checks++;
 }}
 if(!nested){float before=fo2_derby_ui_scale_v066;scoped(1);if(fo2_derby_ui_scale_v066!=before)error=3;}
'''+scope['END']+'''
}
static void *other(void*x){if(fo2_derby_ui_scale_v066!=1.f)error=4;return 0;}
__attribute__((visibility("default")))int run_scope_probe(void){
mem=mmap(0,0x900000,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);if(mem==MAP_FAILED)return 10;
MEM32(0x67DBE0)=0x3b088889u;MEM32(0x67DBE4)=0x3acccccdu;
MEM32(0x80004)=0x10000;*(float*)ADDR(0x8000C)=6;*(float*)ADDR(0x80010)=100;*(float*)ADDR(0x10E00)=2;*(float*)ADDR(0x10E04)=2;
if(mprotect(ADDR(0x67D000),4096,PROT_READ))return 11;
scoped(0);if(fo2_derby_ui_scale_v066!=1.f||*(float*)ADDR(0x10E00)!=2||*(float*)ADDR(0x10E04)!=2||*(float*)ADDR(0x8000C)!=6||*(float*)ADDR(0x80010)!=100)error=5;
fo2_derby_ui_scale_v066=.75f;pthread_t t;if(pthread_create(&t,0,other,0))return 12;pthread_join(t,0);if(fo2_derby_ui_scale_v066!=.75f)error=6;fo2_derby_ui_scale_v066=1;
munmap(mem,0x900000);return error?error:(checks==8004?0:13);}
'''
f=out/'charge_component.c';f.write_text(s)
cmd=json.loads((root/'android-prototype/reports/v063/hud/test-build.json').read_text())['command'][:]
cmd[cmd.index(next(x for x in cmd if x.endswith('test_hud_layout.cpp')))]=str(f);cmd[cmd.index('-o')+1]=str(out/'charge_component.so');cmd[cmd.index('--driver-mode=g++')]='--driver-mode=gcc';cmd[cmd.index('-std=c++17')]='-std=gnu11';cmd.remove('-stdlib=libc++')
env=dict(os.environ);env['LD_LIBRARY_PATH']='/data/user/0/io.hezeai.devkitjobs.preview/cache/flatout2-local-toolchain-20261115/lib'
r=lease.run(cmd,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True);(out/'scope_compile.log').write_text(r.stdout);assert r.returncode==0,r.stdout
private=lease.path;private.mkdir(exist_ok=True);shutil.copy2(out/'charge_component.so',private/'charge_component.so');l=ctypes.CDLL(str(private/'charge_component.so'));rc=l.run_scope_probe();assert rc==0,rc
(out/'scope-component.json').write_text(json.dumps({'actual_arm64_exit':rc,'geometry_coefficient_cases':8004,'checks':['exact new BEGIN/END fragments','shared reciprocal page read-only throughout scope','0.95 sprite coefficient double products bit-identical','relocated anchor preserved with all signed child offsets' ,'nested scope restoration','owner+parent argument exact restoration','other host thread TLS1','main thread TLS unchanged by worker'],'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'source_sha256':hashlib.sha256(s.encode()).hexdigest(),'limits':'Actual scope fragments and coefficient products; not full game vertex submission or collision rendering.'},indent=2)+'\n');print('PASS scope component')

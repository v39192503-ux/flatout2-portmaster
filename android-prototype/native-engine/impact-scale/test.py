import sys
sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if (p / 'tools' / 'test_workspace.py').is_file()) / 'tools'))
from test_workspace import acquire
lease = acquire('flatout2', 'native-engine-impact-scale-test')
#!/usr/bin/env python3
"""MIT. Execute exact injected fragments on native phone ARM64."""
from pathlib import Path
import runpy,json,subprocess,ctypes,shutil,os,hashlib,struct,zlib
root=Path(__file__).resolve().parents[3];out=lease.evidence;m=runpy.run_path(str(Path(__file__).with_name('apply.py')))
s='''#include <stdint.h>
#include <string.h>
#include <math.h>
#include <sys/mman.h>
static unsigned char *mem;
#define ADDR(a) (mem+(uint32_t)(a))
#define MEM32(a) (*(uint32_t*)ADDR(a))
static int checks=0;
#define CHECK(x) do{checks++;if(!(x))return __LINE__;}while(0)
static int one(unsigned event,float width,unsigned stars,float resolution){
uint32_t esp=0x80000,ebx=0x12000;
MEM32(0x8E8410)=0x10000;MEM32(0x104AC)=event;MEM32(esp+4)=0x11000;
*(float*)ADDR(esp+8)=275;*(float*)ADDR(esp+12)=380;
*(float*)ADDR(0x11E00)=resolution;*(float*)ADDR(0x11E04)=resolution;
'''+m['BEGIN']+'''
const float expected=event==0||event==3?.8f:1.f;
CHECK(fo2_aw_s==expected);
for(unsigned i=0;i<stars;i++){
float x=275-width*.5f+i*17,y=402,size=.5f+i*.01f;
*(float*)ADDR(esp)=x;*(float*)ADDR(esp+4)=y;MEM32(esp+8)=0x12345678;MEM32(esp+12)=0x99887766;*(float*)ADDR(esp+16)=size;
'''+m['SPRITE']+'''
CHECK(fabsf(*(float*)ADDR(esp)-(275+expected*(x-275)))<.0001f);
CHECK(fabsf(*(float*)ADDR(esp+4)-(380+expected*(y-380)))<.0001f);
CHECK(fabsf(*(float*)ADDR(esp+16)-expected*size)<.0001f);
CHECK(MEM32(esp+8)==0x12345678&&MEM32(esp+12)==0x99887766);
}
*(float*)ADDR(esp)=275*resolution;*(float*)ADDR(esp+4)=380*resolution;
*(float*)ADDR(ebx+0x4C)=resolution*.5f;*(float*)ADDR(ebx+0x50)=resolution*.5f;
uint32_t savedx=MEM32(ebx+0x4C),savedy=MEM32(ebx+0x50);
'''+m['TEXT_BEGIN']+'''
CHECK(fabsf(*(float*)ADDR(esp)-275*resolution)<.0001f);
CHECK(fabsf(*(float*)ADDR(esp+4)-380*resolution)<.0001f);
CHECK(fabsf(*(float*)ADDR(ebx+0x4C)-resolution*.5f*expected)<.0001f);
/* Arbitrary aligned glyph endpoint obeys same anchor-relative affine. */
CHECK(fabsf((*(float*)ADDR(esp)-width*(*(float*)ADDR(ebx+0x4C)))-(275*resolution-expected*width*resolution*.5f))<.001f);
'''+m['TEXT_END']+'''
CHECK(MEM32(ebx+0x4C)==savedx&&MEM32(ebx+0x50)==savedy);
CHECK(*(float*)ADDR(0x11E00)==resolution&&*(float*)ADDR(0x11E04)==resolution);
return 0;
}
extern "C" int run(){mem=(unsigned char*)mmap(0,0x900000,3,0x22,-1,0);if(mem==(void*)-1)return -1;
if(mprotect(ADDR(0x67D000),8192,PROT_READ))return -2;
for(unsigned event: {0u,1u,3u,5u})for(float width:{10.f,64.f,211.f})for(unsigned stars:{0u,1u,3u,10u})for(float res:{1.f,1.5f,2.25f}){int r=one(event,width,stars,res);if(r)return r;}
return checks==3024?0:-3;}
'''
s='#include <initializer_list>\n'+s
f=out/'component.cpp';f.write_text(s)
cmd=json.loads((root/'android-prototype/reports/v063/hud/test-build.json').read_text())['command'];cmd[cmd.index(str(root/'android-prototype/native-engine/hud-layout/test_hud_layout.cpp'))]=str(f);cmd[cmd.index('-o')+1]=str(out/'component.so')
env=os.environ.copy();env['LD_LIBRARY_PATH']='/data/user/0/io.hezeai.devkitjobs.preview/cache/flatout2-local-toolchain-20261115/lib';env['TMPDIR']=str(lease.path)
r=lease.run(cmd,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True);(out/'compile.log').write_text(r.stdout);assert r.returncode==0,r.stdout
private=lease.path;private.mkdir(exist_ok=True);shutil.copy2(out/'component.so',private/'component.so');rc=ctypes.CDLL(str(private/'component.so')).run();assert rc==0,rc
(out/'component.json').write_text(json.dumps({'arm64_exit':rc,'cases':144,'assertions':3024,'checks':['exact injected fragments','word widths10/64/211','stars0/1/3/10','race/derby only; other events unchanged','3 resolution scales','font state exact restoration','owner scale unchanged','rotation alpha untouched','shared reciprocal pages read-only'],'source_sha256':hashlib.sha256(s.encode()).hexdigest(),'limits':'Geometry/fragment execution, not installed renderer or app tests.'},indent=2)+'\n')
# Audit original PE identity and raw draw-call bindings (no original export).
b=(root/'Files/FlatOut2.exe').read_bytes();assert hashlib.sha256(b).hexdigest()==m['EXE'];pe=struct.unpack_from('<I',b,0x3c)[0];n=struct.unpack_from('<H',b,pe+6)[0];op=struct.unpack_from('<H',b,pe+20)[0];base=struct.unpack_from('<I',b,pe+24+28)[0]
def bytesva(va,count):
 for i in range(n):
  at=pe+24+op+i*40;sz,rva,rawsz,raw=struct.unpack_from('<IIII',b,at+8)
  if rva<=va-base<rva+rawsz:return b[raw+va-base-rva:raw+va-base-rva+count]
 raise AssertionError(hex(va))
calls={}
for va,target in [(0x4B9E62,0x4C0FC0),(0x4C128A,0x4B4D90),(0x4C12B9,0x4B4D90),(0x4C1336,0x532950)]:
 raw=bytesva(va,5);assert raw[0]==0xe8 and va+5+struct.unpack_from('<i',raw,1)[0]==target;calls[hex(va)]={'bytes':raw.hex(),'target':hex(target)}
with (root/'Files/fo2a.bfs').open('rb') as z:z.seek(225928);db=zlib.decompress(z.read(92767))
assert hashlib.sha256(db).hexdigest()=='8cb91fd5f709aa082847e5821b239648ef636aea7805cb5cc897db71dbd503d2'
(out/'audit.json').write_text(json.dumps({'exe_sha256':m['EXE'],'calls':calls,'database_sha256':hashlib.sha256(db).hexdigest(),'CrashScale_literal_present':b'CrashScale' in db,'CrashOffset':list(struct.unpack_from('<ff',db,0x4f383+12)),'scope':'Only0370/sub_004C0FC0; original source outside function preserved'},indent=2)+'\n');print('PASS impact ARM64 geometry and current PE/PDB bindings')

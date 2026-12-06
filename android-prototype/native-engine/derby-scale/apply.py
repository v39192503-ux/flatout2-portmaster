#!/usr/bin/env python3
"""MIT; bounded current-EXE derby draw scale; no relift or input PE edits."""
import argparse, hashlib, json, struct
from pathlib import Path
EXE_SHA='612c6c45d6e675b11751fedb3a11d7674fa381cda1921ec852073464c3d5ba20'
def sha(b): return hashlib.sha256(b).hexdigest()
ENTRY='    RECOMP_ENTER(0x004C0B20u);'
EXIT='    RECOMP_FLAGS_OUT(); esp += 20; RECOMP_RETURN(); /* 0x004C0C2B: ret 0x10 */'
BEGIN='''
    /* FO2 derby-only uniform scale about virtual (640,98).
       Native locals do not alter guest registers, flags or x87 state. */
    const uint32_t fo2_ds_owner = MEM32(esp + 4);
    const uint32_t fo2_ds_addr[4] = {0x67DBE4u, 0x67DBE0u,
                                    fo2_ds_owner + 0xE00u, fo2_ds_owner + 0xE04u};
    uint32_t fo2_ds_saved[4];
    const uint32_t fo2_ds_sp = esp;
    const uint32_t fo2_ds_x = MEM32(esp + 12), fo2_ds_y = MEM32(esp + 16);
    for (unsigned fo2_ds_i=0; fo2_ds_i<4; ++fo2_ds_i) {
        fo2_ds_saved[fo2_ds_i] = MEM32(fo2_ds_addr[fo2_ds_i]);
        *(float*)ADDR(fo2_ds_addr[fo2_ds_i]) *= 0.75f;
    }
    *(float*)ADDR(esp + 12) += 640.0f / 3.0f;
    *(float*)ADDR(esp + 16) += 98.0f / 3.0f;
'''
END='''    /* Restore exact words before any other widget can draw. */
    for (unsigned fo2_ds_i=0; fo2_ds_i<4; ++fo2_ds_i)
        MEM32(fo2_ds_addr[fo2_ds_i]) = fo2_ds_saved[fo2_ds_i];
    MEM32(fo2_ds_sp + 12) = fo2_ds_x;
    MEM32(fo2_ds_sp + 16) = fo2_ds_y;
'''
def prepare(generated,manifest):
 root=Path(__file__).resolve().parents[3]
 pe=(root/'Files/FlatOut2.exe').read_bytes(); assert sha(pe)==EXE_SHA
 nt=struct.unpack_from('<I',pe,60)[0]; n,z=struct.unpack_from('<H',pe,nt+6)[0],struct.unpack_from('<H',pe,nt+20)[0]
 for va, expected in [(0x67DBE0,'8988083b'),(0x67DBE4,'cdcccc3a')]:
  found=False
  for i in range(n):
   v,size,raw=struct.unpack_from('<III',pe,nt+24+z+40*i+12)
   if v+0x400000<=va< v+0x400000+size:
    assert pe[raw+va-v-0x400000:raw+va-v-0x400000+4].hex()==expected;found=True
  assert found
 m=json.loads(manifest.read_text()); assert m['exe']['sha256']==EXE_SHA
 f=generated/'recomp_0369.c'; b=f.read_bytes();e=next(x for x in m['files'] if x['path']==f.name)
 assert e['sha256']==sha(b) and e['bytes']==len(b)
 t=b.decode();assert t.count(ENTRY)==1 and t.count(EXIT)==1
 body=t[t.index('void sub_004C0B20(void)'):t.index('void sub_004C0C30(void)')]
 assert body.count('RECOMP_RETURN()')==1
 assert 'fo2_ds_' not in t
 assert (generated/'recomp_0125.c').read_text().count('(float)fp_pop() * 0.8f;')==2
 borders=(generated/'recomp_0363.c').read_text();assert borders.count('FO2 decorative HUD borders disabled')==3
 t=t.replace(ENTRY,ENTRY+BEGIN).replace(EXIT,END+EXIT)
 return f,b,t,m,e

def main():
 p=argparse.ArgumentParser();p.add_argument('--generated',type=Path,required=True);p.add_argument('--manifest',type=Path,required=True);p.add_argument('--report',type=Path,required=True);p.add_argument('--apply',action='store_true');a=p.parse_args()
 f,b,t,m,e=prepare(a.generated,a.manifest)
 assert not a.report.exists();a.report.parent.mkdir(parents=True,exist_ok=True)
 r={'before_sha256':sha(b),'after_sha256':sha(t.encode()),'file':str(f),'entry':ENTRY,'exit':EXIT,'begin':BEGIN,'end':END,'applied':a.apply,'music_and_border_guards':True}
 if a.apply:
  backup=a.report.parent/'recomp_0369.c.before-scale';assert not backup.exists();backup.write_bytes(b)
  mb=a.report.parent/'manifest.before-scale.json';assert not mb.exists();mb.write_bytes(a.manifest.read_bytes())
  f.write_text(t);e.update(sha256=sha(t.encode()),bytes=len(t.encode()))
  m.setdefault('postprocessing',[]).append({'operation':'derby-draw-uniform-scale-0.75','script_sha256':sha(Path(__file__).read_bytes()),'file':f.name,'before_sha256':sha(b),'after_sha256':e['sha256']})
  a.manifest.write_text(json.dumps(m,indent=2)+'\n')
 a.report.write_text(json.dumps(r,indent=2)+'\n');print('PASS derby scale '+('applied' if a.apply else 'dry-run'))
if __name__=='__main__':main()

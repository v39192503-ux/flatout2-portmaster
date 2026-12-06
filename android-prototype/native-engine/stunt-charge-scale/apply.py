#!/usr/bin/env python3
"""MIT. Gauge-only 0.95 scope; original PE and global reciprocal words untouched."""
from pathlib import Path
import argparse,hashlib,json
EXE='612c6c45d6e675b11751fedb3a11d7674fa381cda1921ec852073464c3d5ba20'
def sha(b):return hashlib.sha256(b).hexdigest()
BEGIN = r"""
    /* FO2_V068_CHARGE: preserve supplied relocated parent, shrink its children. */
    const uint32_t fo2_cs_sp=esp, fo2_cs_owner=MEM32(esp+4);
    const uint32_t fo2_cs_sx=MEM32(fo2_cs_owner+0xE00), fo2_cs_sy=MEM32(fo2_cs_owner+0xE04);
    const uint32_t fo2_cs_x=MEM32(esp+12), fo2_cs_y=MEM32(esp+16);
    const float fo2_cs_tls=fo2_derby_ui_scale_v066;
    fo2_derby_ui_scale_v066 *= 0.95f;
    *(float*)ADDR(fo2_cs_owner+0xE00) *= 0.95f;
    *(float*)ADDR(fo2_cs_owner+0xE04) *= 0.95f;
    *(float*)ADDR(esp+12) /= 0.95f;
    *(float*)ADDR(esp+16) /= 0.95f;
"""
END = r"""
    MEM32(fo2_cs_owner+0xE00)=fo2_cs_sx;
    MEM32(fo2_cs_owner+0xE04)=fo2_cs_sy;
    MEM32(fo2_cs_sp+12)=fo2_cs_x;
    MEM32(fo2_cs_sp+16)=fo2_cs_y;
    fo2_derby_ui_scale_v066=fo2_cs_tls;
"""
def prepare(g,manifest):
 root=Path(__file__).resolve().parents[3]
 assert sha((root/'Files/FlatOut2.exe').read_bytes())==EXE
 m=json.loads(manifest.read_text());assert m['exe']['sha256']==EXE
 p=g/'recomp_0368.c';b=p.read_bytes();t=b.decode();e=next(x for x in m['files'] if x['path']==p.name)
 assert e['sha256']==sha(b) and e['bytes']==len(b),'manifest mismatch'
 assert 'FO2_V068_CHARGE' not in t,'already applied'
 # Existing audited sprite operand scopes are mandatory dependencies.
 for name,fns in [('recomp_0340.c',['sub_004B4C50']),('recomp_0341.c',['sub_004B4D90','sub_004B55F0'])]:
  source=(g/name).read_text()
  for fn in fns:
   body=source.split('void '+fn+'(void) {',1)[1].split('\nvoid ',1)[0]
   assert body.count('* fo2_derby_ui_scale_v066')==2,(fn,'missing scoped sprite operands')
 start=t.index('void sub_004BEC70(void) {');end=t.index('\nvoid ',start+1);body=t[start:end]
 assert sha(body.encode())=='7e880a7d1b6519c4491338bf00ee434918e3a247dc8fd4e0d3192fc919fdfc6c','gauge function changed'
 assert body.count('RECOMP_RETURN()')==1
 enter='    RECOMP_ENTER(0x004BEC70u);';exit='    RECOMP_FLAGS_OUT(); esp += 20; RECOMP_RETURN(); /* 0x004BF162: ret 0x10 */'
 assert body.count(enter)==1 and body.count(exit)==1
 body=body.replace(enter,enter+BEGIN).replace(exit,END+exit)
 t=t[:start]+body+t[end:]
 anchor='#include <string.h>\n';assert t.count(anchor)==1
 t=t.replace(anchor,anchor+'extern __thread float fo2_derby_ui_scale_v066;\n',1)
 return m,p,b,t.encode(),e

def main():
 p=argparse.ArgumentParser();p.add_argument('--generated',type=Path,required=True);p.add_argument('--manifest',type=Path,required=True);p.add_argument('--report',type=Path,required=True);p.add_argument('--apply',action='store_true');a=p.parse_args()
 assert not a.report.exists(),'new receipt required'
 m,f,b,new,e=prepare(a.generated,a.manifest)
 r={'operation':'stunt-charge-0.95-v068','applied':a.apply,'file':f.name,'before_sha256':sha(b),'after_sha256':sha(new),'script_sha256':sha(Path(__file__).read_bytes()),'exe_sha256':EXE,'limits':'Installed visuals and full-game transitions pending.'}
 a.report.parent.mkdir(parents=True,exist_ok=True)
 if a.apply:
  recovery=a.report.parent/'charge-recovery';assert not recovery.exists();recovery.mkdir()
  (recovery/f.name).write_bytes(b);(recovery/'manifest.before.json').write_bytes(a.manifest.read_bytes())
  f.write_bytes(new);e.update(sha256=sha(new),bytes=len(new));m.setdefault('postprocessing',[]).append(r);a.manifest.write_text(json.dumps(m,indent=2)+'\n')
 a.report.write_text(json.dumps(r,indent=2)+'\n');print('PASS charge scope '+('applied' if a.apply else 'dry-run'))
if __name__=='__main__':main()

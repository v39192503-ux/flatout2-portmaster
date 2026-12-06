#!/usr/bin/env python3
"""MIT. Replace v065 shared reciprocals with audited UI-only TLS scaling."""
import argparse,hashlib,json,runpy,struct
from pathlib import Path
EXE='612c6c45d6e675b11751fedb3a11d7674fa381cda1921ec852073464c3d5ba20'
TLS='fo2_derby_ui_scale_v066'
BEGIN='''
    /* FO2_V066: own derby scope; shared PE reciprocals remain read-only. */
    const uint32_t fo2_ds_owner = MEM32(esp + 4);
    const uint32_t fo2_ds_addr[2] = {fo2_ds_owner + 0xE00u, fo2_ds_owner + 0xE04u};
    uint32_t fo2_ds_saved[2];
    const float fo2_ds_tls_saved = fo2_derby_ui_scale_v066;
    fo2_derby_ui_scale_v066 *= 0.75f;
    const uint32_t fo2_ds_sp = esp;
    const uint32_t fo2_ds_x = MEM32(esp + 12), fo2_ds_y = MEM32(esp + 16);
    for (unsigned fo2_ds_i=0; fo2_ds_i<2; ++fo2_ds_i) {
        fo2_ds_saved[fo2_ds_i] = MEM32(fo2_ds_addr[fo2_ds_i]);
        *(float*)ADDR(fo2_ds_addr[fo2_ds_i]) *= 0.75f;
    }
    *(float*)ADDR(esp + 12) += 640.0f / 3.0f;
    *(float*)ADDR(esp + 16) += 98.0f / 3.0f;
'''
END='''    /* Restore owner words and previous thread-local draw scope. */
    for (unsigned fo2_ds_i=0; fo2_ds_i<2; ++fo2_ds_i)
        MEM32(fo2_ds_addr[fo2_ds_i]) = fo2_ds_saved[fo2_ds_i];
    fo2_derby_ui_scale_v066 = fo2_ds_tls_saved;
    MEM32(fo2_ds_sp + 12) = fo2_ds_x;
    MEM32(fo2_ds_sp + 16) = fo2_ds_y;
'''
def sha(b):return hashlib.sha256(b).hexdigest()
def prepare(g,manifest):
 root=Path(__file__).resolve().parents[3]
 assert sha((root/'Files/FlatOut2.exe').read_bytes())==EXE
 m=json.loads(manifest.read_text());assert m['exe']['sha256']==EXE
 old=runpy.run_path(str(Path(__file__).with_name('apply.py')))
 updates=[]
 for name in ['recomp_0340.c','recomp_0341.c','recomp_0369.c']:
  p=g/name;b=p.read_bytes();t=b.decode();e=next(x for x in m['files'] if x['path']==name)
  assert e['sha256']==sha(b) and e['bytes']==len(b),(name,'manifest mismatch')
  assert TLS not in t,(name,'already scoped')
  if name=='recomp_0369.c':
   assert t.count(old['BEGIN'])==1 and t.count(old['END'])==1
   t=t.replace(old['BEGIN'],BEGIN).replace(old['END'],END)
   anchor='#include <string.h>\n';assert t.count(anchor)==1
   t=t.replace(anchor,anchor+'\n/* Thread-local scope used only at audited UI operands; no guest constant writes. */\n__thread float '+TLS+' = 1.0f;\n',1)
  else:
   anchor='#include <string.h>\n';assert t.count(anchor)==1
   t=t.replace(anchor,anchor+'\nextern __thread float '+TLS+';\n',1)
   targets=['sub_004B4C50'] if name=='recomp_0340.c' else ['sub_004B4D90','sub_004B55F0']
   for fn in targets:
    start=t.index('void '+fn+'(void) {');finish=t.find('\nvoid ',start+1)
    if finish<0:finish=len(t)
    body=t[start:finish]
    for addr in ['0x67DBE4','0x67DBE0']:
     reads=['*(float*)&MEM32('+addr+')','*(float*)ADDR('+addr+')']
     assert sum(body.count(x) for x in reads)==1,(fn,addr,'unique operand')
     for expr in reads:
      if expr in body:body=body.replace(expr,'(float)(('+expr+') * '+TLS+')')
    t=t[:start]+body+t[finish:]
  updates.append((p,b,t.encode(),e))
 return m,updates

def main():
 p=argparse.ArgumentParser();p.add_argument('--generated',type=Path,required=True);p.add_argument('--manifest',type=Path,required=True);p.add_argument('--report',type=Path,required=True);p.add_argument('--apply',action='store_true');a=p.parse_args()
 assert not a.report.exists(),'receipt must be new';m,updates=prepare(a.generated,a.manifest)
 receipt={'operation':'derby-ui-tls-scope-v066','script_sha256':sha(Path(__file__).read_bytes()),'original_exe_sha256':EXE,'manifest_before_sha256':sha(a.manifest.read_bytes()),'applied':a.apply,'files':[{'path':x[0].name,'before_sha256':sha(x[1]),'after_sha256':sha(x[2])} for x in updates],'limits':'Direct reachable UI operands audited. Component geometry/state checks are not installed-game collision evidence.'}
 a.report.parent.mkdir(parents=True,exist_ok=True)
 if a.apply:
  recovery=a.report.parent/'scope-recovery';assert not recovery.exists();recovery.mkdir()
  (recovery/'manifest.before.json').write_bytes(a.manifest.read_bytes())
  for f,b,new,e in updates:(recovery/f.name).write_bytes(b)
  for f,b,new,e in updates:f.write_bytes(new);e.update(sha256=sha(new),bytes=len(new))
  m.setdefault('postprocessing',[]).append(receipt)
  a.manifest.write_text(json.dumps(m,indent=2)+'\n');receipt['manifest_after_sha256']=sha(a.manifest.read_bytes())
 a.report.write_text(json.dumps(receipt,indent=2)+'\n');print('PASS scoped derby '+('applied' if a.apply else 'dry-run'))
if __name__=='__main__':main()

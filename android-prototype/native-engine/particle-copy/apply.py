#!/usr/bin/env python3
"""MIT. Preserve ordered x86 REP MOVSD at the audited particle ribbon tail."""
from pathlib import Path
import argparse,hashlib,json,struct
EXE='612c6c45d6e675b11751fedb3a11d7674fa381cda1921ec852073464c3d5ba20'
SOURCE='dd823aa1ee4c6b5fd54b526d219df9f1af1c98b00d3f83c1ac22cd834560fc40'
SITE='0x0059F86D:'
PATCH='''    /* FO2_V067: REP MOVSD is ordered; overlapping ribbon-tail copies propagate. */
    {
        const uint32_t fo2_rep_step = _df > 0 ? 4u : (uint32_t)-4;
        while (ecx) {
            const uint32_t fo2_rep_word = *(volatile uint32_t*)ADDR(esi);
            *(volatile uint32_t*)ADDR(edi) = fo2_rep_word;
            esi += fo2_rep_step;
            edi += fo2_rep_step;
            --ecx;
        }
    } /* exact ordered REP MOVSD 0x0059F86D */'''
def sha(b):return hashlib.sha256(b).hexdigest()
def transform(text):
 assert 'FO2_V067' not in text,'already applied'
 rows=[x for x in text.splitlines() if SITE in x]
 assert len(rows)==1 and 'memmove' in rows[0] and 'rep movsd' in rows[0]
 start=text.index('void sub_0059F310(void)');end=text.index('\nvoid ',start+1)
 assert rows[0] in text[start:end]
 return text.replace(rows[0],PATCH)
def prepare(g,manifest):
 root=Path(__file__).resolve().parents[3]
 exe=(root/'Files/FlatOut2.exe').read_bytes();assert sha(exe)==EXE
 nt=struct.unpack_from('<I',exe,60)[0];tab=nt+24+struct.unpack_from('<H',exe,nt+20)[0]
 for j in range(struct.unpack_from('<H',exe,nt+6)[0]):
  vs,v,s,r=struct.unpack_from('<IIII',exe,tab+j*40+8)
  if v<=0x19f86d<v+s:assert exe[r+0x19f86d-v:r+0x19f86d-v+2]==b'\xf3\xa5';break
 else:raise AssertionError('PE site not mapped')
 m=json.loads(manifest.read_text());assert m['exe']['sha256']==EXE
 p=g/'recomp_0723.c';old=p.read_bytes();row=next(x for x in m['files'] if x['path']==p.name)
 assert sha(old)==SOURCE==row['sha256'] and len(old)==row['bytes'],'source/manifest mismatch'
 new=transform(old.decode()).encode();return m,p,old,new,row
def main():
 p=argparse.ArgumentParser();p.add_argument('--generated',type=Path,required=True);p.add_argument('--manifest',type=Path,required=True);p.add_argument('--report',type=Path,required=True);p.add_argument('--apply',action='store_true');a=p.parse_args()
 assert not a.report.exists(),'receipt must be new'
 m,p,old,new,row=prepare(a.generated,a.manifest)
 receipt=dict(operation='particle-ribbon-ordered-rep-v067',script_sha256=sha(Path(__file__).read_bytes()),original_exe_sha256=EXE,manifest_before_sha256=sha(a.manifest.read_bytes()),applied=a.apply,file=p.name,before_sha256=sha(old),after_sha256=sha(new),site='0x0059F86D',original_instruction='f3a5',limits='Fixes one confirmed lifted instruction semantic defect; installed collision acceptance remains separate.')
 a.report.parent.mkdir(parents=True,exist_ok=True)
 if a.apply:
  recovery=a.report.parent/'particle-copy-recovery';assert not recovery.exists();recovery.mkdir()
  (recovery/'manifest.before.json').write_bytes(a.manifest.read_bytes());(recovery/p.name).write_bytes(old)
  p.write_bytes(new);row.update(sha256=sha(new),bytes=len(new));m.setdefault('postprocessing',[]).append(receipt)
  a.manifest.write_text(json.dumps(m,indent=2)+'\n');receipt['manifest_after_sha256']=sha(a.manifest.read_bytes())
 a.report.write_text(json.dumps(receipt,indent=2)+'\n');print('PASS ordered particle REP '+('applied' if a.apply else 'dry-run'))
if __name__=='__main__':main()

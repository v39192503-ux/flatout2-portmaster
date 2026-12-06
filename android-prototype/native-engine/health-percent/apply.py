#!/usr/bin/env python3
"""Insert native health text at the audited current-EXE healthbar draw tail."""
from pathlib import Path
import argparse,hashlib,json
EXE='612c6c45d6e675b11751fedb3a11d7674fa381cda1921ec852073464c3d5ba20'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--generated',type=Path,required=True);p.add_argument('--manifest',type=Path,required=True);p.add_argument('--report',type=Path,required=True);p.add_argument('--apply',action='store_true');a=p.parse_args()
 m=json.loads(a.manifest.read_text());assert m['exe']['sha256']==EXE
 f=a.generated/'recomp_0368.c';t=f.read_text();before=sha(f)
 e=next(x for x in m['files'] if x['path']==f.name);assert e['sha256']==before
 assert 'FO2_HEALTH_PERCENT_V065' not in t and 'FO2_HEALTH_PERCENT_V066' not in t and 'FO2_HEALTH_PERCENT_V067' not in t and 'FO2_HEALTH_PERCENT_V068' not in t,'Already applied'
 old='L_004BFF91:\n    ecx = MEM32(esp + 0x14); /* 0x004BFF91: mov ecx, dword ptr [esp + 0x14] */'
 assert t.count(old)==1
 assert sum(x.read_text().count('L_004BFF91:') for x in a.generated.glob('recomp_*.c'))==1
 # Exact paths to this shared draw routine, retained after other independent HUD overrides.
 for name,address in [('recomp_0368.c','004BF7FD'),('recomp_0369.c','004C0BCE')]:
  assert f'RECOMP_CALL(sub_004BF940); /* 0x{address}: call 0x4bf940 */' in (a.generated/name).read_text()
 for audit in ['_st[0] -= (double)*(float*)ADDR(edi + 0x30); /* 0x004BF9C8:', '*(float*)ADDR(esp + 0x14) = _v; } /* 0x004BF9CB:', 'MEM32(ebx + 0x148); /* 0x004BF95A:']:
  assert audit in t,audit
 snippet=Path(__file__).with_name('draw.inc').read_text();new='L_004BFF91:\n'+snippet+old.split('\n',1)[1]
 changed=t.replace(old,new);after=hashlib.sha256(changed.encode()).hexdigest()
 r={'operation':'native-health-percent-v068','exe_sha256':EXE,'file':f.name,'before_sha256':before,'after_sha256':after,'snippet_sha256':sha(Path(__file__).with_name('draw.inc')),'edits':[{'old':old,'new':new}],'applied':a.apply,'limits':'Native ABI source audit and component tests; installed rendering remains pending.'}
 assert not a.report.exists(),'Refuse to overwrite recovery evidence'
 if a.apply:
  f.write_text(changed);e.update(sha256=sha(f),bytes=f.stat().st_size)
  m.setdefault('postprocessing',[]).append({k:r[k] for k in ['operation','file','before_sha256','after_sha256','snippet_sha256']})
  a.manifest.write_text(json.dumps(m,indent=2)+'\n')
 a.report.parent.mkdir(parents=True,exist_ok=True);a.report.write_text(json.dumps(r,indent=2)+'\n');print('PASS health-percent '+('applied' if a.apply else 'dry-run'))
if __name__=='__main__':main()

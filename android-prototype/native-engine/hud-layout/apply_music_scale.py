#!/usr/bin/env python3
"""Audited current-EXE music-only generated override; no original PE writes."""
from pathlib import Path
import argparse,hashlib,json

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--generated',type=Path,required=True);p.add_argument('--manifest',type=Path,required=True);p.add_argument('--report',type=Path,required=True);p.add_argument('--apply',action='store_true');a=p.parse_args()
 manifest=json.loads(a.manifest.read_text());assert manifest['exe']['sha256']=='612c6c45d6e675b11751fedb3a11d7674fa381cda1921ec852073464c3d5ba20'
 f=a.generated/'recomp_0125.c';text=f.read_text();before=sha(f)
 entry=next(i for i in manifest['files'] if i['path']=='recomp_0125.c');assert entry['sha256']==before
 edits=[]
 for va,offset in [('00460418','C'),('00460426','10')]:
  old='{ float _v = (float)fp_pop(); *(float*)ADDR(esp + 0x'+offset+') = _v; } /* 0x'+va+': fstp dword ptr [esp + 0x'+offset.lower()+'] */'
  new=old.replace('(float)fp_pop();','(float)fp_pop() * 0.8f;')
  assert text.count(old)==1,(va,'expected unique original store')
  assert sum(x.read_text().count('/* 0x'+va+':') for x in a.generated.glob('recomp_*.c'))==1,(va,'unexpected alias')
  text=text.replace(old,new);edits.append({'old':old,'new':new})
 report={'exe_sha256':manifest['exe']['sha256'],'generated':str(f),'before_sha256':before,'after_sha256':hashlib.sha256(text.encode()).hexdigest(),'edits':edits,'applied':a.apply,'limit':'Exact source override and component evidence; installed full-banner visual test pending.'}
 if a.apply:
  assert not a.report.exists(),'Refuse to overwrite prior audit/recovery report'
  f.write_text(text);entry['sha256']=sha(f);entry['bytes']=f.stat().st_size
  manifest.setdefault('postprocessing',[]).append({'operation':'music-banner-scale-0.8','script_sha256':sha(Path(__file__)),'file':f.name,'before_sha256':before,'after_sha256':entry['sha256']})
  a.manifest.write_text(json.dumps(manifest,indent=2)+'\n')
 a.report.parent.mkdir(parents=True,exist_ok=True);a.report.write_text(json.dumps(report,indent=2)+'\n');print('PASS music draw exact two-store override '+('applied' if a.apply else 'dry-run'))
if __name__=='__main__':main()

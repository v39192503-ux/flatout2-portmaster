#!/usr/bin/env python3
"""Guarded v065-to-v066 health-label revision; original game inputs stay read-only."""
import argparse,hashlib,json
from pathlib import Path
OLD='ed298390033d025e4f62f3faabdf9e30ea75ff6bce655aeb5200df3b44e771e1'
EXE='612c6c45d6e675b11751fedb3a11d7674fa381cda1921ec852073464c3d5ba20'
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--generated',required=True,type=Path);p.add_argument('--manifest',required=True,type=Path);p.add_argument('--report',required=True,type=Path);p.add_argument('--apply',action='store_true');a=p.parse_args()
 root=Path(__file__).resolve().parents[3];assert sha((root/'Files/FlatOut2.exe').read_bytes())==EXE
 m=json.loads(a.manifest.read_text());assert m['exe']['sha256']==EXE
 f=a.generated/'recomp_0368.c';before=f.read_bytes();s=before.decode();row=next(r for r in m['files'] if r['path']==f.name);assert row['sha256']==sha(before) and row['bytes']==len(before)
 start=s.index('L_004BFF91:\n')+len('L_004BFF91:\n');end=s.index('    ecx = MEM32(esp + 0x14); /* 0x004BFF91:',start)
 old=s[start:end];assert sha(old.encode())==OLD,'Unexpected prior label implementation'
 snippet=Path(__file__).with_name('draw.inc').read_text();assert 'FO2_HEALTH_PERCENT_V066' in snippet
 after=(s[:start]+snippet+s[end:]).encode()
 report={'operation':'health-label-v066-native-centering-size','file':f.name,'exe_sha256':EXE,'before_sha256':sha(before),'after_sha256':sha(after),'old_snippet_sha256':OLD,'new_snippet_sha256':sha(snippet.encode()),'applied':a.apply}
 assert not a.report.exists();a.report.parent.mkdir(parents=True,exist_ok=True)
 if a.apply:
  b=a.report.parent/'recomp_0368.c.before';assert not b.exists();b.write_bytes(before)
  b=a.report.parent/'generated-manifest.before.json';assert not b.exists();b.write_bytes(a.manifest.read_bytes())
  f.write_bytes(after);row.update(sha256=sha(after),bytes=len(after));m.setdefault('postprocessing',[]).append(report.copy());a.manifest.write_text(json.dumps(m,indent=2)+'\n')
 a.report.write_text(json.dumps(report,indent=2)+'\n');print('PASS health-label v066 '+('applied' if a.apply else 'dry-run'))
if __name__=='__main__':main()

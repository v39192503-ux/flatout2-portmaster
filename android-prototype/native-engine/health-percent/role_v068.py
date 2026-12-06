#!/usr/bin/env python3
"""Guarded v067-to-v068 role-specific health-label enlargement; original game inputs stay read-only."""
import argparse,hashlib,json
from pathlib import Path
OLD='89129ef5557fa7dd53fae14a56efc1a548c3681c48d019912ddca39fb185bf0b'
EXE='612c6c45d6e675b11751fedb3a11d7674fa381cda1921ec852073464c3d5ba20'
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--generated',required=True,type=Path);p.add_argument('--manifest',required=True,type=Path);p.add_argument('--report',required=True,type=Path);p.add_argument('--apply',action='store_true');a=p.parse_args()
 root=Path(__file__).resolve().parents[3];assert sha((root/'Files/FlatOut2.exe').read_bytes())==EXE
 m=json.loads(a.manifest.read_text());assert m['exe']['sha256']==EXE
 # Pin the reverse-argument distinction to real PE instructions and both callers.
 import struct
 pe=(root/'Files/FlatOut2.exe').read_bytes();nt=struct.unpack_from('<I',pe,60)[0];tab=nt+24+struct.unpack_from('<H',pe,nt+20)[0]
 def read(va,count):
  for j in range(struct.unpack_from('<H',pe,nt+6)[0]):
   vs,rva,size,raw=struct.unpack_from('<IIII',pe,tab+j*40+8)
   if rva+0x400000<=va and va+count<=rva+0x400000+size:return pe[raw+va-rva-0x400000:raw+va-rva-0x400000+count]
  raise AssertionError(hex(va))
 assert read(0x4BF7E6,2)==b'\x6a\x00' and read(0x4C0BAF,2)==b'\x6a\x01'
 assert 'PUSH32(esp, 0); /* 0x004BF7E6: push 0 */' in (a.generated/'recomp_0368.c').read_text()
 assert 'PUSH32(esp, 1); /* 0x004C0BAF: push 1 */' in (a.generated/'recomp_0369.c').read_text()

 f=a.generated/'recomp_0368.c';before=f.read_bytes();s=before.decode();row=next(r for r in m['files'] if r['path']==f.name);assert row['sha256']==sha(before) and row['bytes']==len(before)
 start=s.index('L_004BFF91:\n')+len('L_004BFF91:\n');end=s.index('    ecx = MEM32(esp + 0x14); /* 0x004BFF91:',start)
 old=s[start:end];assert sha(old.encode())==OLD,'Unexpected prior label implementation'
 snippet=Path(__file__).with_name('draw.inc').read_text();assert 'FO2_HEALTH_PERCENT_V068' in snippet
 after=(s[:start]+snippet+s[end:]).encode()
 report={'operation':'health-label-v068-role-sizes','file':f.name,'exe_sha256':EXE,'before_sha256':sha(before),'after_sha256':sha(after),'old_snippet_sha256':OLD,'new_snippet_sha256':sha(snippet.encode()),'applied':a.apply}
 assert not a.report.exists();a.report.parent.mkdir(parents=True,exist_ok=True)
 if a.apply:
  b=a.report.parent/'recomp_0368.c.before';assert not b.exists();b.write_bytes(before)
  b=a.report.parent/'generated-manifest.before.json';assert not b.exists();b.write_bytes(a.manifest.read_bytes())
  f.write_bytes(after);row.update(sha256=sha(after),bytes=len(after));m.setdefault('postprocessing',[]).append(report.copy());a.manifest.write_text(json.dumps(m,indent=2)+'\n')
 a.report.write_text(json.dumps(report,indent=2)+'\n');print('PASS health-label v068 '+('applied' if a.apply else 'dry-run'))
if __name__=='__main__':main()

#!/usr/bin/env python3
"""MIT; exact-EXE inner HUD background draw suppression."""
import argparse,hashlib,json,struct
from pathlib import Path
EXE_SHA='612c6c45d6e675b11751fedb3a11d7674fa381cda1921ec852073464c3d5ba20'
SITES=[('recomp_0368.c',0x4bf7a4,0x4b4bf0,20,'ai_damage_bar_name_bg'),('recomp_0368.c',0x4bf7d1,0x4b4bf0,20,'ai_damage_bar_face_bg_flat'),('recomp_0368.c',0x4bfb99,0x4b4bf0,20,'ai_damage_bar_bg'),('recomp_0369.c',0x4c0b89,0x4b4c50,12,'own derby ai_damage_bar_face_bg_flat')]
def sha(d):return hashlib.sha256(d).hexdigest()
def prepare(root,g,manifest):
 d=(root/'Files/FlatOut2.exe').read_bytes();assert sha(d)==EXE_SHA
 pe=struct.unpack_from('<I',d,60)[0];n=struct.unpack_from('<H',d,pe+6)[0];z=struct.unpack_from('<H',d,pe+20)[0]
 def read(va,count):
  for i in range(n):
   v,s,r=struct.unpack_from('<III',d,pe+24+z+40*i+12)
   if v+0x400000<=va and va+count<=v+0x400000+s:return d[r+va-v-0x400000:r+va-v-0x400000+count]
  raise AssertionError(hex(va))
 m=json.loads(manifest.read_text());assert m['exe']['sha256']==EXE_SHA
 changes=[]
 for name in dict.fromkeys(s[0] for s in SITES):
  f=g/name;b=f.read_bytes();e=next(x for x in m['files'] if x['path']==name);assert e['sha256']==sha(b)
  t=b.decode();edits=[]
  for _,va,callee,pop,label in (s for s in SITES if s[0]==name):
   op=b'\xe8'+struct.pack('<i',callee-va-5);assert read(va,5)==op
   old=f'RECOMP_CALL(sub_{callee:08X}); /* 0x{va:08X}: call 0x{callee:x} */'
   new=f'esp += {pop}; /* FO2 inner backdrop omitted: {label}; original draw 0x{va:08X} */'
   assert t.count(old)==1,(name,old)
   # Keep all argument preparation, x87 pops, UV swaps and following instructions.
   t=t.replace(old,new);edits.append(dict(va=hex(va),original_bytes=op.hex(),old=old,new=new,argument_cleanup=pop,texture=label))
  changes.append((f,b,t,e,edits))
 return m,changes

def main():
 p=argparse.ArgumentParser();p.add_argument('--generated',required=True,type=Path);p.add_argument('--manifest',required=True,type=Path);p.add_argument('--report',required=True,type=Path);p.add_argument('--apply',action='store_true');a=p.parse_args();root=Path(__file__).resolve().parents[3]
 m,changes=prepare(root,a.generated,a.manifest);assert not a.report.exists();a.report.parent.mkdir(parents=True,exist_ok=True)
 report=dict(exe_sha256=EXE_SHA,manifest_before_sha256=sha(a.manifest.read_bytes()),applied=a.apply,files=[])
 if a.apply:
  backup=a.report.parent/'generated-manifest.before.json';assert not backup.exists();backup.write_bytes(a.manifest.read_bytes())
 for f,b,t,e,edits in changes:
  report['files'].append(dict(file=f.name,before_sha256=sha(b),after_sha256=sha(t.encode()),edits=edits))
  if a.apply:
   backup=a.report.parent/(f.name+'.before');assert not backup.exists();backup.write_bytes(b);f.write_text(t);e.update(sha256=sha(t.encode()),bytes=len(t.encode()))
 if a.apply:
  m.setdefault('postprocessing',[]).append(dict(operation='inner-hud-backdrop-draw-suppression',script_sha256=sha(Path(__file__).read_bytes()),files=report['files']))
  a.manifest.write_text(json.dumps(m,indent=2)+'\n')
 a.report.write_text(json.dumps(report,indent=2)+'\n');print('PASS exact four inner HUD background calls '+('applied' if a.apply else 'dry-run'))
if __name__=='__main__':main()

#!/usr/bin/env python3
"""MIT; exact current-EXE decorative border missing-texture-path override."""
import argparse,hashlib,json,struct
from pathlib import Path
EXE_SHA='612c6c45d6e675b11751fedb3a11d7674fa381cda1921ec852073464c3d5ba20'
BRANCHES=[('004BB33A','004BB3F0','0f84b0000000'),('004BB40A','004BB4F4','0f84e4000000'),('004BB50A','004BB5B8','0f84a8000000')]
def sha(d):return hashlib.sha256(d).hexdigest()
def prepare(root,generated,manifest):
 d=(root/'Files/FlatOut2.exe').read_bytes();assert sha(d)==EXE_SHA
 pe=struct.unpack_from('<I',d,60)[0];n,z=struct.unpack_from('<H',d,pe+6)[0],struct.unpack_from('<H',d,pe+20)[0]
 def read(va,count):
  for i in range(n):
   v,s,r=struct.unpack_from('<III',d,pe+24+z+40*i+12)
   if v+0x400000<=va and va+count<=v+0x400000+s:return d[r+va-v-0x400000:r+va-v-0x400000+count]
  raise AssertionError(hex(va))
 m=json.loads(manifest.read_text());assert m['exe']['sha256']==EXE_SHA
 f=generated/'recomp_0363.c';before=f.read_bytes();entry=next(x for x in m['files'] if x['path']==f.name);assert entry['sha256']==sha(before)
 text=before.decode();edits=[]
 for addr,target,op in BRANCHES:
  assert read(int(addr,16),6).hex()==op
  old=f'if (TEST_Z(_flag_a, _flag_b)) goto L_{target}; /* 0x{addr}: je 0x{target.lower().lstrip("0")} */'
  new=f'goto L_{target}; /* FO2 decorative HUD borders disabled; original 0x{addr} missing-texture cleanup */'
  assert text.count(old)==1,(addr,old)
  text=text.replace(old,new);edits.append({'va':addr,'original_bytes':op,'old':old,'new':new})
 music=(generated/'recomp_0125.c').read_text();assert music.count('(float)fp_pop() * 0.8f;')==2
 return f,m,entry,before,text,edits

def main():
 p=argparse.ArgumentParser();p.add_argument('--generated',type=Path,required=True);p.add_argument('--manifest',type=Path,required=True);p.add_argument('--report',type=Path,required=True);p.add_argument('--apply',action='store_true');a=p.parse_args();root=Path(__file__).resolve().parents[3]
 f,m,e,b,t,edits=prepare(root,a.generated,a.manifest)
 report={'exe_sha256':EXE_SHA,'file':str(f),'before_sha256':sha(b),'after_sha256':sha(t.encode()),'edits':edits,'music_scale_preserved':True,'applied':a.apply}
 assert not a.report.exists(),'refuse existing report'
 if a.apply:
  backup=a.report.parent/(f.name+'.before');assert not backup.exists();backup.write_bytes(b)
  mb=a.report.parent/'generated-manifest.before.json';assert not mb.exists();mb.write_bytes(a.manifest.read_bytes())
  f.write_text(t);e.update(sha256=sha(f.read_bytes()),bytes=f.stat().st_size)
  m.setdefault('postprocessing',[]).append({'operation':'decorative-hud-border-cleanup-path','script_sha256':sha(Path(__file__).read_bytes()),'file':f.name,'before_sha256':sha(b),'after_sha256':e['sha256']})
  a.manifest.write_text(json.dumps(m,indent=2)+'\n')
 a.report.parent.mkdir(parents=True,exist_ok=True);a.report.write_text(json.dumps(report,indent=2)+'\n');print('PASS decorative HUD borders '+('applied' if a.apply else 'dry-run'))
if __name__=='__main__':main()

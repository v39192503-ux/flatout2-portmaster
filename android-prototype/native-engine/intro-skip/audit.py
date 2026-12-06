#!/usr/bin/env python3
"""Read-only source-byte and generated-hook proof for the current EXE."""
from pathlib import Path
import hashlib,json,struct
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'android-prototype/reports/v063/intro'
def main():
 d=(ROOT/'Files/FlatOut2.exe').read_bytes()
 assert len(d)==2990080
 assert hashlib.sha256(d).hexdigest()=='612c6c45d6e675b11751fedb3a11d7674fa381cda1921ec852073464c3d5ba20'
 p=struct.unpack_from('<I',d,60)[0];opt=p+24
 base=struct.unpack_from('<I',d,opt+28)[0];assert base==0x400000
 secs=[]
 for i in range(struct.unpack_from('<H',d,p+6)[0]):
  o=opt+struct.unpack_from('<H',d,p+20)[0]+i*40
  vs,v,rs,f=struct.unpack_from('<4I',d,o+8);secs.append((base+v,rs,f))
 def read(v,n):
  for a,s,f in secs:
   if a<=v and v+n<=a+s:return d[f+v-a:f+v-a+n]
  raise ValueError(hex(v))
 records=[]
 def check(v,b,meaning):
  assert read(v,len(b))==b,(hex(v),read(v,len(b)).hex(),b.hex())
  records.append(dict(va=hex(v),bytes=b.hex(),meaning=meaning))
 for v,t in [(0x677e84,'data/video/nvidia.avi'),(0x677e6c,'data/video/empire.avi'),(0x677e54,'data/video/bugbear.avi'),(0x677e38,'data/video/intro%c%c%c.avi')]:check(v,t.encode()+b'\0','boot filename/format')
 for v in (0x520bd9,0x520c17,0x520c55,0x520cad):check(v,b'\xe8'+struct.pack('<i',0x4c8f00-(v+5)),'boot call to AVI player')
 check(0x520bbe,bytes.fromhex('83fa020f95c3'),'language-dependent zero/one selector')
 check(0x520bd5,bytes.fromhex('8d5c1b67'),'selector becomes g or i')
 check(0x520c84,bytes.fromhex('6a6c0fbec36a6e50'),'sprintf character arguments g/i,n,l')
 for v in (0x520be0,0x520c1e,0x520c5c,0x520cb4):check(v,bytes.fromhex('741c'),'zero AVI return bypasses playback')
 gen=ROOT/'android-prototype/variant-build/local-split-generated/generated'
 player=(gen/'recomp_0379.c').read_text()
 assert 'RECOMP_HOOK(0x004C8F00u); { extern uint32_t g_recomp_skip_function;' in player
 assert 'esp += 16; RECOMP_RETURN();' in player
 runtime=(ROOT/'android-prototype/dependencies/pcrecomp-compatible/runtime/recomp32/recomp_types.h').read_text()
 assert 'PUSH32(esp, RECOMP_RETADDR); /* dummy return address */' in runtime
 patch=json.loads((Path(__file__).parent/'patch.json').read_text())
 host=ROOT/'research/native-alternative/flatout2-portmaster-309425a70954afb27c2fb39958369b51b924bfbe'
 for e in patch['edits']:assert (host/e['path']).read_text().count(e['old'])==1
 OUT.mkdir(parents=True,exist_ok=True)
 report=dict(result='pass',exe_sha256=hashlib.sha256(d).hexdigest(),checks=records,generated_player_sha256=hashlib.sha256((gen/'recomp_0379.c').read_bytes()).hexdigest(),skip_stack_adjustment=16,return_address_filter_rejected='direct recompiled calls use dummy RECOMP_RETADDR',scope='four boot-movie opens; copyright/title path retained; no installed UI claim')
 (OUT/'audit.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps(dict(result='pass',checks=len(records))))
if __name__=='__main__':main()

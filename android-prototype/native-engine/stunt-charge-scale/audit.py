#!/usr/bin/env python3
"""MIT. Read-only current EXE and actual bundled database binding audit."""
from pathlib import Path
import hashlib,json,struct,zlib
root=Path(__file__).resolve().parents[3];out=root/'android-prototype/reports/v068/charge'
d=(root/'Files/FlatOut2.exe').read_bytes();assert hashlib.sha256(d).hexdigest()=='612c6c45d6e675b11751fedb3a11d7674fa381cda1921ec852073464c3d5ba20'
pe=struct.unpack_from('<I',d,60)[0];ns=struct.unpack_from('<H',d,pe+6)[0];sz=struct.unpack_from('<H',d,pe+20)[0];secs=[]
for i in range(ns):
 o=pe+24+sz+40*i;vs,va,rs,r=struct.unpack_from('<IIII',d,o+8);secs.append((0x400000+va,rs,r))
def read(va,n):
 for a,s,r in secs:
  if a<=va and va+n<=a+s:return d[r+va-a:r+va-a+n]
 raise ValueError(hex(va))
checks={0x4b9bf7:'83bee804000002',0x4b9c00:'d905bcc58d00',0x4b9c12:'d905c0c58d00',0x4b9c2c:'e83f500000',0x4bec70:'8b442408',0x4bf162:'c21000'}
for va,b in checks.items():assert read(va,len(bytes.fromhex(b))).hex()==b,hex(va)
source=(root/'android-prototype/variant-build/local-split-generated/generated/recomp_0343.c').read_text()
f=open(root/'Files/fo2a.bfs','rb');f.seek(225928);db=zlib.decompress(f.read(92767));assert hashlib.sha256(db).hexdigest()=='8cb91fd5f709aa082847e5821b239648ef636aea7805cb5cc897db71dbd503d2'
bindings=[]
for field,s in [(0x8dc5bc,0x6738b8),(0x8dc5c4,0x6738a8),(0x8dc5cc,0x673894),(0x8dc5d4,0x67387c),(0x8dc5dc,0x673868),(0x8dc5e4,0x673854),(0x8dc5ec,0x673840),(0x8dc5f4,0x67382c)]:
 name=read(s,64).split(b'\0')[0].decode();assert f'= 0x{field:08X}u;' in source
 target=db.index(name.encode()+b'\0');rows=[]
 for off in range(0x4f000,0x50200):
  if off+struct.unpack_from('<I',db,off)[0]==target:
   typ,flags=struct.unpack_from('<II',db,off+4)
   if typ==0x809:rows.append({'offset':hex(off),'type':hex(typ),'flags':flags,'float2':list(struct.unpack_from('<ff',db,off+12))})
 assert rows,(name,'DB float2 record absent')
 bindings.append({'name':name,'guest':hex(field),'records':rows})
result={'exe_sha256':hashlib.sha256(d).hexdigest(),'database_sha256':hashlib.sha256(db).hexdigest(),'pe_checks':{hex(k):v for k,v in checks.items()},'bindings':bindings,'boundary':'004BEC70..004BF164; single ret16; sprite/rotated sprite/clipped sprite and numeric text included','gate':'Original caller HUD+4E8==2; original player/asset checks retained; no new subtype filter. Full subtype enumeration requires separate GameFlow audit.'}
(out/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print('PASS EXE/database charge bindings')

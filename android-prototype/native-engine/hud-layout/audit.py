#!/usr/bin/env python3
"""Read-only exact-EXE HUD anchor audit; does not extract game assets."""
from pathlib import Path
import struct,json,hashlib
ROOT=Path(__file__).resolve().parents[3]
EXE=ROOT/'Files/FlatOut2.exe'
def main():
 d=EXE.read_bytes();assert len(d)==2990080
 assert hashlib.sha256(d).hexdigest()=='612c6c45d6e675b11751fedb3a11d7674fa381cda1921ec852073464c3d5ba20'
 pe=struct.unpack_from('<I',d,60)[0];assert d[pe:pe+4]==b'PE\0\0'
 assert struct.unpack_from('<H',d,pe+4)[0]==0x14c
 ns=struct.unpack_from('<H',d,pe+6)[0];osz=struct.unpack_from('<H',d,pe+20)[0]
 base=struct.unpack_from('<I',d,pe+24+28)[0];assert base==0x400000
 secs=[]
 for i in range(ns):
  o=pe+24+osz+40*i;vs,va,rs,r=struct.unpack_from('<IIII',d,o+8);secs.append((base+va,rs,r))
 def read(va,n):
  for a,s,r in secs:
   if a<=va and va+n<=a+s:return d[r+va-a:r+va-a+n]
  raise ValueError(hex(va))
 checks={
  0x4b9a1f:('d8055cc58d00','DamageOffset X added to viewport origin for opponent group'),
  0x4b9a31:('d90560c58d00','DamageOffset Y added to viewport bottom for opponent group'),
  0x4b9ded:('e87e570000','opponent draw 4BF570 uses common parent anchor'),
  0x4b9e03:('e868570000','second/fading opponent draw uses same common anchor'),
  0x4b9e30:('d905b0c58d00','CrashOffset X loaded for separate hit-award group'),
  0x4b9e42:('d905b4c58d00','CrashOffset Y loaded for separate hit-award group'),
  0x4b9e62:('e859710000','hit-award draw 4C0FC0 receives translated common anchor'),
  0x460418:('d95c240c','music draw stores its local width/640 scale'),
  0x460426:('d95c2410','music draw stores its local height/480 scale'),
  0x4b9f0e:('83e0fe83c802','position title selects right alignment mode 2'),
  0x4ba042:('83e2fe83ca02','position numerals select right alignment mode 2'),
  0x4b9fab:('83e2fc','lap title selects left alignment mode 0'),
  0x4ba18e:('83e2fc','lap numeral selects left alignment mode 0'),
  0x54f2d3:('8b44245083e0038944','text draw masks horizontal alignment low two bits'),
  0x54f326:('83f802750bd9442448d8642420d95e44','mode 2 subtracts measured text width from supplied anchor'),
  0x4b9f01:('d90510c78d00','position title X loaded'),
  0x4ba067:('d90518c78d00','position value X loaded'),
  0x4b9b1e:('d80594c48d00','MeterOffset X added to received right anchor'),
  0x4b9b2c:('d90598c48d00','MeterOffset Y loaded before bottom-anchor addition'),
  0x4b9b41:('e85a430000','calls complete gauge group 0x4BDEA0'),
  0x4b9bb0:('d90564c68d00','RaceMapOffset X loaded'),
  0x4b9bce:('d90568c68d00','RaceMapOffset Y loaded'),
  0x4bdf53:('d9059cc48d00','needle center X relative to received gauge anchor'),
  0x4bdf76:('d905a0c48d00','needle center Y relative to received gauge anchor'),
  0x4bdfc4:('e8f7020000','gauge group calls nitro routine 0x4BE2C0'),
  0x4bdfe0:('d90534c58d00','speed text X relative offset'),
  0x4be638:('e843670000','nitro routine creates real particles with 0x4C4D80'),
 }
 results=[]
 for va,(expected,meaning) in checks.items():
  actual=read(va,len(bytes.fromhex(expected))).hex();assert actual==expected,(hex(va),expected,actual)
  results.append(dict(va=hex(va),bytes=actual,meaning=meaning))
 assert struct.unpack('<f',read(0x67dbe0,4))[0]==struct.unpack('<f',struct.pack('<f',1/480))[0]
 assert struct.unpack('<f',read(0x67dbe4,4))[0]==struct.unpack('<f',struct.pack('<f',1/640))[0]
 generated=ROOT/'android-prototype/variant-build/local-split-generated/generated'
 text=(generated/'recomp_0343.c').read_text()
 for name,target in [('MeterOffset',0x8dc494),('RaceMapOffset',0x8dc664),('DamageOffset',0x8dc55c),('CrashOffset',0x8dc5b0)]:
  # Constructor descriptors bind the named Setting.HUD fields to these float2 addresses.
  assert f'= 0x{target:08X}u;' in text
 result=dict(exe=str(EXE),bytes=len(d),sha256=hashlib.sha256(d).hexdigest(),checks=results,
  virtual_canvas=[640,480],writes=[{'va':'0x8dc55c','name':'Settings.HUD.DamageOffset[0]','value':190},
   {'va':'0x8dc5b0','name':'Settings.HUD.CrashOffset[0]','transform':'originalCrashX + 190 - originalDamageX'},
   {'va':'0x8dc498','name':'Settings.HUD.MeterOffset[1]','value':-386},
   {'va':'0x8dc668','name':'Settings.HUD.RaceMapOffset[1]','value':-380},{'va':'0x8dc710','name':'Settings.HUD.RacePositionTitleOffset[0]','transform':'originalTitleX + 640*56/932'},
   {'va':'0x8dc718','name':'Settings.HUD.RacePositionOffset[0]','transform':'originalValueX + 640*56/932'}],
  limits=['Code/coordinate audit only; not installed game visual evidence.',
   'Map target is its whole canvas anchor; actual track geometry inside it varies by track.',
   'Lap, background bars, derby, stunt and split-screen layouts remain unmodified.'])
 (Path(__file__).parent/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print('PASS exact EXE SHA256, PE32 section mapping, HUD anchor/call and text alignment bytes, virtual canvas constants')
if __name__=='__main__':main()

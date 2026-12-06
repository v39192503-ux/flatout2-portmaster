from pathlib import Path
import struct,hashlib,json,re
b=Path('Files/FlatOut2.exe').read_bytes();u16=lambda o:struct.unpack_from('<H',b,o)[0];u32=lambda o:struct.unpack_from('<I',b,o)[0]
p=u32(60);opt=p+24;base=u32(opt+28);st=opt+u16(p+20);sections=[]
for i in range(u16(p+6)):
 o=st+i*40;name=b[o:o+8].rstrip(b'\0').decode();vs,va,rs,off=struct.unpack_from('<4I',b,o+8);sections.append(dict(name=name,va=base+va,virtual_size=vs,raw_size=rs,raw_offset=off,flags=hex(u32(o+36))))
def loc(va):
 for s in sections:
  x=va-s['va']
  if 0<=x<max(s['virtual_size'],s['raw_size']):return s,x,s['raw_offset']+x if x<s['raw_size'] else None
 return None,None,None
def z(o):return b[o:b.index(0,o)].decode(errors='replace')
imports=[];rva,size=struct.unpack_from('<II',b,opt+104)
if rva:
 _,_,o=loc(base+rva)
 while any(b[o:o+20]):
  oft,_,_,nm,iat=struct.unpack_from('<5I',b,o);_,_,no=loc(base+nm);_,_,to=loc(base+(oft or iat));names=[];k=0
  while u32(to+k*4):
   v=u32(to+k*4)
   if v&0x80000000:n='#'+str(v&65535)
   else:_,_,no2=loc(base+v);n=z(no2+2)
   names.append(n);k+=1
  imports.append({'dll':z(no),'count':k,'iat':hex(base+iat),'names':names});o+=20
addresses={}
root=next(Path('research/native-alternative').glob('flatout2-portmaster-*'))
for f in (root/'config').glob('*.txt'):
 for l in f.read_text().splitlines():
  if l and not l.startswith('#'):
   for x in re.findall(r'0x[0-9A-Fa-f]+',l)[:1]:addresses.setdefault(int(x,16),[]).append(f.name)
for x in [0x8da61c,0x61a3a9,0x524260,0x5b06a0]:addresses.setdefault(x,[]).append('runtime-dependency')
checks=[]
for va,tags in sorted(addresses.items()):
 s,x,o=loc(va);checks.append({'va':hex(va),'tags':tags,'section':s['name'] if s else None,'file_offset':o,'bytes':b[o:o+32].hex(' ') if o is not None else None,'before':b[max(0,o-12):o].hex(' ') if o is not None else None})
r={'md5':hashlib.md5(b).hexdigest(),'sha256':hashlib.sha256(b).hexdigest(),'size':len(b),'machine':hex(u16(p+4)),'characteristics':hex(u16(p+22)),'timestamp':u32(p+8),'image_base':hex(base),'entry':hex(base+u32(opt+16)),'image_size':u32(opt+56),'dll_characteristics':hex(u16(opt+70)),'sections':sections,'directories':{str(i):list(struct.unpack_from('<II',b,opt+96+i*8)) for i in range(u32(opt+92))},'imports':imports,'address_checks':checks}
Path('android-prototype/variant-analysis/current-pe.json').write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps({k:v for k,v in r.items() if k not in ['imports','directories']},indent=2));print('IMPORTS',[(i['dll'],i['count']) for i in imports]);print('DIRS',r['directories'])
from collections import Counter
rr,rs=struct.unpack_from('<II',b,opt+96+5*8);_,_,ro=loc(base+rr);end=ro+rs;types=Counter();invalid=[];blocks=0
while ro<end:
 page,sz=struct.unpack_from('<II',b,ro)
 if sz<8 or sz%2 or ro+sz>end:raise ValueError('invalid relocation block')
 for k in range((sz-8)//2):
  w=u16(ro+8+2*k);t=w>>12;types[t]+=1
  if t and loc(base+page+(w&4095))[0] is None:invalid.append(hex(base+page+(w&4095)))
 ro+=sz;blocks+=1
_,_,to=loc(base+struct.unpack_from('<I',b,opt+96+9*8)[0]);tls=list(struct.unpack_from('<6I',b,to));callbacks=[]
if tls[3]:
 _,_,co=loc(tls[3])
 while u32(co):callbacks.append(hex(u32(co)));co+=4
r['relocation_analysis']={'blocks':blocks,'types':dict(types),'targets_outside_sections':invalid,'consumed_directory':ro==end};r['tls']={'directory':list(map(hex,tls)),'callbacks':callbacks}
_,_,eo=loc(base+u32(opt+16));r['entry_bytes']=b[eo:eo+64].hex(' ')
Path('android-prototype/variant-analysis/current-pe.json').write_text(json.dumps(r,indent=2)+'\n')
print('RELOCS',r['relocation_analysis']);print('TLS',r['tls']);print('ENTRY',r['entry_bytes'])
print('D3DX',[(i['dll'],i['names']) for i in imports if 'd3d' in i['dll'].lower()])

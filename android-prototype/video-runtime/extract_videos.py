"""Read-only BFS video extraction. Format reference: synopia/bfs2pack src/{bfs.h,unpack.cpp,huffman.cpp} (GPL-2.0-or-later).
This independent reader extracts AVI entries only into this task's private data folder.
"""
from pathlib import Path
import struct,zlib,json,hashlib
ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).resolve().parent/'private-game-videos'; OUT.mkdir(exist_ok=True)
records=[]
for p in [ROOT/'Files'/n for n in ['fo2a.bfs','fo2b.bfs','fo2c.bfs']]:
 with p.open('rb') as f:
  magic,a,b,dataoff,n,entries=struct.unpack('<4sHHIII',f.read(20)); assert magic==b'bfs1' and n<100000 and entries<10000
  f.seek(entries*8,1); base=f.tell()
  length,ot,os,ht,hc=struct.unpack('<IIIII',f.read(20))
  assert 20<=ot<=os<=ht<=hc<=length<dataoff
  f.seek(base+ot); offsets=list(struct.unpack('<'+'I'*((os-ot)//4),f.read(os-ot)))+[length-hc]
  sizes=struct.unpack('<'+'H'*((ht-os)//2),f.read(ht-os))
  tree=iter(struct.unpack('<'+'H'*((hc-ht)//2),f.read(hc-ht))); d={}
  def walk(k):
   v=next(tree)
   if 0x8000 < v <= 0x8100:d[k]=v&255
   else:walk(k*2+1);walk(k*2)
  walk(1)
  names=[]
  for i in range(len(offsets)-1):
   f.seek(base+hc+offsets[i]); packed=f.read(offsets[i+1]-offsets[i]); result=bytearray(); pat=1
   for byte in packed:
    for bit in range(8):
     pat=pat*2+((byte>>bit)&1)
     if pat in d:result.append(d[pat]);pat=1
   assert len(result)>=sizes[i]
   names.append(result[:sizes[i]].decode('latin1'))
  f.seek(base+length)
  for idx in range(n):
   typ,off,unpacked,packed,crc,di,fi=struct.unpack('<IIIIIHH',f.read(24))
   assert di<len(names) and fi<len(names) and off+packed<=p.stat().st_size
   name=names[di]+'/'+names[fi]
   if name.lower().endswith('.avi'):
    pos=f.tell();f.seek(off);raw=f.read(packed);f.seek(pos)
    buf=zlib.decompress(raw) if typ==5 else raw
    assert len(buf)==unpacked and buf[:4]==b'RIFF' and buf[8:12]==b'AVI '
    target=OUT/(p.stem+'-'+Path(name.replace('\\','/')).name); assert not target.exists() or target.read_bytes()==buf
    target.write_bytes(buf);record={'archive':p.name,'asset':name,'type':typ,'offset':off,'bytes':len(buf),'sha256':hashlib.sha256(buf).hexdigest(),'extracted':target.name};records.append(record);print(record,flush=True)
(Path(__file__).resolve().parent/'reports/video-assets.json').write_text(json.dumps(records,indent=2)+'\n')

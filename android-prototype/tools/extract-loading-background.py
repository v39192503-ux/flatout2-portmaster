"""Restore the personal launcher artwork from the exact read-only fo2a.bfs.
The output is proprietary game artwork: retain locally, outside Git/public exports.
"""
from pathlib import Path
import argparse,hashlib,struct,zlib
ARCHIVE_SHA='3a3273eec60d5bd1276ddd56b75a7a2afbcbc3296f598efa0da6e0452379aa92'
TGA_SHA='d289b24e1a8840e184d7ce9a867f4e56afc6e4f7690f1da1b9cc95e34fe94477'
PNG_SHA='92faf4bb871a8e867c293d6b6d09568e01925b43fb6c0486cb7e8e72b5279ede'
def chunk(name,data):return struct.pack('>I',len(data))+name+data+struct.pack('>I',zlib.crc32(name+data)&0xffffffff)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--archive',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 with a.archive.open('rb') as f:
  if hashlib.file_digest(f,'sha256').hexdigest()!=ARCHIVE_SHA:raise ValueError('Unsupported archive; inspect BFS directory before adding another identity')
  f.seek(200912940);tga=zlib.decompress(f.read(1254549))
 if hashlib.sha256(tga).hexdigest()!=TGA_SHA or len(tga)!=2359340:raise ValueError('Loading entry hash mismatch')
 if tga[:3]!=b'\0\0\x02' or tga[16]!=24 or tga[17]!=0:raise ValueError('Unexpected TGA format')
 width,height=struct.unpack_from('<HH',tga,12);scan=bytearray()
 for y in range(height):
  row=tga[18+(height-1-y)*width*3:18+(height-y)*width*3];scan.append(0)
  for i in range(0,len(row),3):scan.extend((row[i+2],row[i+1],row[i]))
 # Exact historical PNG used filter0 and zlib6. Check retained identity too.
 png=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',width,height,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(scan,6))+chunk(b'IEND',b'')
 if hashlib.sha256(png).hexdigest()!=PNG_SHA:raise ValueError('PNG differs from retained provenance; output not written')
 if a.output.exists():
  if a.output.read_bytes()!=png:raise ValueError('Refusing to overwrite unknown artwork')
 else:a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_bytes(png)
 print(f'Artwork matches pinned PNG: {len(png)} bytes SHA256 {PNG_SHA}')
if __name__=='__main__':main()

"""Decode actual read-only-extracted bg_main.avi through the genuine native VP3 API probe."""
from pathlib import Path
import ctypes,hashlib,json,struct,zlib,shutil,time
V=Path(__file__).resolve().parent
import sys
sys.path.insert(0,str(V.parents[1]/'tools'))
from test_workspace import acquire
lease=acquire('flatout2','video-vp3')
CACHE=lease.path;CACHE.mkdir(exist_ok=True)
for src in list((V/'build/libs').glob('*.so'))+[V/'build/probe_vp3.so']:shutil.copyfile(src,CACHE/src.name)
ctypes.CDLL(str(CACHE/'libavutil.so'),mode=ctypes.RTLD_GLOBAL)
ctypes.CDLL(str(CACHE/'libavcodec.so'),mode=ctypes.RTLD_GLOBAL)
api=ctypes.CDLL(str(CACHE/'probe_vp3.so'))
a=(ctypes.c_int*15)();assert api.fo2_probe_abi(a)==15
keys=['avcodec_version','avutil_version','codec_tag_offset','packet_data_offset','packet_size_offset','frame_data_offset','frame_linesize_offset','frame_extended_offset','frame_width_offset','frame_height_offset','frame_samples_offset','frame_format_offset','yuv420p','yuvj420p','padding']
abi=dict(zip(keys,a));print(abi,flush=True)
assert list(a)[2:]==[28,24,32,0,64,96,104,108,112,116,0,12,64]
assert api.fo2_probe_open(320,240)==0
raw=(V/'private-game-videos/fo2b-bg_main.avi').read_bytes();start=raw.find(b'movi')+4
out=(ctypes.c_uint8*(320*240*3//2))();frames=[];t=time.monotonic();saved={}
def png(yuv,target):
 w,h=320,240;y=yuv[:w*h];u=yuv[w*h:w*h*5//4];v=yuv[w*h*5//4:];rows=[]
 for row in range(h):
  rgb=bytearray([0])
  for col in range(w):
   yy=max(0,y[row*w+col]-16)*298;uu=u[(row//2)*(w//2)+col//2]-128;vv=v[(row//2)*(w//2)+col//2]-128
   for q in [yy+409*vv,yy-100*uu-208*vv,yy+516*uu]:rgb.append(max(0,min(255,(q+128)>>8)))
  rows.append(rgb)
 def chunk(tag,data):return struct.pack('>I',len(data))+tag+data+struct.pack('>I',zlib.crc32(tag+data)&0xffffffff)
 target.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(b''.join(rows)))+chunk(b'IEND',b''))
def chunks(lo,hi):
 p=lo
 while p+8<=hi:
  tag=raw[p:p+4];n=struct.unpack_from('<I',raw,p+4)[0];end=p+8+n
  if end>hi:break
  if tag==b'LIST':yield from chunks(p+12,end)
  elif tag in [b'00db',b'00dc']:yield raw[p+8:end]
  p=end+(n&1)
for i,data in enumerate(chunks(start,len(raw))):
 inp=ctypes.create_string_buffer(data);n=api.fo2_probe_decode(inp,len(data),out,len(out));assert n==len(out),(i,n)
 digest=hashlib.sha256(bytes(out)).hexdigest();frames.append(digest)
 if i in [0,150,300,600]:
  path=lease.evidence/('bg_main-frame%04d.png'%i);png(bytes(out),path);saved[str(i)]={'png':path.name,'yuv_sha256':digest}
 if i>=600:break
elapsed=time.monotonic()-t;api.fo2_probe_close()
r={'abi':abi,'frames_decoded':len(frames),'distinct_frame_hashes':len(set(frames)),'elapsed_seconds_including_four_python_png_conversions':elapsed,'source_avi_sha256':hashlib.sha256(raw).hexdigest(),'samples':saved,'all_frames_yuv_sha256':frames}
(lease.evidence/'vp3-decode-probe.json').write_text(json.dumps(r,indent=2)+'\n');print('PASS',len(frames),'frames',len(set(frames)),'distinct',elapsed,'seconds',flush=True)

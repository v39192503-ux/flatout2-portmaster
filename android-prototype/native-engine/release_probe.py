"""Real Bionic release dlopen/error/JNI checks; never enters game startup."""
import ctypes as c
import hashlib,json,os,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
ENGINE=ROOT/'android-prototype/build/native-local/libmain.so'
OUT=WORK=None
if len(sys.argv)>1:
 class Extension(c.Structure):
  _fields_=[('flags',c.c_uint64),('reserved_addr',c.c_void_p),('reserved_size',c.c_size_t),('relro_fd',c.c_int),('library_fd',c.c_int),('library_fd_offset',c.c_int64),('namespace',c.c_void_p)]
 loader=c.CDLL('libdl.so').android_dlopen_ext;loader.restype=c.c_void_p;loader.argtypes=[c.c_char_p,c.c_int,c.POINTER(Extension)]
 memfd=c.CDLL(None).memfd_create;memfd.restype=c.c_int;memfd.argtypes=[c.c_char_p,c.c_uint]
 libs=[]
 for path in [ROOT/'android-prototype/app/jniLibs/arm64-v8a/libc++_shared.so',ROOT/'android-prototype/app/jniLibs/arm64-v8a/libSDL2.so',ENGINE]:
  fd=memfd(path.name.encode(),0);os.write(fd,path.read_bytes());info=Extension(0x10,None,0,-1,fd,0,None);handle=loader(path.name.encode(),2|0x100,c.byref(info));assert handle,path;libs.append(c.CDLL(None,handle=handle));os.close(fd)
 lib=libs[-1]
 for name in ['nativeRenderedFrames','nativeControlMode']:
  fn=getattr(lib,'Java_flatout_com_GameActivity_'+name);fn.argtypes=[c.c_void_p,c.c_void_p];fn.restype=c.c_longlong if name=='nativeRenderedFrames' else c.c_int;assert fn(None,None)==0
 args=json.loads(sys.argv[1]);fn=lib.SDL_main;fn.restype=c.c_int;fn.argtypes=[c.c_int,c.POINTER(c.c_char_p)];values=(c.c_char_p*(len(args)+1))(*[a.encode()for a in args],None)
 print(json.dumps({'code':fn(len(args),values)}));raise SystemExit()
sys.path.insert(0,str(ROOT/'tools'))
from test_workspace import acquire
lease=acquire('flatout2','release-probe')
WORK=lease.path;OUT=lease.evidence
log=WORK/'must-not-create-logs'
cases=[(['fo2'],64),(['fo2','relative','--log-dir',str(log)],64)]
base=['fo2',str(WORK/'missing-game'),'--log-dir',str(log)]
for options,code in [([],66),(['--render','1280x576','--cap100'],66),(['--render','319x240'],64),(['--aa','fxaa'],66),(['--aa','MSAA'],64),(['--cpus','auto'],66),(['--cpus','0;id'],64),(['--cpus','0,0'],64),(['--videos=1'],66),(['--videos=0'],66)]:cases.append((base+options,code))
rows=[]
for argv,expected in cases:
 env=os.environ.copy();env.update(NFSU2_PROFILE='1-10',NFSU2_GPU_LOAD='1',NFSU2_GPU_PROBE='1',NFSU2_HANG_DUMP='1',FO2_PAD_TRACE='1')
 result=lease.run([sys.executable,'-P',__file__,json.dumps(argv)],capture_output=True,text=True,env=env,timeout=30)
 actual=json.loads(result.stdout).get('code')if result.returncode==0 else None
 rows.append({'argv':argv,'expected':expected,'actual':actual,'process_exit':result.returncode,'stdout':result.stdout,'stderr':result.stderr,'passed':result.returncode==0 and actual==expected})
report={'engine_sha256':hashlib.file_digest(ENGINE.open('rb'),'sha256').hexdigest(),'cases':rows,'no_log_directory_created':not log.exists(),'passed':all(r['passed']for r in rows)and not log.exists(),'scope':'Actual Bionic memfd dlopen of release libmain and packaged SDL/libc++, JNI initial state and SDL_main startup error validation. Host/game/Activity not started; no graphical/gameplay/lifecycle acceptance.'}
(OUT/'runtime-probe.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'passed':report['passed'],'cases':len(rows)}));raise SystemExit(0 if report['passed']else 1)

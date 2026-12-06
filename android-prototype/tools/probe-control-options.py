"""Actual new JNI bootstrap and SDL_main option error gates; never enters game."""
import argparse
import ctypes as c,hashlib,json,os,subprocess,sys,shutil
from pathlib import Path
parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--report-dir',type=Path);options=parser.parse_args()
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root.parent/'tools'))
from test_workspace import acquire
lease=acquire('flatout2','control-options')
out=options.report_dir or lease.evidence;out.mkdir(parents=True,exist_ok=True);cache=lease.path/'libs';cache.mkdir()
for source in [root/'app/jniLibs/arm64-v8a/libmain.so', root/'app/jniLibs/arm64-v8a/libSDL2.so', root/'app/jniLibs/arm64-v8a/libavcodec.so', root/'app/jniLibs/arm64-v8a/libavutil.so', root/'local-toolchain/ndk29-target/sysroot/usr/lib/aarch64-linux-android/libc++_shared.so']:
 shutil.copy2(source,cache/source.name)
assert hashlib.sha256((cache/'libmain.so').read_bytes()).hexdigest()==hashlib.sha256((root/'app/jniLibs/arm64-v8a/libmain.so').read_bytes()).hexdigest()
child='''import ctypes as c,json,sys
from pathlib import Path
p=Path(sys.argv[1]);c.CDLL(str(p/'libc++_shared.so'),mode=c.RTLD_GLOBAL);c.CDLL(str(p/'libSDL2.so'),mode=c.RTLD_GLOBAL);m=c.CDLL(str(p/'libmain.so'))
mode=m.Java_flatout_com_GameActivity_nativeControlMode;mode.argtypes=[c.c_void_p,c.c_void_p];mode.restype=c.c_int
frames=m.Java_flatout_com_GameActivity_nativeRenderedFrames;frames.argtypes=[c.c_void_p,c.c_void_p];frames.restype=c.c_longlong
assert mode(None,None)==0 and frames(None,None)==0
f=m.SDL_main;f.argtypes=[c.c_int,c.POINTER(c.c_char_p)];f.restype=c.c_int
a=json.loads(sys.argv[2]);v=(c.c_char_p*(len(a)+1))(*[x.encode()for x in a],None);print(json.dumps({'code':f(len(a),v),'initial_mode':0,'initial_frames':0}))
'''
valid=['640x480','1600x700','1540x693','1596x684','2688x1216','4096x2048','600x480','1280x576']
invalid=['','319x240','320x239','700x1600','4097x1000','4096x2160','1600X720','1600x720tail','1600x0','-1x480','999999999999999999999x480','1600x720 ',' 1600x720']
cases=[(['--render',s,'--cap100'],66)for s in valid]+[(['--render',s,'--cap100'],64)for s in invalid]+[(['--cap30'],66),(['--cap60'],66),(['--cap100'],66),(['--cap144'],64)]
cases += [(['--aa',aa],code) for aa,code in [('off',66),('fxaa',66),('MSAA',64),('',64),('fxaa;bad',64)]]+ [(['--aa'],64)]
cases += [(['--cpus',v],code) for v,code in [('auto',66),('0',66),('0,1',66),('0-7',66),('',64),('0,0',64),('-1',64),('1024',64),('0;id',64),('AUTO',64)]]+ [(['--cpus'],64)]
env=os.environ.copy();env['LD_LIBRARY_PATH']=str(cache);rows=[]
for extra,expected in cases:
 argv=['fo2',str(lease.path/'nonexistent-game'),'--log-dir',str(lease.path/'logs'),*extra]
 r=lease.run([sys.executable,'-P','-c',child,str(cache),json.dumps(argv)],env=env,capture_output=True,text=True,timeout=30)
 result=json.loads(r.stdout)if r.returncode==0 else {};ok=r.returncode==0 and result.get('code')==expected
 rows.append({'options':extra,'expected':expected,'exit':r.returncode,'result':result,'passed':ok,'stderr':r.stderr})
report={'cases':rows,'all_passed':all(x['passed']for x in rows),'scope':'Actual Bionic new main JNI getters and option validation in isolated children. Each valid option case stops at missing private game path before SDL/video/guest startup. Not gameplay or frame-rate verification.'}
(out/'native-control-options.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'cases':len(rows),'all_passed':report['all_passed']}));raise SystemExit(0 if report['all_passed']else 1)

"""Load the actual engine in isolated children and exercise pre-host errors only."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--engine',type=Path,required=True)
parser.add_argument('--report',type=Path,required=True)
args=parser.parse_args()
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root.parent/'tools'))
from test_workspace import acquire
lease=acquire('flatout2','engine-errors')
private=lease.path/'libs'
private.mkdir(exist_ok=True)
sources={'libmain.so':args.engine,
         'libSDL2.so':root/'app/jniLibs/arm64-v8a/libSDL2.so',
         'libavcodec.so':root/'app/jniLibs/arm64-v8a/libavcodec.so',
         'libavutil.so':root/'app/jniLibs/arm64-v8a/libavutil.so',
         'libc++_shared.so':root/'local-toolchain/ndk29-target/sysroot/usr/lib/aarch64-linux-android/libc++_shared.so'}
hashes={}
for name,source in sources.items():
    data=source.read_bytes();target=private/name;target.write_bytes(data)
    hashes[name]=hashlib.sha256(data).hexdigest()
    assert hashlib.file_digest(target.open('rb'),'sha256').hexdigest()==hashes[name]
work=lease.path/'work';work.mkdir(exist_ok=True)
empty=work/'empty-game';empty.mkdir(exist_ok=True)
blocked=work/'logs-path-is-a-file'
if blocked.exists() and blocked.read_text()!='owned native error probe\n':
    raise RuntimeError('Do not overwrite an unknown existing probe file')
blocked.write_text('owned native error probe\n')
cases=[(['fo2'],64),(['fo2','relative','--log-dir',str(work/'logs')],64),
       (['fo2',str(work/'nonexistent-game'),'--log-dir',str(work/'logs')],66),
       (['fo2',str(empty),'--log-dir',str(blocked)],73)]
child_code='''import ctypes,json,sys
from pathlib import Path
p=Path(sys.argv[1]);args=json.loads(sys.argv[2])
ctypes.CDLL(str(p/'libc++_shared.so'),mode=ctypes.RTLD_GLOBAL)
ctypes.CDLL(str(p/'libSDL2.so'),mode=ctypes.RTLD_GLOBAL)
lib=ctypes.CDLL(str(p/'libmain.so'));fn=lib.SDL_main
fn.restype=ctypes.c_int;fn.argtypes=[ctypes.c_int,ctypes.POINTER(ctypes.c_char_p)]
values=(ctypes.c_char_p*(len(args)+1))(*[v.encode() for v in args],None)
print(json.dumps({'SDL_main_return':fn(len(args),values)}),flush=True)
'''
rows=[]
env=os.environ.copy();env['LD_LIBRARY_PATH']=str(private)
for argv,expected in cases:
    result=lease.run([sys.executable,'-P','-c',child_code,str(private),json.dumps(argv)],env=env,capture_output=True,text=True,timeout=30)
    actual=json.loads(result.stdout)['SDL_main_return'] if result.returncode==0 else None
    rows.append({'arguments':argv,'process_exit':result.returncode,'expected':expected,'actual':actual,
                 'stdout':result.stdout,'stderr':result.stderr,'passed':result.returncode==0 and actual==expected})
report={'library_sha256':hashes,'cases':rows,'all_passed':all(r['passed'] for r in rows),
        'scope':'Real Bionic dlopen and SDL_main validation in isolated DevKit children; all cases return before fo2_game_main. No Activity, game, APK installation or game process-stop test.'}
args.report.write_text(json.dumps(report,indent=2))
print(json.dumps({'all_passed':report['all_passed'],'cases':len(rows),'game_started':False}))
raise SystemExit(0 if report['all_passed'] else 1)

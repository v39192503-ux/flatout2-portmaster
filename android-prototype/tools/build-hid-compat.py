"""Compile SDL2's unchanged disabled-HID JNI branch missing from its OFF build."""
from pathlib import Path
import ctypes
import hashlib
import json
import os
import subprocess
import tarfile

root=Path(__file__).resolve().parents[1]
tool=Path('/data/user/0/io.hezeai.devkitjobs.preview/cache/flatout2-local-toolchain-20261115')
source=root/'local-toolchain/SDL2-2.32.10/src/hidapi/android/hid.cpp'
archive=root/'local-toolchain/SDL2-2.32.10.tar.gz'
with tarfile.open(archive) as tar:
    original=tar.extractfile('SDL2-2.32.10/src/hidapi/android/hid.cpp').read()
assert source.read_bytes()==original, 'Original SDL source must remain unchanged'
out=root/'build/hid-compat';out.mkdir(exist_ok=True)
env=os.environ.copy();env['LD_LIBRARY_PATH']=str(tool/'lib');env['TMPDIR']=str(out)
library=out/'libSDLhidcompat.so'
command=[str(tool/'bin/clang'),'--driver-mode=g++','--target=aarch64-linux-android29',
         '--sysroot='+str(root/'local-toolchain/ndk29-target/sysroot'),
         '-resource-dir='+str(tool/'runtime/clang'),'--ld-path='+str(tool/'bin/ld.lld'),
         '-L'+str(tool/'runtime/sysroot/usr/lib'),'-fno-termux-rpath','-fno-rtlib-add-rpath',
         '-std=c++17','-O2','-fPIC','-shared','-nostdlib++','-DSDL_HIDAPI_DISABLED=1',
         '-I'+str(root/'local-toolchain/SDL2-2.32.10/include'),str(source),
         '-Wl,-z,defs','-Wl,-z,max-page-size=16384','-Wl,-soname,libSDLhidcompat.so',
         '-o',str(library)]
result=subprocess.run(command,env=env,capture_output=True,text=True)
(out/'compiler.log').write_text(result.stdout+result.stderr)
if result.returncode:raise SystemExit(result.stderr)
dst=root/'app/jniLibs/arm64-v8a/libSDLhidcompat.so'
if dst.exists() and dst.read_bytes()!=library.read_bytes():
    raise RuntimeError('Do not overwrite an unknown existing compatibility library')
dst.write_bytes(library.read_bytes())
private=tool/'hid-compat';private.mkdir(exist_ok=True)
(private/library.name).write_bytes(library.read_bytes())
lib=ctypes.CDLL(str(private/library.name))
prefix='Java_org_libsdl_app_HIDDeviceManager_'
for name in ['HIDDeviceRegisterCallback','HIDDeviceReleaseCallback']:
    function=getattr(lib,prefix+name);function.restype=None
    function.argtypes=[ctypes.c_void_p,ctypes.c_void_p]
    # The unchanged disabled branch ignores both JNI arguments.
    function(None,None)
dynamic=subprocess.check_output(['readelf','-d',str(library)],text=True)
assert '(RUNPATH)' not in dynamic and '(RPATH)' not in dynamic
record={'source':str(source.relative_to(root)),'source_sha256':hashlib.sha256(original).hexdigest(),
        'source_modified':False,'SDL_version':'2.32.10','SDL_HIDAPI_DISABLED':True,
        'command':command,'exit':result.returncode,'library_sha256':hashlib.sha256(library.read_bytes()).hexdigest(),
        'bytes':library.stat().st_size,'real_dlopen_and_disabled_register_release_calls':'passed',
        'scope':'Official disabled raw-HID JNI compatibility; Android InputManager gamepads remain enabled. Not an Activity/game test.',
        'dynamic':dynamic}
(out/'provenance-and-probe.json').write_text(json.dumps(record,indent=2))
print(json.dumps({'bytes':record['bytes'],'sha256':record['library_sha256'],'probe':'passed'}))

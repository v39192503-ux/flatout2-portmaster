"""Run exact compiled helper against native Android system GLES, EGL pbuffer."""
import ctypes as c
import json
import os
import subprocess
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=next(p for p in HERE.parents if (p/'tools/test_workspace.py').is_file())
if 'FO2_GLES_LOCK_FD' not in os.environ:
 sys.path.insert(0,str(ROOT/'tools'))
 from test_workspace import acquire
 lease=acquire('flatout2','gles-probe')
 os.environ['FO2_GLES_LOCK_FD']=str(lease.pass_fds[0])
 os.environ['FO2_GLES_EVIDENCE']=str(lease.evidence)
fd_lock=int(os.environ['FO2_GLES_LOCK_FD'])
EVIDENCE=Path(os.environ['FO2_GLES_EVIDENCE'])
if len(sys.argv)==1:
    rows=[]
    for mode in ('enabled','disabled'):
        result=subprocess.run([sys.executable,str(Path(__file__).resolve()),mode],capture_output=True,text=True,pass_fds=(fd_lock,))
        rows.append(dict(mode=mode,returncode=result.returncode,stdout=result.stdout,stderr=result.stderr))
    report=dict(scope='Exact C++ helper with real system GLES/EGL pbuffer; test proc resolver delegates to eglGetProcAddress; no Activity/game testing',results=rows,passed=all(r['returncode']==0 for r in rows))
    (EVIDENCE/'system-gles-probe.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2));raise SystemExit(0 if report['passed'] else 1)

e=c.CDLL('libEGL.so');g=c.CDLL('libGLESv2.so');P=c.c_void_p;I=c.c_int;U=c.c_uint
def fn(lib,name,result,args):
    f=getattr(lib,name);f.restype=result;f.argtypes=args;return f
display=fn(e,'eglGetDisplay',P,[P])(None)
assert fn(e,'eglInitialize',U,[P,c.POINTER(I),c.POINTER(I)])(display,c.byref(I()),c.byref(I()))
attributes=(I*15)(0x3024,8,0x3023,8,0x3022,8,0x3021,8,0x3033,1,0x3040,0x40,0x3038,0,0)
config=P();count=I()
assert fn(e,'eglChooseConfig',U,[P,c.POINTER(I),c.POINTER(P),I,c.POINTER(I)])(display,attributes,c.byref(config),1,c.byref(count)) and count.value
assert fn(e,'eglBindAPI',U,[U])(0x30a0)
context=fn(e,'eglCreateContext',P,[P,P,P,c.POINTER(I)])(display,config,None,(I*3)(0x3098,3,0x3038))
surface=fn(e,'eglCreatePbufferSurface',P,[P,P,c.POINTER(I)])(display,config,(I*5)(0x3057,32,0x3056,16,0x3038))
make=fn(e,'eglMakeCurrent',U,[P,P,P,P]);assert context and surface and make(display,surface,surface,context)
print('GL',fn(g,'glGetString',c.c_char_p,[U])(0x1f02).decode(),flush=True)
# Shared storage is non-executable in the app linker namespace. Load the exact
# built bytes through Android's library-fd API; no copied installed/shared tool.
class Extension(c.Structure):
    _fields_=[('flags',c.c_uint64),('reserved_addr',P),('reserved_size',c.c_size_t),('relro_fd',I),('library_fd',I),('library_fd_offset',c.c_int64),('namespace',P)]
libc=c.CDLL(None);fd=fn(libc,'memfd_create',I,[c.c_char_p,U])(b'fo2-persistent-probe',0);assert fd>=0
with os.fdopen(os.dup(fd),'wb') as stream:stream.write((HERE/'probe.so').read_bytes())
info=Extension(0x10,None,0,-1,fd,0,None)
handle=fn(c.CDLL('libdl.so'),'android_dlopen_ext',P,[c.c_char_p,I,c.POINTER(Extension)])(b'libfo2-persistent-probe.so',2,c.byref(info));assert handle
lib=c.CDLL(None,handle=handle);run=fn(lib,'run_probe',I,[I]);mode=sys.argv[1];assert run(mode=='disabled')==(2 if mode=='disabled' else 1)
os.close(fd)
assert make(display,None,None,None)
assert fn(e,'eglDestroySurface',U,[P,P])(display,surface)
assert fn(e,'eglDestroyContext',U,[P,P])(display,context)
assert fn(e,'eglTerminate',U,[P])(display)

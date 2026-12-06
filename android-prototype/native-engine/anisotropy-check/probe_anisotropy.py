"""Actual native DevKit EGL pbuffer texture AF parameter test; not a game/UI test."""
import ctypes as c
import json
import math
from pathlib import Path

out={'scope':'Native Android DevKit 16x16 EGL pbuffer; real system GLES texture parameter readback; no Activity or gameplay'}
e=c.CDLL('libEGL.so');g=c.CDLL('libGLESv2.so');P=c.c_void_p;I=c.c_int;U=c.c_uint;F=c.c_float

def fn(lib,name,result,args):
    f=getattr(lib,name);f.restype=result;f.argtypes=args;return f
get_display=fn(e,'eglGetDisplay',P,[P]);initialize=fn(e,'eglInitialize',U,[P,c.POINTER(I),c.POINTER(I)]);choose=fn(e,'eglChooseConfig',U,[P,c.POINTER(I),c.POINTER(P),I,c.POINTER(I)]);bind=fn(e,'eglBindAPI',U,[U]);create=fn(e,'eglCreateContext',P,[P,P,P,c.POINTER(I)]);pbuffer=fn(e,'eglCreatePbufferSurface',P,[P,P,c.POINTER(I)]);make=fn(e,'eglMakeCurrent',U,[P,P,P,P]);gl_string=fn(g,'glGetString',c.c_char_p,[U]);gl_error=fn(g,'glGetError',U,[])
display=get_display(None);ctx=surface=None;textures=(U*2)();major=I();minor=I()
try:
    assert initialize(display,c.byref(major),c.byref(minor)),'EGL initialization failed'
    attributes=(I*17)(0x3024,8,0x3023,8,0x3022,8,0x3021,8,0x3033,1,0x3040,4,0x3038,0,0,0,0);config=P();count=I()
    assert choose(display,attributes,c.byref(config),1,c.byref(count)) and count.value,'No pbuffer config'
    assert bind(0x30a0)
    ctx=create(display,config,None,(I*3)(0x3098,2,0x3038));surface=pbuffer(display,config,(I*5)(0x3057,16,0x3056,16,0x3038))
    assert ctx and surface and make(display,surface,surface,ctx),'Context creation failed'
    out.update(gl_vendor=gl_string(0x1f00).decode(),gl_renderer=gl_string(0x1f01).decode(),gl_version=gl_string(0x1f02).decode())
    extensions=gl_string(0x1f03).decode().split();out['extension_present']='GL_EXT_texture_filter_anisotropic'in extensions
    assert out['extension_present'],'Anisotropy extension unavailable on this context'
    maximum=F();fn(g,'glGetFloatv',None,[U,c.POINTER(F)])(0x84ff,c.byref(maximum));assert gl_error()==0 and math.isfinite(maximum.value)and maximum.value>=1
    out['maximum_anisotropy']=maximum.value
    fn(g,'glGenTextures',None,[I,c.POINTER(U)])(2,textures);bind_tex=fn(g,'glBindTexture',None,[U,U]);set_param=fn(g,'glTexParameterf',None,[U,U,F]);get_param=fn(g,'glGetTexParameterfv',None,[U,U,c.POINTER(F)]);rows=[]
    for index,target in enumerate((0x0de1,0x8513)):
        bind_tex(target,textures[index]);assert gl_error()==0
        for requested in (1,2,4,8,16):
            effective=min(float(requested),maximum.value);set_param(target,0x84fe,effective);actual=F();get_param(target,0x84fe,c.byref(actual));error=gl_error();ok=error==0 and abs(actual.value-effective)<.001
            rows.append({'target':'2D'if target==0x0de1 else'cube','requested':requested,'clamped':effective,'readback':actual.value,'gl_error':error,'passed':ok});assert ok,rows[-1]
    out['texture_parameter_tests']=rows;out['passed']=True
except Exception as error:
    out['passed']=False;out['error']=str(error)
finally:
    if ctx and surface:
        fn(g,'glDeleteTextures',None,[I,c.POINTER(U)])(2,textures)
        make(display,None,None,None)
    if surface:fn(e,'eglDestroySurface',U,[P,P])(display,surface)
    if ctx:fn(e,'eglDestroyContext',U,[P,P])(display,ctx)
    if display:fn(e,'eglTerminate',U,[P])(display)
Path(__file__).with_name('system-gles-af-probe.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2));raise SystemExit(0 if out['passed'] else 1)

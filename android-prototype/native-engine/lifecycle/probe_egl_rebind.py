"""Small native-phone EGL resource-preservation proof; not SDL/Activity testing."""
import ctypes as c
import hashlib
import json
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
import sys
sys.path.insert(0,str(ROOT/'tools'))
from test_workspace import acquire
lease=acquire('flatout2','lifecycle-egl')
OUT = lease.evidence
E = c.CDLL('libEGL.so')
G = c.CDLL('libGLESv2.so')
P, I, U, B = c.c_void_p, c.c_int, c.c_uint, c.c_ubyte

def fn(lib, name, result, args):
    call = getattr(lib, name)
    call.restype, call.argtypes = result, args
    return call

get_error = fn(E, 'eglGetError', U, [])
gl_error = fn(G, 'glGetError', U, [])
make = fn(E, 'eglMakeCurrent', U, [P, P, P, P])
destroy_surface = fn(E, 'eglDestroySurface', U, [P, P])
destroy_context = fn(E, 'eglDestroyContext', U, [P, P])
parked, resume, finished = threading.Event(), threading.Event(), threading.Event()
report = dict(scope='Actual Android system EGL/GLES worker context detached and rebound across replacement pbuffer surfaces; not SDLActivity/game Home/resume testing',
              cycles_requested=20, cycles=[], passed=False, gl_errors=[], egl_errors=[], source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
state = {}

def egl_ok(label):
    value = get_error()
    report['egl_errors'].append(dict(operation=label, error=value))
    assert value == 0x3000, (label, hex(value))

def gl_ok(label):
    value = gl_error()
    report['gl_errors'].append(dict(operation=label, error=value))
    assert value == 0, (label, hex(value))

def create_surface(display, config, size):
    surface = fn(E, 'eglCreatePbufferSurface', P, [P, P, c.POINTER(I)])(
        display, config, (I * 5)(0x3057, size, 0x3056, size, 0x3038))
    assert surface, 'eglCreatePbufferSurface'
    egl_ok('main create pbuffer ' + str(size))
    return surface

display = fn(E, 'eglGetDisplay', P, [P])(None)
assert display
major, minor = I(), I()
assert fn(E, 'eglInitialize', U, [P, c.POINTER(I), c.POINTER(I)])(display, c.byref(major), c.byref(minor))
egl_ok('main initialize')
report['egl_version'] = [major.value, minor.value]
attrs = (I * 15)(0x3024, 8, 0x3023, 8, 0x3022, 8, 0x3021, 8, 0x3033, 1, 0x3040, 0x40, 0x3038, 0, 0)
config, count = P(), I()
assert fn(E, 'eglChooseConfig', U, [P, c.POINTER(I), c.POINTER(P), I, c.POINTER(I)])(display, attrs, c.byref(config), 1, c.byref(count)) and count.value
egl_ok('main choose config')
state['surface'] = create_surface(display, config, 8)

def worker():
    context = None
    current = False
    try:
        assert fn(E, 'eglBindAPI', U, [U])(0x30a0)
        context = fn(E, 'eglCreateContext', P, [P, P, P, c.POINTER(I)])(display, config, None, (I * 3)(0x3098, 3, 0x3038))
        assert context
        egl_ok('worker create context')
        assert make(display, state['surface'], state['surface'], context)
        current = True
        egl_ok('worker initial bind')
        report['gl_version'] = fn(G, 'glGetString', c.c_char_p, [U])(0x1f02).decode()
        report['renderer'] = fn(G, 'glGetString', c.c_char_p, [U])(0x1f01).decode()
        tex, fbo, buffer = U(), U(), U()
        gen_tex = fn(G, 'glGenTextures', None, [I, c.POINTER(U)])
        bind_tex = fn(G, 'glBindTexture', None, [U, U])
        gen_tex(1, c.byref(tex)); bind_tex(0x0de1, tex.value)
        fn(G, 'glTexParameteri', None, [U, U, I])(0x0de1, 0x2801, 0x2600)
        fn(G, 'glTexImage2D', None, [U, I, I, I, I, I, U, U, P])(0x0de1, 0, 0x1908, 16, 16, 0, 0x1908, 0x1401, None)
        fn(G, 'glGenFramebuffers', None, [I, c.POINTER(U)])(1, c.byref(fbo))
        bind_fbo = fn(G, 'glBindFramebuffer', None, [U, U])
        bind_fbo(0x8d40, fbo.value)
        fn(G, 'glFramebufferTexture2D', None, [U, U, U, U, I])(0x8d40, 0x8ce0, 0x0de1, tex.value, 0)
        status = fn(G, 'glCheckFramebufferStatus', U, [U])
        assert status(0x8d40) == 0x8cd5
        fn(G, 'glClearColor', None, [c.c_float] * 4)(17/255, 83/255, 191/255, 1)
        fn(G, 'glClear', None, [U])(0x4000)
        fn(G, 'glGenBuffers', None, [I, c.POINTER(U)])(1, c.byref(buffer))
        bind_buffer = fn(G, 'glBindBuffer', None, [U, U])
        bind_buffer(0x8892, buffer.value)
        pattern = bytes((n * 31 + 7) & 255 for n in range(256))
        data = (B * len(pattern)).from_buffer_copy(pattern)
        fn(G, 'glBufferData', None, [U, c.c_ssize_t, P, U])(0x8892, len(pattern), data, 0x88e4)
        fn(G, 'glFinish', None, [])()
        gl_ok('worker allocate/clear/upload')
        report['resource_names'] = dict(texture=tex.value, framebuffer=fbo.value, buffer=buffer.value)
        def validate():
            for name, ident in [('glIsTexture', tex), ('glIsFramebuffer', fbo), ('glIsBuffer', buffer)]:
                assert fn(G, name, B, [U])(ident.value), name
            bind_fbo(0x8d40, fbo.value)
            assert status(0x8d40) == 0x8cd5
            pixels = (B * 4)()
            fn(G, 'glReadPixels', None, [I, I, I, I, U, U, P])(7, 7, 1, 1, 0x1908, 0x1401, pixels)
            assert bytes(pixels) == bytes([17, 83, 191, 255]), list(pixels)
            bind_buffer(0x8892, buffer.value)
            address = fn(G, 'glMapBufferRange', P, [U, c.c_ssize_t, c.c_ssize_t, U])(0x8892, 0, len(pattern), 1)
            assert address
            actual = c.string_at(address, len(pattern))
            assert fn(G, 'glUnmapBuffer', B, [U])(0x8892)
            assert actual == pattern
            return dict(pixel=list(pixels), buffer_sha256=hashlib.sha256(actual).hexdigest(), resources_alive=True)
        report['initial'] = validate(); gl_ok('worker initial validate')
        for cycle in range(20):
            # No work remains in flight when the context is released. The main
            # thread never accesses worker GL resources or destroys its context.
            fn(G, 'glFinish', None, [])()
            assert make(display, None, None, None)
            current = False
            egl_ok('worker detach ' + str(cycle))
            parked.set()
            assert resume.wait(10), 'main surface replacement timeout'
            resume.clear()
            assert not state.get('main_error'), state.get('main_error')
            assert make(display, state['surface'], state['surface'], context)
            current = True
            egl_ok('worker rebind ' + str(cycle))
            result = validate(); result['cycle'] = cycle + 1
            gl_ok('worker validate ' + str(cycle))
            report['cycles'].append(result)
        fn(G, 'glDeleteBuffers', None, [I, c.POINTER(U)])(1, c.byref(buffer))
        fn(G, 'glDeleteFramebuffers', None, [I, c.POINTER(U)])(1, c.byref(fbo))
        fn(G, 'glDeleteTextures', None, [I, c.POINTER(U)])(1, c.byref(tex))
        gl_ok('worker cleanup')
    except BaseException as problem:
        state['worker_error'] = repr(problem)
        parked.set()
    finally:
        try:
            if current:
                assert make(display, None, None, None)
                egl_ok('worker final detach')
            if context:
                assert destroy_context(display, context)
                egl_ok('worker destroy context')
        except BaseException as problem:
            state['cleanup_error'] = repr(problem)
        finished.set()

start = time.monotonic()
thread = threading.Thread(target=worker, name='fo2-egl-rebind-probe')
thread.start()
try:
    for cycle in range(20):
        assert parked.wait(10), 'worker park timeout'
        parked.clear()
        assert not state.get('worker_error'), state.get('worker_error')
        assert destroy_surface(display, state['surface'])
        egl_ok('main destroy old pbuffer ' + str(cycle))
        state['surface'] = None
        state['surface'] = create_surface(display, config, 8 if cycle % 2 else 12)
        resume.set()
except BaseException as problem:
    state['main_error'] = repr(problem)
    resume.set()
finally:
    assert finished.wait(15), 'worker did not finish; do not destroy a potentially bound surface/context'
    thread.join(1)
    if state.get('surface'):
        assert destroy_surface(display, state['surface'])
        egl_ok('main final surface destroy')
    assert fn(E, 'eglTerminate', U, [P])(display)
    egl_ok('main terminate')
report['elapsed_seconds'] = time.monotonic() - start
report['errors'] = {key: value for key, value in state.items() if key.endswith('_error')}
report['passed'] = len(report['cycles']) == 20 and not report['errors']
(OUT/'result.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(dict(passed=report['passed'], cycles=len(report['cycles']), gl_version=report.get('gl_version'), renderer=report.get('renderer'), elapsed_seconds=report['elapsed_seconds'], errors=report['errors']), indent=2))
raise SystemExit(0 if report['passed'] else 1)

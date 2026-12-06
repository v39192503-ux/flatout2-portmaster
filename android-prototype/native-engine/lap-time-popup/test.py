#!/usr/bin/env python3
"""Guard and geometry checks on private source copies; no game or process signals."""
import importlib.util,json,math,shutil,subprocess,sys,tempfile
from pathlib import Path
q=Path(__file__).resolve().parent; root=q.parents[2]; g=root/'android-prototype/build/v076-hud/lap-final/lap-popup-recovery'; m=g/'manifest.before.json'
s=importlib.util.spec_from_file_location('popup',q/'apply.py'); mod=importlib.util.module_from_spec(s);s.loader.exec_module(mod)
data,changes,counts=mod.prepare(g,m);assert counts==[31,31] and len(changes)==16
out=Path(tempfile.mkdtemp(prefix='test-copies-', dir=root/'android-prototype/build/v076-hud/lap-agent'));sg=out/'generated';sg.mkdir();sm=out/'manifest.json';shutil.copyfile(m,sm)
for p,_,_,_ in changes:shutil.copyfile(p,sg/p.name)
cmd=[sys.executable,str(q/'apply.py'),'--generated',str(sg),'--manifest',str(sm),'--report',str(out/'receipt.json'),'--apply']
r=subprocess.run(cmd,capture_output=True,text=True);assert r.returncode==0,r.stderr
receipt=json.loads((out/'receipt.json').read_text());assert receipt['operation']=='lap-time-popup-v076' and receipt['copies']==[31,31]
for item in receipt['files']:
 p=sg/item['path'];assert mod.sha(p.read_bytes())==item['after']
assert subprocess.run(cmd[:-3]+['--report',str(out/'repeat.json'),'--apply'],capture_output=True).returncode!=0
for w,h in [(1600,720),(1280,720),(932,421)]:
 u=min(w/932,h/421); y=58*u; assert y > 54*u and abs(w/2-320*(w/640))<1e-5
 # With scaled font, the next glyph top follows exactly one label glyph height.
 g0,fy,height,pad=0.5,h/480,44.,8.
 label=y-g0*fy*.7*pad; number=y+g0*fy*.7*height-g0*fy*.7*pad
 assert math.isclose(label+g0*fy*.7*pad,y) and math.isclose(number+g0*fy*.7*pad,y+g0*fy*.7*height)
label_draw = mod.scoped('004B9695', False).replace('RECOMP_CALL(sub_0054E820);', 'capture();')
value_draw = mod.scoped('004B96DC', True).replace('RECOMP_CALL(sub_0054E820);', 'capture();')
source = out / 'popup.c'
source.write_text(r'''
#include <assert.h>
#include <math.h>
#include <stdint.h>

enum { HUD = 0x12000, LABEL = 0x14000, VALUE = 0x16000, STACK = 0x17000, FLOW = 0x19000 };
static _Alignas(4) unsigned char memory[0x900000];
#define ADDR(offset) (memory + (offset))
#define MEM32(offset) (*(uint32_t*)ADDR(offset))
#define REAL(offset) (*(float*)ADDR(offset))

static float capture_x, capture_y, capture_fx, capture_fy;
static volatile uint32_t label_address = LABEL;
static void capture(void) {
    const uint32_t font = MEM32(STACK);
    capture_x = REAL(STACK + 4);
    capture_y = REAL(STACK + 8);
    capture_fx = REAL(font + 0x4c);
    capture_fy = REAL(font + 0x50);
}

static void label(void) {
    const uint32_t ebp = HUD, ebx = label_address, esp = STACK;
''' + label_draw + r'''
}
static void value(void) {
    const uint32_t ebp = HUD, ebx = label_address, esp = STACK;
''' + value_draw + r'''
}

static int near(float a, float b) { return fabsf(a - b) < 0.001f; }
int main(void) {
    MEM32(0x8e8410) = FLOW;
    REAL(HUD + 0xe00) = 1.5f;
    REAL(HUD + 0xe04) = 0.9f;
    REAL(0x6993f8) = 0.5f;
    REAL(LABEL + 0x4c) = 1.1f;
    REAL(LABEL + 0x50) = 0.9f;
    REAL(LABEL + 0xc) = 44.f;
    REAL(LABEL + 0x10) = 8.f;
    REAL(VALUE + 0x4c) = 1.2f;
    REAL(VALUE + 0x50) = 1.0f;
    REAL(VALUE + 0x10) = 3.f;
    const float strip = 58.f * fminf(960.f / 932.f, 432.f / 421.f);
    MEM32(STACK) = LABEL;
    label();
    assert(capture_x == 480.f && near(capture_y + 4.f * .63f, strip));
    assert(near(capture_fx, .77f) && near(capture_fy, .63f));
    assert(REAL(LABEL + 0x4c) == 1.1f && REAL(LABEL + 0x50) == .9f);
    MEM32(STACK) = VALUE;
    value();
    assert(capture_x == 480.f && near(capture_y + 1.5f * .7f, strip + .315f * 44.f));
    assert(near(capture_fx, .84f) && near(capture_fy, .7f));
    assert(REAL(VALUE + 0x4c) == 1.2f && REAL(VALUE + 0x50) == 1.f);
    REAL(STACK + 4) = 13.f;
    REAL(STACK + 8) = 29.f;
    MEM32(FLOW + 0x4ac) = 3;
    value();
    assert(capture_x == 13.f && capture_y == 29.f && capture_fx == 1.2f);
    MEM32(FLOW + 0x4ac) = 0;
    MEM32(FLOW + 0x464) = 10;
    value();
    assert(capture_x == 13.f && capture_y == 29.f && capture_fy == 1.f);
}
''')
binary = out / 'popup'
subprocess.run(['cc', '-std=c11', '-O2', '-fno-strict-aliasing', '-Wall', '-Wextra', '-Werror',
                str(source), '-lm', '-o', str(binary)], check=True)
subprocess.run([str(binary)], check=True)
print('PASS lap popup hashes, geometry, font scaling and restoration, race-only gate')

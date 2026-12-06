#!/usr/bin/env python3
"""Check the production snippets against simulated guest memory."""
import importlib.util, subprocess, tempfile
from pathlib import Path
p=Path(__file__).with_name('apply.py'); spec=importlib.util.spec_from_file_location('wreck',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
source='''#include <stdint.h>
#include <math.h>
#include <stdlib.h>
#include <assert.h>
static unsigned char mem[0x900000];
#define ADDR(x) (mem+(uint32_t)(x))
#define MEM32(x) (*(uint32_t*)ADDR(x))
#define MEM16(x) (*(uint16_t*)ADDR(x))
static float fo2_wreck_center_y;
static int fo2_wreck_side;
'''+m.BASE_CENTER+'''
static void draw(unsigned line) { unsigned ebp=0x10000,ebx=0x12000,esp=0x14000;
 fo2_wreck_center_y=0;
 if(line==1) {'''+m.snippet(1)+'''} else {'''+m.snippet(2)+'''} }
static void animated_draw(void) { unsigned edi=0x12000,esp=0x14000;
'''+m.RAW_CENTER+'''}
int main(void) {
 unsigned o=0x10000,f=0x12000,s=0x14000,l=0x16000,t=0x18000;
 MEM32(0x8DA574)=l; MEM32(l)=0x848; MEM32(l+0x423c)=t;
 MEM16(o+0x61c)='A'; MEM16(o+0x61e)=0; MEM16(t)='A'; MEM16(t+2)=0; MEM16(o+0x51c)='N';
 *(float*)ADDR(o+0xe00)=2; *(float*)ADDR(o+0xe04)=1.5; *(float*)ADDR(0x6993f8)=0.5;
 *(float*)ADDR(f+0xc)=40; *(float*)ADDR(f+0x10)=4; *(float*)ADDR(f+0x50)=1.5;
 *(float*)ADDR(s)=11; *(float*)ADDR(s+4)=12; draw(1);
 assert(*(float*)ADDR(s)==640 && fabsf(*(float*)ADDR(s+4)-322.5f)<0.001);
 *(float*)ADDR(f+0x50)=3.75f; animated_draw();
 assert(fabsf(*(float*)ADDR(s+4)-273.f)<0.001);
 draw(2); animated_draw(); assert(fabsf(*(float*)ADDR(s+4)-357.f)<0.001);
 *(float*)ADDR(f+0x50)=1.5f;
 draw(2); assert(fabsf(*(float*)ADDR(s+4)-361.5f)<0.001);
 MEM16(o+0x51c)=0; draw(2); assert(fabsf(*(float*)ADDR(s+4)-(240*1.5-18))<0.001);
 *(float*)ADDR(s)=11; *(float*)ADDR(s+4)=12; MEM16(t)='B'; draw(1); assert(*(float*)ADDR(s)==11 && *(float*)ADDR(s+4)==12);
 animated_draw(); assert(*(float*)ADDR(s+4)==12);
 MEM16(t)='A'; MEM32(l)=0x847; draw(2); assert(*(float*)ADDR(s)==11 && *(float*)ADDR(s+4)==12);
 MEM32(l)=0x848; *(float*)ADDR(o+0xe00)=NAN; draw(2); assert(*(float*)ADDR(s)==11 && *(float*)ADDR(s+4)==12);
 return 0;
}
'''
with tempfile.TemporaryDirectory() as d:
 f=Path(d)/'wreck.c';f.write_text(source);binary=Path(d)/'wreck';r=subprocess.run(['cc','-std=c11','-O2',str(f),'-o',str(binary),'-lm'],capture_output=True,text=True);assert r.returncode==0,r.stderr
 r=subprocess.run([str(binary)],capture_output=True,text=True);assert r.returncode==0,(r.returncode,r.stderr)
print('PASS exact wreck fragments: settled and animated lines, missing name, unrelated locale text, invalid input')

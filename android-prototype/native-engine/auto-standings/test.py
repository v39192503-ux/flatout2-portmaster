#!/usr/bin/env python3
"""Exercise stage guards and compile the exact injected initialization block."""
import argparse, hashlib, importlib.util, json, subprocess, sys
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('source', type=Path, help='exact v0.7.26 source stage')
parser.add_argument('output', type=Path, help='new fixture output directory beneath build')
args = parser.parse_args()
source = args.source.resolve(strict=True)
out = args.output.resolve()
root = Path(__file__).resolve().parents[3]
build = root / 'android-prototype/build'
if out == build or not out.is_relative_to(build) or out.is_relative_to(source):
    parser.error('output must be beneath build and outside the source stage')
out.mkdir(parents=True, exist_ok=False)
script = Path(__file__).with_name('apply.py')
spec = importlib.util.spec_from_file_location('auto_standings_apply', script)
mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
sha = lambda b: hashlib.sha256(b).hexdigest()
base = json.loads((source/'generated-manifest.json').read_text())

def make(name):
    stage=out/name
    if stage.exists(): raise RuntimeError(f'output already exists: {stage}')
    (stage/'generated').mkdir(parents=True)
    subprocess.run(['ln',str(source/'generated-manifest.json'),str(stage/'generated-manifest.json')],check=True)
    for unit in ('recomp_0343.c','recomp_0043.c'):
        subprocess.run(['ln',str(source/'generated'/unit),str(stage/'generated'/unit)],check=True)
    return stage

def run(stage, backup, ok):
    p=subprocess.run([sys.executable,str(script),str(stage),'--canonical-manifest',str(source/'generated-manifest.json'),'--backup',str(backup)],capture_output=True,text=True)
    if (p.returncode==0)!=ok: raise AssertionError(p.stdout+p.stderr)
    return p

stage=make('fixture-base')
run(stage,out/'backup-base',True)
data=json.loads((stage/'generated-manifest.json').read_text())
assert data['postprocessing'][-1]['profile']=={'event_types':[0,3], 'init_site':'0x004B79DD'}
assert (out/'backup-base/recomp_0343.c').read_bytes()==(source/'generated/recomp_0343.c').read_bytes()
run(stage,out/'duplicate-should-not-exist',False)

assert sha((source/'generated/recomp_0343.c').read_bytes()) == mod.UNIT
assert sha((source/'generated-manifest.json').read_bytes()) == mod.CANONICAL
run(source, out/'canonical-should-not-exist', False)

stage=make('fixture-prior')
data=json.loads((stage/'generated-manifest.json').read_text())
row=next(r for r in data['files'] if r['path']=='recomp_0043.c')
before=row['sha256']; f=stage/'generated/recomp_0043.c'; b=f.read_bytes()+b'\n/* fixture */\n'; f.unlink(); f.write_bytes(b)
row.update(sha256=sha(f.read_bytes()),bytes=f.stat().st_size)
data['postprocessing'].append({'operation':'fixture-ai','units':[{'unit':'recomp_0043.c','before_sha256':before,'after_sha256':row['sha256']} ]})
(stage/'generated-manifest.json').unlink(); (stage/'generated-manifest.json').write_text(json.dumps(data))
run(stage,out/'backup-prior',True)

stage=make('fixture-tamper'); f=stage/'generated/recomp_0343.c'; b=f.read_bytes()+b'\n'; f.unlink(); f.write_bytes(b)
run(stage,out/'tamper-should-not-exist',False)
assert not (out/'tamper-should-not-exist').exists()

# Run the injected statement itself against a small emulated guest memory array.
patch=mod.PATCH.replace(mod.ANCHOR,'MEM32(ebx + 0x40) = esi;')
c='''#include <stdint.h>\n#include <assert.h>\n#include <stdio.h>\nstatic uint32_t mem[0x900000/4];\n#define MEM32(x) mem[(x)/4]\nstatic void init(uint32_t event, uint32_t flow) {\n uint32_t ebx=0x1000, esi=0;\n MEM32(0x8E8410u)=flow; if(flow) MEM32(flow+0x4ACu)=event;\n''' + patch + '''\n}\nint main(void){\n for(unsigned i=0;i<7;i++){init(i,0x2000);assert(MEM32(0x1040)==(i==0||i==3));}\n init(0,0); assert(!MEM32(0x1040));\n init(0,0x2000); MEM32(0x1040)^=1; assert(!MEM32(0x1040));\n init(3,0x2000); assert(MEM32(0x1040));\n puts("PASS event guards, fresh HUD reset and subsequent manual toggle");}\n'''
(out/'probe.c').write_text(c)
subprocess.run(['cc','-std=c11','-Wall','-Wextra','-Werror',str(out/'probe.c'),'-o',str(out/'probe')],check=True)
subprocess.run([str(out/'probe')],check=True)
print('PASS pristine, one independent prior unit, duplicate and altered constructor stage guards')

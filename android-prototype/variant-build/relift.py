"""Relift unchanged validated catalogs with a separately audited generator fork."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import subprocess
import sys
import time

root=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--pcrecomp',required=True,type=Path)
parser.add_argument('--module',choices=['exe','dll','annotate'],required=True)
parser.add_argument('--output',type=Path,default=root/'variant-build/local-x87')
args=parser.parse_args()
pc=args.pcrecomp.resolve();out=args.output.resolve();gen=out/'generated';logs=out/'logs'
if root not in out.parents:raise ValueError('Output must remain in project')
gen.mkdir(parents=True,exist_ok=True);logs.mkdir(exist_ok=True)
port=root.parent/'research/native-alternative/flatout2-portmaster-309425a70954afb27c2fb39958369b51b924bfbe'
inputs=root/'variant-build/local/input';work=root/'variant-build/local/work'
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
assert sha(inputs/'FlatOut2.exe')=='612c6c45d6e675b11751fedb3a11d7674fa381cda1921ec852073464c3d5ba20'
assert sha(inputs/'d3dx9_30.dll')=='5edeed79f2359527a55b8189cfa8b9b121cd608d44eead905a0f3436938ad532'
assert sha(pc/'runtime/recomp32/recomp_types.h')=='2e1383dd4e67b0d192959ab20ecd48d281a71a9055fc96b11c37d491e1122d79'
env=os.environ.copy();env['PCRECOMP']=str(pc)
env['PYTHONPATH']=os.pathsep.join(map(str,[root/'local-toolchain/python-deps/capstone-5.0.6',root/'local-toolchain/python-deps/site']))
env['LIBCAPSTONE_PATH']='/data/user/0/io.hezeai.devkitjobs.preview/cache/flatout2-local-toolchain-20261115/capstone'
env['PYTHONUNBUFFERED']='1'
steps=json.loads((logs/'steps.json').read_text()) if (logs/'steps.json').exists() else []
def run(label,command):
    start=time.monotonic();print('START',label,flush=True)
    with (logs/(label+'.log')).open('wb') as stream:
        result=subprocess.run([sys.executable,*map(str,command)],env=env,stdout=stream,stderr=subprocess.STDOUT,cwd=root)
    row={'label':label,'exit':result.returncode,'seconds':round(time.monotonic()-start,3),'args':list(map(str,command)),
         'lifter_sha256':sha(pc/'tools/lift/lift32.py')}
    steps.append(row);(logs/'steps.json').write_text(json.dumps(steps,indent=2));print('DONE',label,row['exit'],row['seconds'],flush=True)
    if result.returncode:raise SystemExit((logs/(label+'.log')).read_text(errors='replace')[-5000:])
if args.module in ['exe','dll']:
    exe=args.module=='exe';catalog=work/('exe/catalog.json' if exe else 'dll/catalog-reachable.json')
    source=inputs/'FlatOut2.exe' if exe else work/'dll/d3dx9_30.dll'
    # Catalog construction is independent of the lift backend patch. Record its
    # exact bytes and require positive source identity rather than rerun analysis.
    previous=catalog.stat();json.loads(catalog.read_text());assert previous.st_mtime_ns==catalog.stat().st_mtime_ns
    (logs/(args.module+'-inputs.json')).write_text(json.dumps({'catalog':str(catalog),'catalog_sha256':sha(catalog),
        'image_sha256':sha(source),'lifter_sha256':sha(pc/'tools/lift/lift32.py')},indent=2))
    command=[port/'scripts/run_lift.py','lift',source,catalog,gen]
    if not exe:command+=['--prefix','d3dx_']
    run(args.module+'-lift',command)
    stats=json.loads((gen/('lift_stats.json' if exe else 'd3dx_lift_stats.json')).read_text())
    print(json.dumps({k:v for k,v in stats.items() if k not in ['unimplemented_sites','failures']},indent=2),flush=True)
    if stats.get('lift_failures')!=0:raise SystemExit('Actual lift failures remain')
else:
    for name in ['lift_stats.json','d3dx_lift_stats.json']:
        stat=json.loads((gen/name).read_text());assert stat['lift_failures']==0 and stat['functions']>0
    run('lw-strip',[port/'scripts/lw/annotate.py','strip',gen])
    run('lw-analyze',[port/'scripts/lw/analyze.py',gen,gen/'nfs_lw_info.json'])
    run('lw-apply',[port/'scripts/lw/annotate.py','apply',gen,gen/'nfs_lw_info.json'])
    run('lw-header',[port/'scripts/lw/annotate.py','header',gen,gen/'nfs_lw_info.json',gen/'nfs_lw.h'])
    run('x87-float',[port/'scripts/x87float.py',gen,gen/'nfs_lw_info.json',port/'config/x87_float.txt'])

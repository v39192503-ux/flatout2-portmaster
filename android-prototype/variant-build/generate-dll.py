"""Continue only D3DX analysis, preserving completed EXE work and memory headroom."""
from pathlib import Path
import hashlib
import json
import os
import signal
import shutil
import subprocess
import sys
import time

root=Path(__file__).resolve().parents[1]
port=root.parent/'research/native-alternative/flatout2-portmaster-309425a70954afb27c2fb39958369b51b924bfbe'
pc=root/'variant-build/x87-support/pcrecomp-patched'
work=root/'variant-build/local/work/dll'
logs=root/'reports/local-dll-cached';logs.mkdir(exist_ok=True)
dll=work/'d3dx9_30.dll';exe=root/'variant-build/local/input/FlatOut2.exe'
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
assert sha(exe)=='612c6c45d6e675b11751fedb3a11d7674fa381cda1921ec852073464c3d5ba20'
assert sha(root/'variant-build/local/input/d3dx9_30.dll')=='5edeed79f2359527a55b8189cfa8b9b121cd608d44eead905a0f3436938ad532'
env=os.environ.copy();env['PCRECOMP']=str(pc);env['PYTHONUNBUFFERED']='1'
env['PYTHONPATH']=os.pathsep.join(map(str,[root/'local-toolchain/python-deps/capstone-5.0.6',root/'local-toolchain/python-deps/site']))
env['LIBCAPSTONE_PATH']='/data/user/0/io.hezeai.devkitjobs.preview/cache/flatout2-local-toolchain-20261115/capstone'
steps=[]
def run(label,arguments,catalog=False):
    start=time.monotonic(); reserve=3*1024**3; stopped_for_memory=False; observed_rss=0
    print('START',label,'headroom_reserve_MiB',reserve//1024**2 if catalog else None,flush=True)
    with (logs/(label+'.log')).open('wb') as stream:
        child=subprocess.Popen([sys.executable,'-P',*map(str,arguments)],env=env,stdout=stream,stderr=subprocess.STDOUT,cwd=root)
        proc=Path('/proc')/str(child.pid)
        def identity():
            try:return {'pid':child.pid,'uid':proc.stat().st_uid,'starttime':(proc/'stat').read_text().split(') ')[1].split()[19]}
            except OSError:return None
        owned=identity()
        while child.poll() is None:
            if catalog:
                available=int(next(x.split()[1] for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')))*1024
                try:
                    status=(proc/'status').read_text();rss=int(next(x.split()[1] for x in status.splitlines() if x.startswith('VmHWM:')))*1024
                    observed_rss=max(observed_rss,rss)
                except (OSError,StopIteration):pass
                (logs/'live-catalog.json').write_text(json.dumps({'label':label,'identity':owned,'elapsed_s':round(time.monotonic()-start,1),'available_bytes':available,'observed_peak_rss_bytes':observed_rss}))
                if available<reserve and owned and owned['uid']==os.getuid() and identity()==owned:
                    child.terminate();stopped_for_memory=True
                    print('HEADROOM_STOP',label,'available_MiB',available//1024**2,flush=True)
                    break
            time.sleep(.5)
        result=child.wait()
    row={'label':label,'exit':result,'args':list(map(str,arguments)),
         'seconds':round(time.monotonic()-start,3),'observed_peak_rss_bytes':observed_rss,
         'stopped_for_memory_headroom':stopped_for_memory,'identity':owned}
    steps.append(row);(logs/'steps.json').write_text(json.dumps(steps,indent=2))
    print('DONE',label,result,row['seconds'],flush=True)
    if result:raise SystemExit('Catalog headroom guard stopped owned child' if stopped_for_memory else (logs/(label+'.log')).read_text(errors='replace')[-6000:])
    return (logs/(label+'.log')).read_text(errors='replace')
# A future retry restores the last complete, hash-verified pass only. The active
# invocation already loaded its code, so adding recovery does not change its run.
previous=-1
first_pass=1
completed=[]
for candidate in logs.glob('pass-*'):
    receipt=candidate/'receipt.json'
    if receipt.exists():completed.append((int(candidate.name.split('-')[1]),candidate,receipt))
if completed:
    number,checkpoint,receipt=max(completed)
    record=json.loads(receipt.read_text())
    if record['image_sha256']!=sha(dll) or record['catalog_adapter_sha256']!=sha(root/'variant-build/catalog_cached.py'):
        raise RuntimeError('Completed catalog checkpoint inputs differ; explicit re-audit required')
    for row in record['files']:
        if row['path'] not in ['catalog.json','seeds_all.json','jumptable_seeds.json','reloc_seeds.json']:
            raise RuntimeError('Unexpected checkpoint path')
        src=checkpoint/row['path']
        if sha(src)!=row['sha256']:raise RuntimeError('Catalog checkpoint digest mismatch')
    for row in record['files']:shutil.copyfile(checkpoint/row['path'],work/row['path'])
    previous=len(json.loads((work/'seeds_all.json').read_text()))
    first_pass=number+1
    print('RESTORED_VERIFIED_PASS',number,'seed_count',previous,flush=True)
for i in range(first_pass,5):
    text=run('dll-merge-'+str(i),[port/'scripts/merge_seeds.py',work]);count=int(text.strip().splitlines()[-1])
    if count==previous:break
    previous=count
    run('dll-catalog-'+str(i),[root/'variant-build/catalog_cached.py','catalog',dll,work/'seeds_all.json',work/'catalog.json'],catalog=True)
    run('dll-jump-'+str(i),[port/'scripts/jump_table_seeds.py',dll,work/'catalog.json',work/'jumptable_seeds.json'])
    checkpoint=logs/('pass-'+str(i));checkpoint.mkdir(exist_ok=True)
    rows=[]
    for name in ['catalog.json','seeds_all.json','jumptable_seeds.json','reloc_seeds.json']:
        src=work/name
        if src.exists():
            shutil.copyfile(src,checkpoint/name);rows.append({'path':name,'sha256':sha(src)})
    (checkpoint/'receipt.json').write_text(json.dumps({'files':rows,'image_sha256':sha(dll),
        'catalog_adapter_sha256':sha(root/'variant-build/catalog_cached.py')},indent=2))
run('dll-filter',[port/'scripts/reachable_filter.py',exe,dll,work/'catalog.json',work/'catalog-reachable.json'])
run('dll-lift-patched',[root/'variant-build/relift.py','--pcrecomp',pc,'--module','dll'])
run('annotate-patched',[root/'variant-build/relift.py','--pcrecomp',pc,'--module','annotate'])
run('finalize-patched',[root/'variant-build/finalize.py','--generated',root/'variant-build/local-x87/generated',
    '--steps',root/'variant-build/local-x87/logs/steps.json',
    '--patch-record',root/'variant-build/x87-support/patch-record.json','--lifter-file',pc/'tools/lift/lift32.py'])
print('D3DX_AND_PATCHED_GENERATION_COMPLETED',flush=True)

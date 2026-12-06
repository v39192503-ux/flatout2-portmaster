"""Reproduce upstream catalog/lift steps for the exact current user-provided EXE."""
from pathlib import Path
import os,subprocess,sys,json,time,hashlib
root=Path(__file__).resolve().parents[1]
port=root.parent/'research/native-alternative/flatout2-portmaster-309425a70954afb27c2fb39958369b51b924bfbe'
pc=root/'dependencies/pcrecomp-compatible'
work=root/'variant-build/local/work';gen=root/'variant-build/local/generated';logs=root/'reports/local-generation';logs.mkdir(parents=True,exist_ok=True);gen.mkdir(parents=True,exist_ok=True)
exe=root/'variant-build/local/input/FlatOut2.exe';dll=root/'variant-build/local/input/d3dx9_30.dll'
assert exe.stat().st_size==2990080 and hashlib.file_digest(exe.open('rb'),'md5').hexdigest()=='40078c35de1366488d7c3dc761008cd4'
assert hashlib.file_digest(dll.open('rb'),'sha256').hexdigest()=='5edeed79f2359527a55b8189cfa8b9b121cd608d44eead905a0f3436938ad532'
env=os.environ.copy();env['PCRECOMP']=str(pc);env['PYTHONPATH']=os.pathsep.join(map(str,[root/'local-toolchain/python-deps/capstone-5.0.6',root/'local-toolchain/python-deps/site']));env['LIBCAPSTONE_PATH']='/data/user/0/io.hezeai.devkitjobs.preview/cache/flatout2-local-toolchain-20261115/capstone'
steps=[]
base_key=hashlib.sha256((pc/'LOCAL-PROVENANCE.json').read_bytes()+b'local-current-variant-v1').hexdigest()
def run(label,args):
 cache=logs/'checkpoints'/label; meta=cache/'receipt.json'
 if meta.exists():
  record=json.loads(meta.read_text())
  if record.get('base_key')==base_key and record.get('args')==list(map(str,args)):
   valid=all((cache/'outputs'/r['path']).exists() and hashlib.file_digest((cache/'outputs'/r['path']).open('rb'),'sha256').hexdigest()==r['sha256'] for r in record['files'])
   if valid:
    import shutil
    for row in record['files']:
     dst=work/row['path'];dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(cache/'outputs'/row['path'],dst)
    print('REUSE',label,flush=True);return (logs/(label+'.log')).read_text(errors='replace')
 print('START',label,flush=True);start=time.monotonic()
 with (logs/(label+'.log')).open('wb') as f:r=subprocess.run([sys.executable,*map(str,args)],env=env,cwd=root,stdout=f,stderr=subprocess.STDOUT)
 row={'label':label,'args':list(map(str,args)),'exit':r.returncode,'seconds':round(time.monotonic()-start,2)};steps.append(row);(logs/'steps.json').write_text(json.dumps(steps,indent=2))
 print('DONE',label,'exit',r.returncode,'seconds',row['seconds'],flush=True)
 if r.returncode:print((logs/(label+'.log')).read_text(errors='replace')[-5000:],flush=True);raise SystemExit(r.returncode)
 # Cache pre-lift analysis only; lifting/annotation mutates generated files and must
 # run coherently rather than reusing a stale intermediate generated directory.
 if '-lift' not in label and not label.startswith(('lw-','x87-')):
  import shutil
  files=[]
  for src in work.rglob('*'):
   if src.is_file():
    rel=src.relative_to(work);dst=cache/'outputs'/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dst)
    files.append({'path':str(rel),'sha256':hashlib.file_digest(dst.open('rb'),'sha256').hexdigest()})
  (cache/'receipt.json').write_text(json.dumps({'base_key':base_key,'args':list(map(str,args)),'files':files},indent=2))
 return (logs/(label+'.log')).read_text(errors='replace')
exew=work/'exe';exew.mkdir(parents=True,exist_ok=True)
run('exe-vtables',[pc/'tools/cpp/vtable_scan.py',exe,'--seeds',exew/'vtable_seeds.json'])
run('exe-rtti',[pc/'tools/cpp/rtti.py',exe,'--seeds',exew/'rtti_seeds.json'])
previous=-1
for i in range(1,5):
 text=run(f'exe-merge-{i}',[port/'scripts/merge_seeds.py',exew]);count=int(text.strip().splitlines()[-1])
 if count==previous:break
 previous=count
 run(f'exe-catalog-{i}',[port/'scripts/run_lift.py','catalog',exe,exew/'seeds_all.json',exew/'catalog.json'])
 run(f'exe-jump-{i}',[port/'scripts/jump_table_seeds.py',exe,exew/'catalog.json',exew/'jumptable_seeds.json'])
run('exe-sled',[port/'scripts/sled_seeds.py',exe,exew/'catalog.json'])
run('exe-rescue',[port/'scripts/data_pointer_rescue.py',exe,exew/'catalog.json'])
run('exe-lift',[port/'scripts/run_lift.py','lift',exe,exew/'catalog.json',gen])
dllw=work/'dll';dllw.mkdir(parents=True,exist_ok=True);analysisdll=dllw/'d3dx9_30.dll'
run('dll-prepare',[port/'scripts/prepare_module.py',dll,'0x00A00000',analysisdll,dllw/'reloc_seeds.json'])
previous=-1
for i in range(1,5):
 text=run(f'dll-merge-{i}',[port/'scripts/merge_seeds.py',dllw]);count=int(text.strip().splitlines()[-1])
 if count==previous:break
 previous=count
 run(f'dll-catalog-{i}',[port/'scripts/run_lift.py','catalog',analysisdll,dllw/'seeds_all.json',dllw/'catalog.json'])
 run(f'dll-jump-{i}',[port/'scripts/jump_table_seeds.py',analysisdll,dllw/'catalog.json',dllw/'jumptable_seeds.json'])
run('dll-filter',[port/'scripts/reachable_filter.py',exe,analysisdll,dllw/'catalog.json',dllw/'catalog-reachable.json'])
run('dll-lift',[port/'scripts/run_lift.py','lift',analysisdll,dllw/'catalog-reachable.json',gen,'--prefix','d3dx_'])
run('lw-strip',[port/'scripts/lw/annotate.py','strip',gen])
run('lw-analyze',[port/'scripts/lw/analyze.py',gen,gen/'nfs_lw_info.json'])
run('lw-apply',[port/'scripts/lw/annotate.py','apply',gen,gen/'nfs_lw_info.json'])
run('lw-header',[port/'scripts/lw/annotate.py','header',gen,gen/'nfs_lw_info.json',gen/'nfs_lw.h'])
run('x87-float',[port/'scripts/x87float.py',gen,gen/'nfs_lw_info.json',port/'config/x87_float.txt'])
print('GENERATION_STEPS_COMPLETED',flush=True)

"""Build the pinned Capstone x86 backend for this phone's Bionic Python."""
from pathlib import Path
import concurrent.futures as cf
import hashlib
import json
import os
import resource
import subprocess
import time

project = Path(__file__).resolve().parents[1]
tool = Path('/data/user/0/io.hezeai.devkitjobs.preview/cache/flatout2-local-toolchain-20261115')
source = project/'local-toolchain/python-deps/capstone-5.0.6/src'
out = project/'local-toolchain/capstone-build'
out.mkdir(exist_ok=True)
env = os.environ.copy()
env['LD_LIBRARY_PATH'] = str(tool/'lib')
flags = ['--target=aarch64-linux-android29', '--sysroot='+str(project/'local-toolchain/ndk29-target/sysroot'),
         '-resource-dir='+str(tool/'runtime/clang'), '--ld-path='+str(tool/'bin/ld.lld'),
         '-L'+str(tool/'runtime/sysroot/usr/lib'), '-fPIC', '-O2', '-DNDEBUG',
         '-DCAPSTONE_HAS_X86', '-DCAPSTONE_USE_SYS_DYN_MEM', '-I'+str(source/'include')]
names = ['cs.c','Mapping.c','MCInst.c','MCInstrDesc.c','MCRegisterInfo.c','SStream.c','utils.c']
names += [str(p.relative_to(source)) for p in sorted((source/'arch/X86').glob('*.c'))]

def compile_one(name):
    obj = out/(name.replace('/','_')+'.o')
    command = [str(tool/'bin/clang'), *flags, '-c', str(source/name), '-o', str(obj)]
    key = hashlib.sha256(json.dumps(command).encode()+(source/name).read_bytes()).hexdigest()
    stamp = obj.with_suffix('.json')
    if obj.exists() and stamp.exists() and json.loads(stamp.read_text()).get('key') == key:
        return json.loads(stamp.read_text())
    start = time.monotonic()
    with obj.with_suffix('.log').open('wb') as log:
        child = subprocess.Popen(command, env=env, stdout=log, stderr=subprocess.STDOUT)
        _, status, usage = os.wait4(child.pid, 0)
        child.returncode = os.waitstatus_to_exitcode(status)
    row = {'source':name,'command':command,'exit':child.returncode,
           'seconds':round(time.monotonic()-start,3),'peak_rss_kib':usage.ru_maxrss,'key':key}
    stamp.write_text(json.dumps(row,indent=2))
    if child.returncode:
        raise RuntimeError(obj.with_suffix('.log').read_text()[-4000:])
    print(name, row['seconds'], 'seconds', row['peak_rss_kib'], 'KiB', flush=True)
    return row

# Measure the large decoder first; use that actual high-water mark for scheduling.
first = 'arch/X86/X86DisassemblerDecoder.c'
rows = [compile_one(first)]
available = int(next(x.split()[1] for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')))*1024
reserve = max(3*1024**3, available//4+2*1024**3)
per_job = max(256*1024**2, int(rows[0]['peak_rss_kib']*1024*1.5))
workers = max(1,min(os.cpu_count() or 1,(available-reserve)//per_job))
print('Capstone workers',workers,'available',available,'reserve',reserve,flush=True)
with cf.ThreadPoolExecutor(max_workers=workers) as pool:
    rows += list(pool.map(compile_one,[n for n in names if n != first]))
lib = out/'libcapstone.so'
command = [str(tool/'bin/clang'), *flags, '-shared', '-Wl,-z,defs', '-Wl,-soname,libcapstone.so.5',
           *[str(out/(n.replace('/','_')+'.o')) for n in names], '-o', str(lib)]
done = subprocess.run(command,env=env,capture_output=True,text=True)
(out/'link.log').write_text(done.stdout+done.stderr)
if done.returncode:
    raise RuntimeError(done.stderr)
private = tool/'capstone'
private.mkdir(exist_ok=True)
(private/'libcapstone.so').write_bytes(lib.read_bytes())
report = {'sources':rows,'workers':workers,'reserve_bytes':reserve,'link_command':command,
          'sha256':hashlib.file_digest(lib.open('rb'),'sha256').hexdigest(),'private_path':str(private)}
(out/'build.json').write_text(json.dumps(report,indent=2))
print('Native Android Capstone built', report['sha256'],flush=True)

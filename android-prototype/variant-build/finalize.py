"""Record only actual successful current-input translation; never substitute code."""
from pathlib import Path
import argparse
import hashlib
import json
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--generated',type=Path,default=root/'variant-build/local/generated')
parser.add_argument('--steps',type=Path,default=root/'reports/local-generation/steps.json')
parser.add_argument('--patch-record',type=Path)
parser.add_argument('--lifter-file',type=Path)
args = parser.parse_args()
gen = args.generated.resolve()
logs = args.steps.resolve().parent
steps = json.loads(args.steps.read_text())
latest = {step['label']:step for step in steps}
required = ['exe-lift','dll-lift','lw-strip','lw-analyze','lw-apply','lw-header','x87-float']
if (not steps or steps[-1]['label'] != 'x87-float' or
        any(name not in latest or latest[name]['exit'] != 0 for name in required)):
    raise SystemExit('Generation has not completed all required stages successfully')
stats = {name:json.loads((gen/name).read_text()) for name in ['lift_stats.json','d3dx_lift_stats.json']}
for name, stat in stats.items():
    if stat.get('functions',0) <= 0 or stat.get('lift_failures') != 0:
        raise SystemExit('Incomplete genuine translation: '+name+' '+json.dumps(stat))
files = []
for p in sorted(gen.iterdir()):
    if p.is_file():
        files.append({'path':p.name,'bytes':p.stat().st_size,
                      'sha256':hashlib.file_digest(p.open('rb'),'sha256').hexdigest()})
manifest = {
    'exe':{'md5':'40078c35de1366488d7c3dc761008cd4','sha256':'612c6c45d6e675b11751fedb3a11d7674fa381cda1921ec852073464c3d5ba20','bytes':2990080},
    'dll':{'sha256':'5edeed79f2359527a55b8189cfa8b9b121cd608d44eead905a0f3436938ad532'},
    'generator':{'baseline_commit':'35548b8d0fd8aa853da67edcf7cd6134f6b9cdc7','patched_tree':'eb0a063ca15066f003c3d4be20a8ce0233c48896','sdk_commit':'50a2fe4b8037719c8ce577fbb4a471d5f2084d6b'},
    'files':files,'execution_location':'Android phone, native DevKit',
    'unimplemented':{name:stat.get('unimplemented_total') for name,stat in stats.items()},
    'menu_tested':False,'race_tested':False,
    'historical_failed_steps':[step for step in steps if step['exit']],
}
if args.patch_record:
    manifest['generator']['local_patch_record'] = json.loads(args.patch_record.read_text())
    manifest['generator']['local_patch_record_sha256'] = hashlib.file_digest(args.patch_record.open('rb'),'sha256').hexdigest()
if args.lifter_file:
    manifest['generator']['lifter_sha256'] = hashlib.file_digest(args.lifter_file.open('rb'),'sha256').hexdigest()
path = gen.parent/'generated-manifest.json'
path.write_text(json.dumps(manifest,indent=2))
result = subprocess.run([sys.executable,str(root/'native-engine/verify_generated.py'),
    '--generated',str(gen),'--manifest',str(path),'--cmake-output',str(logs/'generated-sources.cmake'),
    '--record',str(logs/'verified-generated.json')])
if result.returncode:
    raise SystemExit(result.returncode)
print(json.dumps({'manifest':str(path),'files':len(files),'unimplemented':manifest['unimplemented']}))

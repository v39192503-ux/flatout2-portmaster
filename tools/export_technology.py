"""Export the immutable v0.4 Git source, not game inputs or build artifacts."""
import argparse,hashlib,json,subprocess
from pathlib import Path
P=argparse.ArgumentParser(description=__doc__);P.add_argument('--output',required=True,type=Path);a=P.parse_args()
root=Path(__file__).resolve().parents[1];out=a.output.resolve();out.mkdir(parents=True,exist_ok=True)
G=['git','-c','safe.directory='+str(root),'-C',str(root)]
commit=subprocess.check_output(G+['rev-parse','v0.4^{commit}'],text=True).strip()
assert commit=='5f82438df68f43c74e4ef5a5e09587033efbb9d2','Unexpected release tag'
bundle=out/'source-v0.4.bundle'
if bundle.exists():raise SystemExit('Refusing to overwrite existing source bundle')
subprocess.run(G+['bundle','create',str(bundle),'v0.4'],check=True)
subprocess.run(G+['bundle','verify',str(bundle)],check=True,capture_output=True)
raw=subprocess.check_output(G+['ls-tree','-rz','--full-tree','v0.4']);rows=[]
entries=[v.split(b'\t',1)for v in raw.split(b'\0')if v]
proc=subprocess.Popen(G+['cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
def category(p):
 if p.startswith(('android-prototype/dependencies/pcrecomp-compatible/','android-prototype/variant-build/x87-support/pcrecomp-patched/')):return 'universal-candidate-generator-sdk'
 if '/third_party/mojoshader/'in p:return 'universal-candidate-unmodified-shader-library'
 if p.startswith('android-prototype/variant-build/x87-support/'):return 'universal-candidate-x87-and-tests'
 if '/runtime/native/'in p or '/runtime/guest/fo2_'in p or p.endswith(('apply_aspect.py','GameData.java')):return 'flatout2-specific'
 if '/runtime/'in p or p.startswith(('android-prototype/native-engine/','android-prototype/app/','android-prototype/variant-build/','android-prototype/variant-analysis/')):return 'mixed-review-before-reuse'
 return 'provenance-documentation-test-or-tooling'
for info,name in entries:
 mode,typ,oid=info.decode().split();p=name.decode();assert typ=='blob'and mode=='100644'
 assert not p.startswith(('Files/','.attachments/'))and not p.lower().endswith(('.apk','.exe','.dll','.bfs','.sav','.so','.o','.jks','.keystore','.pem','.key'))
 proc.stdin.write(oid.encode()+b'\n');proc.stdin.flush();header=proc.stdout.readline().split();size=int(header[2]);data=proc.stdout.read(size);assert proc.stdout.read(1)==b'\n'
 rows.append({'path':p,'git_blob':oid,'bytes':size,'sha256':hashlib.sha256(data).hexdigest(),'classification':category(p)})
proc.stdin.close();assert proc.wait()==0
(out/'source-inventory.json').write_text(json.dumps(rows,indent=2)+'\n')
record={'schema':1,'source_tag':'v0.4','source_commit':commit,'bundle':'source-v0.4.bundle','bundle_bytes':bundle.stat().st_size,'bundle_sha256':hashlib.sha256(bundle.read_bytes()).hexdigest(),'inventory_sha256':hashlib.sha256((out/'source-inventory.json').read_bytes()).hexdigest(),'files':len(rows),'game_data_generated_game_C_native_binaries_signing_keys_included':False,'classification_is_review_guidance_not_plug_and_play_API':True,'large_dependencies':'Pinned separately; not duplicated','full_clean_rebuild_verified':False}
(out/'export-manifest.json').write_text(json.dumps(record,indent=2)+'\n');print(json.dumps(record,indent=2))

set -eu
cd /tmp/flatout2-android-20261115-00lyOI
mkdir -p deps/runtime-parent deps/pcrecomp-compatible
python3 - <<'REMOTE'
import tarfile
with tarfile.open('runtime-parent-inputs.tar.gz') as t:t.extractall('deps/runtime-parent',filter='data')
REMOTE
GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null git -C deps/pcrecomp-compatible init
GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null git -C deps/pcrecomp-compatible remote add origin https://github.com/sp00nznet/pcrecomp.git
GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null git -C deps/pcrecomp-compatible fetch --depth=1 origin 35548b8d0fd8aa853da67edcf7cd6134f6b9cdc7
GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null git -C deps/pcrecomp-compatible checkout --detach FETCH_HEAD
GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null git -C deps/pcrecomp-compatible -c user.name='FlatOut2 Task Build' -c user.email='build@localhost.invalid' am --3way "$PWD"/deps/runtime-parent/patches/pcrecomp/*.patch
python3 - <<'REMOTE'
from pathlib import Path
import shutil,hashlib,json,subprocess
pc=Path('deps/pcrecomp-compatible');parent=Path('deps/runtime-parent');rows=[]
for f in (parent/'ports/r36s/sdk/include/recomp32').iterdir():
 if f.is_file() and f.suffix in ['.h','.c']:
  dst=pc/'runtime/recomp32'/f.name;shutil.copyfile(f,dst);rows.append({'path':str(dst),'sha256':hashlib.file_digest(dst.open('rb'),'sha256').hexdigest()})
record={'baseline':'35548b8d0fd8aa853da67edcf7cd6134f6b9cdc7','parent_source':'manuelpllull/nfsu2-recompiled-r36s@50a2fe4b8037719c8ce577fbb4a471d5f2084d6b','patch_count':14,'patched_tree':subprocess.check_output(['git','-C',str(pc),'rev-parse','HEAD^{tree}'],text=True).strip(),'runtime_overlay':rows}
Path('artifacts/pcrecomp-compatible-provenance.json').write_text(json.dumps(record,indent=2));print(json.dumps(record,indent=2))
REMOTE

set -eu
cd /tmp/flatout2-android-20261115-00lyOI
python3 - <<'REMOTE'
import tarfile,pathlib
with tarfile.open('downloads/cabextract-1.11.tar.gz') as t:t.extractall('deps',filter='data')
REMOTE
cd deps/cabextract-1.11
./configure --prefix="$PWD/local" CC=/usr/bin/gcc > ../../artifacts/cabextract-configure.log 2>&1
../../deps/android-ndk-r29/prebuilt/linux-x86_64/bin/make -j2 > ../../artifacts/cabextract-build.log 2>&1
./cabextract --version
mkdir -p ../../artifacts/directx
./cabextract -d ../../artifacts/directx -F '*d3dx9_30*x86*' ../../downloads/directx_Jun2010_redist.exe
for cab in ../../artifacts/directx/*.cab; do ./cabextract -d ../../artifacts/directx -F 'd3dx9_30.dll' "$cab"; done
cd ../..
python3 - <<'REMOTE'
import pathlib,hashlib,json
p=pathlib.Path('artifacts/directx/d3dx9_30.dll');d={'bytes':p.stat().st_size,'md5':hashlib.file_digest(p.open('rb'),'md5').hexdigest(),'sha256':hashlib.file_digest(p.open('rb'),'sha256').hexdigest(),'source':'Official Microsoft DirectX June 2010 redist; archive extracted only, installer not executed'};pathlib.Path('artifacts/directx/d3dx9_30-provenance.json').write_text(json.dumps(d,indent=2));print(json.dumps(d,indent=2))
REMOTE

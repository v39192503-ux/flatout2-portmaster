set -eu
cd /tmp/flatout2-android-20261115-00lyOI
python3 - <<'PY'
import pathlib,zipfile,tarfile,hashlib
p=pathlib.Path('downloads')
assert hashlib.file_digest((p/'android-ndk-r29-linux.zip').open('rb'),'sha1').hexdigest()=='87e2bb7e9be5d6a1c6cdf5ec40dd4e0c6d07c30b'
checks={line.split()[1].lstrip('*'):line.split()[0] for line in (p/'cmake-3.31.6-SHA-256.txt').read_text().splitlines()}
assert hashlib.file_digest((p/'cmake-3.31.6-linux-x86_64.tar.gz').open('rb'),'sha256').hexdigest()==checks['cmake-3.31.6-linux-x86_64.tar.gz']
for name in ['android-ndk-r29-linux.zip','ninja-linux.zip']:
 with zipfile.ZipFile(p/name) as z:
  assert z.testzip() is None
  target=pathlib.Path('deps/ninja') if name.startswith('ninja') else pathlib.Path('deps')
  z.extractall(target)
  for i in z.infolist():
   f=target/i.filename
   if f.is_file():f.chmod((i.external_attr>>16)&0o777 or 0o644)
for name in ['SDL2-2.32.10.tar.gz','cmake-3.31.6-linux-x86_64.tar.gz']:
 with tarfile.open(p/name) as t:
  for i in t:
   if i.name.startswith('/') or '..' in pathlib.Path(i.name).parts:raise ValueError('unsafe archive path')
   t.extract(i,'deps',filter='data')
print('Archive integrity and available authoritative checksums passed.')
PY
./deps/cmake-3.31.6-linux-x86_64/bin/cmake -S deps/SDL2-2.32.10 -B build/sdl -G Ninja \
 -DCMAKE_MAKE_PROGRAM="$PWD/deps/ninja/ninja" \
 -DCMAKE_TOOLCHAIN_FILE="$PWD/deps/android-ndk-r29/build/cmake/android.toolchain.cmake" \
 -DANDROID_ABI=arm64-v8a -DANDROID_PLATFORM=android-29 -DANDROID_STL=c++_shared \
 -DCMAKE_BUILD_TYPE=Release -DSDL_SHARED=ON -DSDL_STATIC=OFF -DSDL_TEST=OFF \
 -DSDL_HIDAPI=OFF -DSDL_JOYSTICK=ON -DSDL_OPENGLES=ON -DSDL_VULKAN=OFF
./deps/cmake-3.31.6-linux-x86_64/bin/cmake --build build/sdl --parallel 2
cp build/sdl/libSDL2.so artifacts/
cp downloads/manifest.json artifacts/download-manifest.json
cp deps/SDL2-2.32.10/LICENSE.txt artifacts/SDL2-LICENSE.txt
cp deps/android-ndk-r29/source.properties artifacts/ndk-source.properties
./deps/android-ndk-r29/toolchains/llvm/prebuilt/linux-x86_64/bin/llvm-readelf -h -d artifacts/libSDL2.so > artifacts/SDL2-elf.txt
python3 - <<'PY'
from pathlib import Path
import hashlib,json,tarfile
root=Path('artifacts')
with tarfile.open(root/'sdl-android-java.tar.gz','w:gz') as t:
 for p in sorted(Path('deps/SDL2-2.32.10/android-project/app/src/main/java').rglob('*.java')):t.add(p,arcname=str(p.relative_to('deps/SDL2-2.32.10/android-project/app/src/main/java')))
entries=[{'path':str(p),'bytes':p.stat().st_size,'sha256':hashlib.file_digest(p.open('rb'),'sha256').hexdigest()} for p in sorted(root.iterdir()) if p.is_file()]
(root/'manifest.json').write_text(json.dumps(entries,indent=2))
print(json.dumps(entries,indent=2))
PY

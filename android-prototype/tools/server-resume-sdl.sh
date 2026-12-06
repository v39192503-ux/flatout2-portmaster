set -eu
cd /tmp/flatout2-android-20261115-00lyOI
python3 - <<'REMOTE'
import pathlib,zipfile,stat
root=pathlib.Path('deps').resolve();count=0
with zipfile.ZipFile('downloads/android-ndk-r29-linux.zip') as z:
 for i in z.infolist():
  if stat.S_ISLNK(i.external_attr>>16):
   path=root/i.filename;target=z.read(i).decode()
   if not (path.parent/target).resolve().is_relative_to(root):raise ValueError('unsafe link')
   if not path.is_symlink():
    assert path.is_file() and path.read_bytes()==z.read(i)
    path.unlink();path.symlink_to(target);count+=1
print('Restored ZIP symlinks:',count)
REMOTE
./deps/cmake-3.31.6-linux-x86_64/bin/cmake -S deps/SDL2-2.32.10 -B build/sdl -G Ninja -DCMAKE_MAKE_PROGRAM="$PWD/deps/ninja/ninja" -DCMAKE_TOOLCHAIN_FILE="$PWD/deps/android-ndk-r29/build/cmake/android.toolchain.cmake" -DANDROID_ABI=arm64-v8a -DANDROID_PLATFORM=android-29 -DANDROID_STL=c++_shared -DCMAKE_BUILD_TYPE=Release -DSDL_SHARED=ON -DSDL_STATIC=OFF -DSDL_TEST=OFF -DSDL_HIDAPI=OFF -DSDL_JOYSTICK=ON -DSDL_OPENGLES=ON -DSDL_VULKAN=OFF
./deps/cmake-3.31.6-linux-x86_64/bin/cmake --build build/sdl --parallel 2
cp build/sdl/libSDL2.so artifacts/
cp downloads/manifest.json artifacts/download-manifest.json
cp deps/SDL2-2.32.10/LICENSE.txt artifacts/SDL2-LICENSE.txt
cp deps/android-ndk-r29/source.properties artifacts/ndk-source.properties
./deps/android-ndk-r29/toolchains/llvm/prebuilt/linux-x86_64/bin/llvm-readelf -h -d artifacts/libSDL2.so > artifacts/SDL2-elf.txt
python3 - <<'REMOTE'
from pathlib import Path
import hashlib,json,tarfile
root=Path('artifacts')
with tarfile.open(root/'sdl-android-java.tar.gz','w:gz') as t:
 for p in sorted(Path('deps/SDL2-2.32.10/android-project/app/src/main/java').rglob('*.java')):t.add(p,arcname=str(p.relative_to('deps/SDL2-2.32.10/android-project/app/src/main/java')))
entries=[{'path':str(p),'bytes':p.stat().st_size,'sha256':hashlib.file_digest(p.open('rb'),'sha256').hexdigest()} for p in sorted(root.iterdir()) if p.is_file()]
(root/'manifest.json').write_text(json.dumps(entries,indent=2))
print(json.dumps(entries,indent=2))
REMOTE

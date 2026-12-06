set -u
cd /tmp/flatout2-android-20261115-00lyOI
mkdir -p native-engine artifacts/native-engine
python3 - <<'REMOTE'
import tarfile,os,time
from pathlib import Path
with tarfile.open('native-engine-source.tar.gz') as t:t.extractall('native-engine',filter='data')
now=time.time()
for p in Path('native-engine').iterdir():
 if p.is_file():os.utime(p,(now,now))
REMOTE
./deps/cmake-3.31.6-linux-x86_64/bin/cmake -S native-engine -B build/native-engine -G Ninja  -DCMAKE_MAKE_PROGRAM="$PWD/deps/ninja/ninja"  -DCMAKE_TOOLCHAIN_FILE="$PWD/deps/android-ndk-r29/build/cmake/android.toolchain.cmake"  -DANDROID_ABI=arm64-v8a -DANDROID_PLATFORM=android-29 -DANDROID_STL=c++_shared -DCMAKE_BUILD_TYPE=Release  -DPORT_SOURCE_DIR="$PWD/source/flatout2-portmaster-309425a70954afb27c2fb39958369b51b924bfbe"  -DPCRECOMP_RUNTIME_DIR="$PWD/deps/pcrecomp-compatible/runtime/recomp32"  -DSDL2_SOURCE_DIR="$PWD/deps/SDL2-2.32.10" -DSDL2_SOURCE_ARCHIVE="$PWD/downloads/SDL2-2.32.10.tar.gz"  > artifacts/native-engine/configure.log 2>&1
echo "$?" > artifacts/native-engine/configure.exit
for target in renderer_objects runtime_guest_objects bridge_objects native_audio_objects native_video_objects host_objects mojoshader_objects; do
 ./deps/cmake-3.31.6-linux-x86_64/bin/cmake --build build/native-engine --target "$target" --parallel 1 --verbose > "artifacts/native-engine/$target.log" 2>&1
 code=$?
 echo "$code" > "artifacts/native-engine/$target.exit"
 echo "$target exit $code"
 if [ "$code" != 0 ]; then tail -22 "artifacts/native-engine/$target.log"; fi
done
cp build/native-engine/staged-patches.json build/native-engine/verified-inputs.json build/native-engine/compile_commands.json artifacts/native-engine/

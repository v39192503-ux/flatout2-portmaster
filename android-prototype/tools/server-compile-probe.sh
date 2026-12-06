set -u
cd /tmp/flatout2-android-20261115-00lyOI
mkdir -p compile-probe source artifacts/compile-probe
python3 - <<'REMOTE'
import tarfile
for src,dst in [('downloads/port-source.tar.gz','source'),('compile-probe.tar.gz','compile-probe')]:
 with tarfile.open(src) as t:t.extractall(dst,filter='data')
REMOTE
./deps/cmake-3.31.6-linux-x86_64/bin/cmake -S compile-probe -B build/renderer-android -G Ninja  -DCMAKE_MAKE_PROGRAM="$PWD/deps/ninja/ninja"  -DCMAKE_TOOLCHAIN_FILE="$PWD/deps/android-ndk-r29/build/cmake/android.toolchain.cmake"  -DANDROID_ABI=arm64-v8a -DANDROID_PLATFORM=android-29 -DANDROID_STL=c++_shared -DCMAKE_BUILD_TYPE=Release  -DPORT_SOURCE_DIR="$PWD/source/flatout2-portmaster-309425a70954afb27c2fb39958369b51b924bfbe"  -DSDL2_SOURCE_DIR="$PWD/deps/SDL2-2.32.10" -DSDL2_SOURCE_ARCHIVE="$PWD/downloads/SDL2-2.32.10.tar.gz"  > artifacts/compile-probe/configure.log 2>&1
config=$?
echo "$config" > artifacts/compile-probe/configure.exit
if [ "$config" = 0 ]; then
 ./deps/cmake-3.31.6-linux-x86_64/bin/cmake --build build/renderer-android --target mojoshader_objects --parallel 2 --verbose > artifacts/compile-probe/mojoshader.log 2>&1
 echo "$?" > artifacts/compile-probe/mojoshader.exit
 ./deps/cmake-3.31.6-linux-x86_64/bin/cmake --build build/renderer-android --target renderer_objects --parallel 2 --verbose > artifacts/compile-probe/renderer.log 2>&1
 echo "$?" > artifacts/compile-probe/renderer.exit
 cp build/renderer-android/compile_commands.json build/renderer-android/verified-inputs.json artifacts/compile-probe/
fi
cat artifacts/compile-probe/*.exit
tail -45 artifacts/compile-probe/renderer.log 2>/dev/null || tail -25 artifacts/compile-probe/configure.log

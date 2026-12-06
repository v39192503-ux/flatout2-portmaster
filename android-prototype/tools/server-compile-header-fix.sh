set -u
cd /tmp/flatout2-android-20261115-00lyOI
python3 - <<'REMOTE'
import tarfile,pathlib,shutil
with tarfile.open('compile-probe.tar.gz') as t:t.extractall('compile-probe',filter='data')
src=pathlib.Path('build/renderer-android/compile_commands.json');dst=pathlib.Path('artifacts/compile-probe/baseline-compile_commands.json')
if src.exists() and not dst.exists():shutil.copyfile(src,dst)
REMOTE
./deps/cmake-3.31.6-linux-x86_64/bin/cmake -S compile-probe -B build/renderer-android -DFO2_ANDROID_HEADER_FIXES=ON > artifacts/compile-probe/configure-header-fix.log 2>&1
code=$?
echo "$code" > artifacts/compile-probe/configure-header-fix.exit
if [ "$code" = 0 ]; then
 ./deps/cmake-3.31.6-linux-x86_64/bin/cmake --build build/renderer-android --target renderer_objects --parallel 2 --verbose > artifacts/compile-probe/renderer-header-fix.log 2>&1
 echo "$?" > artifacts/compile-probe/renderer-header-fix.exit
 cp build/renderer-android/compile_commands.json artifacts/compile-probe/header-fix-compile_commands.json
 find build/renderer-android -maxdepth 2 -name '*patch*' -o -name '*stage*'
fi
tail -45 artifacts/compile-probe/renderer-header-fix.log 2>/dev/null || tail -20 artifacts/compile-probe/configure-header-fix.log

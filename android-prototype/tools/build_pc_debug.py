#!/usr/bin/env python3
"""Builds the launcher APK on a PC (aapt2 + javac + d8 + apksigner), no Gradle.

Native libraries and extra assets are NOT part of the repository. Point --libs and --extra-assets at local
folders (lib/arm64-v8a layout: libmain.so, libSDL2.so, ...). Nothing from them is ever committed.
"""
import argparse, os, shutil, subprocess, sys, zipfile, glob

ap = argparse.ArgumentParser()
ap.add_argument('--tools', required=True, help='folder with build-tools, platform-35 (android.jar)')
ap.add_argument('--app', default=os.path.join(os.path.dirname(__file__), '..', 'app'))
ap.add_argument('--out', required=True)
ap.add_argument('--libs', help='folder with the arm64-v8a .so files (local only)')
ap.add_argument('--extra-assets', help='folder merged into assets/ (local only)')
ap.add_argument('--ks', required=True)
ap.add_argument('--ks-pass-file', required=True)
ap.add_argument('--alias', default='devkit-build')
ap.add_argument('--java-home')
a = ap.parse_args()

bt = os.path.join(a.tools, 'build-tools')
jar = os.path.join(a.tools, 'platform-35', 'android.jar')
app = os.path.abspath(a.app)
work = os.path.join(os.path.abspath(a.out), 'work')
shutil.rmtree(work, ignore_errors=True)
for d in ('gen', 'classes', 'dex'):
    os.makedirs(os.path.join(work, d))
jh = a.java_home or os.environ.get('JAVA_HOME', '')
def tool(n): return os.path.join(jh, 'bin', n + '.exe') if jh else n
def run(cmd):
    if cmd[0].lower().endswith('.bat'): cmd = ['cmd', '/c'] + cmd
    r = subprocess.run(cmd, capture_output=True, text=True, shell=False)
    if r.returncode:
        print(' '.join(cmd)[:300]); print((r.stdout + r.stderr)[-2500:]); sys.exit(1)
    return r.stdout

run([os.path.join(bt, 'aapt2.exe'), 'compile', '--dir', os.path.join(app, 'res'), '-o', os.path.join(work, 'res.zip')])
base = os.path.join(work, 'base.apk')
run([os.path.join(bt, 'aapt2.exe'), 'link', '-o', base, '-I', jar, '--manifest', os.path.join(app, 'AndroidManifest.xml'),
     '--java', os.path.join(work, 'gen'), '--auto-add-overlay', '-R', os.path.join(work, 'res.zip')])
src = [f for f in glob.glob(os.path.join(app, 'src', '**', '*.java'), recursive=True)] + \
      glob.glob(os.path.join(work, 'gen', '**', '*.java'), recursive=True)
lst = os.path.join(work, 'sources.txt')
open(lst, 'w', encoding='utf-8').write('\n'.join('"%s"' % s.replace('\\', '/') for s in src))
run([tool('javac'), '-encoding', 'UTF-8', '--release', '8', '-nowarn', '-cp', jar, '-d', os.path.join(work, 'classes'), '@' + lst])
cj = os.path.join(work, 'classes.jar')
run([tool('jar'), 'cf', cj, '-C', os.path.join(work, 'classes'), '.'])
run([os.path.join(bt, 'd8.bat'), '--release', '--min-api', '29', '--lib', jar, '--output', os.path.join(work, 'dex'), cj])

unsigned = os.path.join(work, 'unsigned.apk')
with zipfile.ZipFile(base) as zin, zipfile.ZipFile(unsigned, 'w', zipfile.ZIP_DEFLATED) as z:
    for i in zin.infolist():
        z.writestr(i, zin.read(i.filename), compress_type=zipfile.ZIP_STORED if i.filename.endswith('.arsc') else zipfile.ZIP_DEFLATED)
    z.write(os.path.join(work, 'dex', 'classes.dex'), 'classes.dex')
    seen = set(z.namelist())
    def add_tree(root, prefix):
        for r, _, fs in os.walk(root):
            for f in fs:
                p = os.path.join(r, f)
                n = prefix + os.path.relpath(p, root).replace('\\', '/')
                if n in seen: continue  # repo assets win over local extras
                seen.add(n); z.write(p, n)
    add_tree(os.path.join(app, 'assets'), 'assets/')
    if a.extra_assets: add_tree(a.extra_assets, 'assets/')
    if a.libs:
        for so in glob.glob(os.path.join(a.libs, '*.so')):
            z.write(so, 'lib/arm64-v8a/' + os.path.basename(so))
aligned = os.path.join(work, 'aligned.apk')
run([os.path.join(bt, 'zipalign.exe'), '-f', '-p', '16384', unsigned, aligned])
final = os.path.join(os.path.abspath(a.out), 'FlatOut2-fork-debug.apk')
if os.path.exists(final): os.remove(final)
run([os.path.join(bt, 'apksigner.bat'), 'sign', '--ks', a.ks, '--ks-pass', 'file:' + a.ks_pass_file, '--ks-key-alias', a.alias,
     '--out', final, aligned])
run([os.path.join(bt, 'apksigner.bat'), 'verify', final])
print('APK:', final, round(os.path.getsize(final) / 1e6, 1), 'MB')

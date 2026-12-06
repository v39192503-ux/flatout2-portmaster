"""Verify an actual signed prototype APK; does not install it or assert gameplay."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import zipfile
import zlib

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('apk',type=Path)
parser.add_argument('--report',required=True,type=Path)
parser.add_argument('--version-code',default='1')
parser.add_argument('--version-name',default='0.1-prototype')
parser.add_argument('--allow-private-bundle',action='store_true',help='Explicitly verify a user-authorized private bundled game; not permission to distribute')
args = parser.parse_args()
apk = args.apk.resolve()
root = Path(__file__).resolve().parents[1]
report = {'apk':str(apk),'bytes':apk.stat().st_size,
          'sha256':hashlib.file_digest(apk.open('rb'),'sha256').hexdigest(),
          'installed':False,'menu_tested':False,'race_tested':False}

def run(command):
    result = subprocess.run(command,capture_output=True,text=True)
    if result.returncode:
        raise RuntimeError(str(command[0])+' failed: '+result.stderr[-4000:])
    return result.stdout+result.stderr

report['badging'] = run(['aapt2','dump','badging',str(apk)])
for fragment in ["name='flatout.com'","versionCode='"+args.version_code+"'","versionName='"+args.version_name+"'","native-code: 'arm64-v8a'"]:
    if fragment not in report['badging']:
        raise ValueError('APK identity/ABI mismatch: '+fragment)
report['signature'] = run(['apksigner','verify','--verbose','--print-certs',str(apk)])
expected_certificate='280d9fc01f919a3bd0f0309a4207bf8748941eac281c30450a1815801f58712c'
if expected_certificate not in report['signature'].lower() or 'CN=flatout.com' not in report['signature']:
    raise ValueError('APK is not signed with the dedicated prototype certificate')
with zipfile.ZipFile(apk) as archive:
    bad = archive.testzip()
    if bad:
        raise ValueError('Corrupt ZIP entry: '+bad)
    names = archive.namelist()
    if int(args.version_code)>=2 and 'lib/arm64-v8a/libSDLhidcompat.so' not in names:
        raise ValueError('Missing disabled-HID JNI compatibility library')
    components=json.loads(archive.read('assets/runtime-components.json'))
    actual_main=archive.read('lib/arm64-v8a/libmain.so')
    if (components['engine']['bytes']!=len(actual_main) or
            components['engine']['sha256']!=hashlib.sha256(actual_main).hexdigest()):
        raise ValueError('Embedded engine identity metadata differs from actual APK library')
    for required in ['AndroidManifest.xml','classes.dex','lib/arm64-v8a/libSDL2.so','lib/arm64-v8a/libmain.so','lib/arm64-v8a/libc++_shared.so']:
        if required not in names:
            raise ValueError('Missing actual APK input: '+required)
    if any(name.lower().endswith(('.exe','.dll','.bfs','.asi','.bat')) for name in names):
        raise ValueError('Game input data must not be bundled in APK')
    bundle_names={n for n in names if n.startswith('assets/bundled-game/')}
    if bundle_names and not args.allow_private_bundle:
        raise ValueError('Private game bundle needs explicit --allow-private-bundle verification')
    if args.allow_private_bundle:
        manifest_name='assets/bundled-game/manifest.json'
        if manifest_name not in bundle_names or archive.getinfo(manifest_name).file_size>1048576:
            raise ValueError('Missing/oversized private bundle manifest')
        manifest_data=archive.read(manifest_name);manifest=json.loads(manifest_data)
        required={'FlatOut2.exe','d3dx9_30.dll','fo2a.bfs','fo2b.bfs','fo2c.bfs','patch1.bfs','filesystem','patch'}
        if manifest['version']!=1 or {f['name'] for f in manifest['files']}!=required or len(manifest['files'])!=len(required):
            raise ValueError('Unexpected bundled game file scope')
        expected_assets={manifest_name};verified_files=[]
        for entry in manifest['files']:
            file_sha=hashlib.sha256();file_md5=hashlib.md5();file_size=0
            for chunk in entry['chunks']:
                asset='assets/'+chunk['asset']
                if asset in expected_assets or not re.fullmatch(r'assets/bundled-game/[A-Za-z0-9._-]+',asset):raise ValueError('Unsafe/repeated bundle asset')
                expected_assets.add(asset)
                compressed_sha=hashlib.sha256();plain_sha=hashlib.sha256();compressed_size=plain_size=0
                if chunk['encoding'] not in ('stored','deflate-raw') or not 0<chunk['size']<=64*1024*1024:raise ValueError('Invalid chunk contract')
                inflater=zlib.decompressobj(-15) if chunk['encoding']=='deflate-raw' else None
                def accept(raw):
                    plain_sha.update(raw);file_sha.update(raw);file_md5.update(raw)
                with archive.open(asset) as input:
                    while block:=input.read(65536):
                        compressed_sha.update(block);compressed_size+=len(block)
                        raw=inflater.decompress(block,64*1024*1024+1) if inflater else block
                        if inflater and (inflater.unconsumed_tail or inflater.unused_data):raise ValueError('Oversized/trailing deflate chunk')
                        plain_size+=len(raw)
                        if plain_size>chunk['size']:raise ValueError('Oversized raw chunk')
                        accept(raw)
                if inflater and not inflater.eof:raise ValueError('Truncated deflate chunk')
                if compressed_size!=chunk['compressed_size'] or compressed_sha.hexdigest()!=chunk['compressed_sha256'] or plain_size!=chunk['size'] or plain_sha.hexdigest()!=chunk['sha256']:raise ValueError('Bundled chunk hash/size mismatch')
                file_size+=plain_size
            if file_size!=entry['size'] or file_sha.hexdigest()!=entry['sha256']:raise ValueError('Bundled complete file hash mismatch')
            if entry['name']=='FlatOut2.exe' and (file_size!=2990080 or file_md5.hexdigest()!='40078c35de1366488d7c3dc761008cd4'):raise ValueError('Unsupported bundled EXE')
            if entry['name']=='d3dx9_30.dll' and file_sha.hexdigest()!='5edeed79f2359527a55b8189cfa8b9b121cd608d44eead905a0f3436938ad532':raise ValueError('Unsupported bundled D3DX')
            verified_files.append({'name':entry['name'],'bytes':file_size,'sha256':file_sha.hexdigest()})
        if expected_assets!=bundle_names:raise ValueError('Unmanifested or missing private game assets')
        report['private_bundle']={'manifest_sha256':hashlib.sha256(manifest_data).hexdigest(),'files':verified_files,'all_chunks_inflated_and_verified':True,'installed_extraction_tested':False}
    if any(name.startswith('lib/') and not name.startswith('lib/arm64-v8a/') for name in names):
        raise ValueError('Unexpected Android ABI')
    libraries=[]
    for name in names:
        if not name.startswith('lib/') or not name.endswith('.so'):
            continue
        data=archive.read(name)
        if data[:6] != b'\x7fELF\x02\x01' or int.from_bytes(data[18:20],'little') != 183:
            raise ValueError('Not ELF64 AArch64: '+name)
        local = root/'build/apk-verification'/Path(name).name
        local.parent.mkdir(parents=True,exist_ok=True)
        local.write_bytes(data)
        dynamic=run(['readelf','-d',str(local)])
        for line in dynamic.splitlines():
            if '(RPATH)' in line or '(RUNPATH)' in line:
                if not re.search(r'\[\$ORIGIN\]',line):
                    raise ValueError('Build/private runtime search path must not enter standalone APK: '+name)
        segments=run(['readelf','-l',str(local)])
        loads=[line for line in segments.splitlines() if re.match(r'\s*LOAD\s',line)]
        if not loads or any(not line.rstrip().endswith('0x4000') for line in loads):
            raise ValueError('Expected 16KiB LOAD alignment: '+name)
        libraries.append({'path':name,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),
                          'dynamic':dynamic,'segments':segments})
report['libraries']=libraries
report['zip_integrity']='passed'
args.report.write_text(json.dumps(report,indent=2))
print(json.dumps({k:report[k] for k in ['apk','bytes','sha256','zip_integrity','installed','menu_tested','race_tested']},indent=2))

set -eu
cd /tmp/flatout2-android-20261115-00lyOI
python3 - <<'REMOTE'
import urllib.request,pathlib,hashlib,json,zipfile,tarfile,sys,platform
print('server Python',sys.version.split()[0],platform.machine())
p=pathlib.Path('downloads/pcrecomp-837e037f4cde5f077e47033875df48d224185a01.tar.gz');url='https://codeload.github.com/sp00nznet/pcrecomp/tar.gz/837e037f4cde5f077e47033875df48d224185a01'
with urllib.request.urlopen(url,timeout=45) as r:p.write_bytes(r.read())
entries=[{'path':str(p),'url':url,'sha256':hashlib.file_digest(p.open('rb'),'sha256').hexdigest(),'bytes':p.stat().st_size}]
with tarfile.open(p) as t:t.extractall('deps',filter='data')
lib=pathlib.Path('deps/python-variant');lib.mkdir(exist_ok=True)
for pkg,version in [('capstone','5.0.6'),('pefile','2024.8.26')]:
 meta=json.load(urllib.request.urlopen('https://pypi.org/pypi/'+pkg+'/'+version+'/json',timeout=30))
 candidates=[x for x in meta['urls'] if x['filename'].endswith('.whl') and ('none-any.whl' in x['filename'] or ('manylinux' in x['filename'] and 'x86_64' in x['filename']))]
 if not candidates:raise RuntimeError('No compatible wheel for '+pkg)
 item=candidates[0];file=pathlib.Path('downloads')/item['filename']
 with urllib.request.urlopen(item['url'],timeout=45) as r:file.write_bytes(r.read())
 sha=hashlib.file_digest(file.open('rb'),'sha256').hexdigest();assert sha==item['digests']['sha256']
 with zipfile.ZipFile(file) as z:
  assert z.testzip() is None;z.extractall(lib)
 entries.append({'path':str(file),'url':item['url'],'sha256':sha,'bytes':file.stat().st_size})
pathlib.Path('artifacts/variant-dependencies.json').write_text(json.dumps(entries,indent=2))
sys.path.insert(0,str(lib));import capstone,pefile
md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_32);assert next(md.disasm(b'\x90',0)).mnemonic=='nop'
exe=pathlib.Path('variant/input/FlatOut2.exe');assert hashlib.file_digest(exe.open('rb'),'md5').hexdigest()=='40078c35de1366488d7c3dc761008cd4';pe=pefile.PE(str(exe));print('current PE',hex(pe.FILE_HEADER.Machine),hex(pe.OPTIONAL_HEADER.ImageBase),hex(pe.OPTIONAL_HEADER.AddressOfEntryPoint))
print(json.dumps(entries,indent=2))
for f in pathlib.Path('deps/pcrecomp-837e037f4cde5f077e47033875df48d224185a01').glob('AGENTS*'):print('pcrecomp instruction file',f)
REMOTE

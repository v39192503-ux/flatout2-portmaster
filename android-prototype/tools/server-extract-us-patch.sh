set -eu
cd /tmp/flatout2-android-20261115-00lyOI
mkdir -p deps/unshield artifacts/us-patch/cabinets
python3 - <<'REMOTE'
import pathlib,urllib.request,hashlib,tarfile,io,struct,json
rows=[]
for name in ['unshield_1.4.2-1_amd64.deb','libunshield0_1.4.2-1_amd64.deb']:
 url='https://deb.debian.org/debian/pool/main/u/unshield/'+name;p=pathlib.Path('downloads')/name
 with urllib.request.urlopen(url,timeout=30) as r:p.write_bytes(r.read())
 b=p.read_bytes();assert b[:8]==b'!<arch>\n';pos=8
 while pos+60<=len(b):
  hdr=b[pos:pos+60];n=hdr[:16].decode().strip().rstrip('/');size=int(hdr[48:58]);data=b[pos+60:pos+60+size]
  if n.startswith('data.tar'):
   with tarfile.open(fileobj=io.BytesIO(data)) as t:t.extractall('deps/unshield',filter='data')
  pos+=60+size+(size%2)
 rows.append({'url':url,'file':str(p),'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)})
pathlib.Path('artifacts/us-patch/unshield-provenance.json').write_text(json.dumps(rows,indent=2))
b=pathlib.Path('downloads/flatout2_update_US_10-11_12.exe').read_bytes()
# Carve the three self-extractor payload streams; never execute the installer.
for name,start,end in [('data1.cab',121897,606372),('data1.hdr',606412,622187),('data2.cab',622228,len(b))]:
 assert b[start:start+4]==b'ISc(';pathlib.Path('artifacts/us-patch/cabinets',name).write_bytes(b[start:end])
REMOTE
LD_LIBRARY_PATH="$PWD/deps/unshield/usr/lib/x86_64-linux-gnu" ./deps/unshield/usr/bin/unshield l artifacts/us-patch/cabinets/data1.cab > artifacts/us-patch/files.txt
head -30 artifacts/us-patch/files.txt
LD_LIBRARY_PATH="$PWD/deps/unshield/usr/lib/x86_64-linux-gnu" ./deps/unshield/usr/bin/unshield -d artifacts/us-patch/extracted x artifacts/us-patch/cabinets/data1.cab > artifacts/us-patch/extraction.txt
python3 - <<'REMOTE'
import pathlib,hashlib,json
for p in pathlib.Path('artifacts/us-patch/extracted').rglob('*'):
 if p.name.lower()=='flatout2.exe':
  d={'path':str(p),'bytes':p.stat().st_size,'md5':hashlib.file_digest(p.open('rb'),'md5').hexdigest(),'sha256':hashlib.file_digest(p.open('rb'),'sha256').hexdigest(),'installer_executed':False};pathlib.Path('artifacts/us-patch/exe-check.json').write_text(json.dumps(d,indent=2));print(json.dumps(d,indent=2))
REMOTE

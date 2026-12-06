"""Export a committed FlatOut source tree without unrelated research or secrets."""
import argparse,hashlib,json,os,re,subprocess,zipfile
from pathlib import Path

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True,type=Path);p.add_argument('--commit',default='HEAD');p.add_argument('--binary-tag',default='v0.7.0');a=p.parse_args()
 if not re.fullmatch(r'v\d+\.\d+\.\d+',a.binary_tag):p.error('Expected a release tag such as v0.7.0')
 prefix='FlatOut2-'+a.binary_tag[1:]+'/'
 root=Path(__file__).resolve().parents[1];git=['git','-c','safe.directory='+str(root),'-C',str(root)]
 commit=subprocess.check_output(git+['rev-parse',a.commit+'^{commit}'],text=True).strip()
 excluded=('NFSU2/','research/nfs-underground2-assessment/','exports/','reports/history-cleanup-20261118/NFS_READ_ONLY_AUDIT.md')
 forbidden={'.apk','.apks','.exe','.dll','.bfs','.asi','.jks','.keystore','.sav','.so','.o','.class','.pyc','.gz','.7z','.zip','.mp4'}
 files=[]
 with zipfile.ZipFile(a.output,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6)as z:
  for entry in subprocess.check_output(git+['ls-tree','-rz','--full-tree',commit]).split(b'\0'):
   if not entry:continue
   meta,name=entry.split(b'\t',1);mode,kind,oid=meta.split();name=name.decode()
   if kind!=b'blob'or name.startswith(excluded):continue
   file=root/name;assert file.suffix.lower()not in forbidden,name
   data=os.readlink(file).encode()if file.is_symlink()else file.read_bytes()
   assert hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==oid.decode(),name
   assert (b'-----BEGIN '+b'OPENSSH PRIVATE KEY-----')not in data and (b'-----BEGIN '+b'RSA PRIVATE KEY-----')not in data,name
   z.writestr(prefix+name,data);files.append({'path':name,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()})
  z.writestr(prefix+'SOURCE_EXPORT.json',json.dumps({'source_commit':commit,'binary_source_tag':a.binary_tag,'scope':'Committed FlatOut tree; NFS project/assessment and historical technology snapshots excluded. Native dependencies, licenses and provenance are retained. Restore ignored build inputs and tools using the release README.','files':files},indent=2))
 with zipfile.ZipFile(a.output)as z:assert z.testzip()is None
 print(json.dumps({'source_commit':commit,'files':len(files),'bytes':a.output.stat().st_size}))
if __name__=='__main__':main()

"""Build private chunk assets from the read-only, exact supported local game.
No game download, executable launch, save/plugin inclusion or APK installation.
"""
import argparse, hashlib, json, os, time, zlib
from pathlib import Path

REQUIRED=('FlatOut2.exe','d3dx9_30.dll','fo2a.bfs','fo2b.bfs','fo2c.bfs','patch1.bfs','filesystem','patch')
CHUNK=64*1024*1024
IDENTITIES={'FlatOut2.exe':(2990080,'md5','40078c35de1366488d7c3dc761008cd4'),'d3dx9_30.dll':(2388176,'sha256','5edeed79f2359527a55b8189cfa8b9b121cd608d44eead905a0f3436938ad532')}
def sha(data):return hashlib.sha256(data).hexdigest()
def file_hash(path,alg='sha256'):
    with path.open('rb') as source:return hashlib.file_digest(source,alg).hexdigest()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--report',type=Path,required=True);p.add_argument('--level',type=int,choices=range(1,10),default=6);a=p.parse_args()
    source=a.source.resolve();output=a.output.resolve()
    if source==output or source in output.parents:raise ValueError('Output must be outside original game folder')
    if output.exists():raise ValueError('Use a new output directory; existing assets are retained')
    for name in REQUIRED:
        path=source/name
        if path.is_symlink() or not path.is_file() or path.stat().st_size<=0:raise ValueError('Missing/unsafe input '+name)
    for name,(size,algorithm,expected) in IDENTITIES.items():
        path=source/name
        if path.stat().st_size!=size or file_hash(path,algorithm)!=expected:raise ValueError('Unsupported exact input '+name)
    started=time.monotonic();folder=output/'bundled-game';folder.mkdir(parents=True)
    manifest={'version':1,'files':[]};index=0;total_in=total_out=0
    for name in REQUIRED:
        path=source/name;before=path.stat();whole=hashlib.sha256();chunks=[]
        with path.open('rb') as inp:
            while raw:=inp.read(CHUNK):
                compressor=zlib.compressobj(a.level,zlib.DEFLATED,-15)
                packed=compressor.compress(raw)+compressor.flush()
                encoding='deflate-raw'
                if len(packed)>=len(raw):packed=raw;encoding='stored'
                asset=f'bundled-game/{index:04d}.bin';index+=1
                target=output/asset
                with target.open('xb') as out:out.write(packed)
                chunks.append({'asset':asset,'encoding':encoding,'size':len(raw),'sha256':sha(raw),'compressed_size':len(packed),'compressed_sha256':sha(packed)})
                whole.update(raw);total_in+=len(raw);total_out+=len(packed)
                print(f'{name}: total {total_in//1048576} MiB -> {total_out//1048576} MiB',flush=True)
        after=path.stat()
        if (before.st_size,before.st_mtime_ns)!=(after.st_size,after.st_mtime_ns):raise ValueError('Input changed during packing '+name)
        manifest['files'].append({'name':name,'size':before.st_size,'sha256':whole.hexdigest(),'chunks':chunks})
    data=(json.dumps(manifest,indent=2)+'\n').encode();(folder/'manifest.json').write_bytes(data)
    # Read back every persisted chunk, inflate, and compare both hashes plus file digest.
    for entry in manifest['files']:
        whole=hashlib.sha256();size=0
        for chunk in entry['chunks']:
            packed=(output/chunk['asset']).read_bytes()
            if len(packed)!=chunk['compressed_size'] or sha(packed)!=chunk['compressed_sha256']:raise ValueError('Written chunk corruption')
            raw=zlib.decompress(packed,-15) if chunk['encoding']=='deflate-raw' else packed
            if len(raw)!=chunk['size'] or sha(raw)!=chunk['sha256']:raise ValueError('Decompressed chunk corruption')
            whole.update(raw);size+=len(raw)
        if size!=entry['size'] or whole.hexdigest()!=entry['sha256'] or whole.hexdigest()!=file_hash(source/entry['name']):raise ValueError('Roundtrip differs from original '+entry['name'])
    report={'source':str(source),'output':str(output),'manifest_sha256':sha(data),'raw_bytes':total_in,'payload_bytes':total_out,'chunk_count':index,'compression_level':a.level,'zlib_version':zlib.ZLIB_RUNTIME_VERSION,'roundtrip':'every persisted chunk and complete source file matched SHA256','files':[{k:v for k,v in e.items() if k!='chunks'} for e in manifest['files']],'excluded':'all saves, ASI/proxy DLLs, BAT, alternate language archives, unrelated files','seconds':round(time.monotonic()-started,3)}
    a.report.parent.mkdir(parents=True,exist_ok=True);a.report.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()

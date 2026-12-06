#!/usr/bin/env python3
"""Stream a personal ZIP32 APK with bundled assets, align and sign on this phone.

Signing uses DEVKIT_SIGNING_DIR/{build.jks,password}, alias devkit-build.
No password/key contents are read by this script or included in reports.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import resource
import shutil
import struct
import subprocess
import time
import zipfile

MAX32 = 0xFFFFFFFF
MAX_ASSET = 256 * 1024 * 1024
CERT = '280d9fc01f919a3bd0f0309a4207bf8748941eac281c30450a1815801f58712c'
# CPython otherwise emits ZIP64 conservatively above 2GiB. ZIP32 sizes/offsets
# are unsigned32; exact sizes are supplied and total upper bound is preflighted.
zipfile.ZIP64_LIMIT = MAX32


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def safe_name(name):
    p = PurePosixPath(name)
    if not name or name.startswith('/') or '\\' in name or '..' in p.parts or ':' in name:
        raise ValueError('Unsafe archive name: ' + name)
    return name


def signature_entry(name):
    return name.upper().startswith('META-INF/') and (name.upper().endswith(('.SF', '.RSA', '.DSA', '.EC')) or name.upper() == 'META-INF/MANIFEST.MF')


def run(command):
    start = time.monotonic()
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(Path(command[0]).name + ' failed: ' + result.stderr[-3000:])
    return {'exit_code': result.returncode, 'seconds': time.monotonic()-start,
            'output': result.stdout + result.stderr}


def aligned_extra(offset, name, extra):
    base = offset + 30 + len(name.encode('utf-8')) + len(extra)
    if base % 4:
        padding = (-(base + 4)) % 4
        extra += struct.pack('<HH', 0xD935, padding) + b'\0' * padding
    return extra


def inspect_zip(path):
    with path.open('rb') as f:
        f.seek(max(0, path.stat().st_size-65557)); tail = f.read()
        i = tail.rfind(b'PK\x05\x06')
        if i < 0 or tail[i-20:i-16] == b'PK\x06\x07':
            raise ValueError('Missing ZIP32 EOCD or forbidden ZIP64 locator')
        e = struct.unpack_from('<4s4H2IH', tail, i)
        if e[4] >= 65535 or e[5] == MAX32 or e[6] == MAX32:
            raise ValueError('ZIP32 central directory bound exceeded')
    assets=[]
    with zipfile.ZipFile(path) as z, path.open('rb') as f:
        bad=z.testzip()
        if bad: raise ValueError('CRC mismatch: '+bad)
        for info in z.infolist():
            f.seek(info.header_offset); h=f.read(30)
            n,x=struct.unpack_from('<HH',h,26); data=info.header_offset+30+n+x
            extra=info.extra; pos=0
            while pos+4<=len(extra):
                kind,size=struct.unpack_from('<HH',extra,pos)
                if kind==1: raise ValueError('Forbidden ZIP64 entry extra')
                pos+=4+size
            if info.compress_type==zipfile.ZIP_STORED and data%4:
                raise ValueError('Unaligned STORED entry: '+info.filename)
            if info.filename.startswith('assets/bundled-game/'):
                with z.open(info) as src:
                    h=hashlib.sha256(); total=0
                    while b:=src.read(1024*1024): h.update(b); total+=len(b)
                assets.append({'name':info.filename,'bytes':total,'sha256':h.hexdigest()})
    return {'entries':e[4], 'central_directory_offset':e[6], 'zip64':False,
            'crc_verified':True,'stored_alignment':4,'asset_streams':assets}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('base','assets','output','report'): parser.add_argument('--'+name,required=True,type=Path)
    args=parser.parse_args(); start=time.monotonic()
    args.output=args.output.resolve(); args.base=args.base.resolve(); args.assets=args.assets.resolve()
    if args.output.exists(): raise ValueError('Output already exists; refusing overwrite')
    signing=Path(os.environ['DEVKIT_SIGNING_DIR'])
    if not (signing/'build.jks').is_file() or not (signing/'password').is_file(): raise ValueError('Signing files unavailable')
    assets=[]
    for p in sorted(args.assets.rglob('*')):
        if p.is_symlink(): raise ValueError('Asset symlink forbidden')
        if p.is_file():
            relative=safe_name(p.relative_to(args.assets).as_posix())
            if not relative.startswith('bundled-game/'): raise ValueError('Asset outside bundled-game/')
            if p.stat().st_size>=MAX_ASSET: raise ValueError('Asset entry must be below256MiB')
            assets.append((p,'assets/'+relative,p.stat().st_size))
    if not assets: raise ValueError('No payload assets')
    base_signature=run(['apksigner','verify','--verbose','--print-certs',str(args.base)])
    if CERT not in base_signature['output'].lower(): raise ValueError('Base certificate mismatch')
    with zipfile.ZipFile(args.base) as base:
        entries=[i for i in base.infolist() if not signature_entry(i.filename)]
        base_identity={i.filename:(i.file_size,i.CRC,i.compress_type) for i in entries}
        names=[safe_name(i.filename) for i in entries]+[n for _,n,_ in assets]
        if len(names)!=len(set(names)) or len(names)>=65535: raise ValueError('Duplicate names or too many entries')
        # Deflate worst-case upper bound, local/central headers, padding and a
        # generous16MiB signing-block allowance. No final ZIP32 offset can wrap.
        bound=16*1024*1024
        for info in entries:
            n=info.file_size
            if n>=MAX32: raise ValueError('Base entry exceeds ZIP32')
            bound+=n+(n//16383+1)*5+300+2*len(info.filename.encode())+2*len(info.extra)
        bound+=sum(n+300+2*len(name.encode()) for _,name,n in assets)
        if bound>=MAX32: raise ValueError('Preflight APK ZIP32 bound exceeded')
        args.output.parent.mkdir(parents=True,exist_ok=True)
        with zipfile.ZipFile(args.output,'w',allowZip64=False) as out:
            for old in entries:
                info=zipfile.ZipInfo(old.filename,old.date_time)
                info.compress_type=old.compress_type; info.external_attr=old.external_attr
                info.file_size=old.file_size
                if old.compress_type==zipfile.ZIP_STORED: info.extra=aligned_extra(out.fp.tell(),info.filename,b'')
                with base.open(old) as src,out.open(info,'w') as dst: shutil.copyfileobj(src,dst,1024*1024)
            for path,name,size in assets:
                info=zipfile.ZipInfo(name,(2026,11,16,0,0,0));info.file_size=size;info.compress_type=zipfile.ZIP_STORED
                info.extra=aligned_extra(out.fp.tell(),name,b'')
                with path.open('rb') as src,out.open(info,'w') as dst: shutil.copyfileobj(src,dst,1024*1024)
    unsigned_bytes=args.output.stat().st_size
    # apksigner signs in place through its own temporary replacement. The input
    # signing block was dropped when the base ZIP entries were rewritten.
    sign=run(['apksigner','sign','--ks',str(signing/'build.jks'),'--ks-key-alias','devkit-build',
              '--ks-pass','file:'+str(signing/'password'),
              '--v1-signing-enabled','false','--v2-signing-enabled','true','--v3-signing-enabled','true',str(args.output)])
    signature=run(['apksigner','verify','--verbose','--print-certs',str(args.output)])
    # Default verification chooses v3 for minSdk29; separately exercise v2
    # at API24–27 instead of mistaking its default 'false' for absence.
    signature_v2=run(['apksigner','verify','--verbose','--min-sdk-version','24','--max-sdk-version','27',str(args.output)])
    if CERT not in signature['output'].lower() or 'Verified using v2 scheme (APK Signature Scheme v2): true' not in signature_v2['output'] or 'Verified using v3 scheme (APK Signature Scheme v3): true' not in signature['output']:
        raise ValueError('Final signature/certificate mismatch')
    badging=run(['aapt2','dump','badging',str(args.output)])
    if "name='flatout.com'" not in badging['output']: raise ValueError('Package identity mismatch')
    checks=inspect_zip(args.output)
    with zipfile.ZipFile(args.output) as final:
        for name,identity in base_identity.items():
            info=final.getinfo(name)
            if (info.file_size,info.CRC,info.compress_type)!=identity:
                raise ValueError('Base entry changed: '+name)
    checks['base_entry_identity_preserved']=True
    report={'apk':str(args.output),'bytes':args.output.stat().st_size,'sha256':digest(args.output),
            'unsigned_bytes':unsigned_bytes,'preflight_upper_bound':bound,'base_sha256':digest(args.base),
            'sign':sign,'signature':signature,'signature_v2':signature_v2,'badging':badging,'zip':checks,'installed':False,
            'seconds':time.monotonic()-start,'python_peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            'children_peak_rss_kib':resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss}
    args.report.parent.mkdir(parents=True,exist_ok=True);args.report.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:report[k] for k in ('apk','bytes','sha256','seconds','python_peak_rss_kib','children_peak_rss_kib')}))

if __name__=='__main__': main()

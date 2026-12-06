#!/usr/bin/env python3
"""Package and verify a private native-only update from FlatOut 2 v0.7.33."""

import argparse
import ctypes
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import zipfile
from zipfile import ZipFile, ZipInfo, ZIP_STORED


ANDROID = Path(__file__).resolve().parents[1]
PROJECT = ANDROID.parent
RECEIPT = PROJECT / 'releases/v0.7.33/release.json'
SIGNER = ANDROID / 'build/v0733-exit-saves'
TOOLCHAIN = ANDROID / 'local-toolchain/handoff'
JAVA = TOOLCHAIN / 'ubuntu-java/usr/lib/jvm/java-21-openjdk-arm64/bin/java'
APKSIG = TOOLCHAIN / 'toolchain/android-sdk/build-tools/36.0.0/lib/apksigner.jar'
AAPT = TOOLCHAIN / 'toolchain/bin/aapt2'
BASE_MANIFEST = 'e3f628334a6f8b42715a0d96c5de4e7fa8dac4a5595bf5ab80070680ea8ebecb'
ENGINE = 'lib/arm64-v8a/libmain.so'
META = 'assets/runtime-components.json'
VERSION = '0.7.34'
CODE = 50
# The full APK uses ZIP32 offsets above CPython's conservative 2 GiB limit.
zipfile.ZIP64_LIMIT = 0xffffffff


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def patch_manifest(source):
    if hashlib.sha256(source).hexdigest() != BASE_MANIFEST:
        raise ValueError('Unexpected v0.7.33 binary manifest')
    manifest = bytearray(source.replace('0.7.33'.encode('utf-16le'), VERSION.encode('utf-16le')))
    if len(manifest) != len(source) or struct.unpack_from('<I', manifest, 1716) != (49,):
        raise ValueError('Unexpected manifest version fields')
    struct.pack_into('<I', manifest, 1716, CODE)
    return bytes(manifest)


def selected(name, full):
    return not name.startswith('META-INF/') and (full or not name.startswith('assets/bundled-game/'))


def package(incoming, file, engine, linkfile, full):
    meta = json.loads(incoming.read(META))
    meta['application'].update(versionName=VERSION, versionCode=CODE)
    meta['status'] = 'FlatOut 2 v0.7.34 stunt object mass update'
    meta['engine'].update(sha256=sha(engine), bytes=engine.stat().st_size, build_fingerprint=sha(linkfile))
    replacements = {
        'AndroidManifest.xml': patch_manifest(incoming.read('AndroidManifest.xml')),
        META: (json.dumps(meta, indent=2) + '\n').encode(),
    }
    with ZipFile(file, 'w', allowZip64=False) as out:
        for item in incoming.infolist():
            name = item.filename
            if not selected(name, full):
                continue
            info = ZipInfo(name, item.date_time)
            info.external_attr = item.external_attr
            info.compress_type = item.compress_type
            info.file_size = (engine.stat().st_size if name == ENGINE else
                              len(replacements[name]) if name in replacements else item.file_size)
            if info.compress_type == ZIP_STORED:
                alignment = 16384 if name.startswith('lib/') and name.endswith('.so') else 4
                padding = -(out.fp.tell() + 30 + len(name.encode()) + 4) % alignment
                info.extra = struct.pack('<HH', 0xd935, padding) + bytes(padding)
            source = (engine.open('rb') if name == ENGINE else io.BytesIO(replacements[name])
                      if name in replacements else incoming.open(item))
            with source, out.open(info, 'w') as destination:
                shutil.copyfileobj(source, destination, 1024 * 1024)


def member_hashes(archive, full):
    hashes = {}
    for item in archive.infolist():
        if selected(item.filename, full):
            if item.filename in hashes:
                raise ValueError('Duplicate baseline APK member: ' + item.filename)
            with archive.open(item) as source:
                hashes[item.filename] = hashlib.file_digest(source, 'sha256').hexdigest()
    return hashes


def verify(path, original, baseline, engine_digest):
    for scheme in (2, 3):
        bounds = ['--min-sdk-version', '24', '--max-sdk-version', '27'] if scheme == 2 else []
        cmd = [JAVA, '-Xmx256m', '-jar', APKSIG, 'verify', '--verbose', '--print-certs', *bounds, path]
        result = subprocess.check_output(cmd, text=True)
        if (f'Verified using v{scheme} scheme (APK Signature Scheme v{scheme}): true' not in result or
            'Signer #1 certificate SHA-256 digest: ' + baseline['certificate_sha256'] not in result):
            raise ValueError(f'APK signature scheme v{scheme} or signing identity differs')
    termux = TOOLCHAIN / 'termux-aapt/data/data/com.termux/files/usr/lib'
    env = dict(os.environ, LD_LIBRARY_PATH=':'.join(map(str, (SIGNER / 'lib', termux,
                                                           TOOLCHAIN / 'toolchain/clang/lib'))))
    badging = subprocess.check_output([AAPT, 'dump', 'badging', path], text=True, env=env)
    expected = f"package: name='flatout.com' versionCode='{CODE}' versionName='{VERSION}'"
    if expected not in badging or "native-code: 'arm64-v8a'" not in badging:
        raise ValueError('Package, version or ABI check failed')
    with ZipFile(path) as new, path.open('rb') as raw:
        if set(new.namelist()) != original.keys() or len(new.namelist()) != len(original):
            raise ValueError('Unexpected signed APK inventory')
        changed = set()
        for item in new.infolist():
            name = item.filename
            # Reading every member also verifies the ZIP CRC.
            with new.open(item) as a:
                current = hashlib.file_digest(a, 'sha256').hexdigest()
                if current != original[name]:
                    changed.add(name)
            if name == ENGINE and current != engine_digest:
                raise ValueError('Packaged native engine differs from the checked engine')
            if name.startswith('lib/') and name.endswith('.so'):
                raw.seek(item.header_offset + 26)
                name_size, extra_size = struct.unpack('<HH', raw.read(4))
                if item.compress_type != ZIP_STORED or (item.header_offset + 30 + name_size + extra_size) % 16384:
                    raise ValueError('Native ZIP alignment differs: ' + name)
                with new.open(item) as elf:
                    header = elf.read(64)
                    if header[:6] != b'\x7fELF\x02\x01' or struct.unpack_from('<H', header, 18) != (183,):
                        raise ValueError('Native member is not ARM64: ' + name)
                    program = struct.unpack_from('<Q', header, 32)[0]
                    size, count = struct.unpack_from('<HH', header, 54)
                    elf.seek(program)
                    loads = [row for _ in range(count) if (row := elf.read(size))[:4] == b'\x01\0\0\0']
                    if not loads or any(struct.unpack_from('<Q', row, 48)[0] < 16384 for row in loads):
                        raise ValueError('Native ELF alignment differs: ' + name)
        if changed != {'AndroidManifest.xml', META, ENGINE}:
            raise ValueError(f'Unexpected changes from v0.7.33: {changed}')
    return {'version': VERSION, 'version_code': CODE, 'package': 'flatout.com', 'abi': 'arm64-v8a',
            'certificate_sha256': baseline['certificate_sha256'], 'engine_sha256': engine_digest,
            'signature_schemes_verified': [2, 3], 'checked_apk_entries': len(original),
            'zip_integrity': 'passed', 'native_zip_and_elf_alignment': 16384,
            'changed_entries': sorted(changed), 'apk_path': path.name, 'bytes': path.stat().st_size, 'sha256': sha(path)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('variant', choices=('full', 'compact'))
    for name in ('base', 'engine', 'link', 'keystore', 'output', 'verification'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--recovery', type=Path, help='Verified prior APK recovery archive before replacing the full APK')
    parser.add_argument('--delivered-update', type=Path)
    parser.add_argument('--delivered-receipt', type=Path)
    args = parser.parse_args()
    if args.output.exists() or args.output.is_symlink() or args.verification.exists():
        raise FileExistsError('Refusing to overwrite an existing APK or receipt')
    baseline = json.loads(RECEIPT.read_text())
    link = json.loads(args.link.read_text())
    if (sha(args.base) != baseline['sha256'] or link['baseline_engine_sha256'] != baseline['engine_sha256'] or
        link['diagnostic'] is not False or sha(args.engine) != link['engine_sha256']):
        raise ValueError('Candidate source identity differs from the build receipts')
    full = args.variant == 'full'
    memfd_create = ctypes.CDLL(None, use_errno=True).memfd_create
    memfd_create.argtypes = [ctypes.c_char_p, ctypes.c_uint]
    memfd_create.restype = ctypes.c_int
    descriptor = memfd_create(b'flatout-stunt-mass-update', 1)
    if descriptor < 0:
        raise OSError(ctypes.get_errno(), 'Unable to allocate a seekable memory file')
    with os.fdopen(descriptor, 'w+b') as staged:
        with ZipFile(args.base) as base:
            original = member_hashes(base, full)
            package(base, staged, args.engine, args.link, full)
        staged.flush()
        staged.seek(0)
        print(f'{args.variant} APK prepared in memory', flush=True)
        if args.recovery:
            from recover_flatout_0733 import verify_recovery
            old_path = RECEIPT.parent / baseline['apk_path']
            if not full or args.base != old_path or not args.delivered_update or not args.delivered_receipt:
                raise ValueError('Replacing the full APK requires a delivered update and verified recovery')
            update = json.loads(args.delivered_receipt.read_text())
            if (update['version'] != VERSION or update['certificate_sha256'] != baseline['certificate_sha256'] or
                update['engine_sha256'] != link['engine_sha256'] or update['checked_apk_entries'] >= len(original) or
                sha(args.delivered_update) != update['sha256']):
                raise ValueError('Delivered update does not match the same release')
            verify_recovery(args.recovery)
            if sha(old_path) != baseline['sha256']:
                raise ValueError('Previous full APK changed before replacement')
            old_path.unlink()
        subprocess.run([JAVA, '-Xmx384m', '-cp', f'{SIGNER}:{APKSIG}', 'SignFromDescriptor',
                        args.keystore, 'devkit-build', args.output], stdout=staged, check=True)
        verified = verify(args.output, original, baseline, link['engine_sha256'])
        with args.verification.open('x') as out:
            json.dump(verified, out, indent=2)
            out.write('\n')
        print(verified['sha256'], verified['bytes'], flush=True)


if __name__ == '__main__':
    main()

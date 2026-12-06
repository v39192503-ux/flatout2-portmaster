#!/usr/bin/env python3
"""Archive the signed v0.7.33 APK using retained payload bytes as a base."""

import argparse
import hashlib
import json
from pathlib import Path
import struct
import tarfile
from zipfile import ZipFile, ZIP_DEFLATED, ZIP_STORED

from package_stunt_mass_release import ANDROID, ENGINE, RECEIPT, sha


PAYLOAD = Path('/sdcard/Source-project/FlatOut2-NFSU2-Handoff/Release-build-inputs.tar')
NATIVE = ANDROID / 'build/v0732-graphics-final/libmain.so'
SOURCES = {'payload': PAYLOAD, 'engine': NATIVE}
LIMIT = 8_000_000


def ranges(file, offset, length):
    file.seek(offset)
    while length:
        data = file.read(min(length, 1024 * 1024))
        if not data:
            raise ValueError('Retained byte range is incomplete')
        yield data
        length -= len(data)


def data_start(file, member):
    file.seek(member.header_offset + 26)
    name, extra = struct.unpack('<HH', file.read(4))
    return member.header_offset + 30 + name + extra


def source_ranges():
    with tarfile.open(PAYLOAD, mode='r:') as tar:
        assets = {}
        for item in tar:
            for prefix, destination in (('FlatOut2/app/assets/', 'assets/'), ('FlatOut2/app/jniLibs/', 'lib/')):
                if item.isfile() and item.name.startswith(prefix):
                    assets[destination + item.name[len(prefix):]] = ('payload', item.offset_data, item.size)
    assets[ENGINE] = ('engine', 0, NATIVE.stat().st_size)
    return assets


def build_recovery(old_path, output):
    old = json.loads(RECEIPT.read_text())
    if sha(old_path) != old['sha256'] or sha(NATIVE) != old['engine_sha256']:
        raise ValueError('Previous release APK or retained engine does not match v0.7.33')
    assets = source_ranges()
    chunks = []
    cursor = literals = 0
    with ZipFile(old_path) as apk, old_path.open('rb') as previous, PAYLOAD.open('rb') as payload, NATIVE.open('rb') as engine:
        source = {'payload': payload, 'engine': engine}
        with ZipFile(output, 'x', compression=ZIP_DEFLATED) as recovery:
            def stash(start, end):
                nonlocal literals
                if start == end:
                    return
                literals += end - start
                if literals > LIMIT:
                    raise ValueError('Archive exceeds budget for bytes absent from retained inputs')
                name = f'parts/{len(chunks):03}'
                with recovery.open(name, 'w') as stream:
                    for data in ranges(previous, start, end - start):
                        stream.write(data)
                chunks.append({'literal': name})

            for item in sorted(apk.infolist(), key=lambda member: member.header_offset):
                if item.filename not in assets or item.compress_type != ZIP_STORED:
                    continue
                key, location, length = assets[item.filename]
                if length != item.file_size:
                    continue
                start = data_start(previous, item)
                if not all(a == b for a, b in zip(ranges(previous, start, length),
                                                  ranges(source[key], location, length), strict=True)):
                    continue
                stash(cursor, start)
                chunks.append({'source': key, 'start': location, 'length': length})
                cursor = start + length
            stash(cursor, old['bytes'])
            recovery.writestr('recipe.json', json.dumps({'apk_sha256': old['sha256'], 'parts': chunks}, indent=2))


def verify_recovery(path, staged=None):
    old = json.loads(RECEIPT.read_text())
    digest = hashlib.sha256()
    length = 0
    with ZipFile(path) as patch, PAYLOAD.open('rb') as payload, NATIVE.open('rb') as engine:
        recipe = json.loads(patch.read('recipe.json'))
        if recipe['apk_sha256'] != old['sha256']:
            raise ValueError('Unexpected recovery target')
        source = {'payload': payload, 'engine': engine}
        for row in recipe['parts']:
            if 'literal' in row:
                literal = patch.read(row['literal'])
                blocks = (literal,)
            else:
                blocks = ranges(source[row['source']], row['start'], row['length'])
            for data in blocks:
                digest.update(data)
                length += len(data)
                if staged is not None:
                    staged.write(data)
    if digest.hexdigest() != old['sha256'] or length != old['bytes']:
        raise ValueError('Restored v0.7.33 is not byte-identical')
    return digest.hexdigest()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('--make-from', type=Path)
    parser.add_argument('--restore-to', type=Path)
    args = parser.parse_args()
    if args.make_from:
        build_recovery(args.make_from, args.archive)
    if args.restore_to:
        temporary = args.restore_to.with_suffix('.restoring')
        if args.restore_to.exists() or args.restore_to.is_symlink():
            raise FileExistsError(args.restore_to)
        with temporary.open('xb') as output:
            verified = verify_recovery(args.archive, output)
        if args.restore_to.exists() or args.restore_to.is_symlink():
            raise FileExistsError(args.restore_to)
        temporary.rename(args.restore_to)
    else:
        verified = verify_recovery(args.archive)
    print(verified)

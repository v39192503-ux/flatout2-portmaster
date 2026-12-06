"""Create the private career archive with synchronized cup prizes and shop prices."""
import argparse
import hashlib
import json
import struct
import zlib
from pathlib import Path

from career_shop_prices import TRANSFORMS as SHOP_TRANSFORMS

ARCHIVE_SHA256 = '44161384b346e4ee3a0fc78062a60b82b50b0b67e0778b5e01b3fb24dadc7fd0'
ARCHIVE_SIZE = 1041889
SCRIPT_SHA256 = '07d70f6da52c40a33849b8e2e4a7d76cc07a0e15c2d2df757a5f0b2cab25251e'
PREVIEW = 'data/scripts/careerracemapmenu.bed'
ENTRIES = {
    PREVIEW: (5, 765835, 47521, 8910, 0x9a6f1372),
    'data/scripts/careercarshop.bed': (5, 752468, 9272, 2375, 0x9401694b),
    'data/scripts/carselectiongenericmenu.bed': (5, 784635, 16869, 3695, 0x5e29d45f),
    'data/scripts/garage.bed': (5, 819708, 21142, 5065, 0x1a533748),
    'data/scripts/upgrademenu.bed': (5, 985154, 21792, 4473, 0x922b141e),
}
OLD = b'''\t\t_data=Classes[state.selected_class].Cups[windowdata.id]\r\n\t\tW("prize_1"):SetTitle(MONEY(_data.CupWinnings[1]))\r\n\t\tW("prize_2"):SetTitle(MONEY(_data.CupWinnings[2]))\r\n\t\tW("prize_3"):SetTitle(MONEY(_data.CupWinnings[3]))\r\n'''
NEW = b'''\t\t_data=Classes[state.selected_class].Cups[windowdata.id]\r\n\t\t-- Match the career cup settlement; never modify the shared prize table.\r\n\t\tlocal limits = { 8, 9, 10, 3 }\r\n\t\tlocal limit = limits[state.selected_class] or 0\r\n\t\tlocal multiplier = windowdata.id >= 1 and windowdata.id <= limit and 3 or 1\r\n\t\tW("prize_1"):SetTitle(MONEY(_data.CupWinnings[1] * multiplier))\r\n\t\tW("prize_2"):SetTitle(MONEY(_data.CupWinnings[2] * multiplier))\r\n\t\tW("prize_3"):SetTitle(MONEY(_data.CupWinnings[3] * multiplier))\r\n'''


def digest(b):
    return hashlib.sha256(b).hexdigest()


def transform_script(data):
    if digest(data) != SCRIPT_SHA256 or data.count(OLD) != 1:
        raise ValueError('unexpected source menu script')
    return data.replace(OLD, NEW, 1)


def make_archive(original, *, expanded_economy=False):
    if len(original) != ARCHIVE_SIZE or digest(original) != ARCHIVE_SHA256:
        raise ValueError('unexpected patch1.bfs')
    transforms = {PREVIEW: transform_script, **SHOP_TRANSFORMS}
    entries = dict(ENTRIES)
    if expanded_economy:
        from stage_career_capital_v0729 import ENTRIES as PROFILE_ENTRIES, TRANSFORMS as PROFILE_TRANSFORMS
        from stage_career_event_prizes_v0729 import transform as transform_events

        classes = 'data/scripts/classes.bed'
        entries.update(PROFILE_ENTRIES)
        entries[classes] = (5, 788717, 35059, 3850, 0x2156d8aa)
        transforms.update(PROFILE_TRANSFORMS)
        transforms[classes] = transform_events
    if transforms.keys() != entries.keys():
        raise ValueError('missing or unexpected career archive entry')
    derived = bytearray(original)
    scripts = {}
    for name, entry in entries.items():
        marker = struct.pack('<IIIII', *entry)
        if original.count(marker) != 1:
            raise ValueError('archive entry is not unique: ' + name)
        position = original.index(marker)
        kind, offset, size, packed, checksum = entry
        old_script = zlib.decompress(original[offset:offset + packed])
        if len(old_script) != size or (~zlib.crc32(old_script) & 0xffffffff) != checksum:
            raise ValueError('original asset verification failed: ' + name)
        new_script = transforms[name](old_script)
        compressed = zlib.compress(new_script)
        start = len(derived)
        if start + len(compressed) > 0xffffffff:
            raise ValueError('archive exceeds BFS offset range')
        struct.pack_into('<IIIII', derived, position, kind, start, len(new_script),
                         len(compressed), ~zlib.crc32(new_script) & 0xffffffff)
        derived.extend(compressed)
        if zlib.decompress(derived[start:]) != new_script:
            raise ValueError('derived asset verification failed: ' + name)
        scripts[name] = {'bytes': len(new_script), 'sha256': digest(new_script),
                         'directory_row_offset': position}
    data = bytes(derived)
    report = {'original_sha256': ARCHIVE_SHA256, 'derived_sha256': digest(data),
              'derived_bytes': len(data), 'scripts': scripts,
              'cup_preview_podium_multiplier': 3,
              'car_purchase_multiplier': 1.10, 'upgrade_purchase_multiplier': 1.15,
              'car_sale_multiplier': 0.50, 'rounding': 'floor to whole CR'}
    if expanded_economy:
        report.update(starting_career_credits=7000, individual_event_podium_multiplier=2,
                      profile_delete='stock Del confirmation')
    return data, report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path)
    p.add_argument('output', type=Path)
    p.add_argument('--expanded-economy', action='store_true')
    a = p.parse_args()
    source = a.source.resolve(strict=True)
    output = a.output.resolve()
    project = Path(__file__).resolve().parents[2]
    originals = (project / 'Files').resolve()
    if output == source or output.is_relative_to(originals) or output.exists():
        p.error('output must be a new file outside Files')
    derived, report = make_archive(source.read_bytes(), expanded_economy=a.expanded_economy)
    with output.open('xb') as stream:
        stream.write(derived)
    if output.read_bytes() != derived:
        raise IOError('derived archive readback failed')
    print(json.dumps(report, indent=2))

if __name__ == '__main__':
    main()

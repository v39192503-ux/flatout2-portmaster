#!/usr/bin/env python3
"""Initialize the stock roster toggle once per race/Derby HUD construction."""
import argparse
import copy
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from nitro_boost import replace_file

CANONICAL = '7e77b8cb79e1316fc06336886d713d8bf945c1ec3a185cc85996a0a9a8e2d663'
UNIT = '876ab5cfa0e3dfa500618d95c2444d0a1475c19fea2d5b6d91d8720bed4a02f8'
ANCHOR = '    MEM32(ebx + 0x40) = esi; /* 0x004B79DD: mov dword ptr [ebx + 0x40], esi */'
PATCH = '''    MEM32(ebx + 0x40) = esi; /* 0x004B79DD: mov dword ptr [ebx + 0x40], esi */
    /* Initialize the existing standings toggle once for this newly created HUD.
       All later input, animation, ranking and draw logic remains stock. */
    {
        const uint32_t fo2_auto_flow = MEM32(0x8E8410u);
        if (fo2_auto_flow && fo2_auto_flow < 0xFFFFF000u) {
            const uint32_t fo2_auto_event = MEM32(fo2_auto_flow + 0x4ACu);
            if (fo2_auto_event == 0u || fo2_auto_event == 3u)
                MEM32(ebx + 0x40) = 1u;
        }
    }'''

def sha(b):
    return hashlib.sha256(b).hexdigest()

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('stage', type=Path)
    p.add_argument('--canonical-manifest', type=Path, required=True)
    p.add_argument('--backup', type=Path, required=True)
    a = p.parse_args()
    stage = a.stage.resolve()
    manifest = stage / 'generated-manifest.json'
    build = Path(__file__).resolve().parents[2] / 'build'
    if not stage.is_relative_to(build) or manifest.resolve() == a.canonical_manifest.resolve():
        raise ValueError('Stage must be separate from canonical and below android-prototype/build')
    canonical_bytes = a.canonical_manifest.read_bytes()
    if sha(canonical_bytes) != CANONICAL:
        raise ValueError('Unexpected canonical manifest')
    base = json.loads(canonical_bytes)
    before_manifest = manifest.read_bytes()
    data = json.loads(before_manifest)
    # Accept the pristine baseline or one independent stage changing only 0043.
    expected = copy.deepcopy(base)
    rows = {r['path']: r for r in data['files']}
    if len(rows) != len(data['files']):
        raise ValueError('Duplicate source rows')
    if data != base:
        prior = data['postprocessing'][len(base['postprocessing']):]
        if len(prior) != 1 or prior[0].get('operation') == 'auto-standings-v0727':
            raise ValueError('Unexpected preceding stage')
        unit_changes = prior[0].get('units', [])
        if len(unit_changes) != 1 or unit_changes[0].get('unit') != 'recomp_0043.c':
            raise ValueError('Preceding stage must change only recomp_0043.c')
        old43 = next(r for r in expected['files'] if r['path'] == 'recomp_0043.c')
        new43 = rows['recomp_0043.c']
        change = unit_changes[0]
        before = change['before_sha256']
        after = change['after_sha256']
        if before != old43['sha256'] or after != new43['sha256']:
            raise ValueError('Preceding stage hash chain mismatch')
        actual43 = (stage / 'generated' / 'recomp_0043.c').read_bytes()
        if sha(actual43) != new43['sha256'] or len(actual43) != new43['bytes']:
            raise ValueError('Preceding unit does not match manifest')
        old43.update(new43)
        expected['postprocessing'].extend(prior)
        if data != expected:
            raise ValueError('Unexpected manifest change')
    path = stage / 'generated' / 'recomp_0343.c'
    original = path.read_bytes()
    row = rows[path.name]
    if sha(original) != UNIT or row['sha256'] != UNIT or row['bytes'] != len(original):
        raise ValueError('Unexpected HUD constructor unit')
    source = original.decode('utf-8')
    if source.count(ANCHOR) != 1:
        raise ValueError('Unexpected constructor anchor')
    result = source.replace(ANCHOR, PATCH, 1).encode()
    if a.backup.exists():
        raise ValueError('Backup already exists')
    a.backup.mkdir(parents=True)
    (a.backup / path.name).write_bytes(original)
    (a.backup / 'manifest.before.json').write_bytes(before_manifest)
    row.update(sha256=sha(result), bytes=len(result))
    data['postprocessing'].append({'operation': 'auto-standings-v0727',
        'units': [{'unit': path.name, 'before_sha256': UNIT, 'after_sha256': sha(result)}],
        'profile': {'event_types': [0, 3], 'init_site': '0x004B79DD'}})
    try:
        replace_file(path, result)
        replace_file(manifest, (json.dumps(data, indent=2) + '\n').encode())
    except BaseException:
        replace_file(path, original)
        replace_file(manifest, before_manifest)
        raise
    print('PASS auto-standings-v0727', sha(result))

if __name__ == '__main__':
    main()

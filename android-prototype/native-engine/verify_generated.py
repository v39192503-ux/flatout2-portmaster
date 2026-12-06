"""Check a genuine current-EXE/D3DX generation manifest and emit a CMake source list."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re

EXE_MD5 = '40078c35de1366488d7c3dc761008cd4'
EXE_SHA = '612c6c45d6e675b11751fedb3a11d7674fa381cda1921ec852073464c3d5ba20'
DLL_SHA = '5edeed79f2359527a55b8189cfa8b9b121cd608d44eead905a0f3436938ad532'
GENERATOR = {
    'baseline_commit': '35548b8d0fd8aa853da67edcf7cd6134f6b9cdc7',
    'patched_tree': 'eb0a063ca15066f003c3d4be20a8ce0233c48896',
    'sdk_commit': '50a2fe4b8037719c8ce577fbb4a471d5f2084d6b',
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--generated', required=True, type=Path)
    parser.add_argument('--manifest', required=True, type=Path)
    parser.add_argument('--cmake-output', required=True, type=Path)
    parser.add_argument('--record', required=True, type=Path)
    args = parser.parse_args()
    root = args.generated.resolve()
    manifest = json.loads(args.manifest.read_text())
    exe, dll = manifest['exe'], manifest['dll']
    if (exe['md5'], exe['sha256'], exe['bytes']) != (EXE_MD5, EXE_SHA, 2990080):
        raise ValueError('Generated EXE identity differs from the authorized current EXE')
    if dll['sha256'] != DLL_SHA:
        raise ValueError('Generated D3DX input hash differs from the authorized DLL')
    for key, expected in GENERATOR.items():
        if manifest['generator'].get(key) != expected:
            raise ValueError(f'Generator provenance mismatch: {key}')
    entries = {}
    for entry in manifest['files']:
        relative = PurePosixPath(entry['path'])
        if relative.is_absolute() or '..' in relative.parts or '\\' in entry['path']:
            raise ValueError('Unsafe generated path')
        path = root.joinpath(*relative.parts)
        if root not in path.resolve().parents or path.is_symlink():
            raise ValueError('Generated input must be a regular file inside generation directory')
        if relative.as_posix() in entries:
            raise ValueError('Duplicate generated manifest entry')
        data = path.read_bytes()
        if len(data) != entry['bytes'] or hashlib.sha256(data).hexdigest() != entry['sha256']:
            raise ValueError(f'Generated file hash/size mismatch: {relative}')
        entries[relative.as_posix()] = path
    mandatory = {'recomp_funcs.h', 'recomp_dispatch.c', 'recomp_imports.c',
                 'd3dx_recomp_funcs.h', 'd3dx_recomp_dispatch.c', 'd3dx_recomp_imports.c',
                 'nfs_lw.h', 'nfs_lw_info.json', 'lift_stats.json', 'd3dx_lift_stats.json'}
    if mandatory - entries.keys():
        raise ValueError(f'Missing genuine generated files: {sorted(mandatory - entries.keys())}')
    for prefix in ['', 'd3dx_']:
        units = [name for name in entries if re.fullmatch(prefix + r'recomp_\d+\.c', name)]
        if not units:
            raise ValueError(f'Missing real lifted function units for prefix {prefix!r}')
        stats = json.loads(entries[prefix + 'lift_stats.json'].read_text())
        if stats.get('functions', 0) <= 0 or stats.get('lift_failures') != 0:
            raise ValueError(f'Incomplete lift for prefix {prefix!r}: functions/lift_failures')
    # Entry dispatch must resolve to an actual translated function, preserving loader checks.
    dispatch = entries['recomp_dispatch.c'].read_text()
    if not re.search(r'0x00602638u\s*,\s*sub_00602638', dispatch, re.IGNORECASE):
        raise ValueError('Current EXE entry 0x602638 is absent from genuine dispatch')
    source_names = sorted(name for name in entries if re.fullmatch(r'(?:d3dx_)?recomp_.*\.c', name))
    actual_source_names = sorted(p.name for p in root.glob('*recomp_*.c'))
    if actual_source_names != source_names:
        raise ValueError('Generated C files and manifest differ; stale/unlisted sources are forbidden')
    lines = ['# Verified real generated sources. Reconfigure after any change.', 'set(FO2_VERIFIED_GENERATED_C']
    for name in source_names:
        text = str(entries[name]).replace('\\', '/').replace('"', '\\"')
        if any(c in text for c in [';', '\n', '\r', '$']):
            raise ValueError('Generated directory path cannot be represented safely in CMake source list')
        lines.append(f'  "{text}"')
    lines.append(')')
    args.cmake_output.write_text('\n'.join(lines) + '\n')
    record = {'exe': exe, 'dll': dll, 'generator': manifest['generator'],
              'manifest_sha256': hashlib.sha256(args.manifest.read_bytes()).hexdigest(),
              'compiled_generated_units': len(source_names),
              'unimplemented': {prefix or 'exe': json.loads(entries[prefix+'lift_stats.json'].read_text()).get('unimplemented_total') for prefix in ['', 'd3dx_']},
              'gameplay_validated': False}
    args.record.write_text(json.dumps(record, indent=2, sort_keys=True)+'\n')
    print(f'Verified {len(entries)} generated files and {len(source_names)} real C units')


if __name__ == '__main__':
    main()

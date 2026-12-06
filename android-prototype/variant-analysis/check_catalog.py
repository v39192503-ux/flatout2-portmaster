#!/usr/bin/env python3
"""Audit pinned FlatOut 2 config sites against a completed current-EXE catalog.

Run locally after the final EXE catalog rescue pass. This reads inputs only and
prints JSON; redirect stdout to retain evidence. Exit 0 means address checks
passed, 1 means definite missing/unusable config sites, 2 means unavailable or
invalid inputs. Boundary coverage does not prove matching guest ABI/semantics.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
PORT = ROOT.parent / 'research/native-alternative/flatout2-portmaster-309425a70954afb27c2fb39958369b51b924bfbe'
BINDINGS = ROOT / 'local-toolchain/python-deps/capstone-5.0.6'
SITE = ROOT / 'local-toolchain/python-deps/site'
CAPSTONE_LIB = Path('/data/user/0/io.hezeai.devkitjobs.preview/cache/flatout2-local-toolchain-20261115/capstone')


def config_rows(path):
    if not path.is_file():
        return []
    rows = []
    seen = set()
    for number, line in enumerate(path.read_text(encoding='utf-8-sig').splitlines(), 1):
        text = line.split('#', 1)[0].strip()
        if not text:
            continue
        parts = text.split(None, 1)
        address = int(parts[0], 16)
        if address in seen:
            raise ValueError('Duplicate address in %s:%d' % (path, number))
        seen.add(address)
        rows.append({'address': address, 'comment': parts[1] if len(parts) > 1 else '', 'line': number})
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--catalog', type=Path, default=ROOT / 'variant-build/local/work/exe/catalog.json')
    parser.add_argument('--exe', type=Path, default=ROOT / 'variant-build/local/input/FlatOut2.exe')
    args = parser.parse_args()
    if not args.catalog.is_file():
        raise ValueError('Completed EXE catalog is not available: %s' % args.catalog)
    raw_exe = args.exe.read_bytes()
    md5 = hashlib.md5(raw_exe).hexdigest()
    if len(raw_exe) != 2990080 or md5 != '40078c35de1366488d7c3dc761008cd4':
        raise ValueError('Unsupported EXE identity; expected current 2990080-byte variant')
    before = args.catalog.stat()
    raw_catalog = args.catalog.read_bytes()
    after = args.catalog.stat()
    if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
        raise ValueError('Catalog changed while reading; retry after final catalog pass')
    catalog = json.loads(raw_catalog)
    sys.path[:0] = [str(BINDINGS), str(SITE)]
    os.environ['LIBCAPSTONE_PATH'] = str(CAPSTONE_LIB)
    import capstone
    import pefile
    if not Path(capstone.__file__).resolve().is_relative_to(BINDINGS.resolve()):
        raise ValueError('Unexpected Capstone Python bindings path')
    if capstone.__version__ != '5.0.6':
        raise ValueError('Unexpected Capstone binding version: ' + capstone.__version__)
    pe = pefile.PE(data=raw_exe, fast_load=True)
    base = pe.OPTIONAL_HEADER.ImageBase
    if catalog['image_base'] != base:
        raise ValueError('Catalog image base differs from EXE')
    image = pe.get_memory_mapped_image()
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    configs = {name: config_rows(PORT / 'config' / (name + '.txt'))
               for name in ('hooks', 'overrides', 'exclude', 'skippable', 'setjmp')}
    targets = {row['address'] for rows in configs.values() for row in rows}
    functions = {fd['address']: fd for fd in catalog['functions']}
    holders = {address: [] for address in targets}
    # Only decode blocks containing requested sites; avoid a second full disassembly.
    for fd in functions.values():
        for block in fd['blocks']:
            start, end = block[:2]
            relevant = [address for address in targets if start <= address < end]
            if not relevant:
                continue
            if start < base or end <= start or end - base > len(image):
                raise ValueError('Invalid catalog block bounds at %#x' % start)
            decoded = {}
            # Decode from the catalogued block start, never from a guessed target.
            for address, size, mnemonic, operands in md.disasm_lite(image[start-base:end-base], start):
                if address in relevant:
                    decoded[address] = {'mnemonic': mnemonic, 'operands': operands, 'bytes': image[address-base:address-base+size].hex()}
                if address > max(relevant):
                    break
            for address in relevant:
                holders[address].append({'function': fd['address'], 'block_start': start,
                                         'block_end': end, 'instruction': decoded.get(address)})
    hooks = {row['address'] for row in configs['hooks']}
    replaced = {row['address'] for name in ('overrides', 'exclude') for row in configs[name]}
    errors, warnings, rows = [], [], []
    for kind, source_rows in configs.items():
        for source in source_rows:
            address = source['address']
            owners = holders[address]
            boundary_owners = [owner for owner in owners if owner['instruction'] is not None]
            active = [owner for owner in boundary_owners if owner['function'] not in replaced]
            issues = []
            entry = address in functions
            if kind == 'hooks':
                # Hooks are instruction sites, including legitimate internal sites.
                if not active:
                    issues.append('hook is not an instruction boundary in any non-replaced catalog function')
            elif kind == 'exclude':
                # Exclusions deliberately mark false discovery as non-code.
                if not entry:
                    issues.append('exclusion has no catalog function entry and cannot be applied')
            else:
                # Overrides/skippable are keyed by fd.address, unlike internal hooks.
                if not entry:
                    issues.append(kind + ' requires an exact catalog function entry')
                if kind != 'overrides' and not boundary_owners:
                    issues.append(kind + ' address is not a decoded catalog instruction boundary')
                if kind == 'skippable':
                    if address not in hooks:
                        issues.append('skippable entry lacks corresponding configured hook')
                    if address in replaced:
                        issues.append('skippable entry is overridden/excluded, so its hook/return rewrite is bypassed')
            result = dict(source, address=hex(address), kind=kind, function_entry=entry,
                          holders=owners, instruction_boundary=bool(boundary_owners), issues=issues)
            if kind == 'skippable' and entry:
                expected_pop = int(source['comment'].split()[0])
                returns = []
                for block in functions[address]['blocks']:
                    start, end = block[:2]
                    for va, size, mnemonic, operands in md.disasm_lite(image[start-base:end-base], start):
                        if mnemonic in ('ret', 'rep ret', 'repz ret'):
                            pop = 4 + (int(operands, 0) if operands else 0)
                            returns.append({'address': hex(va), 'pop_including_return': pop})
                result['skippable_expected_pop_including_return'] = expected_pop
                result['observed_returns'] = returns
                if returns and any(row['pop_including_return'] != expected_pop for row in returns):
                    warnings.append({'address': hex(address), 'warning': 'Observed RET stack adjustment differs from skippable config; inspect ABI/control flow before acceptance'})
                elif not returns:
                    warnings.append({'address': hex(address), 'warning': 'No RET observed in catalog function; skippable stack adjustment still needs ABI review'})
            if kind == 'setjmp' and (not source['comment'].split() or source['comment'].split()[0] not in ('setjmp', 'longjmp')):
                issues.append('unknown setjmp rewrite kind')
            if issues:
                errors.append({'kind': kind, 'address': hex(address), 'issues': issues})
            rows.append(result)
    report = {
        'status': 'address_mismatches' if errors else 'address_checks_passed',
        'exe': str(args.exe), 'exe_md5': md5, 'exe_bytes': len(raw_exe),
        'catalog': str(args.catalog), 'catalog_sha256': hashlib.sha256(raw_catalog).hexdigest(),
        'catalog_mtime_ns': after.st_mtime_ns, 'catalog_functions': len(functions),
        'capstone_python': str(Path(capstone.__file__).resolve()),
        'capstone_binding_version': capstone.__version__, 'capstone_core_version': capstone.cs_version(),
        'libcapstone_path': str(CAPSTONE_LIB),
        'config_files': {name: {'exists': (PORT/'config'/(name+'.txt')).is_file(),
                                  'sha256': hashlib.sha256((PORT/'config'/(name+'.txt')).read_bytes()).hexdigest() if (PORT/'config'/(name+'.txt')).is_file() else None,
                                  'entries': len(values)} for name, values in configs.items()},
        'sites': rows, 'errors': errors, 'warnings': warnings,
        'limits': ['Run only after final EXE catalog rescue pass; this snapshot does not prove a later pass will not change the catalog.',
                   'Instruction boundary coverage does not prove guest ABI, hook semantics or current-variant runtime compatibility.',
                   'Internal hooks do not require function entry addresses; overrides/skippable do.',
                   'Exclusions intentionally need not decode as code. Empty setjmp/exclude files yield no configured targets.']}
    print(json.dumps(report, indent=2))
    return 1 if errors else 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError, ImportError) as error:
        print(json.dumps({'status': 'input_unavailable_or_invalid', 'error': str(error)}, indent=2))
        sys.exit(2)

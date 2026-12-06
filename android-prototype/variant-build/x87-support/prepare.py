"""Prepare a pinned independent lifter fork; never edit the running generator."""
import argparse
import difflib
import hashlib
import json
from pathlib import Path
import shutil

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[2]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=PROJECT/'android-prototype/dependencies/pcrecomp-compatible')
    parser.add_argument('--destination', type=Path, default=HERE/'pcrecomp-patched')
    args = parser.parse_args()
    source, destination = args.source.resolve(), args.destination.resolve()
    relative = Path('tools/lift/lift32.py')
    original = (source/relative).read_text()
    old = '''        elif m in ('fcomip', 'fucomip', 'fcompp', 'fucompp'):
            lines.append(f"_fpu_cmp = FPU_CMP(_st[0], _st[1]); {comment}")
            if m in ('fcompp', 'fucompp'):
                lines.append(f"fp_pop(); fp_pop();")
            else:
                lines.append(f"fp_pop();")
            lines.append("_flag_a = (uint32_t)_fpu_cmp; _flag_b = 0;")
            self._flag_state = ('fcom', '_fpu_cmp')
            self._flag_seq += 1
'''
    new = '''        elif m in ('fcompp', 'fucompp'):
            lines.append(f"_fpu_cmp = FPU_CMP(_st[0], _st[1]); {comment}")
            lines.append("fp_pop(); fp_pop();")

        # Backport the genuine upstream837e037 FCOMI flag-image approach to the
        # compatible NFS runtime helper. Keep modeled non-arithmetic flags and
        # x87 condition codes; the existing non-trapping NaN model is unchanged.
        elif m in ('fcomi', 'fucomi', 'fcompi', 'fucompi', 'fcomip', 'fucomip'):
            source = self._fmt_fpu_src(ops)
            lines.append(f"_flag_a = (recomp_eflags(_flag_k, _flag_a, _flag_b, _cf, _df) & ~0x8D5u) | "
                         f"simd_comi_eflags(_st[0], {source}); _flag_b = 0; "
                         f"_cf = _flag_a & 1u; {comment}")
            lines.append("if (_fpu_cmp >= 0x10000) _fpu_cmp &= ~0x0200;")
            if m in ('fcompi', 'fucompi', 'fcomip', 'fucomip'):
                lines.append("fp_pop();")
            self._flag_state = ('eflags', '_flag_a, _flag_b')
            self._flag_seq += 1

        # Conditions follow upstream837e037's CPU backend, through this backend's
        # existing lazy integer-flag decoder. Assignment also carries the exact
        # fild64 shadow; register aliases and all supported x87 windows stay valid.
        elif m in ('fcmovb', 'fcmovnb', 'fcmove', 'fcmovne',
                   'fcmovbe', 'fcmovnbe', 'fcmovu', 'fcmovnu'):
            condition = {'fcmovb': 'jb', 'fcmovnb': 'jae', 'fcmove': 'je',
                         'fcmovne': 'jne', 'fcmovbe': 'jbe', 'fcmovnbe': 'ja',
                         'fcmovu': 'jp', 'fcmovnu': 'jnp'}[m]
            source_index = ops[-1].reg - X86_REG_ST0
            if not 0 <= source_index < 8:
                raise ValueError(f"Invalid x87 conditional-move source: {insn}")
            lines.append(f"if ({self._make_condition(condition)}) {{ _st[0] = _st[{source_index}]; "
                         f"g_st_i64[0] = g_st_i64[{source_index}]; }} {comment}")
'''
    if original.count(old) != 1:
        raise ValueError('Compatible original FCOMIP block does not match exactly')
    patched = original.replace(old, new)
    patch = ''.join(difflib.unified_diff(original.splitlines(True), patched.splitlines(True),
                                        fromfile='a/'+relative.as_posix(), tofile='b/'+relative.as_posix()))
    (HERE/'0001-x87-fcomi-fcmov.patch').write_text(patch)
    before = []
    for path in sorted(source.rglob('*')):
        if any(part in ('.git', '__pycache__') for part in path.relative_to(source).parts) or not path.is_file():
            continue
        data = path.read_bytes()
        before.append({'path': path.relative_to(source).as_posix(), 'bytes': len(data), 'sha256': digest(data)})
    if destination.exists():
        raise ValueError('Use a new independent destination; existing fork is never overwritten')
    shutil.copytree(source, destination, ignore=shutil.ignore_patterns('.git', '__pycache__', '*.pyc'))
    (destination/relative).write_text(patched)
    after = []
    for row in before:
        path = destination/row['path']
        data = path.read_bytes()
        after.append({'path': row['path'], 'bytes': len(data), 'sha256': digest(data)})
    changed = [{'path': a['path'], 'before_sha256': b['sha256'], 'after_sha256': a['sha256']}
               for b,a in zip(before,after) if b['sha256'] != a['sha256']]
    if len(changed) != 1 or changed[0]['path'] != relative.as_posix():
        raise ValueError('Only genuine lifter source may change')
    source_digest = digest(json.dumps(before,sort_keys=True,separators=(',',':')).encode())
    fork_digest = digest(json.dumps(after,sort_keys=True,separators=(',',':')).encode())
    record = {'schema':1,'baseline_commit':'35548b8d0fd8aa853da67edcf7cd6134f6b9cdc7',
              'pre_overlay_tree':'eb0a063ca15066f003c3d4be20a8ce0233c48896',
              'sdk_commit':'50a2fe4b8037719c8ce577fbb4a471d5f2084d6b',
              'upstream_reference_commit':'837e037f4cde5f077e47033875df48d224185a01',
              'patch_sha256':digest(patch.encode()), 'source_inventory_sha256':source_digest,
              'patched_fork_inventory_sha256':fork_digest,'changed_files':changed,
              'runtime_headers_changed':False,'upstream_source_modified':False,
              'source_files':len(before),'source_inventory':before,'fork_inventory':after}
    (HERE/'patch-record.json').write_text(json.dumps(record,indent=2,sort_keys=True)+'\n')
    (destination/'X87-LOCAL-PATCH.json').write_text(json.dumps({k:v for k,v in record.items() if k not in ('source_inventory','fork_inventory')},indent=2,sort_keys=True)+'\n')
    print(json.dumps({k:v for k,v in record.items() if k not in ('source_inventory','fork_inventory')},indent=2))


if __name__ == '__main__':
    main()

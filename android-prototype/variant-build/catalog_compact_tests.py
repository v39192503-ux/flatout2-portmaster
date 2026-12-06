#!/usr/bin/env python3
"""Focused real-decoder equivalence and retained-memory tests for catalog_compact."""
import contextlib
import gc
import hashlib
import io
import json
import os
from pathlib import Path
import resource
import struct
import subprocess
import sys
import time
import tracemalloc

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import catalog_compact as compact
ROOT = HERE.parent
WORK = HERE / 'catalog-compact-check'


def fixture(path):
    """Actual PE32 file with imports, callbacks, switch arms, alias and loop."""
    raw = bytearray(0x600)
    raw[:2] = b'MZ'; struct.pack_into('<I', raw, 0x3c, 0x80)
    raw[0x80:0x84] = b'PE\0\0'
    struct.pack_into('<HHIIIHH', raw, 0x84, 0x14c, 2, 0, 0, 0, 224, 0x102)
    opt = 0x98
    struct.pack_into('<H', raw, opt, 0x10b)
    struct.pack_into('<III', raw, opt+16, 0x1000, 0x1000, 0x2000)
    struct.pack_into('<III', raw, opt+28, 0x400000, 0x1000, 0x200)
    struct.pack_into('<HH', raw, opt+40, 4, 0)
    struct.pack_into('<HH', raw, opt+48, 4, 0)
    struct.pack_into('<II', raw, opt+56, 0x3000, 0x200)
    struct.pack_into('<HH', raw, opt+68, 3, 0)
    struct.pack_into('<IIIIII', raw, opt+72, 0x100000, 0x1000, 0x100000, 0x1000, 0, 16)
    struct.pack_into('<II', raw, opt+104, 0x2000, 40)
    for off, name, rva, fileoff, flags in [(0x178, b'.text', 0x1000, 0x200, 0x60000020), (0x1a0, b'.data', 0x2000, 0x400, 0xc0000040)]:
        raw[off:off+8] = name.ljust(8,b'\0')
        struct.pack_into('<IIIIIIHHI', raw, off+8, 0x200, rva, 0x200, fileoff, 0, 0, 0, 0, flags)
    raw[0x200:0x400] = b'\xcc'*0x200
    def put(va, data): raw[0x200+va-0x401000:0x200+va-0x401000+len(data)] = data
    def rel(op, at, to): return bytes([op])+struct.pack('<i',to-at-5)
    put(0x401000,b'\x55\x8b\xec\x68'+struct.pack('<I',0x401080)+rel(0xe8,0x401008,0x401040)+b'\x85\xc0\x74\x17\xa1'+struct.pack('<I',0x402030)+b'\xff\x24\x85'+struct.pack('<I',0x402060))
    put(0x401020,b'\xb8\x01\0\0\0\xeb\x09')
    put(0x401028,b'\xb8\x02\0\0\0\x90\x90\x90\x5d\xc3')
    put(0x401040,b'\x8b\xff\x55\x8b\xec\x8b\x4c\x24\x04\x53\xff\x15'+struct.pack('<I',0x402040)+b'\x5b'+rel(0xe9,0x401051,0x401060))
    put(0x401060,b'\xb8\x03\0\0\0\xc3')
    put(0x401080,b'\x8d\x44\x8a\xf8\xf3\xa5\xc3')
    put(0x4010a0,b'\xb8\x07\0\0\0\xc3')
    put(0x4010b0,b'\xb9\x02\0\0\0\xe2\xfe\xc3')
    put(0x4010c0,b'\x55\x8b\xec\x74\x07'+rel(0xe9,0x4010c5,0x4010cc)+b'\x90\x90\x5d\xc3')
    struct.pack_into('<IIIII',raw,0x400,0x2050,0,0,0x2080,0x2040)
    struct.pack_into('<II',raw,0x440,0x2090,0)
    struct.pack_into('<II',raw,0x450,0x2090,0)
    struct.pack_into('<IIII',raw,0x460,0x401020,0x401028,0,0)
    raw[0x480:0x48d]=b'KERNEL32.dll\0'
    raw[0x490:0x498]=b'\0\0Sleep\0'
    struct.pack_into('<I',raw,0x4a0,0x4010a0)
    path.write_bytes(raw)


def operand_snapshot(operand):
    kind = int(operand.type)
    if kind == 1: value = int(operand.reg)
    elif kind == 2: value = int(operand.imm)
    elif kind == 3:
        mem = operand.mem
        value = (int(mem.segment),int(mem.base),int(mem.index),int(mem.scale),int(mem.disp))
    else: value = 0
    return (kind,value,int(operand.size),int(operand.access),int(operand.avx_bcast),bool(operand.avx_zero_opmask))


def function_snapshot(function, disasm):
    if function is None: return None
    result = disasm._func_to_dict(function, full=True)
    result.update(jump_targets=sorted(function.jump_targets), called_from=sorted(function.called_from))
    result['operand_properties'] = [
        (i.address,i.size,i.is_call,i.is_ret,i.is_cond_jump,i.is_uncond_jump,i.is_jump,i.is_terminator,
         i.end_address,i.get_branch_target(),i.get_mem_operand(),
         tuple(operand_snapshot(op) for op in i.operands) if i.operands is not None else None)
        for block in sorted(function.blocks.values(),key=lambda b:b.start) for i in block.instructions]
    return result


def real_inputs(driver):
    pe_path = ROOT/'variant-build/local/work/dll/d3dx9_30.dll'
    if not pe_path.is_file(): raise RuntimeError('Prepared genuine D3DX file missing')
    import pefile
    pe = pefile.PE(str(pe_path)); base=pe.OPTIONAL_HEADER.ImageBase
    wanted = {b'D3DXCreateEffect',b'D3DXLoadSurfaceFromMemory',b'D3DXSaveSurfaceToFileA'}
    roots=[base+pe.OPTIONAL_HEADER.AddressOfEntryPoint]
    roots += [base+symbol.address for symbol in pe.DIRECTORY_ENTRY_EXPORT.symbols if symbol.name in wanted]
    if len(set(roots)) != 4: raise RuntimeError('Missing expected genuine DLL exports')
    info=driver.analyze_pe(str(pe_path));iat=driver.build_iat_map(info)
    return pe_path,info,iat,roots


def memory_worker(mode):
    driver,disasm=compact.load_upstream(); path,info,iat,roots=real_inputs(driver)
    cls=disasm.Disassembler if mode=='original' else compact.compact_disassembler(disasm.Disassembler)
    raw=path.read_bytes();decoder=cls(raw,info.image_base,info.sections)
    gc.collect();tracemalloc.start();before=tracemalloc.get_traced_memory()[0]
    def rss():
        for line in Path('/proc/self/status').read_text().splitlines():
            if line.startswith('VmRSS:'):return int(line.split()[1])*1024
    rss_before=rss();retained=[];instructions=0
    # Exactly the same four genuine roots and three repeats in both processes.
    for repeat in range(3):
        for address in roots:
            function=decoder.disassemble_function(address,iat);retained.append(function)
            instructions += function.num_instructions if function else 0
    gc.collect();current,peak=tracemalloc.get_traced_memory()
    print(json.dumps({'mode':mode,'functions_retained':len(retained),'instructions_retained':instructions,
                      'python_retained_bytes':current-before,'python_peak_bytes':peak-before,
                      'rss_delta_bytes':rss()-rss_before,'max_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                      'unique_instruction_objects':len(decoder._instruction_pool) if mode=='compact' else instructions,
                      'operand_restorations':getattr(decoder,'compact_operand_restorations',0)}))


def main():
    WORK.mkdir(exist_ok=True)
    driver,disasm=compact.load_upstream();Original=disasm.Disassembler;Compact=compact.compact_disassembler(Original)
    path=WORK/'fixture.exe';fixture(path);seeds=WORK/'seeds.json';seeds.write_text(json.dumps([{'address':0x401000},{'address':0x4010b0}]))
    info=driver.analyze_pe(str(path));iat=driver.build_iat_map(info);raw=path.read_bytes()
    assert any(name=='Sleep' for dll,name in iat.values()),iat
    with contextlib.redirect_stdout(io.StringIO()):
        original=Original(raw,info.image_base,info.sections).find_functions(info.code_start,info.code_end,iat,seeds=[0x401000,0x4010b0],release_operands=False)
        optimized=Compact(raw,info.image_base,info.sections).find_functions(info.code_start,info.code_end,iat,seeds=[0x401000,0x4010b0],release_operands=False)
    assert set(original)==set(optimized)
    for address in original:assert function_snapshot(original[address],disasm)==function_snapshot(optimized[address],disasm),hex(address)
    assert 0x401080 in original,'Immediate callback was not discovered'
    assert 0x4010a0 in original,'Data pointer callback was not discovered'
    assert any(f.entry_kind=='alias' for f in original.values()),'Fixture did not exercise aliases'
    assert any(f.jump_targets for f in original.values()),'Fixture did not exercise switch discovery'
    for mode,cls in [('original',Original),('compact',Compact)]:
        driver.Disassembler=cls
        with (WORK/(mode+'-catalog.log')).open('w') as out,contextlib.redirect_stdout(out):
            driver.cmd_catalog(str(path),str(seeds),str(WORK/(mode+'-catalog.json')))
    a=(WORK/'original-catalog.json').read_bytes();b=(WORK/'compact-catalog.json').read_bytes();assert a==b,'Upstream catalog output bytes differ'
    pe_path,real_info,real_iat,roots=real_inputs(driver);real_raw=pe_path.read_bytes();real=[]
    baseline=Original(real_raw,real_info.image_base,real_info.sections);optimized=Compact(real_raw,real_info.image_base,real_info.sections)
    for address in roots:
        original_fn=baseline.disassemble_function(address,real_iat);compact_fn=optimized.disassemble_function(address,real_iat)
        assert original_fn and compact_fn,hex(address)
        assert function_snapshot(original_fn,disasm)==function_snapshot(compact_fn,disasm),hex(address)
        assert all(isinstance(op,compact.CompactOperand) for block in compact_fn.blocks.values() for ins in block.instructions for op in (ins.operands or ()))
        real.append({'address':hex(address),'instructions':original_fn.num_instructions,'blocks':len(original_fn.blocks),'serialization_equal':True})
    # Compare overlapping genuine DLL entries, not just disjoint export wrappers.
    parent_address=roots[0]
    parent_fn=baseline.disassemble_function(parent_address,real_iat)
    overlap_roots=[block.start for block in sorted(parent_fn.blocks.values(),key=lambda b:b.start) if block.start!=parent_address][:4]
    overlap_decoder=Compact(real_raw,real_info.image_base,real_info.sections)
    overlap_functions=[];overlap=[]
    for address in [parent_address]+overlap_roots:
        original_fn=baseline.disassemble_function(address,real_iat)
        shared_fn=overlap_decoder.disassemble_function(address,real_iat)
        assert function_snapshot(original_fn,disasm)==function_snapshot(shared_fn,disasm),hex(address)
        overlap_functions.append(shared_fn)
        overlap.append({'address':hex(address),'instructions':shared_fn.num_instructions,'serialization_equal':True})
    occurrences=sum(fn.num_instructions for fn in overlap_functions)
    unique_ids={id(ins) for fn in overlap_functions for block in fn.blocks.values() for ins in block.instructions}
    assert len(unique_ids)<occurrences,'Real overlap fixture did not share instructions'
    # Exact release/restore barrier: old-round views lose operands; a new alias
    # must restore branch and callback values from its freshly decoded operands.
    callback_address=0x401008  # overlaps the real direct call in the entry body
    restore_decoder=Compact(raw,info.image_base,info.sections)
    old_fn=restore_decoder.disassemble_function(0x401000,iat)
    old_by_va={ins.address:ins for block in old_fn.blocks.values() for ins in block.instructions}
    for ins in old_by_va.values():ins.operands=None
    alias_fn=restore_decoder.disassemble_function(callback_address,iat)
    expected_alias=Original(raw,info.image_base,info.sections).disassemble_function(callback_address,iat)
    assert function_snapshot(alias_fn,disasm)==function_snapshot(expected_alias,disasm)
    assert restore_decoder.compact_operand_restorations>0
    assert old_by_va[callback_address].operands is not None
    assert old_by_va[callback_address].get_branch_target()==0x401040
    # Exercise callback immediates after the same release barrier as find_functions.
    callback_parent=restore_decoder.disassemble_function(0x401000,iat)
    for block in callback_parent.blocks.values():
        for ins in block.instructions:ins.operands=None
    restored=restore_decoder.disassemble_function(0x401000,iat)
    callbacks={op.imm&0xffffffff for block in restored.blocks.values() for ins in block.instructions
               if not(ins.is_call or ins.is_jump) for op in(ins.operands or ()) if op.type==2}
    assert 0x401080 in callbacks,'Callback immediate disappeared after canonical restoration'
    # Same bytes with genuinely different operand values must not merge.
    same_a=disasm.Instruction(0x4011f0,1,'test','eax',b'\x90',[compact.CompactOperand(2,1,4,0,0,False)])
    same_b=disasm.Instruction(0x4011f0,1,'test','eax',b'\x90',[compact.CompactOperand(2,2,4,0,0,False)])
    keys=[(ins.address,ins.size,ins.bytes,ins.mnemonic,ins.op_str,tuple(ins.operands))for ins in(same_a,same_b)]
    assert keys[0]!=keys[1]
    driver.Disassembler=Original
    memory=[]
    for mode in ('original','compact'):
        result=lease.run([sys.executable,'-P',str(Path(__file__).resolve()),'--memory-worker',mode],check=True,capture_output=True,text=True)
        memory.append(json.loads(result.stdout))
    assert memory[0]['instructions_retained']==memory[1]['instructions_retained']
    assert memory[1]['python_retained_bytes']<memory[0]['python_retained_bytes'],'No measured Python memory reduction'
    report={'status':'passed','execution':'native Android ARM64; focused tests only; no full DLL catalog',
            'wrapper_sha256':hashlib.sha256((HERE/'catalog_compact.py').read_bytes()).hexdigest(),
            'upstream_disasm_sha256':compact.EXPECTED_DISASM_SHA256,'upstream_driver_sha256':compact.EXPECTED_DRIVER_SHA256,
            'synthetic_pe_sha256':hashlib.sha256(raw).hexdigest(),'synthetic_functions':len(original),
            'synthetic_aliases':[hex(a) for a,f in original.items()if f.entry_kind=='alias'],
            'synthetic_immediate_callback_discovered':0x401080 in original,'synthetic_data_callback_discovered':0x4010a0 in original,
            'synthetic_byte_identical_upstream_catalog':True,'synthetic_catalog_sha256':hashlib.sha256(a).hexdigest(),
            'all_function_instruction_operand_properties_equal':True,'real_dll_path':str(pe_path),'real_dll_sha256':hashlib.sha256(real_raw).hexdigest(),
            'genuine_dll_roots':real,'genuine_overlapping_dll_roots':overlap,
            'overlap_instruction_occurrences':occurrences,'overlap_unique_instruction_objects':len(unique_ids),
            'release_restore_branch_and_callback_equal':True,'operand_restorations_in_barrier_test':restore_decoder.compact_operand_restorations,
            'distinct_operand_decodes_have_distinct_pool_keys':True,'memory':memory,'python_retained_reduction_ratio':1-memory[1]['python_retained_bytes']/memory[0]['python_retained_bytes'],
            'limits':['Full DLL discovery has not been rerun by this test.','Per-function construction still temporarily uses full Capstone operands.', 'Canonical pool keeps compact operand tuples for exact decode identity and release/restore safety.','This preserves discovery; it does not reduce or filter seeds/functions.','Catalog-only adapter; lift uses original rebuilt full operand details.','OS RSS deltas include allocator behavior and are reported separately from traced live Python allocations.']}
    (lease.evidence/'catalog-compact-validation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))


if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--memory-worker':memory_worker(sys.argv[2])
    else:
        sys.path.insert(0,str(ROOT.parent/'tools'))
        from test_workspace import acquire
        lease=acquire('flatout2','catalog-compact')
        WORK=lease.path/'catalog'
        main()

#!/usr/bin/env python3
"""Independent exact-output, window/lifecycle and real-root timing checks."""
import contextlib
import gc
import hashlib
import io
import json
from pathlib import Path
import statistics
import sys
import time

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import catalog_cached as cached
import catalog_compact_tests as prior
ROOT=HERE.parent
WORK=HERE/'catalog-cached-check'


def stream_snapshot(instruction):
    return (instruction.address,instruction.size,instruction.mnemonic,instruction.op_str,instruction.bytes,
            instruction.is_call,instruction.is_ret,instruction.is_cond_jump,instruction.is_jump,
            instruction.get_branch_target(),instruction.get_mem_operand(),
            tuple(prior.operand_snapshot(op)for op in(instruction.operands or ())))


def main():
    WORK.mkdir(exist_ok=True)
    driver,disasm=cached.load_upstream();Original=disasm.Disassembler;Compact=cached.compact.compact_disassembler(Original);Cached=cached.cached_disassembler(Original)
    fixture=WORK/'fixture.exe';prior.fixture(fixture);seeds=WORK/'seeds.json';seeds.write_text(json.dumps([{'address':0x401000},{'address':0x4010b0}]))
    info=driver.analyze_pe(str(fixture));iat=driver.build_iat_map(info);raw=fixture.read_bytes()
    original=Original(raw,info.image_base,info.sections);optimized=Cached(raw,info.image_base,info.sections)
    # Warm through complete code and overlapping starts, then check every short
    # window around prefixes, immediates, SIB memory, call, jump, ret and invalid
    # bytes. Compare with fresh original decoding using the exact same bounds.
    list(optimized.disassemble_at(0x401000,0x200))
    window_checks=0
    for address in list(range(0x401000,0x401035))+list(range(0x401040,0x401058))+list(range(0x401080,0x401089)):
        list(optimized.disassemble_at(address,32))
        for length in range(0,17):
            a=[stream_snapshot(ins)for ins in original.disassemble_at(address,length)]
            b=[stream_snapshot(ins)for ins in optimized.disassemble_at(address,length)]
            assert a==b,(hex(address),length,a,b)
            window_checks+=1
    for address,length in [(0x4011fc,16),(0x4011ff,1),(0x4011ff,16),(0x4021ff,16),(0x403000,32)]:
        assert [stream_snapshot(ins)for ins in original.disassemble_at(address,length)]==[stream_snapshot(ins)for ins in optimized.disassemble_at(address,length)]
        window_checks+=1
    # A consumer stopping early must not eagerly populate all later instructions.
    lazy=Cached(raw,info.image_base,info.sections);stream=lazy.disassemble_at(0x401000,0x200);next(stream);stream.close()
    assert lazy.decode_cache_misses==1 and len(lazy._decode_cache)==1
    with contextlib.redirect_stdout(io.StringIO()):
        functions_a=Original(raw,info.image_base,info.sections).find_functions(info.code_start,info.code_end,iat,seeds=[0x401000,0x4010b0],release_operands=False)
        functions_b=Cached(raw,info.image_base,info.sections).find_functions(info.code_start,info.code_end,iat,seeds=[0x401000,0x4010b0],release_operands=False)
    assert set(functions_a)==set(functions_b)
    for address in functions_a:assert prior.function_snapshot(functions_a[address],disasm)==prior.function_snapshot(functions_b[address],disasm),hex(address)
    assert 0x401080 in functions_b and 0x4010a0 in functions_b
    assert any(fn.entry_kind=='alias'for fn in functions_b.values())
    assert any(fn.jump_targets for fn in functions_b.values())
    for label,cls in [('original',Original),('cached',Cached)]:
        driver.Disassembler=cls
        with(WORK/(label+'-catalog.log')).open('w')as output,contextlib.redirect_stdout(output):driver.cmd_catalog(str(fixture),str(seeds),str(WORK/(label+'-catalog.json')))
    catalog_a=(WORK/'original-catalog.json').read_bytes();catalog_b=(WORK/'cached-catalog.json').read_bytes();assert catalog_a==catalog_b
    # Exact upstream release barrier followed by cached pass-one/CFG reuse.
    restored=Cached(raw,info.image_base,info.sections);fn=restored.disassemble_function(0x401000,iat)
    for block in fn.blocks.values():
        for ins in block.instructions:ins.operands=None
    alias=restored.disassemble_function(0x401008,iat)
    assert prior.function_snapshot(alias,disasm)==prior.function_snapshot(Original(raw,info.image_base,info.sections).disassemble_function(0x401008,iat),disasm)
    again=restored.disassemble_function(0x401000,iat)
    callbacks={op.imm&0xffffffff for block in again.blocks.values()for ins in block.instructions if not(ins.is_call or ins.is_jump)for op in(ins.operands or ())if op.type==2}
    assert 0x401080 in callbacks and restored.decode_operand_restorations>0
    pe_path,real_info,real_iat,roots=prior.real_inputs(driver);real_raw=pe_path.read_bytes();baseline=Original(real_raw,real_info.image_base,real_info.sections);real_decoder=Cached(real_raw,real_info.image_base,real_info.sections)
    parent=baseline.disassemble_function(roots[0],real_iat);overlap=[b.start for b in sorted(parent.blocks.values(),key=lambda b:b.start)if b.start!=roots[0]][:4]
    root_list=list(dict.fromkeys(roots+overlap));real=[]
    for address in root_list:
        a=baseline.disassemble_function(address,real_iat);b=real_decoder.disassemble_function(address,real_iat)
        assert prior.function_snapshot(a,disasm)==prior.function_snapshot(b,disasm),hex(address)
        real.append({'address':hex(address),'instructions':a.num_instructions,'exact_equality':True})
    # Three independent repetitions per implementation; each uses a fresh decoder
    # and the identical root order. Retain return objects to preserve workload.
    timing=[]
    for repeat in range(3):
        for label,cls in [('compact_v2',Compact),('cached',Cached)]:
            gc.collect();decoder=cls(real_raw,real_info.image_base,real_info.sections);kept=[]
            wall=time.perf_counter();cpu=time.process_time()
            for round_number in range(8):
                for address in root_list:kept.append(decoder.disassemble_function(address,real_iat))
            elapsed=time.perf_counter()-wall;cpu_elapsed=time.process_time()-cpu
            timing.append({'repeat':repeat,'mode':label,'root_calls':len(kept),'instruction_occurrences':sum(f.num_instructions for f in kept),'elapsed_seconds':elapsed,'cpu_seconds':cpu_elapsed,'cache_hits':getattr(decoder,'decode_cache_hits',None),'cache_misses':getattr(decoder,'decode_cache_misses',None),'unique_instruction_objects':len(decoder._instruction_pool)})
    medians={mode:statistics.median(row['elapsed_seconds']for row in timing if row['mode']==mode)for mode in('compact_v2','cached')}
    report={'status':'passed','execution':'native Android ARM64; no full DLL catalog run or active-process modification',
            'adapter_sha256':hashlib.sha256((HERE/'catalog_cached.py').read_bytes()).hexdigest(),'compact_v2_sha256':cached.EXPECTED_COMPACT_SHA256,
            'synthetic_catalog_byte_identical':True,'synthetic_catalog_sha256':hashlib.sha256(catalog_a).hexdigest(),'synthetic_functions':len(functions_b),'exact_window_comparisons':window_checks,
            'lazy_first_yield_only_one_cached_instruction':True,'post_release_branch_and_callback_equal':True,'decode_operand_restorations':restored.decode_operand_restorations,
            'real_dll_sha256':hashlib.sha256(real_raw).hexdigest(),'genuine_dll_and_overlapping_roots':real,
            'timing_samples':timing,'median_elapsed_seconds':medians,'focused_elapsed_reduction_ratio':1-medians['cached']/medians['compact_v2'],
            'limits':['Full DLL catalog byte equality and speed are not yet established.','Benchmark repeats real roots and shared interior entries; it is not a full-pass runtime prediction.','Decode cache additionally retains first-pass instructions that may not appear in returned CFGs.','Cache assumes the pinned immutable PE and unchanged x86-32 detailed decoder configuration per instance.','Version2 running process and frozen sources were not modified.']}
    (lease.evidence/'catalog-cached-validation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))


if __name__=='__main__':
 sys.path.insert(0,str(ROOT.parent/'tools'))
 from test_workspace import acquire
 lease=acquire('flatout2','catalog-cached')
 WORK=lease.path/'catalog'
 main()

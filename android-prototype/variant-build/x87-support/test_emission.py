"""Decode real x87 opcodes and re-emit one real FO2 function with the isolated fork."""
from pathlib import Path
import collections
import importlib.util
import json
import os
import sys

HERE=Path(__file__).resolve().parent
PROJECT=HERE.parents[2]
AP=PROJECT/'android-prototype'
FORK=HERE/'pcrecomp-patched'
os.environ['PCRECOMP']=str(FORK)
os.environ.setdefault('LIBCAPSTONE_PATH','/data/user/0/io.hezeai.devkitjobs.preview/cache/flatout2-local-toolchain-20261115/capstone')
sys.path[:0]=[str(AP/'local-toolchain/python-deps/capstone-5.0.6'),str(AP/'local-toolchain/python-deps/site')]
for sub in ['lift','disasm','pe']:sys.path.insert(0,str(FORK/'tools'/sub))
from capstone import Cs,CS_ARCH_X86,CS_MODE_32
from disasm32 import Instruction
from lift32 import Lifter


def decode(raw,alias=None):
    md=Cs(CS_ARCH_X86,CS_MODE_32);md.detail=True
    result=[]
    for ins in md.disasm(bytes.fromhex(raw),0x1000):
        result.append(Instruction(ins.address,ins.size,alias or ins.mnemonic,ins.op_str,bytes(ins.bytes),list(ins.operands)))
    if sum(i.size for i in result)!=len(bytes.fromhex(raw)):raise ValueError('Incomplete instruction fixture decode')
    return result


def cases():
    result=[]
    for name,first,base in [('fcomi','db',0xf0),('fucomi','db',0xe8),('fcompi','df',0xf0),('fucompi','df',0xe8)]:
        for source in [0,1,3,7]:result.append({'name':f'{name}_{source}','raw':first+f'{base+source:02x}','source':source,'kind':'compare','pop':int(first=='df')})
    for alias,raw in [('fcomip','dff3'),('fucomip','dfeb')]:
        result.append({'name':alias+'_alias','raw':raw,'source':3,'kind':'compare','pop':1,'alias':alias})
    for name,first,base in [('fcmovb','da',0xc0),('fcmove','da',0xc8),('fcmovbe','da',0xd0),('fcmovu','da',0xd8),('fcmovnb','db',0xc0),('fcmovne','db',0xc8),('fcmovnbe','db',0xd0),('fcmovnu','db',0xd8)]:
        for source in [0,1,3,7]:result.append({'name':f'{name}_{source}','raw':first+f'{base+source:02x}','source':source,'kind':'move','condition':name[5:]})
    result += [{'name':'fcomi_adc','raw':'dbf383d000','source':3,'kind':'adc'},
               {'name':'fcomi_inc_fcmovb','raw':'dbf341dac3','source':3,'kind':'incmove'},
               {'name':'fcompp','raw':'ded9','source':1,'kind':'status','pop':2},
               {'name':'fucompp','raw':'dae9','source':1,'kind':'status','pop':2},
               {'name':'fcompp_fnstsw','raw':'ded9dfe0','source':1,'kind':'status','pop':2,'fnstsw':True},
               {'name':'fcomi_fnstsw','raw':'dbf3dfe0','source':3,'kind':'compare','pop':0,'fnstsw':True},
               {'name':'fxam_fcomi_fnstsw','raw':'d9e5dbf3dfe0','source':3,'kind':'compare','pop':0,'fnstsw':True,'fxam':True}]
    return result


def emit_cases():
    conditions=['jb','jae','jp','jnp','je','jne','jl','jge','js','jns','jo','jno','ja','jbe','jg','jle']
    result=[]
    for case in cases():
        lifter=Lifter(precise_carry=True)
        instructions=decode(case['raw'],case.get('alias'))
        lines=[line for ins in instructions for line in lifter.lift_instruction(ins)]
        if any('RECOMP_UNIMPL' in line for line in lines):raise AssertionError((case,lines))
        if case['kind']=='move':
            assert not any('fp_pop' in line or '_flag_k =' in line for line in lines)
            assert f'g_st_i64[{case["source"]}]' in '\n'.join(lines)
        result.append({**case,'decoded':[(i.mnemonic,i.op_str) for i in instructions],'lines':lines,
                       'conditions':[lifter._make_condition(c) for c in conditions]})
    return result


def check_real_function():
    import pefile
    source=PROJECT/'research/native-alternative/flatout2-portmaster-309425a70954afb27c2fb39958369b51b924bfbe/scripts/run_lift.py'
    spec=importlib.util.spec_from_file_location('fo2_run_lift_probe',source);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    catalog=json.loads((AP/'variant-build/local/work/exe/catalog.json').read_text())
    fd=next(f for f in catalog['functions'] if f['address']==0x562da0)
    pe=pefile.PE(str(AP/'variant-build/local/input/FlatOut2.exe'),fast_load=True)
    md=Cs(CS_ARCH_X86,CS_MODE_32);md.detail=True
    function=module.rebuild(md,pe.get_memory_mapped_image(),pe.OPTIONAL_HEADER.ImageBase,fd)
    counts=collections.Counter(ins.mnemonic for block in function.blocks.values() for ins in block.instructions)
    lifter=Lifter(lifted={f['address'] for f in catalog['functions']},precise_carry=True,hook_sites=set(module.va_list('hooks.txt')))
    text=lifter.lift_function(function)
    RESULTS.mkdir(exist_ok=True)
    (RESULTS/'fo2-00562DA0.c').write_text(text)
    assert 'RECOMP_UNIMPL' not in text
    return {'function':'00562DA0','source_instruction_counts':dict(counts),'generated_lines':len(text.splitlines()),
            'new_fp_instructions':sum(n for m,n in counts.items() if m.startswith(('fcomi','fcmov'))),
            'remaining_unimplemented_in_this_function':0,'full_game_relift_performed':False}


if __name__=='__main__':
    import sys
    sys.path.insert(0,str(PROJECT/'tools'))
    from test_workspace import acquire
    lease=acquire('flatout2','x87-emission')
    RESULTS=lease.evidence
    emitted=emit_cases()
    result={'instruction_fixtures':len(emitted),'cases':emitted,'real_function':check_real_function()}
    (RESULTS/'emission.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(json.dumps({'instruction_fixtures':len(emitted),'real_function':result['real_function']},indent=2))

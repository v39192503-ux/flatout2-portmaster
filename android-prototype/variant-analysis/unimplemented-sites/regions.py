import os,sys,json,struct
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'local-toolchain/python-deps/capstone-5.0.6'),str(ROOT/'local-toolchain/python-deps/site')]
os.environ['LIBCAPSTONE_PATH']='/data/user/0/io.hezeai.devkitjobs.preview/cache/flatout2-local-toolchain-20261115/capstone'
import capstone,pefile
pe=pefile.PE(str(ROOT/'variant-build/local/input/FlatOut2.exe'));base=pe.OPTIONAL_HEADER.ImageBase;img=pe.get_memory_mapped_image();md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_32)
funcs=json.loads((ROOT/'variant-build/local/work/exe/catalog.json').read_text())['functions']
relocs={base+e.rva for block in pe.DIRECTORY_ENTRY_BASERELOC for e in block.entries if e.type==3}
regions=[(0x613300,0x613480),(0x64a210,0x64a27a),(0x6841a0,0x6841e8),(0x6612b0,0x6612f0),(0x5630d0,0x563100),(0x5635a0,0x563740)]
lines=[]
for start,end in regions:
 lines.append('\nREGION %#x-%#x\n'%(start,end))
 for address,size,mn,op in md.disasm_lite(img[start-base:end-base],start):lines.append('%08x %-20s %s %s\n'%(address,img[address-base:address-base+size].hex(),mn,op))
 lines.append('HEX '+img[start-base:end-base].hex()+'\n')
needle_targets=[0x6841b0,0x6841b2,0x6612d0,0x64a240,0x562da0,0x5630d0,0x5635a6,0x56370e,0x563716]
# Cross-references through relocations to nearby tables and callback functions.
for target in needle_targets:
 lines.append('\nTARGET %#x\n'%target)
 for r in sorted(relocs):
  value=int.from_bytes(img[r-base:r-base+4],'little')
  if value==target or (target in (0x6841b0,0x6612d0) and target-0x20<=value<=target+0x40):
   holders=[f['address'] for f in funcs if any(s<=r<e for s,e,*_ in f['blocks'])]
   lines.append('reloc %08x -> %08x holders %s\n'%(r,value,','.join(hex(h) for h in holders)))
 for f in funcs:
  if target in f['calls_to']:lines.append('CALLER %08x\n'%f['address'])
 lines.append('incoming jump/call graph aliases at containing parent blocks:\n')
 for f in funcs:
  if any(s<=target<e for s,e,*_ in f['blocks']):lines.append(' holder %08x (%s)\n'%(f['address'],f['entry_kind']))
(ROOT/'variant-analysis/unimplemented-sites/regions.txt').write_text(''.join(lines))
print(''.join(lines))

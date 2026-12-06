import os,sys,json,struct
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'local-toolchain/python-deps/capstone-5.0.6'),str(ROOT/'local-toolchain/python-deps/site')]
os.environ['LIBCAPSTONE_PATH']='/data/user/0/io.hezeai.devkitjobs.preview/cache/flatout2-local-toolchain-20261115/capstone'
import capstone,pefile
pe=pefile.PE(str(ROOT/'variant-build/local/input/FlatOut2.exe'));base=pe.OPTIONAL_HEADER.ImageBase;img=pe.get_memory_mapped_image();md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_32)
cat=json.loads((ROOT/'variant-build/local/work/exe/catalog.json').read_text());funcs={f['address']:f for f in cat['functions']}
evidence=json.loads((ROOT/'variant-analysis/unimplemented-sites/evidence.json').read_text())
def decode_block(s,e):return [{'va':hex(a),'bytes':img[a-base:a-base+n].hex(),'text':m+' '+o} for a,n,m,o in md.disasm_lite(img[s-base:e-base],s)]
physics_ins=[]
for s,e,*_ in funcs[0x562da0]['blocks']:
 seq=decode_block(s,e)
 for i,ins in enumerate(seq):
  if ins['text'].startswith(('fcomi ','fcmovb ','fcmovnb ')):physics_ins.append({'instruction':ins,'surrounding':seq[max(0,i-2):i+3]})
parent_calls=[]
for s,e,*_ in funcs[0x5630d0]['blocks']:
 seq=decode_block(s,e)
 for i,ins in enumerate(seq):
  if ins['text']=='call 0x562da0':parent_calls.append({'call':ins,'surrounding':seq[max(0,i-3):i+4]})
trap_owners={row['owner'] for row in evidence['sites'] if row['mnemonic'].startswith('int ')}
trap_indexes=[]
for index in range(64):
 at=0x6841ae+index*4;value=int.from_bytes(img[at-base:at-base+4],'little')
 if value in trap_owners:trap_indexes.append({'index':index,'table_field':hex(at),'entry':hex(value),'bytes':img[value-base:value-base+5].hex()})
header=list(struct.unpack_from('<6I',img,0x6612bc-base));data_rows=[]
for index in range(header[4]):
 row=list(struct.unpack_from('<4I',img,header[5]-base+index*header[1]));guid,offset,kind,flags=row;category=kind&31;width=4 if(category&3 or category&16)else 1
 data_rows.append({'index':index,'guid':hex(guid),'offset':offset,'type':hex(kind),'flags':hex(flags),'valid_data_extent':offset+width<=header[3]})
report={'floating_trap_selector':decode_block(0x613457,0x613464),'floating_trap_table_indexes':trap_indexes,'directinput_data_header':{'address':'0x6612bc','dwords':header,'table_end':hex(header[5]+header[4]*header[1]),'all_objects_within_data_size':all(row['valid_data_extent']for row in data_rows)},'directinput_records':data_rows,'physics_unsupported_instructions':physics_ins,'physics_parent_calls':parent_calls,'alias_entries':{hex(f['address']):f['entry_kind'] for f in funcs.values() if f['address'] in [0x5630d0,0x5635a6,0x56370e,0x563716]}}
(ROOT/'variant-analysis/unimplemented-sites/focused-evidence.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k not in ('directinput_records','physics_unsupported_instructions')},indent=2));print('physics unsupported counts',len(physics_ins))

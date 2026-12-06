"""Read-only focused disassembly/catalog evidence; run with python3 -P."""
import sys,os,json,hashlib,re,collections,struct
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];PORT=ROOT.parent/'research/native-alternative/flatout2-portmaster-309425a70954afb27c2fb39958369b51b924bfbe'
sys.path[:0]=[str(ROOT/'local-toolchain/python-deps/capstone-5.0.6'),str(ROOT/'local-toolchain/python-deps/site')]
os.environ['LIBCAPSTONE_PATH']='/data/user/0/io.hezeai.devkitjobs.preview/cache/flatout2-local-toolchain-20261115/capstone'
import capstone,pefile
exe=ROOT/'variant-build/local/input/FlatOut2.exe';raw=exe.read_bytes();pe=pefile.PE(data=raw);base=pe.OPTIONAL_HEADER.ImageBase;img=pe.get_memory_mapped_image();md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_32)
catpath=ROOT/'variant-build/local/work/exe/catalog.json';catraw=catpath.read_bytes();cat=json.loads(catraw);funcs={f['address']:f for f in cat['functions']}
sites=[]
for p in (ROOT/'variant-build/local/generated').glob('recomp_[0-9]*.c'):
 owner=None
 with p.open() as stream:
  for number,line in enumerate(stream,1):
   match=re.match(r'void sub_([0-9A-F]{8})\(void\)',line)
   if match:owner=int(match[1],16)
   match=re.search(r'RECOMP_UNIMPL\(0x([0-9A-Fa-f]+)u, "((?:int|aam)\b[^"\n]*)"',line)
   if match:sites.append({'site':int(match[1],16),'owner':owner,'mnemonic':match[2],'generated_file':str(p.relative_to(ROOT)),'line':number})

def disasm(start,end):return [{'va':hex(a),'bytes':img[a-base:a-base+s].hex(),'text':m+' '+o} for a,s,m,o in md.disasm_lite(img[start-base:end-base],start)]
targets={s['site'] for s in sites}|{0x562da0,0x56c850}
for row in sites:
 target=row['site'];owner=row['owner'];holders=[]
 for f in funcs.values():
  for start,end,*_ in f['blocks']:
   if start<=target<end:
    # Decode the actual existing block instruction stream, including aliases.
    seq=disasm(start,end);matches=[(i,s) for i,s in enumerate(seq) if int(s['va'],16)<=target<int(s['va'],16)+len(bytes.fromhex(s['bytes']))]
    holders.append({'owner':hex(f['address']),'block_start':hex(start),'block_end':hex(end),'containing_instruction':matches[0][1] if matches else None,'surrounding':seq[max(0,matches[0][0]-3):matches[0][0]+4] if matches else []})
 row['holders']=holders
 row['catalog_function']=funcs.get(owner)
 row['incoming_calls_to_owner']=[hex(f['address']) for f in funcs.values() if owner in f['calls_to']]
 row['incoming_jumps_to_owner']=[hex(f['address']) for f in funcs.values() if owner in f['jump_targets'] or any(owner in b[2] for b in f['blocks'])]
 row['nearby_function_entries']=[hex(a) for a in funcs if owner-48<=a<=owner+48]
 row['nearby_bytes']=img[target-base-32:target-base+32].hex()
 # Absolute code/data pointers are evidence of table references, not proof of calls.
 needle=struct.pack('<I',owner);positions=[];off=img.find(needle)
 while off!=-1:
  positions.append(hex(base+off));off=img.find(needle,off+1)
 row['absolute_pointer_locations']=positions[:100]
 row['entry_disassembly']=disasm(owner,min(owner+80,funcs[owner]['end']))
physics={}
for target in [0x562da0,0x56c850]:
 f=funcs.get(target);physics[hex(target)]={'catalog_function':f,'incoming_calls':[hex(fd['address']) for fd in funcs.values() if target in fd['calls_to']],'incoming_jumps':[hex(fd['address']) for fd in funcs.values() if target in fd['jump_targets'] or any(target in b[2] for b in fd['blocks'])],'entry_disassembly':disasm(target,target+96)}
# BFS through catalog direct calls and explicit jump targets only, retaining path evidence.
for source,target in [(0x56c850,0x562da0),(base+pe.OPTIONAL_HEADER.AddressOfEntryPoint,0x562da0)]:
 todo=collections.deque([source]);seen={source:None}
 while todo and target not in seen:
  a=todo.popleft();f=funcs.get(a)
  if not f:continue
  for nxt in set(f['calls_to'])|set(f['jump_targets']):
   if nxt in funcs and nxt not in seen:seen[nxt]=a;todo.append(nxt)
 path=[]
 if target in seen:
  a=target
  while a is not None:path.append(hex(a));a=seen[a]
  path.reverse()
 physics.setdefault(hex(target),{}).setdefault('static_paths',[]).append({'source':hex(source),'path':path,'visited_functions':len(seen),'edges':'catalog calls_to and jump_targets; overapproximation, no runtime proof'})
report={'exe_md5':hashlib.md5(raw).hexdigest(),'exe_sha256':hashlib.sha256(raw).hexdigest(),'catalog_sha256':hashlib.sha256(catraw).hexdigest(),'sites':sites,'physics':physics}
(ROOT/'variant-analysis/unimplemented-sites/evidence.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'sites':[{k:v for k,v in s.items() if k in ('site','owner','mnemonic','incoming_calls_to_owner','incoming_jumps_to_owner','absolute_pointer_locations','nearby_function_entries')} for s in sites],'physics':physics},indent=2))

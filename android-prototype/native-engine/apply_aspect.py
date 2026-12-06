"""Audited FlatOut aspect selector override, including its overlapping entries."""
from pathlib import Path
import hashlib,json,re,shutil
root=Path(__file__).resolve().parents[1]
gen=root/'variant-build/local-split-generated/generated';mp=gen.parent/'generated-manifest.json'
out=root/'reports/phone-run-20261116/aspect-patch';out.mkdir(exist_ok=True)
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
manifest=json.loads(mp.read_text());shutil.copyfile(mp,out/'original-manifest.json')
sites={0x4510EE:('64','40800000'),0x4510F6:('68','40400000'),0x451107:('64','40800000'),0x45110F:('68','40400000'),0x451119:('64','41800000'),0x451121:('68','41200000'),0x45112B:('64','41800000'),0x451133:('68','41100000'),0x45113D:('64','40A00000'),0x451145:('68','40800000')}
seen={a:0 for a in sites};changes=[]
for p in gen.glob('recomp_*.c'):
    text=p.read_text();old=text
    for address,(offset,bits) in sites.items():
        pattern=rf'MEM32\(esp \+ 0x{offset}\) = 0x{bits}u; (/\* 0x{address:08X}: mov[^\n]*)'
        getter='numerator' if offset=='64' else 'denominator'
        text,count=re.subn(pattern,lambda m:f'MEM32(esp + 0x{offset}) = fo2_android_aspect_{getter}_bits(); '+m.group(1),text,flags=re.I)
        seen[address]+=count
    call=r'    RECOMP_ICALL\(MEM32\(eax \+ 0x28\)\); /\* 0x0045115F: call dword ptr \[eax \+ 0x28\] \*/'
    text,calls=re.subn(call,'    MEM32(esp) = fo2_android_aspect_numerator_bits();\n    MEM32(esp + 4) = fo2_android_aspect_denominator_bits();\n'+r'\g<0>',text)
    if text!=old:
        assert 'void sub_00450BA0(void)' in old or '0x004511' in old
        shutil.copyfile(p,out/p.name)
        text='/* Android requested render aspect, original selector and aliases retained. */\nextern unsigned int fo2_android_aspect_numerator_bits(void);\nextern unsigned int fo2_android_aspect_denominator_bits(void);\n'+text
        p.write_text(text);changes.append({'path':p.name,'before':hashlib.sha256(old.encode()).hexdigest(),'after':sha(p)})
assert all(seen.values()),seen
for row in manifest['files']:
    p=gen/row['path'];row.update(bytes=p.stat().st_size,sha256=sha(p))
record={'sites':{hex(a):n for a,n in seen.items()},'changes':changes,'original_PE_changed':False,'purpose':'Pass actual render width/height to FlatOut aspect setter for all selector cases and aliases; presentation independently preserves aspect.'}
(out/'proof.json').write_text(json.dumps(record,indent=2));manifest['generator']['android_aspect_override']=record
mp.write_text(json.dumps(manifest,indent=2));print(json.dumps(record))

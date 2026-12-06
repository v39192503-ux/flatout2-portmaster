#!/usr/bin/env python3
"""SPDX-License-Identifier: MIT. Scoped opponent-wreck notification draw override."""
import argparse, hashlib, json
from pathlib import Path
EXE='612c6c45d6e675b11751fedb3a11d7674fa381cda1921ec852073464c3d5ba20'
FONT_INCLUDE = '#include "recomp_funcs.h"\n'
RAW_ANCHOR = '    RECOMP_CALL(sub_0054F050); /* 0x00532501: call 0x54f050 */'
MARKER = 'RECOMP_TLS float fo2_wreck_center_y;\nRECOMP_TLS int fo2_wreck_side;\n'
BASE_CENTER = '''
static float fo2_wreck_top(float center, int side, float global, float fy, float height, float pad) {
    const float scale = global * fy;
    return center - scale * (pad + (1.f - side) * 0.5f * height) + side * center / 80.f;
}
'''
RAW_CENTER = '''    if (fo2_wreck_center_y > 0.f) {
        const float fy = *(float*)ADDR(edi + 0x50u);
        if (fy > 0.f && fy < 250.f) {
            *(float*)ADDR(esp + 4) = fo2_wreck_top(fo2_wreck_center_y, fo2_wreck_side,
                *(float*)ADDR(0x6993F8u), fy, *(float*)ADDR(edi + 0xCu), *(float*)ADDR(edi + 0x10u));
        }
    }
'''
def sha(b): return hashlib.sha256(b).hexdigest()
# The queued label at +61c is compared to the current locale's exact 0x847
# entry. The bounded comparison also rejects missing, empty and overlong text.
def snippet(line):
 return '''    /* FO2_V076_WRECK: locale-bound opponent notification only. */
    {
        uint32_t fo2_lang = MEM32(0x8DA574u);
        int fo2_match = 0;
        if (fo2_lang && fo2_lang < 0xFFFFBDB8u && MEM32(fo2_lang) > 0x847u) {
            uint32_t fo2_text = MEM32(fo2_lang + 0x423Cu);
            if (fo2_text && fo2_text < 0xFFFFFE00u && ebp < 0xFFFFF000u) {
                for (unsigned fo2_i = 0; fo2_i < 128; ++fo2_i) {
                    uint16_t fo2_a = MEM16(ebp + 0x61Cu + 2u * fo2_i);
                    uint16_t fo2_b = MEM16(fo2_text + 2u * fo2_i);
                    if (fo2_a != fo2_b) break;
                    if (!fo2_a) { fo2_match = fo2_i != 0; break; }
                }
            }
        }
        if (fo2_match && ebx && ebx < 0xFFFFFF80u) {
            float fo2_sx = *(float*)ADDR(ebp + 0xE00u);
            float fo2_sy = *(float*)ADDR(ebp + 0xE04u);
            float fo2_g = *(float*)ADDR(0x6993F8u);
            float fo2_h = *(float*)ADDR(ebx + 0xCu);
            float fo2_pad = *(float*)ADDR(ebx + 0x10u);
            float fo2_fy = *(float*)ADDR(ebx + 0x50u);
            if (fo2_sx > 0.01f && fo2_sx < 100.f && fo2_sy > 0.01f && fo2_sy < 100.f &&
                fo2_g > 0.f && fo2_g < 16.f && fo2_h > 0.f && fo2_h < 1024.f &&
                fo2_pad > -1024.f && fo2_pad < 1024.f && fo2_fy > 0.f && fo2_fy < 100.f) {
                fo2_wreck_center_y = 240.f * fo2_sy;
                fo2_wreck_side = %s;
                *(float*)ADDR(esp) = 320.f * fo2_sx;
                *(float*)ADDR(esp + 4) = fo2_wreck_top(fo2_wreck_center_y, fo2_wreck_side,
                                                        fo2_g, fo2_fy, fo2_h, fo2_pad);
            }
        }
    }
''' % ('-1' if line == 1 else '(MEM16(ebp + 0x51Cu) ? 1 : 0)')

def scoped_draw(anchor, line):
 return '''    {
        const float previous_wreck_y = fo2_wreck_center_y;
        const int previous_wreck_side = fo2_wreck_side;
        fo2_wreck_center_y = 0.f;
'''+snippet(line)+anchor+'''
        fo2_wreck_center_y = previous_wreck_y;
        fo2_wreck_side = previous_wreck_side;
    }'''

def prepare(g, manifest):
 data=json.loads(manifest.read_text()); assert data['exe']['sha256']==EXE
 rows={x['path']:x for x in data['files']}; changed=[]; counts=[0,0,0]
 for p in sorted(g.glob('recomp_*.c')):
  b=p.read_bytes(); s=b.decode(); original=s
  for i,va in enumerate(('004B97D5','004B98E2')):
   anchor=f'    RECOMP_CALL(sub_00532950); /* 0x{va}: call 0x532950 */'
   count=s.count(anchor); counts[i]+=count
   if count: s=s.replace(anchor,scoped_draw(anchor,i+1))
  count=s.count(RAW_ANCHOR); counts[2]+=count
  if count:
   assert p.name=='recomp_0567.c'
   s=s.replace(RAW_ANCHOR,RAW_CENTER+RAW_ANCHOR)
  if s!=original:
   row=rows[p.name]; assert row['sha256']==sha(b) and row['bytes']==len(b)
   assert 'FO2_V076_WRECK' not in original
   assert s.count(FONT_INCLUDE)==1
   definitions=MARKER if count else 'extern RECOMP_TLS float fo2_wreck_center_y;\nextern RECOMP_TLS int fo2_wreck_side;\n'
   s=s.replace(FONT_INCLUDE,FONT_INCLUDE+definitions+BASE_CENTER,1)
   changed.append((p,row,b,s.encode()))
 assert counts==[31,31,1],counts
 assert len(changed)==17,len(changed)
 return data,changed,counts
def main():
 a=argparse.ArgumentParser();a.add_argument('--generated',type=Path,required=True);a.add_argument('--manifest',type=Path,required=True);a.add_argument('--report',type=Path,required=True);a.add_argument('--apply',action='store_true');a=a.parse_args()
 assert not a.report.exists();data,changes,counts=prepare(a.generated,a.manifest)
 receipt={'operation':'opponent-wreck-center-v076','exe_sha256':EXE,'applied':a.apply,'copies':counts,'files':[{'path':p.name,'before':sha(b),'after':sha(n)} for p,row,b,n in changes],'scope':'locale entry 0x847 only; two stock text calls; no installed-game validation'}
 a.report.parent.mkdir(parents=True,exist_ok=True)
 if a.apply:
  backup=a.report.parent/'wreck-center-recovery';assert not backup.exists();backup.mkdir();(backup/'manifest.before.json').write_bytes(a.manifest.read_bytes())
  for p,row,b,n in changes:
   (backup/p.name).write_bytes(b);p.write_bytes(n);row.update(sha256=sha(n),bytes=len(n))
  data.setdefault('postprocessing',[]).append(receipt);a.manifest.write_text(json.dumps(data,indent=2)+'\n')
 a.report.write_text(json.dumps(receipt,indent=2)+'\n');print('PASS wreck-center '+('applied' if a.apply else 'dry run'))
if __name__=='__main__':main()

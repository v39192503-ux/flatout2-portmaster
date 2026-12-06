#!/usr/bin/env python3
"""Guarded local completed-lap draw override; no original PE or game-data writes."""
import argparse, hashlib, json
from pathlib import Path
EXE='612c6c45d6e675b11751fedb3a11d7674fa381cda1921ec852073464c3d5ba20'
def sha(b): return hashlib.sha256(b).hexdigest()
def scoped(va, second):
    call=f'    RECOMP_CALL(sub_0054E820); /* 0x{va}: call 0x54e820 */'
    # cdecl arguments at call: font, x, y, format, ... . ebx retains label font.
    return '''    {
        /* FO2_LAP_POPUP: normal race, non-split screen, this pair only. */
        uint32_t fo2_gf = MEM32(0x8E8410u), fo2_f = MEM32(esp);
        uint32_t fo2_oldx = 0, fo2_oldy = 0;
        int fo2_changed = 0;
        if (fo2_gf && fo2_gf < 0xFFFFF000u && MEM32(fo2_gf + 0x4ACu) == 0u &&
            MEM32(fo2_gf + 0x464u) != 10u && ebp < 0xFFFFF000u &&
            fo2_f && fo2_f < 0xFFFFFF80u && ebx && ebx < 0xFFFFFF80u) {
            float sx = *(float*)ADDR(ebp + 0xE00u), sy = *(float*)ADDR(ebp + 0xE04u);
            float g = *(float*)ADDR(0x6993F8u);
            float fy = *(float*)ADDR(fo2_f + 0x50u), pad = *(float*)ADDR(fo2_f + 0x10u);
            float labely = *(float*)ADDR(ebx + 0x50u), height = *(float*)ADDR(ebx + 0xCu);
            if (sx >= 0.25f && sx <= 16.f && sy >= 0.25f && sy <= 16.f &&
                g > 0.f && g < 16.f && fy > 0.f && fy < 100.f &&
                labely > 0.f && labely < 100.f && height > 0.f && height < 1024.f &&
                pad > -1024.f && pad < 1024.f) {
                float u = fminf(640.f * sx / 932.f, 480.f * sy / 421.f);
                fo2_oldx = MEM32(fo2_f + 0x4Cu); fo2_oldy = MEM32(fo2_f + 0x50u);
                *(float*)ADDR(fo2_f + 0x4Cu) *= 0.7f;
                *(float*)ADDR(fo2_f + 0x50u) *= 0.7f;
                *(float*)ADDR(esp + 4) = 320.f * sx;
                *(float*)ADDR(esp + 8) = 58.f * u - g * fy * 0.7f * pad'''+(' + g * labely * 0.7f * height' if second else '')+''';
                fo2_changed = 1;
            }
        }
'''+call+'''
        if (fo2_changed) { MEM32(fo2_f + 0x4Cu) = fo2_oldx; MEM32(fo2_f + 0x50u) = fo2_oldy; }
    }'''
def prepare(g,m):
 data=json.loads(m.read_text()); assert data['exe']['sha256']==EXE
 rows={r['path']:r for r in data['files']}; changes=[]; counts=[0,0]
 for p in sorted(g.glob('recomp_*.c')):
  b=p.read_bytes();s=b.decode(); old=s
  for i,va in enumerate(('004B9695','004B96DC')):
   a=f'    RECOMP_CALL(sub_0054E820); /* 0x{va}: call 0x54e820 */'
   n=s.count(a); counts[i]+=n
   if n:
    assert 'FO2_LAP_POPUP' not in old
    s=s.replace(a,scoped(va,i==1))
  if s!=old:
   row=rows[p.name];assert row['sha256']==sha(b) and row['bytes']==len(b)
   changes.append((p,row,b,s.encode()))
 assert counts==[31,31],counts
 return data,changes,counts
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--generated',required=True,type=Path);ap.add_argument('--manifest',required=True,type=Path);ap.add_argument('--report',required=True,type=Path);ap.add_argument('--apply',action='store_true');a=ap.parse_args()
 assert not a.report.exists();data,changes,counts=prepare(a.generated,a.manifest)
 receipt={'operation':'lap-time-popup-v076','exe_sha256':EXE,'applied':a.apply,'copies':counts,'files':[{'path':p.name,'before':sha(b),'after':sha(n)} for p,r,b,n in changes], 'scope':'normal race, non-split-screen label 0x4B9695 and time 0x4B96DC only; installed visuals unverified'}
 a.report.parent.mkdir(parents=True,exist_ok=True)
 if a.apply:
  backup=a.report.parent/'lap-popup-recovery';assert not backup.exists();backup.mkdir();(backup/'manifest.before.json').write_bytes(a.manifest.read_bytes())
  for p,row,b,n in changes:
   (backup/p.name).write_bytes(b);p.write_bytes(n);row.update(sha256=sha(n),bytes=len(n))
  data.setdefault('postprocessing',[]).append(receipt);a.manifest.write_text(json.dumps(data,indent=2)+'\n')
 a.report.write_text(json.dumps(receipt,indent=2)+'\n');print('PASS lap popup', 'applied' if a.apply else 'dry run')
if __name__=='__main__':main()

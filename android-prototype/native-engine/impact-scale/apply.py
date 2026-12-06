#!/usr/bin/env python3
"""SPDX-License-Identifier: MIT. Local award draw-input override; no PE writes."""
import argparse,hashlib,json
from pathlib import Path
EXE='612c6c45d6e675b11751fedb3a11d7674fa381cda1921ec852073464c3d5ba20'
def sha(b):return hashlib.sha256(b).hexdigest()
BEGIN='''
    /* FO2_V068_IMPACT: capture unchanged logical CrashOffset group anchor. */
    uint32_t fo2_aw_font = 0, fo2_aw_fx = 0, fo2_aw_fy = 0;
    const uint32_t fo2_aw_owner = MEM32(esp + 4);
    const float fo2_aw_x = *(float*)ADDR(esp + 8);
    const float fo2_aw_y = *(float*)ADDR(esp + 12);
    const uint32_t fo2_aw_gf = MEM32(0x8E8410u);
    const uint32_t fo2_aw_event = fo2_aw_gf && fo2_aw_gf < 0xFFFFF000u ? MEM32(fo2_aw_gf + 0x4ACu) : ~0u;
    const float fo2_aw_s = (fo2_aw_event == 0 || fo2_aw_event == 3) ? 0.8f : 1.0f;
'''
SPRITE='''    /* Complete star/icon draw: position and dimensions use one affine scale. */
    if (fo2_aw_s != 1.0f) {
        *(float*)ADDR(esp) = fo2_aw_x + fo2_aw_s * (*(float*)ADDR(esp) - fo2_aw_x);
        *(float*)ADDR(esp + 4) = fo2_aw_y + fo2_aw_s * (*(float*)ADDR(esp + 4) - fo2_aw_y);
        *(float*)ADDR(esp + 16) *= fo2_aw_s;
    }
'''
TEXT_BEGIN='''    /* Measurements are complete: scale font only for the final award word. */
    fo2_aw_font = ebx;
    fo2_aw_fx = MEM32(fo2_aw_font + 0x4C); fo2_aw_fy = MEM32(fo2_aw_font + 0x50);
    if (fo2_aw_s != 1.0f) {
        const float fo2_aw_px = fo2_aw_x * *(float*)ADDR(fo2_aw_owner + 0xE00);
        const float fo2_aw_py = fo2_aw_y * *(float*)ADDR(fo2_aw_owner + 0xE04);
        *(float*)ADDR(esp) = fo2_aw_px + fo2_aw_s * (*(float*)ADDR(esp) - fo2_aw_px);
        *(float*)ADDR(esp + 4) = fo2_aw_py + fo2_aw_s * (*(float*)ADDR(esp + 4) - fo2_aw_py);
        *(float*)ADDR(fo2_aw_font + 0x4C) *= fo2_aw_s;
        *(float*)ADDR(fo2_aw_font + 0x50) *= fo2_aw_s;
    }
'''
TEXT_END='''
    MEM32(fo2_aw_font + 0x4C) = fo2_aw_fx;
    MEM32(fo2_aw_font + 0x50) = fo2_aw_fy;
'''
def transform(t):
 start=t.index('void sub_004C0FC0(void) {');end=t.index('\nvoid ',start+1)
 body=t[start:end];assert 'FO2_V068_IMPACT' not in body
 anchor='    RECOMP_ENTER(0x004C0FC0u);';assert body.count(anchor)==1
 body=body.replace(anchor,anchor+BEGIN)
 for va in ['004C128A','004C12B9']:
  call=f'    RECOMP_CALL(sub_004B4D90); /* 0x{va}: call 0x4b4d90 */';assert body.count(call)==1
  body=body.replace(call,SPRITE+call)
 call='    RECOMP_CALL(sub_00532950); /* 0x004C1336: call 0x532950 */';assert body.count(call)==1
 body=body.replace(call,TEXT_BEGIN+call+TEXT_END)
 return t[:start]+body+t[end:]
def prepare(g,m):
 p=g/'recomp_0370.c';b=p.read_bytes();data=json.loads(m.read_text());assert data['exe']['sha256']==EXE
 row=next(x for x in data['files'] if x['path']==p.name);assert row['sha256']==sha(b) and row['bytes']==len(b)
 return data,row,p,b,transform(b.decode()).encode()
def main():
 a=argparse.ArgumentParser();a.add_argument('--generated',type=Path,required=True);a.add_argument('--manifest',type=Path,required=True);a.add_argument('--report',type=Path,required=True);a.add_argument('--apply',action='store_true');a=a.parse_args()
 assert not a.report.exists();root=Path(__file__).resolve().parents[3];assert sha((root/'Files/FlatOut2.exe').read_bytes())==EXE
 data,row,p,b,new=prepare(a.generated,a.manifest)
 receipt={'operation':'award-affine-v068','applied':a.apply,'script_sha256':sha(Path(__file__).read_bytes()),'exe_sha256':EXE,'file':p.name,'before_sha256':sha(b),'after_sha256':sha(new),'manifest_before_sha256':sha(a.manifest.read_bytes()),'scope':'sub_004C0FC0 final three draw sites only; events0/3'}
 a.report.parent.mkdir(parents=True,exist_ok=True)
 if a.apply:
  recovery=a.report.parent/'impact-recovery';assert not recovery.exists();recovery.mkdir();(recovery/p.name).write_bytes(b);(recovery/'manifest.before.json').write_bytes(a.manifest.read_bytes())
  p.write_bytes(new);row.update(sha256=sha(new),bytes=len(new));data.setdefault('postprocessing',[]).append(receipt);a.manifest.write_text(json.dumps(data,indent=2)+'\n')
 a.report.write_text(json.dumps(receipt,indent=2)+'\n');print('PASS award '+('applied' if a.apply else 'dry-run'))
if __name__=='__main__':main()

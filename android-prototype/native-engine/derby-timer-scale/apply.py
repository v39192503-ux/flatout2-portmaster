#!/usr/bin/env python3
"""SPDX-License-Identifier: MIT. Scope timer font scaling to its three draw calls."""
import argparse, hashlib, json, re
from pathlib import Path
EXE='612c6c45d6e675b11751fedb3a11d7674fa381cda1921ec852073464c3d5ba20'
HEADER = '''#include <stdlib.h>

static int fo2_derby_timer_enabled(void) {
    const char *option = getenv("FO2_TOUCH_HUD");
    return !option || option[0] != '0';
}
'''
def sha(b): return hashlib.sha256(b).hexdigest()
def transform(t):
    parts=re.split(r'(?=^void sub_[0-9A-F]+\(void\) \{)',t,flags=re.M)
    n=0
    for i,body in enumerate(parts):
        if '0x004BAD83: call 0x54e820' not in body: continue
        assert 'FO2_DERBY_TIMER_90' not in body
        title='    RECOMP_CALL(sub_0054E820); /* 0x004BAA90: call 0x54e820 */'
        integer='    RECOMP_CALL(sub_0054E820); /* 0x004BAD04: call 0x54e820 */'
        fraction='    RECOMP_CALL(sub_0054E820); /* 0x004BAD83: call 0x54e820 */'
        assert body.count(title)<=1 and body.count(integer)==body.count(fraction)==1
        # Keep measured positions and the shared font unchanged after each draw.
        def wrap(call,font,extra=''):
            return ('    { /* FO2_DERBY_TIMER_90 */\n'
                    '      const int scale = fo2_derby_timer_enabled();\n'
                    f'      const uint32_t font = {font};\n'
                    '      uint32_t fx, fy;\n'
                    '      if (scale) {\n'
                    '        fx = MEM32(font + 0x4C); fy = MEM32(font + 0x50);\n'
                    '        *(float*)ADDR(font + 0x4C) *= 0.9f;\n'
                    '        *(float*)ADDR(font + 0x50) *= 0.9f;\n'
                    +extra+'      }\n'+call+'\n'
                    '      if (scale) { MEM32(font + 0x4C) = fx; MEM32(font + 0x50) = fy; }\n    }')
        body=body.replace(title,wrap(title,'edi'))
        # Save the integer origin outside the temporary call scope. Fraction is a
        # separately drawn small string; affine-transform its position as well.
        body=body.replace(integer,'    float fo2_timer_x=*(float*)ADDR(esp+4), fo2_timer_y=*(float*)ADDR(esp+8);\n'+wrap(integer,'ebx'))
        body=body.replace(fraction,wrap(fraction,'ebx','        *(float*)ADDR(esp+4)=fo2_timer_x+0.9f*(*(float*)ADDR(esp+4)-fo2_timer_x);\n        *(float*)ADDR(esp+8)=fo2_timer_y+0.9f*(*(float*)ADDR(esp+8)-fo2_timer_y);\n'))
        parts[i]=body;n+=1
    if n:
        anchor = '#include "recomp_funcs.h"\n'
        assert parts[0].count(anchor) == 1
        parts[0] = parts[0].replace(anchor, anchor + HEADER, 1)
    return ''.join(parts),n

def main():
    p=argparse.ArgumentParser();p.add_argument('--generated',type=Path,required=True);p.add_argument('--manifest',type=Path,required=True);p.add_argument('--report',type=Path,required=True);p.add_argument('--apply',action='store_true');a=p.parse_args()
    assert not a.report.exists(); manifest=json.loads(a.manifest.read_text());assert manifest['exe']['sha256']==EXE
    changes=[]
    for row in manifest['files']:
        if not re.fullmatch(r'recomp_\d+\.c',row['path']):continue
        f=a.generated/row['path'];b=f.read_bytes()
        if b'0x004BAD83: call 0x54e820' not in b:continue
        assert sha(b)==row['sha256'] and len(b)==row['bytes']
        new,n=transform(b.decode());assert n>0
        changes.append((f,row,b,new.encode(),n))
    assert len(changes)==18 and sum(x[4] for x in changes)==43, (len(changes),sum(x[4] for x in changes))
    receipt={'operation':'derby-timer-scale-0.9','script_sha256':sha(Path(__file__).read_bytes()),'exe_sha256':EXE,'applied':a.apply,'files':[{'path':f.name,'before_sha256':sha(b),'after_sha256':sha(new),'function_copies':n} for f,row,b,new,n in changes]}
    a.report.parent.mkdir(parents=True,exist_ok=True)
    if a.apply:
        for f,row,b,new,n in changes:
            tmp=f.with_suffix('.fo2tmp');assert not tmp.exists();tmp.write_bytes(new);tmp.replace(f)
            row.update(sha256=sha(new),bytes=len(new))
        manifest.setdefault('postprocessing',[]).append(receipt)
        tmp=a.manifest.with_suffix('.fo2tmp');assert not tmp.exists();tmp.write_text(json.dumps(manifest,indent=2)+'\n');tmp.replace(a.manifest)
    a.report.write_text(json.dumps(receipt,indent=2)+'\n');print('PASS',len(changes),'files',sum(x[4] for x in changes),'function copies')
if __name__=='__main__':main()

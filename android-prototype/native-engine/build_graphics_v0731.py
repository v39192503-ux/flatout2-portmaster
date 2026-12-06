#!/usr/bin/env python3
"""Relink the verified v0.7.30 engine with startup graphics options on the phone."""
import hashlib, json, os, pathlib, subprocess
P=pathlib.Path.cwd(); base=P/'android-prototype/build/v072-damage/native'; out=P/'android-prototype/build/v0731-graphics-final'; out.mkdir(exist_ok=True)
sha=lambda p: hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
expected='49dedd059540b8fb226f81b809652344d2959747f633791a40395e8014550ef4'
artifact=json.loads((base/'engine-artifact.json').read_text()); assert artifact['sha256']==expected and sha(base/'libmain.so')==expected
base_manifest=sha(base.parent/'source-v072/generated-manifest.json')
assert base_manifest==json.loads((base/'tool-inputs.json').read_text())['generated_manifest_sha256']
base_release=P/'releases/v0.7.30/release.json'
release_manifest=json.loads(base_release.read_text())['generated_manifest_sha256']
commands=json.loads((base/'compile_commands.json').read_text()); link=artifact['command'][:]
env=os.environ.copy(); env['LD_LIBRARY_PATH']=str(P/'android-prototype/local-toolchain/handoff/toolchain/clang/lib')+':'+env.get('LD_LIBRARY_PATH','')
def run(args): subprocess.run(args,check=True,env=env)
# Prove that every retained object and the linker input reconstruct the release.
link[-1]=str(out/'baseline.so'); run(link); assert sha(out/'baseline.so')==expected, 'retained objects do not reproduce release'
source=P/'android-prototype/build/v072-damage/source-v072/generated/recomp_0100.c'; assert sha(source)=='d9d00391646cad7a5692eddf2adb3085636cf91b0efcef2a6f37233626380fa0'; text=source.read_text(); needle='L_00450F44:\n'; assert text.count(needle)==1
text=text.replace('#include <string.h>','#include <string.h>\nextern int fo2_android_texture_quality(void);\nextern int fo2_android_view_distance(void);',1)
text=text.replace(needle,needle+'''    /* Android launcher overrides after stock settings/defaults load. */
    { int v = fo2_android_texture_quality(); if (v >= 0) MEM32(0x69C2E0) = (uint32_t)v; }
    { int v = fo2_android_view_distance(); if (v >= 0) MEM32(0x69C2EC) = (uint32_t)v; }
''')
staged=out/'recomp_0100.c'; staged.write_text(text)
changed={}
for suffix in ('/recomp_0100.c','/android_entry.cpp'):
 row=next(x for x in commands if x['file'].endswith(suffix)); args=row['arguments'][:]; old=row['output']; obj=out/pathlib.Path(old).name
 args[args.index('-MF')+1]=str(obj)+'.d'; args[args.index('-MT')+1]=str(obj); args[args.index('-o')+1]=str(obj)
 if suffix=='/recomp_0100.c': args[args.index('-c')+1]=str(staged)
 run(args); changed[old]={'old_sha256':sha(old),'path':str(obj),'sha256':sha(obj),'command':args}
for i,a in enumerate(link):
 if a in changed: link[i]=changed[a]['path']
link[-1]=str(out/'libmain.so'); run(link)
delta={'schema':'flatout-generated-source-delta-v1','base_release_generated_manifest_sha256':release_manifest,'base_build_generated_manifest_sha256':base_manifest,'base_engine_sha256':expected,'retained_base_object_sha256':sha(base/'objects/generated_guest_objects-recomp_0100-89b3e689aa.o'),'source':'recomp_0100.c','base_source_sha256':sha(source),'modified_source_sha256':sha(staged),'modified_object_sha256':changed[str(base/'objects/generated_guest_objects-recomp_0100-89b3e689aa.o')]['sha256']}
(out/'generated-source-delta.json').write_text(json.dumps(delta,indent=2)+'\n')
receipt={'generated_source_delta_manifest':str(out/'generated-source-delta.json'),'generated_source_delta_manifest_sha256':sha(out/'generated-source-delta.json'),'base_engine_sha256':expected,'base_release_generated_manifest_sha256':release_manifest,'base_build_generated_manifest_sha256':base_manifest,'release_evidence':str(base_release),'baseline_relink_sha256':sha(out/'baseline.so'),'engine_sha256':sha(out/'libmain.so'),'changed_objects':changed,'generated_source':str(staged),'generated_source_sha256':sha(staged),'original_generated_source_sha256':sha(source),'link_command':link,'gameplay_tested':False}
(out/'graphics-link.json').write_text(json.dumps(receipt,indent=2)+'\n'); print(json.dumps({'engine_sha256':receipt['engine_sha256'],'changed_objects':changed},indent=2))

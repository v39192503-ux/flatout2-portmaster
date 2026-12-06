"""Repartition genuine annotated C translation units without changing a function.

Only complete external sub_XXXXXXXX definitions move. Original source, catalogs,
annotation headers, dispatch/import units, and statistics are never rewritten.
"""
import argparse
from collections import Counter
import copy
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys

HERE=Path(__file__).resolve().parent
PROJECT=HERE.parents[1]
NUMBERED=re.compile(r'(d3dx_)?recomp_\d+\.c\Z')
FUNCTION=re.compile(rb'^void (sub_[0-9A-F]{8})\(void\) \{',re.M)
CLOSE=re.compile(rb'^}\r?(?:\n|$)',re.M)
DIRECTIVE=re.compile(rb'^[ \t]*#([^\r\n]*)(?:\r?\n|$)',re.M)


def digest(data):return hashlib.sha256(data).hexdigest()


def file_digest(path):
    with path.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()


def canonical_digest(value):
    return digest(json.dumps(value,sort_keys=True,separators=(',',':')).encode())


def directives(data):
    cursor=0
    while True:
        match=DIRECTIVE.search(data,cursor)
        if not match:return
        end=match.end()
        while data[match.start():end].rstrip(b'\r\n').endswith(b'\\'):
            newline=data.find(b'\n',end)
            end=len(data) if newline<0 else newline+1
        raw=data[match.start():end]
        kind=re.match(rb'^[ \t]*#[ \t]*(\w+)',raw).group(1)
        yield kind,raw
        cursor=end


def update_state(state,data,allow_include=False):
    for kind,raw in directives(data):
        if kind==b'include':
            if not allow_include:raise ValueError('Unexpected #include after function definitions')
            continue
        if kind not in (b'define',b'undef'):
            raise ValueError('Unsupported generated directive; cannot prove macro context: '+raw.decode())
        match=re.match(rb'^[ \t]*#[ \t]*(?:define|undef)[ \t]+([A-Za-z_]\w*)',raw)
        if not match:raise ValueError('Malformed generated macro directive')
        name=match.group(1).decode()
        state.pop(name,None)
        state[name]=raw if kind==b'define' else None


def state_digest(state):
    return canonical_digest({name:raw.decode() if raw is not None else None for name,raw in state.items()})


def replay_state(state):
    # Explicit undef before define preserves overrides of force-included header macros.
    parts=[]
    for name,raw in state.items():
        parts.append(('#undef '+name+'\n').encode())
        if raw is not None:
            parts.append(raw)
            if not raw.endswith(b'\n'):parts.append(b'\n')
    return b''.join(parts)


def split_functions(data,filename):
    matches=list(FUNCTION.finditer(data))
    if not matches:raise ValueError('No genuine external function definitions in '+filename)
    preamble=data[:matches[0].start()]
    state={};update_state(state,preamble,allow_include=True)
    functions=[]
    for index,match in enumerate(matches):
        end=matches[index+1].start() if index+1<len(matches) else len(data)
        segment=data[match.start():end]
        endings=list(CLOSE.finditer(segment))
        if len(endings)==1:
            body_end=endings[0].end()
        elif not endings:
            # The upstream native-override wrapper is intentionally one complete line.
            line_end=segment.find(b'\n')
            if line_end<0:line_end=len(segment)
            line=segment[:line_end]
            stripped=re.sub(rb'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'',b'""',line)
            if not stripped.rstrip().endswith(b'}') or stripped.count(b'{')!=stripped.count(b'}'):
                raise ValueError('Cannot locate exact complete function end: '+filename+':'+match.group(1).decode())
            body_end=line_end+(line_end<len(segment))
        else:
            raise ValueError('Ambiguous external closing brace: '+filename+':'+match.group(1).decode())
        # The suffix is annotation preprocessor state/whitespace, never another C statement.
        suffix=segment[body_end:]
        stripped_suffix=DIRECTIVE.sub(b'',suffix)
        stripped_suffix=re.sub(rb'/\*[\s\S]*?\*/|//[^\r\n]*',b'',stripped_suffix)
        if stripped_suffix.strip():
            raise ValueError('Unexpected non-directive text between generated functions')
        functions.append({'name':match.group(1).decode(),'segment':segment,'body':segment[:body_end],
                          'body_sha256':digest(segment[:body_end]),'segment_sha256':digest(segment),
                          'macro_context_sha256':state_digest(state),'state':dict(state)})
        update_state(state,segment)
    return preamble,functions


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--manifest',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True,help='New project directory; generated/ and manifest are created inside')
    parser.add_argument('--max-bytes',type=int,default=512*1024)
    parser.add_argument('--max-functions',type=int,default=16)
    parser.add_argument('--resume-incomplete',action='store_true',help='Resume only this splitter-owned incomplete output with matching original manifest')
    args=parser.parse_args()
    source=args.source.resolve();output=args.output.resolve();manifest_path=args.manifest.resolve()
    if PROJECT not in output.parents or source==output or source in output.parents:
        raise ValueError('Output must be separate from source and inside this project')
    if output.exists():
        marker=output/'original-verified.json'
        if not args.resume_incomplete or not marker.is_file() or (output/'generated-manifest.json').exists():
            raise ValueError('New output directory required, or verified incomplete-output resume')
        if json.loads(marker.read_text()).get('manifest_sha256')!=file_digest(manifest_path):
            raise ValueError('Incomplete output belongs to a different original manifest')
    if args.max_bytes<4096 or args.max_functions<1:raise ValueError('Invalid TU size/function budget')
    manifest=json.loads(manifest_path.read_text());entries=manifest['files']
    seen=set()
    for entry in entries:
        relative=PurePosixPath(entry['path'])
        if relative.is_absolute() or '..' in relative.parts or len(relative.parts)!=1 or relative.as_posix() in seen:
            raise ValueError('Expected unique safe flat generated filenames')
        seen.add(relative.as_posix());path=source/relative.name
        if path.is_symlink() or not path.is_file() or path.stat().st_size!=entry['bytes'] or file_digest(path)!=entry['sha256']:
            raise ValueError('Original generated manifest mismatch: '+relative.name)
    actual={p.name for p in source.iterdir() if p.is_file()}
    if actual!=seen:raise ValueError('Unlisted/stale generated source files; refuse incomplete preservation')
    output.mkdir(exist_ok=True);destination=output/'generated';destination.mkdir(exist_ok=True)
    original_manifest_sha=file_digest(manifest_path)
    # Run the existing genuine generation verifier before any repartitioning.
    verifier=HERE/'verify_generated.py'
    result=subprocess.run([sys.executable,str(verifier),'--generated',str(source),'--manifest',str(manifest_path),
                           '--cmake-output',str(output/'original-sources.cmake'),'--record',str(output/'original-verified.json')],
                          capture_output=True,text=True)
    (output/'original-verification.log').write_text(result.stdout+result.stderr)
    if result.returncode:raise RuntimeError('Original genuine generation verifier rejected input')
    counters={'':0,'d3dx_':0};mapping=[];new_entries=[];original_multiset=Counter();source_counts=Counter();oversized=[]
    for entry in entries:
        filename=entry['path'];match=NUMBERED.fullmatch(filename)
        if not match:
            target=destination/filename
            if target.exists():
                if file_digest(target)!=entry['sha256']:raise ValueError('Changed incomplete output: '+filename)
            else:shutil.copyfile(source/filename,target)
            assert file_digest(target)==entry['sha256']
            new_entries.append(copy.deepcopy(entry));continue
        prefix=match.group(1) or ''
        data=(source/filename).read_bytes();preamble,functions=split_functions(data,filename)
        source_counts[prefix]+=len(functions)
        chunk=[];chunk_bytes=0;chunk_preamble=None
        def flush():
            nonlocal chunk,chunk_bytes,chunk_preamble
            if not chunk:return
            name=prefix+f'recomp_{counters[prefix]:04d}.c';counters[prefix]+=1
            content=chunk_preamble+b''.join(item['segment'] for item in chunk)
            path=destination/name
            if path.exists():
                if file_digest(path)!=digest(content):raise ValueError('Changed incomplete output: '+name)
            else:path.write_bytes(content)
            new_entries.append({'path':name,'sha256':digest(content),'bytes':len(content)})
            for item in chunk:
                mapping.append({'name':item['name'],'original_file':filename,'new_file':name,
                                'body_bytes':len(item['body']),'body_sha256':item['body_sha256'],
                                'segment_sha256':item['segment_sha256'],'macro_context_sha256':item['macro_context_sha256']})
            if len(content)>args.max_bytes:
                oversized.append({'file':name,'bytes':len(content),'functions':[item['name'] for item in chunk],
                                  'reason':'One complete genuine function exceeds the requested TU byte budget'})
            chunk=[];chunk_bytes=0;chunk_preamble=None
        for item in functions:
            original_multiset[(item['name'],item['body_sha256'],item['segment_sha256'],item['macro_context_sha256'])]+=1
            if chunk and (len(chunk)>=args.max_functions or chunk_bytes+len(item['segment'])>args.max_bytes):flush()
            if not chunk:
                chunk_preamble=preamble+replay_state(item['state'])
                chunk_bytes=len(chunk_preamble)
            chunk.append(item);chunk_bytes+=len(item['segment'])
        flush()
        print(f'SPLIT {filename}: {len(functions)} genuine definitions preserved',flush=True)
    if any(count!=1 for count in Counter(item['name'] for item in mapping).values()):
        raise ValueError('Duplicate original/generated function name')
    # Independent parse of final output: prove exact function bytes and macro state.
    final_multiset=Counter()
    for entry in new_entries:
        if not NUMBERED.fullmatch(entry['path']):continue
        _,functions=split_functions((destination/entry['path']).read_bytes(),entry['path'])
        for item in functions:final_multiset[(item['name'],item['body_sha256'],item['segment_sha256'],item['macro_context_sha256'])]+=1
    if final_multiset!=original_multiset:
        missing=list((original_multiset-final_multiset).elements())[:3];extra=list((final_multiset-original_multiset).elements())[:3]
        raise ValueError('Function byte/macro equivalence failed: '+repr((missing,extra)))
    expected_counts={'':json.loads((source/'lift_stats.json').read_text())['functions'],
                     'd3dx_':json.loads((source/'d3dx_lift_stats.json').read_text())['functions']}
    if dict(source_counts)!=expected_counts:raise ValueError('Definitions differ from actual module function statistics')
    mapping_path=output/'function-map.json';mapping_path.write_text(json.dumps(mapping,indent=2,sort_keys=True)+'\n')
    before_digest=canonical_digest(sorted([list(key)+[value] for key,value in original_multiset.items()]))
    after_digest=canonical_digest(sorted([list(key)+[value] for key,value in final_multiset.items()]))
    largest=sorted(mapping,key=lambda item:item['body_bytes'],reverse=True)[:12]
    postprocess={'operation':'whole-function-translation-unit-split','execution_location':'native-phone',
                 'splitter_sha256':file_digest(Path(__file__).resolve()),'original_manifest_sha256':original_manifest_sha,
                 'max_bytes':args.max_bytes,'max_functions':args.max_functions,'original_units':sum(bool(NUMBERED.fullmatch(e['path'])) for e in entries),
                 'new_units':sum(counters.values()),'module_functions':dict(source_counts),'unique_functions':len(mapping),
                 'body_segment_and_macro_multiset_before_sha256':before_digest,
                 'body_segment_and_macro_multiset_after_sha256':after_digest,
                 'mapping':{'path':'../function-map.json','sha256':file_digest(mapping_path)},
                 'oversized_units':oversized,'largest_functions':largest,
                 'instructions_rewritten':False,'relift_performed':False,'catalog_regenerated':False}
    new_manifest=copy.deepcopy(manifest);new_manifest['files']=sorted(new_entries,key=lambda item:item['path'])
    history=new_manifest['generator'].get('local_postprocessing',[])
    if not isinstance(history,list):history=[history]
    new_manifest['generator']['local_postprocessing']=[*history,postprocess]
    new_manifest_path=output/'generated-manifest.json';new_manifest_path.write_text(json.dumps(new_manifest,indent=2)+'\n')
    report={'status':'equivalence-verified','postprocessing':postprocess,'original_manifest':str(manifest_path),
            'new_manifest':str(new_manifest_path),'compile_performed':False,
            'single_functions_above_2MiB':[item for item in largest if item['body_bytes']>2*1024*1024]}
    (output/'split-report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    result=subprocess.run([sys.executable,str(verifier),'--generated',str(destination),'--manifest',str(new_manifest_path),
                           '--cmake-output',str(output/'verified-sources.cmake'),'--record',str(output/'verified-generated.json')],
                          capture_output=True,text=True)
    (output/'final-verification.log').write_text(result.stdout+result.stderr)
    if result.returncode:raise RuntimeError('New genuine generation verifier rejected split output')
    report['generation_verifier_exit']=result.returncode
    (output/'split-report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    print(json.dumps({'status':report['status'],'functions':len(mapping),'new_units':sum(counters.values()),
                      'oversized_units':oversized,'max_function_bytes':largest[0]['body_bytes'],
                      'exact_multiset_sha256':before_digest,'generation_verifier_exit':result.returncode},indent=2),flush=True)


if __name__=='__main__':main()

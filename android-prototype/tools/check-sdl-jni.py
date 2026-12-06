#!/usr/bin/env python3
"""Check org.libsdl.app Java native declarations against defined ELF JNI exports.

No Activity or native code is executed. Exit 0 means complete symbol coverage,
1 means missing direct JNI exports, 2 means invalid/unhandled inputs. Dynamic
RegisterNatives can register hidden native functions; this tool reports direct
export coverage only, and does not prove runtime registration or JNI signatures.

Repeat --library to select exact staged binaries. Without it, *.so from --jni-dir
are used. --self-test runs parser/escaping/symbol-filter tests without a phone UI.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]


def jni_escape(text):
    out=[]
    encoded=text.encode('utf-16-be',errors='surrogatepass')
    for offset in range(0,len(encoded),2):
        code=int.from_bytes(encoded[offset:offset+2],'big');char=chr(code)
        if 48<=code<=57 or 65<=code<=90 or 97<=code<=122:out.append(char)
        elif char=='/':out.append('_')
        elif char=='_':out.append('_1')
        elif char==';':out.append('_2')
        elif char=='[':out.append('_3')
        else:out.append('_0%04x'%code)
    return ''.join(out)


def masked_java(source):
    pattern=r'//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\''
    return re.sub(pattern,lambda match:''.join('\n'if char=='\n'else' 'for char in match[0]),source,flags=re.S)


def split_parameters(text):
    out=[];start=0;depth=0
    for index,char in enumerate(text):
        if char=='<':depth+=1
        elif char=='>':depth-=1
        elif char==',' and depth==0:out.append(text[start:index]);start=index+1
    if text[start:].strip():out.append(text[start:])
    if depth:raise ValueError('Unbalanced generic parameter type')
    return out


def parameter_descriptor(text,package,imports):
    text=re.sub(r'@[\w.$]+\s*','',text)
    text=re.sub(r'\bfinal\s+','',text).strip()
    match=re.fullmatch(r'(.+?)\s+([\w$]+)\s*((?:\[\s*\]\s*)*)',text,re.S)
    if not match:raise ValueError('Unhandled native parameter: '+text)
    type_name=match[1]+match[3]
    type_name=type_name.replace('...','[]')
    type_name=re.sub(r'<[^<>]*(?:<[^<>]*>[^<>]*)*>','',type_name)
    dimensions=len(re.findall(r'\[\s*\]',type_name));type_name=re.sub(r'\[\s*\]','',type_name).strip()
    primitive={'boolean':'Z','byte':'B','char':'C','short':'S','int':'I','long':'J','float':'F','double':'D'}
    if type_name in primitive:base=primitive[type_name]
    else:
        if not re.fullmatch(r'[\w$]+(?:\.[\w$]+)*',type_name):raise ValueError('Unhandled parameter type: '+type_name)
        if type_name in imports:qualified=imports[type_name]
        elif type_name in('String','Object','Class','Throwable'):qualified='java.lang.'+type_name
        elif '.' in type_name:qualified=type_name
        else:qualified=package+'.'+type_name
        base='L'+qualified.replace('.','/')+';'
    return '['*dimensions+base


def native_declarations(source,label='<memory>'):
    clean=masked_java(source)
    package_match=re.search(r'\bpackage\s+([\w.]+)\s*;',clean)
    if not package_match:raise ValueError('Missing Java package: '+label)
    package=package_match[1]
    imports={match[1].rsplit('.',1)[-1]:match[1]for match in re.finditer(r'\bimport\s+([\w.$]+)\s*;',clean)}
    pairs={};stack=[];depths={}
    for index,char in enumerate(clean):
        if char=='{':depths[index]=len(stack);stack.append(index)
        elif char=='}':
            if not stack:raise ValueError('Unbalanced Java braces: '+label)
            pairs[stack.pop()]=index
    if stack:raise ValueError('Unbalanced Java braces: '+label)
    classes=[]
    for match in re.finditer(r'\b(?:class|interface|enum)\s+([\w$]+)\b',clean):
        opening=clean.find('{',match.end());semicolon=clean.find(';',match.end())
        if opening<0 or opening not in pairs or(semicolon>=0 and semicolon<opening):continue
        classes.append((opening,pairs[opening],match[1]))
    declaration=re.compile(r'\bnative\s+([\w.$]+(?:\s*<[^;()]*>)?(?:\s*\[\s*\])*)\s+([\w$]+)\s*\(([^()]*)\)\s*(?:throws\s+[\w.,\s$]+)?;',re.S)
    rows=[];matched_native=[]
    for match in declaration.finditer(clean):
        enclosing=sorted((entry for entry in classes if entry[0]<match.start()<entry[1]),key=lambda entry:entry[0])
        if not enclosing:raise ValueError('Native declaration outside a named class: '+label)
        current_depth=sum(1 for opening,closing in pairs.items()if opening<match.start()<closing)
        if current_depth!=len(enclosing):raise ValueError('Unhandled local/anonymous native class scope: '+label)
        binary_name=package+'.'+'$'.join(entry[2]for entry in enclosing)
        parameters=split_parameters(match[3]);signature=''.join(parameter_descriptor(param,package,imports)for param in parameters)
        short='Java_'+jni_escape(binary_name.replace('.','/'))+'_'+jni_escape(match[2])
        rows.append({'class':binary_name,'method':match[2],'return_type':re.sub(r'\s+','',match[1]),'argument_descriptor':signature,'line':source.count('\n',0,match.start())+1,'source':label,'short_symbol':short,'long_symbol':short+'__'+jni_escape(signature)})
        matched_native.append(match.start())
    keywords=[match.start()for match in re.finditer(r'\bnative\b',clean)]
    if keywords!=matched_native:raise ValueError('Unparsed native declaration; refusing partial coverage: '+label)
    groups={}
    for row in rows:groups.setdefault((row['class'],row['method']),[]).append(row)
    for group in groups.values():
        signatures=[row['argument_descriptor']for row in group]
        if len(set(signatures))!=len(signatures):raise ValueError('Duplicate native descriptor: '+label)
        for row in group:row['overloaded']=len(group)>1
    return rows


def parse_symbols(output):
    symbols=set()
    for line in output.splitlines():
        fields=line.split()
        if len(fields)<8 or not re.fullmatch(r'\d+:',fields[0]):continue
        kind,binding,visibility,index,name=fields[3:8]
        if kind not in('FUNC','IFUNC')or binding not in('GLOBAL','WEAK')or visibility not in('DEFAULT','PROTECTED')or index in('UND','UNDEF'):continue
        if '[...]'in name or name.endswith('...'):raise ValueError('readelf truncated symbol names; use a wide-output reader')
        if '@@'in name:name=name.split('@@',1)[0]
        symbols.add(name)
    return symbols


def coverage(rows,symbols):
    result=[]
    for row in rows:
        candidates=[row['long_symbol']]if row['overloaded']else[row['short_symbol'],row['long_symbol']]
        found=sorted(set(candidates)&symbols)
        result.append({**row,'lookup_candidates':candidates,'defined_export_present':bool(found),'matched_exports':found})
    return result


class ParserTests(unittest.TestCase):
    def test_multiline_native_and_extra_class_visibility(self):
        source='package org.libsdl.app; public class First { public static native int call(\n final String name, int[] ids, byte tail[]\n); } class Second { private native void stop(); }'
        rows=native_declarations(source);self.assertEqual([(r['class'],r['method'])for r in rows],[('org.libsdl.app.First','call'),('org.libsdl.app.Second','stop')]);self.assertEqual(rows[0]['argument_descriptor'],'Ljava/lang/String;[I[B')
    def test_comments_and_strings_are_not_declarations(self):
        rows=native_declarations('package p; class C { String text="native void nope(); { class Bad {} }"; /* native int bad(); */ // native long wrong();\n native int good(); }');self.assertEqual([r['method']for r in rows],['good'])
    def test_named_nested_class_and_underscore_escape(self):
        rows=native_declarations('package org.libsdl.app; class Outer_1 { static class Inner { native void key_down(); } }');self.assertEqual(rows[0]['short_symbol'],'Java_org_libsdl_app_Outer_11_00024Inner_key_1down')
    def test_utf16_jni_escaping(self):
        self.assertEqual(jni_escape('a_b/c;[Ω😀'),'a_1b_c_2_3_003a9_0d83d_0de00')
    def test_overloads_require_distinct_long_names(self):
        rows=native_declarations('package p; class C { native void f(int x); native void f(String x); }');self.assertTrue(all(row['overloaded']for row in rows));self.assertFalse(any(row['defined_export_present']for row in coverage(rows,{'Java_p_C_f'})));self.assertTrue(all(row['defined_export_present']for row in coverage(rows,{r['long_symbol']for r in rows})))
    def test_symbol_filter_rejects_undefined_hidden_and_object(self):
        text='1: 0001 8 FUNC GLOBAL DEFAULT 5 Java_p_C_yes\n2: 0000 0 FUNC GLOBAL DEFAULT UND Java_p_C_no\n3: 0001 8 FUNC GLOBAL HIDDEN 5 Java_p_C_hidden\n4: 0001 8 OBJECT GLOBAL DEFAULT 5 Java_p_C_data';self.assertEqual(parse_symbols(text),{'Java_p_C_yes'})
    def test_unparsed_native_fails_closed(self):
        with self.assertRaises(ValueError):native_declarations('package p; class C { native @Bad int thing(); }')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--java-root',type=Path,default=ROOT/'app/src/org/libsdl/app')
    parser.add_argument('--jni-dir',type=Path,default=ROOT/'app/jniLibs/arm64-v8a')
    parser.add_argument('--library',type=Path,action='append',default=[])
    parser.add_argument('--readelf',default=shutil.which('readelf')or shutil.which('llvm-readelf'))
    parser.add_argument('--output',type=Path)
    parser.add_argument('--self-test',action='store_true')
    args=parser.parse_args()
    if args.self_test:
        result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(ParserTests));return 0 if result.wasSuccessful()else 2
    if not args.readelf:raise ValueError('A working readelf tool is required')
    rows=[];sources=[]
    for path in sorted(args.java_root.rglob('*.java')):
        source=path.read_text();decls=native_declarations(source,str(path.resolve()))
        rows.extend(row for row in decls if row['class'].startswith('org.libsdl.app.'))
        sources.append({'path':str(path.resolve()),'sha256':hashlib.sha256(source.encode()).hexdigest()})
    if not rows:raise ValueError('No SDL Java native declarations found')
    libraries=list(dict.fromkeys(path.resolve()for path in(args.library or sorted(args.jni_dir.glob('*.so')))))
    if not libraries:raise ValueError('No explicit or staged native libraries found')
    all_symbols=set();library_rows=[]
    for path in libraries:
        run=subprocess.run([args.readelf,'--dyn-syms',str(path)],capture_output=True,text=True)
        if run.returncode:raise ValueError('readelf failed for '+str(path)+': '+run.stderr.strip())
        symbols=parse_symbols(run.stdout);all_symbols.update(symbols)
        library_rows.append({'path':str(path),'bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'defined_jni_exports':sorted(name for name in symbols if name.startswith('Java_')),'JNI_OnLoad_defined':'JNI_OnLoad'in symbols})
    checked=coverage(rows,all_symbols);missing=[row for row in checked if not row['defined_export_present']]
    report={'status':'missing_direct_exports'if missing else'complete_direct_export_coverage','java_native_methods':len(rows),'missing_count':len(missing),'overloaded_native_methods':sum(row['overloaded']for row in rows),'readelf':args.readelf,'sources':sources,'libraries':library_rows,'methods':checked,'missing':missing,'limits':['Direct ELF JNI name coverage only; no Activity launch, ART native lookup, JNI registration/signature execution or gameplay test.','Hidden functions registered through RegisterNatives can be valid without direct exports; audit their actual registration separately.','Overloads require their long JNI argument-descriptor names; a short symbol alone is insufficient for this checker.']}
    if args.output:
        path=args.output.resolve()
        if ROOT.parent not in path.parents:raise ValueError('Report must stay in the selected project')
        path.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'status':report['status'],'java_native_methods':len(rows),'missing_count':len(missing),'missing':[row['class']+'.'+row['method']for row in missing],'output':str(args.output)if args.output else None},indent=2))
    return 1 if missing else 0


if __name__=='__main__':
    try:raise SystemExit(main())
    except (OSError,ValueError,subprocess.SubprocessError)as error:
        print(json.dumps({'status':'input_or_parser_error','error':str(error)},indent=2));raise SystemExit(2)

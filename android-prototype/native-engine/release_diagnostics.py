"""Release-only staged source policy. Original pinned upstream remains untouched."""
import re

def mask(text):
    return re.sub(r'//[^\n]*|/\*[\s\S]*?\*/|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'', lambda m: ''.join('\n' if c=='\n' else ' ' for c in m[0]), text)

def end_block(text, start, opening='{', closing='}'):
    code=mask(text); depth=0
    for i in range(start,len(text)):
        if code[i]==opening: depth+=1
        elif code[i]==closing:
            depth-=1
            if depth==0:return i+1
    raise ValueError('Unbalanced release source')

def apply(staged, edits):
    def change(path, old, new):
        text=staged[path].decode()
        if text.count(old)!=1:raise ValueError(f'Release anchor mismatch: {path}: {old[:80]}')
        staged[path]=text.replace(old,new).encode()
        edits.append({'file':path,'old':old,'new':new,'release_policy':True})
    def section(path, start, stop):
        text=staged[path].decode();a=text.index(start);b=text.index(stop,a)
        change(path,text[a:b],'/* Release: diagnostic collection removed. */\n')
    def body(path, signature, replacement=''):
        text=staged[path].decode();a=text.index('{',text.index(signature));b=end_block(text,a)
        change(path,text[a:b],'{'+replacement+'}')
    renderer='runtime/d3d9_gles/d3d9_gles.cpp'
    section(renderer,'    if (frame % 30 == 0 && access(', '    if (frame == 1 && !g_gameTid.load())')
    section(renderer,'    gpuLoadFrame(frame);','    if (!g_paceOnGameThread) nfsEmulatePace();')
    section(renderer,'    {\n        // CPU time of the presenting','    // Overlays go onto the buffer being shown;')
    for signature in ['void profileWrite(', 'void profileFrame(', 'void gpuLoadFrame(', 'void gpuLoadReport(', 'void perfThreadsReport(', 'extern "C" void nfsCsWait(', 'extern "C" void nfsWaitAdd(']:body(renderer,signature)
    body(renderer,'inline bool glCheckEnabled()', 'return false;')
    # Driver CPU clocks and hitch clocks are purely measurements.
    path='runtime/d3d9_gles/gl_state_cache.h'
    text=staged[path].decode();a=text.index('struct DriverCpuTimer {');b=end_block(text,text.index('{',a))
    change(path,text[a:b],'struct DriverCpuTimer { explicit DriverCpuTimer(double = 1.0) {} }')
    path='runtime/d3d9_gles/d3d9_gles.h'
    text=staged[path].decode();a=text.index('struct HitchTimer {');b=end_block(text,text.index('{',a))
    change(path,text[a:b],'struct HitchTimer { explicit HitchTimer(int) {} }')
    audio='runtime/guest/guest_audio.inc'
    body(audio,'static void sdlAudioCallback(', '\n    soundMixer.render(reinterpret_cast<float*>(stream), unsigned(len / (sizeof(float) * 2)));\n')
    body('runtime/guest/guest_runtime.cpp', 'void startStallWatch(')
    # Audio diagnostic maps and voice enumeration do not participate in mixing.
    change(audio, 'else if(++soundMethodCalls[soundToken]<=3)', 'else if(false)')
    section(audio, '        uint64_t key=(uint64_t(self)<<1)', '        ret(0,2);return;}\n    case 17:')
    change(audio, '        unsigned active=0;for(auto& slot:soundMixer.voices)if(slot&&slot->playing)++active;', '        unsigned active=0;')
    mixer='runtime/guest/audio_mixer.h'
    change(mixer, '            float amplitude=std::abs(output[i]);peakAmplitude=std::max(peakAmplitude,amplitude);\n            if(amplitude>1.f)++clippedSamples;\n', '')
    change(mixer, '++voice->playedGranules;if(!voice->fresh[lastGranule])++voice->staleGranules;', '')
    change(renderer, 'if (g_screenshotRequest.exchange(false))', 'if (false)')
    change(renderer, 'DrawTimer() : glsc::DriverCpuTimer((++g_drawTick & 7u) == 0 ? 8.0 : 0.0) {}', 'DrawTimer() : glsc::DriverCpuTimer(0.0) {}')
    change('runtime/d3d9_gles/gl_state_cache.h', '#define GLSC_REQ() (++::glsc::requested())', '#define GLSC_REQ() ((void)0)')
    change('runtime/d3d9_gles/gl_state_cache.h', '#define GLSC_ISSUE() (++::glsc::issued())', '#define GLSC_ISSUE() ((void)0)')
    resources='runtime/d3d9_gles/d3d9_gles_resources.h'
    section(resources, '            const uint64_t begin = glesPersistentNowNs();', '            use.orphanFrame = frame;')
    # GPU completion is functional synchronization; keep it without clock sampling.
    change(resources, '/* Release: diagnostic collection removed. */\n            use.orphanFrame = frame;', 'glFinish();\n            use.orphanFrame = frame;')
    section(resources, '        ++glesPersistentWriteCount();', '        return true;\n    }\n};')
    # Literal diagnostic switches are replaced before any static initialization.
    off={'NFSU2_GPU_LOAD','NFSU2_GPU_PROBE'}
    disabled={'NFSU2_PROFILE','NFSU2_SEGV_TRACE','NFSU2_HANG_DUMP','NFSU2_TRACE_FRAME','NFSU2_TRACE_DUMP','AS2_TRACE_GLDUMP','NFSU2_SIM_TRACE','NFSU2_DIAG_FRAMES','NFSU2_DRAW_STATS','NFSU2_SHOW_FPS','NFSU2_GCOV_DUMP','NFSU2_GCOV_DUMP_FRAME','NFSU2_SLOW_RACE_MS','FO2_FMOD_TRACE','FO2_FMOD_WATCH','FO2_PAD_TRACE','AS2_SOUND_TRACE','FO2_VB_LOCK_LOG','AS2_LOCK_LOG','FO2_IO_TRACE','FO2_FRAME_LOG'}
    for path,data in list(staged.items()):
        if not path.startswith('runtime/') or not path.endswith(('.cpp','.c','.h','.inc')):continue
        text=data.decode();new=text
        for name in sorted(disabled|off):
            new=re.sub(r'(?:std::)?getenv\("'+name+r'"\)', '("0")' if name in off else 'static_cast<const char*>(nullptr)',new)
        if new!=text:staged[path]=new.encode();edits.append({'file':path,'release_switches_disabled':True})
        # Remove actual console/log calls and argument evaluation. Formatting to memory/files stays functional.
        text=staged[path].decode();code=mask(text);ranges=[]
        pattern=r'(?<![\w:])(?:std::)?(?:printf|fprintf|puts|putchar|fputs|fputc|fflush|__android_log_print)\s*\('
        for m in re.finditer(pattern,code):
            a=m.start();o=code.index('(',a);b=end_block(text,o,'(',')');call=text[a:b]
            name=code[a:o].strip().split('::')[-1]
            if name=='__android_log_print' and 'ANDROID_LOG_ERROR' in call:continue
            if name in ('fprintf','fputs','fputc','fflush'):
                # Only stdout/stderr; never touch shader caches, saves or profiling-file writers here.
                if not re.search(r'\b(?:stdout|stderr)\b',call):continue
            ranges.append((a,b))
        for a,b in reversed(ranges):text=text[:a]+'(0)'+text[b:]
        if ranges:staged[path]=text.encode();edits.append({'file':path,'release_console_calls_removed':len(ranges)})
    # Eliminate runtime log formatting and argument evaluation at preprocessing time.
    staged['runtime/guest/runtime_log.h']=b'#pragma once\n#include <android/log.h>\n#define NFS_RUNTIME_LOG(...) ((void)0)\n'
    edits.append({'file':'runtime/guest/runtime_log.h','release_runtime_logging_compiled_out':True})

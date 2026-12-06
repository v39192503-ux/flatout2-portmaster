"""Create an auditable SDL Android integration tree from hash-verified source."""
import argparse
import hashlib
import json
from pathlib import Path


def digest(data):
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', required=True, type=Path)
    parser.add_argument('--destination', required=True, type=Path)
    parser.add_argument('--record', required=True, type=Path)
    args = parser.parse_args()
    source = args.port.resolve()
    destination = args.destination.resolve()
    if source == destination or source in destination.parents or destination in source.parents:
        raise ValueError('Staged output must be separate from upstream')
    inventory = json.loads(Path(__file__).with_name('runtime-source-inventory.json').read_text())
    originals = {}
    for item in inventory['inputs']:
        relative = item['path']
        data = (source / relative).read_bytes()
        if len(data) != item['bytes'] or digest(data) != item['sha256']:
            raise ValueError(f'Original input changed: {relative}')
        originals[relative] = data
    staged = dict(originals)
    edits = []

    def replace(relative, old, new, expected=1):
        old, new = old.encode(), new.encode()
        count = staged[relative].count(old)
        if count != expected:
            raise ValueError(f'{relative}: expected {expected} occurrences, found {count}: {old!r}')
        staged[relative] = staged[relative].replace(old, new)
        edits.append({'file': relative, 'old': old.decode(), 'new': new.decode(), 'count': count})

    # Android SDL hosts export stderr as native-engine.log, while logcat remains useful.
    # Copy the va_list: both real sinks must receive the complete original arguments.
    replace('runtime/guest/runtime_log.h',
            '#include <android/log.h>\n#define NFS_RUNTIME_LOG __android_log_print',
            r"""#include <android/log.h>
#if defined(FO2_ANDROID_SDL)
#include <cstdio>
#include <cstdarg>
inline int fo2AndroidRuntimeLog(int priority, const char* tag, const char* format, ...) {
    va_list args;
    va_start(args, format);
    va_list androidArgs;
    va_copy(androidArgs, args);
    const int result = __android_log_vprint(priority, tag, format, androidArgs);
    va_end(androidArgs);
    ::flockfile(stderr);
    std::fprintf(stderr, "[%s] ", tag ? tag : "FlatOut2");
    std::vfprintf(stderr, format, args);
    std::fputc('\n', stderr);
    std::fflush(stderr);
    ::funlockfile(stderr);
    va_end(args);
    return result;
}
#define NFS_RUNTIME_LOG fo2AndroidRuntimeLog
#else
#define NFS_RUNTIME_LOG __android_log_print
#endif""")

    renderer = 'runtime/d3d9_gles/d3d9_gles.cpp'
    header = 'runtime/d3d9_gles/d3d9_gles.h'
    replace('runtime/d3d9_gles/d3d9_gles_shaders.h',
            '#include "../../../third_party/mojoshader/mojoshader.h"', '#include "mojoshader.h"')
    replace(header, '#ifdef __ANDROID__\n', '#ifdef __ANDROID__\n#include <SDL2/SDL.h>\n')
    # Keep actual Android platform selection and the R36S render worker. Select SDL ownership
    # only for creation, destruction, size querying and presentation, never by pointer casts.
    for original in [
        '#ifdef __ANDROID__\n    ANativeWindow* aWindow',
        '#ifdef __ANDROID__\n    if (m_eglDisplay != EGL_NO_DISPLAY)',
        '#ifdef __ANDROID__\n        if (m_eglDisplay != EGL_NO_DISPLAY',
        '#ifdef __ANDROID__\n    if (g_hostWindow) {\n        sw = ANativeWindow_getWidth',
        '#ifdef __ANDROID__\n    m_instancing.drawElementsInstanced',
    ]:
        replace(renderer, original, original.replace('#ifdef __ANDROID__', '#if defined(__ANDROID__) && !defined(FO2_ANDROID_SDL)', 1))
    replace(renderer, '    presenter::shutdown();\n    if (m_glContext && m_sdlWindow)',
            '#ifndef __ANDROID__\n    presenter::shutdown();\n#endif\n    if (m_glContext && m_sdlWindow)')
    replace(renderer, '        st.gpuNs = presenter::S.gpuWaitTotalNs.load();',
            '#ifndef __ANDROID__\n        st.gpuNs = presenter::S.gpuWaitTotalNs.load();\n#endif')
    metric = '''        const uint64_t gpuNs = presenter::S.gpuWaitTotalNs.load();
        const double gpuMs = (gpuNs - st.gpuNs) / 1e6 / st.frames;
        st.gpuNs = gpuNs;
        std::snprintf(st.line2, sizeof st.line2, "%.1f ms  worst %.0f ms   GPU %.1f ms", 1000.0 * span / st.frames, st.worstMs, gpuMs);'''
    replace(renderer, metric, '#ifndef __ANDROID__\n' + metric + '''
#else
        std::snprintf(st.line2, sizeof st.line2, "%.1f ms  worst %.0f ms   GPU n/a", 1000.0 * span / st.frames, st.worstMs);
#endif''')
    # Do not enable Linux presenter::init or hidden/shared-context machinery on Android.
    # Existing #ifndef __ANDROID__ guards remain intact around all presenter operations.
    bridge_header = 'runtime/guest/d3d9_bridge.h'
    bridge_prefix = '''#if (defined(NFS_R36S) || defined(NFS_GLES)) && !defined(__ANDROID__)
typedef void ANativeWindow;
#else
struct ANativeWindow;
#endif'''
    replace(bridge_header, bridge_prefix, '''#if defined(FO2_ANDROID_SDL)
struct SDL_Window;
using Fo2HostWindow = SDL_Window;
#else
#if (defined(NFS_R36S) || defined(NFS_GLES)) && !defined(__ANDROID__)
typedef void ANativeWindow;
#else
struct ANativeWindow;
#endif
using Fo2HostWindow = ANativeWindow;
#endif''')
    replace(bridge_header, 'void setD3D9HostWindow(ANativeWindow* window);', 'void setD3D9HostWindow(Fo2HostWindow* window);')
    bridge = 'runtime/guest/d3d9_bridge.cpp'
    replace(bridge, 'extern "C" void dxvkAndroidSetWindow(ANativeWindow* window);', 'extern "C" void dxvkAndroidSetWindow(void* window);')
    replace(bridge, 'std::atomic<ANativeWindow*> hostWindow{nullptr};', 'std::atomic<Fo2HostWindow*> hostWindow{nullptr};')
    replace(bridge, 'void setD3D9HostWindow(ANativeWindow* window){', 'void setD3D9HostWindow(Fo2HostWindow* window){')
    # An explicit audio choice uses the existing genuine PCM mixer/SDL backend.
    replace('runtime/guest/guest_runtime.cpp', '#ifdef __ANDROID__\n#include <aaudio/AAudio.h>',
            '#if defined(__ANDROID__) && !defined(FO2_ANDROID_SDL_AUDIO)\n#include <aaudio/AAudio.h>')
    replace('runtime/guest/guest_audio.inc', '#ifdef __ANDROID__', '#if defined(__ANDROID__) && !defined(FO2_ANDROID_SDL_AUDIO)', expected=2)
    # Select the APK's derived career archive only for an existing-file read.
    # The host verifies the stock base; writes and other paths retain stock handling.
    replace('runtime/guest/guest_files.inc', 'void createFile(){',
            'std::atomic<bool> careerArchiveOpened{false};\nbool profileDeleteAvailable=false;\nvoid createFile(){')
    replace('runtime/guest/guest_files.inc',
            '    bool existed=std::filesystem::exists(path);\n    int descriptor=disposition==3',
            '''    bool careerArchiveRead = false;
#if defined(FO2_ANDROID_SDL)
    if (disposition == 3 && !(access & 0x40000000u)
            && lower(path.filename().string()) == "patch1.bfs"
            && path.parent_path() == std::filesystem::weakly_canonical(hostGameRoot)) {
        if (const char* archive = std::getenv("FO2_CAREER_ARCHIVE"); archive && archive[0]) {
            path = archive;
            careerArchiveRead = true;
        }
    }
#endif
    bool existed=std::filesystem::exists(path);
    int descriptor=disposition==3''')
    replace('runtime/guest/guest_files.inc',
            '    NFS_RUNTIME_LOG(ANDROID_LOG_INFO,"NFSU2","Guest file %s access=%x disposition=%u"',
            '''    if (careerArchiveRead && descriptor >= 0)
        careerArchiveOpened.store(true, std::memory_order_relaxed);
    NFS_RUNTIME_LOG(ANDROID_LOG_INFO,"NFSU2","Guest file %s access=%x disposition=%u"''')
    replace('runtime/guest/guest_runtime.cpp',
            'extern "C" uint64_t nfsQpcNow(){return qpcRead();}',
            '''extern "C" uint64_t nfsQpcNow(){return qpcRead();}
extern "C" int fo2_career_archive_active(){
    return careerArchiveOpened.load(std::memory_order_relaxed);
}''')
    replace('runtime/guest/guest_runtime.cpp', '        hostGameRoot=std::string(executable);',
            '''        careerArchiveOpened.store(false, std::memory_order_relaxed);
        profileDeleteAvailable=false;
        hostGameRoot=std::string(executable);''')
    # Page Down and Delete must reach DirectInput and the Windows keyboard hook.
    replace('runtime/guest/guest_window.inc',
            '        case 0xc8:key=0x26;break;case 0xd0:key=0x28;break;case 0xcb:key=0x25;break;case 0xcd:key=0x27;break;',
            '        case 0xc8:key=0x26;break;case 0xd0:key=0x28;break;case 0xcb:key=0x25;break;case 0xcd:key=0x27;break;case 0xd1:key=0x22;break;case 0xd3:key=0x2e;break;')
    host = 'runtime/host/main.cpp'
    replace(host, '        case SDLK_DOWN: return 0xd0;',
            '        case SDLK_DOWN: return 0xd0;\n        case SDLK_PAGEDOWN: return 0xd1;\n        case SDLK_DELETE: return 0xd3;')
    replace(host, 'int main(int argc, char** argv) {', 'int fo2_game_main(int argc, char** argv) {')
    replace(host, '    setD3D9HostWindow(static_cast<void*>(g_window));', '''#if defined(FO2_ANDROID_SDL)
    setD3D9HostWindow(g_window);
#else
    setD3D9HostWindow(static_cast<void*>(g_window));
#endif''')
    replace(host, ' Alien Shooter 2 Reloaded - recompiled, Linux ARM64 ', ' FlatOut 2 - native Android ARM64 experiment ')
    # The upstream no-fullscreen rule is KMSDRM-specific; Android must request
    # fullscreen through SDL so subsequent window creation does not show bars.
    replace(host, '    Uint32 windowFlags = SDL_WINDOW_OPENGL | SDL_WINDOW_SHOWN;',
            '    Uint32 windowFlags = SDL_WINDOW_OPENGL | SDL_WINDOW_SHOWN;\n#if defined(FO2_ANDROID_SDL)\n    if (config.fullscreen) windowFlags |= SDL_WINDOW_FULLSCREEN_DESKTOP;\n#endif')
    # Only variant identity changes here. Exact hash verification and genuine regeneration
    # remain required; active hook semantics are owned by the separate variant audit.
    variant = 'runtime/native/nfs_exe_addr.h'
    replace(variant, '#define NFS_EXE_ID "fo2-zoom"', '#define NFS_EXE_ID "fo2-local-40078c"')
    replace(variant, '#define NFS_EXE_SIZE 3004832u', '#define NFS_EXE_SIZE 2990080u')
    replace(variant, 'FO2_EXE_BUILT_FOR=fo2-zoom:3004832', 'FO2_EXE_BUILT_FOR=fo2-local-40078c:2990080')
    replace(variant, 'FlatOut 2 (Zoom Platform FlatOut2.exe, 3,004,832 bytes, built 2006-09-29).',
            'FlatOut 2 current user-owned EXE, 2,990,080 bytes; MD5 40078c35de1366488d7c3dc761008cd4.')
    # Android VP3 playback uses the isolated, pinned FFmpeg7.1.1 build. Official
    # headers were probed on this phone: ctx codec_tag28; packet data24,size32;
    # frame data0,linesize64,extended96,width104,height108,samples112,format116.
    # Refuse another ABI under Android instead of trusting a matching SONAME.
    video = 'runtime/native/fo2_video.c'
    replace(video, '#include <stdint.h>', '#include <stdint.h>\n#include <limits.h>')
    replace(video, '    void (*packet_free)(void**);', '''    void (*packet_free)(void**);
#if defined(FO2_ANDROID_SDL)
    int (*new_packet)(void*, int);
    void (*packet_unref)(void*);
    unsigned (*codec_version)(void);
    unsigned (*util_version)(void);
#endif''')
    replace(video, '    static const char* const pairs[][2] = {', '''    static const char* const pairs[][2] = {
#if defined(FO2_ANDROID_SDL)
        {"libavcodec.so", "libavutil.so"},
#endif''')
    replace(video, '        LOAD(lav, packet_free, "av_packet_free");', '''        LOAD(lav, packet_free, "av_packet_free");
#if defined(FO2_ANDROID_SDL)
        LOAD(lav, new_packet, "av_new_packet");
        LOAD(lav, packet_unref, "av_packet_unref");
        LOAD(lav, codec_version, "avcodec_version");
        LOAD(util, util_version, "avutil_version");
        if (ff.codec_version() != ((61u << 16) | (19u << 8) | 101u) ||
            ff.util_version() != ((59u << 16) | (39u << 8) | 100u)) {
            fprintf(stderr, "[FO2 VIDEO] rejected unverified FFmpeg ABI: %u/%u\\n",
                    ff.codec_version(), ff.util_version());
            continue;
        }
#endif''')
    original_threads = '    { const char* e = getenv("FO2_VIDEO_THREADS"); if (e && e[0]) ff.opt_set(s->ctx, "threads", e, 0); }'
    replace(video, original_threads, '''#if defined(FO2_ANDROID_SDL)
    { const char* e = getenv("FO2_VIDEO_THREADS");
      int threads = e && e[0] ? atoi(e) : 2;
      if (threads < 1) threads = 1;
      if (threads > 2) threads = 2;
      char count[8]; snprintf(count, sizeof count, "%d", threads);
      ff.opt_set(s->ctx, "threads", count, 0); }
#else
''' + original_threads + '\n#endif')
    original_packet = '''            p->data = (uint8_t*)ADDR(data);
            p->size = (int)size;
            int sent = ff.send_packet(s->ctx, s->packet);
            p->data = NULL; p->size = 0;'''
    replace(video, original_packet, '''#if defined(FO2_ANDROID_SDL)
            /* av_new_packet owns and zero-pads AV_INPUT_BUFFER_PADDING_SIZE bytes.
             * Guest queue memory has no such guarantee; never expose it directly. */
            ff.packet_unref(s->packet);
            int sent = -1;
            if (size <= INT_MAX && ff.new_packet(s->packet, (int)size) >= 0) {
                memcpy(p->data, (const void*)ADDR(data), size);
                sent = ff.send_packet(s->ctx, s->packet);
            } else {
                fprintf(stderr, "[FO2 VIDEO] packet allocation failed (%u bytes)\\n", size);
            }
            ff.packet_unref(s->packet);
#else
''' + original_packet + '\n#endif')

    # Real AF support; source anchors and changes are included in stage provenance.
    af_changes = json.loads((Path(__file__).parent / 'anisotropy-patch.json').read_text())
    for change in af_changes:
        replace(change['path'], change['before'], change['after'])

    # Phone-measured Adreno large-buffer update stall repair. Original source unchanged.
    persistent_changes = json.loads((Path(__file__).parent / 'persistent-buffer/patch.json').read_text())
    for change in persistent_changes:
        replace(change['path'], change['before'], change['after'])
    # This metric is sampled on the presenting worker, not the guest game thread.
    replace(renderer, 'frame=%u game-thread CPU %.2f ms/frame',
            'frame=%u presenting-thread CPU %.2f ms/frame')

    # Actual final-backbuffer FXAA; Off retains the original scaler.
    for change in json.loads((Path(__file__).parent/'antialiasing/patch.json').read_text()):
        replace(change['path'],change['before'],change['after'])

    # Actual guest-state snapshots on the owner thread; UI polls atomics only.
    state_dir=Path(__file__).parent / 'game-state'
    state_patch=json.loads((state_dir/'patch.json').read_text())
    for change in state_patch['edits']:
        replace(change['path'],change['old'],change['new'])
    replace('runtime/guest/guest_runtime.cpp',
            'extern "C" recomp_func_t recomp_lookup(uint32_t va) {',
            '''extern "C" void sub_00518A00(void);
static void fo2ProfileDeleteMessage();
static void fo2SaveDevicePoll(){fo2ProfileDeleteMessage();sub_00518A00();}
extern "C" recomp_func_t recomp_lookup(uint32_t va) {
    if(va==0x00518A00u)return fo2SaveDevicePoll;''')
    for filename in state_patch['files_to_stage']:
        relative='runtime/guest/'+filename
        data=(state_dir/filename).read_bytes()
        staged[relative]=data
        edits.append({'file':relative,'added_source_sha256':digest(data)})

    # Real HUD coordinate fields, updated on the same guest owner Present path.
    hud_dir=Path(__file__).parent/'hud-layout'
    hud_patch=json.loads((hud_dir/'patch.json').read_text())
    for change in hud_patch['edits']:
        replace(change['path'],change['old'],change['new'])
    for filename in hud_patch['files_to_stage']:
        relative='runtime/guest/'+filename
        data=(hud_dir/filename).read_bytes()
        staged[relative]=data
        edits.append({'file':relative,'added_source_sha256':digest(data)})
    replace(host,'else if (arg == "--cap60") config.frameLimit = 60;',
            'else if (arg == "--cap60") config.frameLimit = 60;\n        else if (arg == "--cap100") config.frameLimit = 100;')
    # GL worker detaches before SDL releases its Surface, and rebinds original context.
    life_dir=Path(__file__).parent/'lifecycle'
    life_patch=json.loads((life_dir/'patch.json').read_text())
    for change in life_patch['edits']:
        replace(change['path'],change['old'],change['new'])
    for filename in life_patch['files_to_stage']:
        relative='runtime/guest/'+filename
        data=(life_dir/filename).read_bytes();staged[relative]=data
        edits.append({'file':relative,'added_source_sha256':digest(data)})
    # Skip only audited boot cinematics; preserve menu/race video playback.
    intro_dir=Path(__file__).parent/'intro-skip'
    intro_patch=json.loads((intro_dir/'patch.json').read_text())
    for change in intro_patch['edits']:
        replace(change['path'],change['old'],change['new'])
    for filename in intro_patch['files_to_stage']:
        relative='runtime/guest/'+filename
        data=(intro_dir/filename).read_bytes();staged[relative]=data
        edits.append({'file':relative,'added_source_sha256':digest(data)})
    # Count completed renderer swaps, not UI redraws or physics ticks.
    replace(renderer,'static std::atomic<uint32_t> g_d3d9PresentCount{0};',
            'static std::atomic<uint32_t> g_d3d9PresentCount{0};\nstatic std::atomic<uint64_t> fo2CompletedFrames{0};\nextern "C" uint64_t fo2AndroidCompletedFrames(){return fo2CompletedFrames.load(std::memory_order_relaxed);}')
    replace(renderer,'        SDL_GL_SwapWindow(m_sdlWindow);',r"""#if defined(FO2_ANDROID_SDL)
        // SDL2's internal WithResult symbol is hidden. Its void public wrapper
        // preserves SDL's thread-local error on each failure; clear before calling.
        SDL_ClearError();
        SDL_GL_SwapWindow(m_sdlWindow);
        const char* swapError=SDL_GetError();
        if(!swapError || !*swapError) fo2CompletedFrames.fetch_add(1,std::memory_order_relaxed);
        else {
            static unsigned failures=0;
            if((failures++%120)==0) std::fprintf(stderr,"[FO2 lifecycle] swap failed: %s\n",swapError);
        }
#else
        SDL_GL_SwapWindow(m_sdlWindow);
#endif""")

    from release_diagnostics import apply as apply_release_diagnostics
    apply_release_diagnostics(staged, edits)

    destination.mkdir(parents=True, exist_ok=True)
    changed = []
    for relative, data in staged.items():
        target = destination / relative
        if target.is_symlink():
            raise ValueError(f'Unexpected staged symlink: {relative}')
        target.parent.mkdir(parents=True, exist_ok=True)
        # Avoid unnecessary writes on CMake reconfiguration.
        if not target.is_file() or target.read_bytes() != data:
            target.write_bytes(data)
        if data != originals.get(relative):
            changed.append({'path': relative, 'original_sha256': digest(originals[relative]) if relative in originals else None, 'staged_sha256': digest(data)})
    record = {'port_commit': inventory['port_commit'], 'variant': 'fo2-local-40078c',
              'source_files': len(staged), 'changes': edits, 'changed_files': changed,
              'original_license_sha256': digest(originals['LICENSE']),
              'original_license_text': originals['LICENSE'].decode(),
              'runtime_tested': False, 'surface_recovery_validated': False}
    output = json.dumps(record, indent=2, sort_keys=True) + '\n'
    if not args.record.is_file() or args.record.read_text() != output:
        args.record.write_text(output)
    print(f'Staged {len(originals)} pinned upstream inputs plus {len(staged)-len(originals)} local files, {len(changed)} changed files; upstream unchanged')


if __name__ == '__main__':
    main()

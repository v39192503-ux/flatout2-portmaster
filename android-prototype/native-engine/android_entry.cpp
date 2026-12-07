// Android entry point for the actual recompiled game host. No substitute engine.
#define SDL_MAIN_HANDLED
#include <SDL2/SDL.h>
#include <android/log.h>
#include <cerrno>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <filesystem>
#include <fcntl.h>
#include <unistd.h>
#include <sched.h>
#include <dirent.h>
#include <cctype>
#include <cstdint>
#include <jni.h>
#include "render_options.h"
#include "cpu-policy/cpu_policy.h"
#include "control_state.h"
#include "guest_runtime.h"

int fo2_game_main(int argc, char** argv);
extern "C" uint64_t fo2AndroidCompletedFrames();
extern "C" int fo2ControlSnapshot();
extern "C" JNIEXPORT jlong JNICALL Java_flatout_com_GameActivity_nativeRenderedFrames(JNIEnv*,jclass){
    return static_cast<jlong>(fo2AndroidCompletedFrames());
}
extern "C" JNIEXPORT void JNICALL Java_flatout_com_GameActivity_nativeProfileDeleteKey(JNIEnv*,jclass,jboolean down){
    // The bundled SDL Android keyboard path can drop Forward Delete.
    // Send the PC scan code, which the stock profile dialog already handles.
    if (!down || (fo2ControlSnapshot() & fo2controls::kProfileDeleteFlag))
        setGuestKey(0xd3,down);
}
static int textureQuality = -1, viewDistance = -1, trackDetail = -1, carReflections = 1;
extern "C" int fo2_android_texture_quality() { return textureQuality; }
extern "C" int fo2_android_view_distance() { return viewDistance; }
extern "C" int fo2_android_track_detail() { return trackDetail; }
extern "C" int fo2_android_car_reflections() { return carReflections; }
static uint32_t aspectWidth=0x44200000u, aspectHeight=0x43F00000u;
extern "C" uint32_t fo2_android_aspect_numerator_bits() { return aspectWidth; }
extern "C" uint32_t fo2_android_aspect_denominator_bits() { return aspectHeight; }

extern "C" __attribute__((visibility("default"))) int SDL_main(int argc, char** argv) {
    if (argc < 4 || !argv[1] || argv[1][0] != '/' || !argv[2] ||
        std::strcmp(argv[2], "--log-dir") != 0 || !argv[3] || argv[3][0] != '/') {
        __android_log_print(ANDROID_LOG_ERROR, "FlatOut2", "Expected external gamePath --log-dir privateLogsPath");
        return 64;
    }
    int parsedTextureQuality = -1, parsedViewDistance = -1, parsedTrackDetail = -1, parsedCarReflections = -1;
    const char* cpus=nullptr;
    const char* render="640x480";
    const char* aa="off";
    const char* af="1"; const char* videos="0";
    for(int i=4;i<argc;++i) {
        if(std::strcmp(argv[i],"--cpus")==0 && i+1<argc) {
            if(cpus) return 64;
            cpus=argv[++i]; cpu_set_t checked; if(std::strcmp(cpus,"auto") && !fo2cpu::parse(cpus,checked)) return 64;
        } else if(std::strcmp(argv[i],"--texture-quality")==0 && i+1<argc) {
            if (parsedTextureQuality >= 0) return 64;
            const char* value = argv[++i];
            if (std::strlen(value) != 1 || value[0] < '0' || value[0] > '4') return 64;
            parsedTextureQuality = value[0] - '0';
        } else if(std::strcmp(argv[i],"--car-reflections")==0 && i+1<argc) {
            if (parsedCarReflections >= 0) return 64;
            const char* value = argv[++i];
            if (std::strlen(value) != 1 || value[0] < '0' || value[0] > '1') return 64;
            parsedCarReflections = value[0] - '0';
        } else if(std::strcmp(argv[i],"--track-detail")==0 && i+1<argc) {
            if (parsedTrackDetail >= 0) return 64;
            const char* value = argv[++i];
            if (std::strlen(value) != 1 || value[0] < '0' || value[0] > '2') return 64;
            parsedTrackDetail = value[0] - '0';
        } else if(std::strcmp(argv[i],"--view-distance")==0 && i+1<argc) {
            if (parsedViewDistance >= 0) return 64;
            const char* value = argv[++i];
            size_t length = std::strlen(value);
            if (!length || length > 3) return 64;
            int parsed = 0;
            for (size_t j = 0; j < length; ++j) {
                if (value[j] < '0' || value[j] > '9') return 64;
                parsed = parsed * 10 + value[j] - '0';
            }
            if (parsed > 100) return 64;
            parsedViewDistance = parsed;
        } else if(std::strcmp(argv[i],"--render")==0 && i+1<argc) {
            render=argv[++i];
            unsigned checkedWidth=0,checkedHeight=0;
            if(!fo2RenderSize(render,checkedWidth,checkedHeight)) return 64;
        } else if(std::strcmp(argv[i],"--aa")==0 && i+1<argc) {
            aa=argv[++i];
            if(std::strcmp(aa,"off") && std::strcmp(aa,"fxaa")) return 64;
        } else if(std::strcmp(argv[i],"--af")==0 && i+1<argc) {
            af=argv[++i];
            if(std::strcmp(af,"1") && std::strcmp(af,"2") && std::strcmp(af,"4") && std::strcmp(af,"8") && std::strcmp(af,"16")) return 64;
        } else if(std::strcmp(argv[i],"--videos=1")==0) videos="1";
        else if(std::strcmp(argv[i],"--videos=0")==0) videos="0";
        else if(std::strcmp(argv[i],"--cap30") && std::strcmp(argv[i],"--cap60") && std::strcmp(argv[i],"--cap100") &&
                  std::strcmp(argv[i],"--videos=0")) return 64;
    }
    textureQuality = parsedTextureQuality;
    viewDistance = parsedViewDistance;
    trackDetail = parsedTrackDetail;
    carReflections = parsedCarReflections < 0 ? 1 : parsedCarReflections;
    std::error_code error;
    const std::filesystem::path game(argv[1]);
    if (!std::filesystem::is_directory(game, error) || error) {
        __android_log_print(ANDROID_LOG_ERROR, "FlatOut2", "Selected external game directory is unavailable");
        return 66;
    }
    if (chdir(game.c_str()) != 0) {
        return 72;
    }
    // SDLActivity owns the Android Surface. The D3D render worker creates/presents
    // the selected SDL GL context; the raw ANativeWindow/EGL backend is disabled.
    // First-run baseline: use genuine existing switches, without optional camera,
    // reduced physics or an unprovided FFmpeg video backend. Android also defines
    // __linux__: bypass the upstream RK3326-only CPU1..3 affinity restriction.
    const char* settings[][2] = {
        {"NFSU2_RENDER_THREAD", "1"}, {"FO2_CAM4", "0"}, {"FO2_PHYSICS_HALF", "0"},
        {"FO2_SKIP_INTRO", "1"}, {"FO2_VIDEOS", videos}, {"FO2_SKIP_LOGO", "1"}, {"FO2_CPU_ALL", "1"}
    };
    for (const auto& setting : settings) {
        if (setenv(setting[0], setting[1], 1) != 0) {
            return 71;
        }
    }
    unsigned rw=0,rh=0; if(!fo2RenderSize(render,rw,rh)) return 64;
    float fw=float(rw),fh=float(rh); std::memcpy(&aspectWidth,&fw,4); std::memcpy(&aspectHeight,&fh,4);
    if(setenv("FO2_AA",aa,1)!=0) return 71;
    if(setenv("FO2_RENDER",render,1)!=0 || setenv("FO2_AF",af,1)!=0 || setenv("FO2_VIDEO_THREADS","1",1)!=0) return 71;
    if(!fo2cpu::apply(cpus)) {
        return 71;
    }
    SDL_SetMainReady();
    return fo2_game_main(argc, argv);
}

// SPDX-License-Identifier: MIT
// Include once at file scope in d3d9_bridge.cpp, before its anonymous namespace.
#include "worker_lifecycle.h"
#include <SDL2/SDL.h>
#include <cstdio>
#include <cstdlib>
namespace fo2lifecycle {
static Gate gate;
static thread_local SDL_Window* window=nullptr;
static thread_local SDL_GLContext context=nullptr;
[[noreturn]] static void fatal(const char* reason){
    std::fprintf(stderr,"[FO2 lifecycle] unrecoverable: %s; original GL resources cannot be recreated safely\n",reason);
    std::fflush(stderr);
    // Fail closed in the isolated game process. This is not a save-completion path.
    std::abort();
}
static bool detach(){
    window=SDL_GL_GetCurrentWindow();context=SDL_GL_GetCurrentContext();
    if(context&&(!window||SDL_GL_MakeCurrent(window,nullptr)!=0))return false;
    std::fprintf(stderr,"[FO2 lifecycle] worker detached window=%p context=%p\n",static_cast<void*>(window),context);std::fflush(stderr);
    return true;
}
static bool attach(){
    // The same original context is rebound to SDL's newly created window surface.
    // No fallback context is created: renderer textures/maps must retain identity.
    if(context&&SDL_GL_MakeCurrent(window,context)!=0){
        std::fprintf(stderr,"[FO2 lifecycle] worker rebind failed: %s\n",SDL_GetError());return false;
    }
    std::fprintf(stderr,"[FO2 lifecycle] worker rebound window=%p context=%p\n",static_cast<void*>(window),context);std::fflush(stderr);
    return true;
}
static bool workerCheckpoint(){
    if(gate.checkpoint(detach,attach))return true;
    if(gate.hasFailed())fatal("GL detach/rebind failed");
    return false; // normal stop wakes a parked worker without executing more GL work
}
static void workerStart(){gate.start();}
static void beforeDrain(){if(!gate.canDrain()){gate.stop();fatal("shutdown requested while renderer is suspended or failed");}}
static void workerStop(){gate.stop();}
}
extern "C" void fo2LifecyclePause(){
    // Called only by SDL main while handling WILLENTERBACKGROUND, outside SDL's mutex.
    if(SDL_GL_GetCurrentContext())fo2lifecycle::fatal("SDL event thread unexpectedly owns a GL context");
    if(!fo2lifecycle::gate.pause(350))fo2lifecycle::fatal("render worker did not acknowledge pause within350ms");
    std::fprintf(stderr,"[FO2 lifecycle] pause acknowledged\n");std::fflush(stderr);
}
extern "C" void fo2LifecycleResume(){
    // SDL has already recreated the surface and completed its own NULL-context restore.
    fo2lifecycle::gate.resume();
    std::fprintf(stderr,"[FO2 lifecycle] resume requested\n");std::fflush(stderr);
}

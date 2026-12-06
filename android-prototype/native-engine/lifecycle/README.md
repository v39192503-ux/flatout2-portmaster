# Android surface lifecycle proposal and component — 2026-11-16

## Confirmed source defect and observed symptom

The SDL main thread handles `SDL_PollEvent` in runtime/host/main.cpp. The guest
runs independently and its SPSC D3D queue executes on `rt::loop`; device creation
there creates the renderer's SDL GLES context. SDL2 2.32.10 stores current context
and window in thread-local slots. Consequently SDL main has no current GL context.

SDL's android_egl_context_backup executes on the event pumping thread. It stores
that thread's `SDL_GL_GetCurrentContext()` (NULL), calls MakeCurrent(NULL), and
marks backup_done. It does not detach the worker's context. The Java surface
callback then destroys/releases the old EGLSurface/window and later creates a
new surface. SDL's restore on main sees its saved NULL context; MakeCurrent(NULL)
succeeds and cannot rebind the worker to the new surface. The worker retains the
old surface binding. `SDL_GL_SwapWindow` uses SDL's new surface but discards the
result; ordinary frame counters can advance despite failed presentation.

The latest exported log session starts at native-engine.log line7929, PID22807.
There is a new surface-format line at10182. Before that, frame13920 reports
SwapWindow4.4ms; frame14040 after it reports0.0ms, while draws and GPU work continue.
Similar surface-format lines occur10276 and10368. This is consistent with the
source defect and reported black surface/FPS overlay. The log has no EGL error
or current-surface records, so it does not establish the exact driver error or
prove that this is the only installed failure. Existing shader errors predate
these surface transitions.

## Minimal integration

Stage worker_lifecycle.h and worker_lifecycle.inc in runtime/guest. Apply the
seven unique replacements in patch.json after ordinary Android SDL staging.
The include belongs at bridge file scope before its anonymous namespace.
Do not modify SDL originals or enable SDL_VIDEO_EXTERNAL_CONTEXT.

The host handles WILLENTERBACKGROUND in its SDL event switch. It requests a
pause through an independent mutex/CV gate and waits for worker acknowledgement.
The worker checks this gate before each command and on idle iterations. It
captures its own context/window, unbinds that context and parks before ack.
The SDL main event thread remains free of a GL context.

SDL PumpEvents first emits MINIMIZED, WILL and DID background events. It uses
pending DID events and pause semaphore count to defer entering its paused state.
SDL_WaitEventTimeout's poll sentinel prevents another pump while the current
queue batch drains. The host therefore handles WILL before a later pump performs
context backup. Even if multiple queued pauses set isPaused immediately, actual
backup happens only in the next pump. No UI callback or event watch waits while
holding Android_ActivityMutex.

SDL's later backup(NULL) legitimately sees a detached worker. The Java callback
can release the old surface. On resume SDL recreates its surface before posting
the resume semaphore. PumpEvents emits foreground events, restores its own NULL
context and returns. The host then handles DIDENTERFOREGROUND and releases the
gate. The worker rebinds its original context to SDL's replacement surface before
executing more commands. It creates no empty replacement GL context and touches
no game data or saves. Textures, programs, buffers and persistent maps keep their
original context identity.

The normal render-command path is one atomic acquire load and branch. Mutexes
and condition variables are used only during transitions. The separate gate does
not inject commands into the guest-owned SPSC queue and does not mutate its
shadow state or arenas. Do not call rt::runOnRenderThread from SDL main or UI to
implement this pause; that helper assumes guest producer ownership.

## Stop/error behavior and limits

Normal foreground shutdown retains the existing queue drain, worker stop and
join. Stop wakes a parked worker without allowing more commands. A guard also
precedes shutdownD3D9Bridge's first synchronous queue operation, which occurs
before rt::stop; guarding only rt::stop would leave an earlier deadlock.

If shutdown is requested while rendering remains suspended, the integration
stops the latch and prints a clear reason, then aborts only the existing isolated
game process. It does not wait forever on a parked queue or perform unowned GL
resource deletion. Context detach/rebind failure and pause acknowledgement
failure use the same fail-closed fallback. This is not graceful save completion;
background destruction, genuine context loss and an error-to-launcher UI remain
unsupported acceptance paths. A new context cannot safely recover260MB of
textures plus original renderer state and persistent mappings without a separate
resource-reconstruction implementation.

Pause acknowledgement is bounded350ms, shorter than SDL's roughly490ms surface
release retry. A single GL command exceeding that bound, such as slow shader
compilation during loading, can fail closed. No installed test has measured that
boundary. The alternate NFSU2_RENDER_THREAD=0 route has a different GL owner and
is not covered by this component; integration must require the render worker or
explicitly reject that alternate route.

## Checks performed anew

The exact worker_lifecycle.h compiled with native Android ARM64 Clang and ran
through ctypes in the existing task-owned private cache. test-results.json
records exit0 for100 pause/resume cycles, owner-thread callbacks, no commands
between pause ack and resume, repeated/early pause, parked-stop wakeup, pause
ack timeout, detach and rebind failure, and a second pause arriving during attach.
The test deliberately models GL callbacks; it does not create an Android window
or establish real EGL surface recovery. No installed app was started/stopped.

patch-audit.json verifies all seven edit contexts are unique in pinned original
upstream source. The parent owns staged full translation-unit compilation, link,
APK integration and installed Home/return/rapid transitions/loading/quit tests.
No original SDL, existing staged/build files, GameActivity, shared tools or game
files were changed by this task.

## Parent integration review during full build

Read-only inspection of the current staged bridge, worker and host confirmed all
seven hooks in their intended locations. The host's ordinary input tail uses an
independent input mutex and atomic race query; it does not wait for the parked
render queue before it can pump SDL's resume. The Android entry now explicitly
sets NFSU2_RENDER_THREAD=1, covering this helper's required owner model.

The pinned SDL binary hides SDL_GL_SwapWindowWithResult; it is an internal symbol
and is not usable as an external application API. The parent therefore clears
SDL's thread-local error, invokes public SDL_GL_SwapWindow, then inspects
SDL_GetError on the same worker. Pinned SDL_video.c validates the current window,
and SDL_EGL_SwapBuffers records an SDL error whenever eglSwapBuffers fails. The
completed-frame counter advances only when that call leaves no SDL error; failures
are logged. This corrects the prior counter's unconditional advancement without
requiring an SDL rebuild. It still does not prove that Android displayed a pixel.
The parent owns the running full compile/link and its outcome.

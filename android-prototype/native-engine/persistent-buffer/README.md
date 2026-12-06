# Persistent dynamic GLES buffers

This isolated patch targets the pinned PortMaster `309425a` resources header.
`make_fragment.py` emits eight unique exact replacements in `patch.json` and a
review-only patched header. It never edits upstream or a build staging tree.
`provenance.json` records source, helper and fragment SHA-256 values. The parent
build applies the fragment and owns final renderer compilation and APK validation.

The helper requires GLES >=3.1, the exact `GL_EXT_buffer_storage` extension token,
and both storage/map entrypoints resolved through SDL. `FO2_PERSISTENT_BUFFERS=0`
selects the original mutable implementation. Static buffers retain that path.
Successful initialization keeps one immutable, coherently mapped GL name for the
dynamic vertex/index buffer's lifetime and preserves the complete CPU backing.
Deletion of that GL name ends the mapping. Failed mapping deletes and recreates
the name before mutable `glBufferData`, preventing an immutable-storage fallback
error. Initialization diagnostics report actual version, extension and procs.

`glFinish` precedes DISCARD, plain writes, the first NOOVERWRITE of each frame,
and any same-frame update overlapping tracked draws. That conservative barrier
protects existing GPU reads; coherent visibility alone does not provide ownership
of bytes still being read. DISCARD copies the complete CPU backing to propagate
particle clearing outside the current locked range. Other writes copy only their
range. READONLY performs no upload. Invalid ranges fail visibly. Separate
cumulative write/byte/wait/time/max/fallback diagnostics appear every 120 frames;
persistent waits do not increment the mutable orphan counter.

Specification: https://registry.khronos.org/OpenGL/extensions/EXT/EXT_buffer_storage.txt

## Validation

`compile.json` records the successful native Android ARM64/API29 compilation of
`probe.cpp`, which includes the exact `persistent_buffer.h`. `run_probe.py` loads
the exact binary bytes using the existing project's Android library-fd technique:
ordinary dlopen from shared storage initially failed the Android linker namespace
restriction. No shared tool or application installation is involved.

`system-gles-probe.json` records passing real system GLES 3.2 EGL pbuffer checks:

- Initial full backing and unchanged bytes outside partial uploads.
- READONLY makes no writes and introduces no wait.
- Disjoint NOOVERWRITE avoids additional waits within a frame.
- Overlap waits preserve the first draw's red pixels while a second draw sees
  green at the same mapped offset.
- Frame reuse waits and the next draw sees blue.
- DISCARD propagates CPU backing edits outside the locked range.
- Plain writes wait; the successful buffer retains the same GL name.
- An actual indexed draw reads the persistent element buffer correctly.
- Injected map failure after immutable allocation recreates a mutable buffer;
  subsequent glBufferData returns no GL error.
- A separate disabled-mode process uses mutable storage successfully.

The component harness substitutes EGL driver proc lookup for SDL's context-bound
resolver and injects one failed map. Its render/storage calls otherwise execute
against the real system driver. This is not Activity, lifecycle, game, or SDL
context-creation acceptance. The parent owns performance measurements, complete
renderer/build checks, and the installed-app test gate.

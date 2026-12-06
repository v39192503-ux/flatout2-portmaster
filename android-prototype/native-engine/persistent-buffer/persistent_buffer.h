// Included inside d3d9_gles after GlesBufferUse. Android GLES extension only.
// CPU backing vectors remain authoritative. No guest-memory ownership changes.

inline uint64_t& glesPersistentWaitCount() { static uint64_t n = 0; return n; }
inline uint64_t& glesPersistentWriteCount() { static uint64_t n = 0; return n; }
struct GlesPersistentStats {
    uint64_t writes = 0, bytes = 0, waits = 0, waitNs = 0, maxWaitNs = 0, fallbacks = 0;
    uint32_t reportFrame = ~0u;
};
inline GlesPersistentStats& glesPersistentStats() { static GlesPersistentStats s; return s; }
inline uint64_t glesPersistentNowNs() {
    timespec t{}; clock_gettime(CLOCK_MONOTONIC, &t);
    return uint64_t(t.tv_sec) * 1000000000ULL + uint64_t(t.tv_nsec);
}
struct GlesPersistentAPI {
    using Storage = void (*)(GLenum, GLsizeiptr, const void*, GLbitfield);
    using Map = void* (*)(GLenum, GLintptr, GLsizeiptr, GLbitfield);
    Storage storage = nullptr;
    Map map = nullptr;
    bool supported = false;
    GlesPersistentAPI() {
        const char* version = reinterpret_cast<const char*>(glGetString(GL_VERSION));
        const char* ext = reinterpret_cast<const char*>(glGetString(GL_EXTENSIONS));
        int major = 0, minor = 0;
        if (version) std::sscanf(version, "OpenGL ES %d.%d", &major, &minor);
        bool extension = false;
        const char* name = "GL_EXT_buffer_storage";
        const size_t len = std::strlen(name);
        if (ext) for (const char* at = ext; (at = std::strstr(at, name)); at += len)
            if ((at == ext || at[-1] == ' ') && (at[len] == 0 || at[len] == ' ')) { extension = true; break; }
        storage = reinterpret_cast<Storage>(SDL_GL_GetProcAddress("glBufferStorageEXT"));
        map = reinterpret_cast<Map>(SDL_GL_GetProcAddress("glMapBufferRange"));
        const char* setting = std::getenv("FO2_PERSISTENT_BUFFERS");
        supported = (!setting || setting[0] != '0') && (major > 3 || (major == 3 && minor >= 1)) && extension && storage && map;
        std::printf("[FO2 persistent] %s: version=%s GL_EXT_buffer_storage=%d storage_proc=%d map_proc=%d setting=%s\n",
                    supported ? "available" : "unsupported/disabled", version ? version : "?", int(extension), int(storage != nullptr), int(map != nullptr), setting ? setting : "default");
    }
};
inline const GlesPersistentAPI& glesPersistentAPI() { static const GlesPersistentAPI api; return api; }

struct GlesPersistentBuffer {
    // The GL name belongs to the enclosing D3D buffer; deleting it also ends mapping.
    uint8_t* mapped = nullptr;
    bool initialize(GLenum target, GLuint& name, UINT length, const uint8_t* initial) {
        const GlesPersistentAPI& api = glesPersistentAPI();
        if (!api.supported || !length) return false;
        constexpr GLbitfield access = 0x0002 | 0x0040 | 0x0080; // WRITE | PERSISTENT_EXT | COHERENT_EXT
        // Errors are diagnosed here, never inherited as a false storage success.
        GLenum oldError = glGetError();
        if (oldError != GL_NO_ERROR) std::printf("[FO2 persistent] pre-existing GL error=%x\n", unsigned(oldError));
        api.storage(target, length, nullptr, access);
        GLenum error = glGetError();
        if (error == GL_NO_ERROR) {
            mapped = static_cast<uint8_t*>(api.map(target, 0, length, access));
            error = glGetError();
        }
        if (mapped && error == GL_NO_ERROR) {
            if (initial) std::memcpy(mapped, initial, length);
            else std::memset(mapped, 0, length);
            std::atomic_thread_fence(std::memory_order_release);
            static bool logged = false;
            if (!logged) { logged = true; std::printf("[FO2 persistent] enabled: coherent dynamic buffers, GPU finish before hazardous writes\n"); }
            return true;
        }
        // BufferStorage made the old name immutable. Recreate before mutable fallback.
        mapped = nullptr;
        ++glesPersistentStats().fallbacks;
        glBindBuffer(target, 0);
        glDeleteBuffers(1, &name);
        glGenBuffers(1, &name);
        glBindBuffer(target, name);
        static bool loggedFailure = false;
        if (!loggedFailure) { loggedFailure = true; std::printf("[FO2 persistent] allocation/map failed (%x); recreated buffer for mutable fallback\n", unsigned(error)); }
        return false;
    }
    bool upload(UINT length, UINT offset, UINT size, const uint8_t* cpu, DWORD flags, GlesBufferUse& use) {
        if (!mapped) return false;
        if ((flags & D3DLOCK_READONLY) || !size) return true;
        // Caller validates lock ranges; keep this guard against wraparound too.
        if (offset > length || size > length - offset) {
            std::fprintf(stderr, "[FO2 persistent] invalid upload range offset=%u size=%u length=%u\n", offset, size, length);
            std::abort();
        }
        const uint32_t frame = getD3D9PresentCount();
        const bool discard = (flags & D3DLOCK_DISCARD) != 0;
        const bool noOverwrite = (flags & D3DLOCK_NOOVERWRITE) != 0;
        const bool overlap = use.drawFrame == frame && offset < use.drawHi && offset + size > use.drawLo;
        if (discard || !noOverwrite || use.orphanFrame != frame || overlap) {
            // Coherence does not grant permission to overwrite GPU reads still in flight.
            const uint64_t begin = glesPersistentNowNs();
            glFinish();
            const uint64_t elapsed = glesPersistentNowNs() - begin;
            GlesPersistentStats& stats = glesPersistentStats();
            ++stats.waits; stats.waitNs += elapsed; stats.maxWaitNs = std::max(stats.maxWaitNs, elapsed);
            ++glesPersistentWaitCount();
            use.orphanFrame = frame; use.drawFrame = frame; use.drawLo = use.drawHi = 0;
        }
        // DISCARD also propagates particle-clear edits outside the locked range.
        if (discard) std::memcpy(mapped, cpu, length);
        else std::memcpy(mapped + offset, cpu + offset, size);
        std::atomic_thread_fence(std::memory_order_release);
        ++glesPersistentWriteCount();
        GlesPersistentStats& stats = glesPersistentStats();
        ++stats.writes; stats.bytes += discard ? length : size;
        if (frame % 120 == 0 && stats.reportFrame != frame) {
            stats.reportFrame = frame;
            std::printf("[FO2 persistent] frame=%u cumulative writes=%llu bytes=%llu waits=%llu wait_ms=%.3f max_wait_ms=%.3f init_fallbacks=%llu\n",
                        frame, static_cast<unsigned long long>(stats.writes), static_cast<unsigned long long>(stats.bytes),
                        static_cast<unsigned long long>(stats.waits), double(stats.waitNs) / 1e6, double(stats.maxWaitNs) / 1e6,
                        static_cast<unsigned long long>(stats.fallbacks));
        }
        return true;
    }
};

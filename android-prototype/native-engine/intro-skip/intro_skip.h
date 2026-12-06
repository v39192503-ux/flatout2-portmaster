// SPDX-License-Identifier: MIT
#pragma once
#include <cstddef>
// Exact filenames emitted by this EXE's boot-movie routine 0x00520BB0.
// A bounded equality check stops at the first NUL; prefixes/suffixes do not match.
static inline bool fo2IsBootMovie(const char* name) {
    if (!name) return false;
    static const char* const movies[] = {
        "data/video/nvidia.avi", "data/video/empire.avi", "data/video/bugbear.avi",
        "data/video/intrognl.avi", "data/video/introinl.avi"
    };
    for (const char* expected : movies) {
        std::size_t n = 0;
        while (expected[n] && name[n] == expected[n]) ++n;
        if (!expected[n] && !name[n]) return true;
    }
    return false;
}

#pragma once

#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern int fo2_android_car_reflections(void);

static unsigned fo2_reflection_shader_mask;

unsigned fo2_android_reflection_shader_mask(void) {
    return __atomic_load_n(&fo2_reflection_shader_mask, __ATOMIC_RELAXED);
}

// Exact stock material sources from the verified fo2a.bfs. The coefficients
// control the environment RGB blend, while z/w, diffuse, dirt and specular
// remain stock. Scope the edit to the body's and tire's effect source buffers.
static void fo2_disable_material_reflection(char *source, uint32_t size) {
    if (!source || fo2_android_car_reflections()) return;

    static const char neutral[] = "float4(0.00f, 0.00f, 1.0f, 0.0f)";
    static const struct {
        uint32_t size, offset;
        uint64_t fingerprint;
        const char *original;
        unsigned bit;
    } materials[] = {
        {3520,3290,UINT64_C(0x9ceceb595853f78a),"float4(0.15f, 1.00f, 1.0f, 0.0f)",1},
        {3288,3082,UINT64_C(0x7f71efdda81c3f9c),"float4(0.15f, 0.50f, 1.0f, 0.0f)",2},
    };
    for (size_t i=0;i<sizeof(materials)/sizeof(materials[0]);++i) {
        if (size!=materials[i].size || memcmp(source+materials[i].offset,materials[i].original,sizeof(neutral)-1))
            continue;
        uint64_t hash=UINT64_C(14695981039346656037);
        for (uint32_t j=0;j<size;++j) {
            hash=(hash^(unsigned char)source[j])*UINT64_C(1099511628211);
        }
        if (hash!=materials[i].fingerprint) return;
        memcpy(source+materials[i].offset,neutral,sizeof(neutral)-1);
        __atomic_fetch_or(&fo2_reflection_shader_mask,materials[i].bit,__ATOMIC_RELAXED);
        return;
    }
}

"""Pure generated-source transforms for compatible stock UC environment data."""
from hashlib import sha256
from road_poles import SCALE_MASS
from uc35_weights import TUNE_BODY

INPUTS = {
    'recomp_0708.c': 'bde0d528e50644ab55da1d578835b7a9e8152a2a93e92deb5623c72a772061b3',
    'recomp_0709.c': '2b1ab2ebc68c9fbefc525c637817c0b977ad3de1ea38c9422aa99259e5c461e7',
    'recomp_0712.c': '54e848a1b5abfb144bb6157575a1406cc9309715ce50d1025b0701cf749b8354',
    'recomp_0716.c': 'e4d45c1932998b58cf6268c7050a829cea59b2cc171ab97a37d22632ebc2c41a',
    'recomp_0724.c': 'c808e0be36b26365d20c1b2e0a0cd9676a95282bdeb2947f7ca4ab081dd82197',
}

def replace(s, old, new, count=1):
    if s.count(old) != count: raise ValueError('Unexpected source anchor: ' + old[:100])
    return s.replace(old, new)

HELPER = '''static int uc_object_is(const char *type, const char *name) {
    return type && strcmp(type, name) == 0;
}
static double uc_object_mass(const char *type, double mass) {
    static const struct { const char *type; double old_value, new_value; } rows[] = {
        {"metal_gate_180", 400, 100}, {"plastic_obstacle", 200, 180},
        {"plastic_medium", 500, 350}, {"plastic_heavy", 1200, 700},
        {"metal_oiltank", 2000, 3000}, {"rac_boulder", 1200, 2500},
        {"rac_boulder_medium", 900, 1200}, {"rac_boulder_small", 700, 900},
        {"racing_crane", 600, 700},
    };
    if (!type) return mass;
    for (size_t i = 0; i < sizeof(rows) / sizeof(rows[0]); ++i)
        if (strcmp(type, rows[i].type) == 0 && mass == rows[i].old_value) return rows[i].new_value;
    return mass;
}
static unsigned uc_explosion_force(const char *type, unsigned force) {
    static const struct { const char *type; unsigned old_value; } rows[] = {
        {"exploding_medium_gasbottle", 1600}, {"exploding_mild_gasbottle", 2000},
        {"exploding_weak_gasbottle", 2900}, {"gasbottle_explosion", 6500},
        {"metal_barrel_explosive", 2000},
    };
    if (!type) return force;
    for (size_t i = 0; i < sizeof(rows) / sizeof(rows[0]); ++i)
        if (strcmp(type, rows[i].type) == 0 && force == rows[i].old_value) return 1000;
    return force;
}
'''
EXP_HELPER = HELPER[HELPER.index('static unsigned uc_explosion_force'):]
NAME = '(MEM32(esp + 0x3C) ? (const char*)ADDR(MEM32(esp + 0x3C)) : NULL)'
EXP_STORE = '    MEM32(ebp + 0x1C0) = eax; /* 0x0059154E: mov dword ptr [ebp + 0x1c0], eax */\n'

def update_unit(name, source):
    if name not in INPUTS or sha256(source.encode()).hexdigest() != INPUTS[name]:
        raise ValueError('Unexpected v0.7.13 source for ' + name)
    if name == 'recomp_0708.c':
        source = replace(source, SCALE_MASS, '')
        source = replace(source, TUNE_BODY, '')
        start = source.index('\n#include <math.h>\n')
        end = source.index('\n#undef RECOMP_GENERATED_CODE\n', start)
        source = source[:start] + '\n#include <stddef.h>\n#include <string.h>\n\n' + HELPER + source[end:]
        source = replace(source, '    forget_road_pole_body(esi + 0x30);\n', '')
        anchor = '    { float _v = (float)fp_pop(); *(float*)ADDR(esp + 0x54) = _v; } /* 0x0059110B: fstp dword ptr [esp + 0x54] */\n'
        source = replace(source, anchor, '    _st[0] = uc_object_mass(' + NAME + ', _st[0]);\n' + anchor)
        anchor = '    { float _v = (float)fp_pop(); *(float*)ADDR(ebp + 0x194) = _v; } /* 0x00591166: fstp dword ptr [ebp + 0x194] */\n'
        source = replace(source, anchor, '    if (uc_object_is(' + NAME + ', "racing_crane") && _st[0] == 10.0) _st[0] = 8.0;\n' + anchor)
        anchor = '    esi = eax; /* 0x00591272: mov esi, eax */\n'
        source = replace(source, anchor, '    if (uc_object_is(' + NAME + ', "metal_gate_180") && eax == 2) eax = 1;\n' + anchor)
        anchor = 'L_0059132C:\n'
        source = replace(source, anchor, anchor + '    if (uc_object_is(' + NAME + ', "metal_gate_180")) MEM32(esp + 0x4C) |= 2;\n')
        source = replace(source, EXP_STORE, '    eax = uc_explosion_force(' + NAME + ', eax);\n' + EXP_STORE)
    elif name == 'recomp_0709.c':
        source = replace(source, '#include <string.h>\n', '#include <string.h>\n\n' + EXP_HELPER)
        source = replace(source, EXP_STORE, '    eax = uc_explosion_force(' + NAME + ', eax);\n' + EXP_STORE, 7)
    elif name == 'recomp_0712.c':
        anchor = '    { float _v = (float)fp_pop(); *(float*)ADDR(edi * 4 + 0x8D81DC) = _v; } /* 0x00594C81: fstp dword ptr [edi*4 + 0x8d81dc] */\n'
        patch = '    if (edi == 3 && (float)_st[0] == 0.5f) _st[0] = 0.2f;\n    if (edi == 8 && (float)_st[0] == 0.05f) _st[0] = 0.02f;\n'
        source = replace(source, anchor, patch + anchor, 4)
    elif name == 'recomp_0716.c':
        anchor = '    RECOMP_CALL(sub_00523750); /* 0x0059A163: call 0x523750 */\n    RECOMP_FLAGS_IN();\n'
        patch = '    if (ebx && strcmp((const char*)ADDR(ebx), "metal_gate_180") == 0 && eax == 2) eax = 1;\n'
        source = replace(source, anchor, anchor + patch)
    else:
        source = replace(source, '\nextern void forget_road_pole_body(uint32_t body);\n', '')
        source = replace(source, '    forget_road_pole_body(esi + 0x30);\n', '', 2)
    return source

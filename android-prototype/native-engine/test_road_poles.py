"""Exercise the staged mass and damage paths for identified road props."""

import argparse
import subprocess
from pathlib import Path

from contact_damage import ADD_DAMAGE
from road_pole_tuning_v079 import TUNED_DAMAGE
from road_poles import (BASE_DESTRUCTION, FORGET_BODY, HELPER, HINGE_DESTRUCTION,
                        JOINT_DESTRUCTION, MASS, SCALE_MASS, SCALE_POLE_DAMAGE)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("generated", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--tuned-poles", action="store_true")
    args = parser.parse_args()
    generated, output = args.generated, args.output
    body_source = (generated / "recomp_0708.c").read_text()
    damage_source = (generated / "recomp_0043.c").read_text()
    derived_source = (generated / "recomp_0724.c").read_text()
    helper = HELPER.read_text()
    if body_source.count(SCALE_MASS + MASS) != 1 or body_source.count(helper) != 1:
        raise ValueError("The generated mass path differs from the test inputs")
    damage_hook = TUNED_DAMAGE if args.tuned_poles else SCALE_POLE_DAMAGE
    if damage_source.count(damage_hook) != 1:
        raise ValueError("The generated damage path differs from the test inputs")
    for unit, anchor in ((body_source, BASE_DESTRUCTION), (derived_source, HINGE_DESTRUCTION),
                         (derived_source, JOINT_DESTRUCTION)):
        if unit.count(FORGET_BODY + anchor) != 1:
            raise ValueError("A road-pole destructor does not remove body registration")
    start = damage_source.index("    fp_push", damage_source.index("L_00426EFE:"))
    end = damage_source.index("    _fpu_cmp", damage_source.index(ADD_DAMAGE, start))
    damage = damage_source[start:end]

    output.mkdir()
    source = output / "road_poles_fixture.c"
    source.write_text(helper + r'''
#include <assert.h>
#include <stdio.h>

enum { CAR = 0x100, TYPE_NAME = 0x6000, MODEL_NAME = 0x6200, OWNER = 0x8000, CONTACT = 0x9000, FRAME = 0xa000 };
static _Alignas(4) unsigned char memory[0xb000];
#define ADDR(offset) (memory + (offset))
#define MEM32(offset) (*(uint32_t*)ADDR(offset))

static void set_real(unsigned offset, float value) {
    memcpy(ADDR(offset), &value, sizeof(value));
}

static float load_mass(uint32_t body, const char *type, const char *model, double mass) {
    const uint32_t ebp = body - 0x30, esp = FRAME;
    double _st[] = {mass};
    MEM32(FRAME + 0x3c) = type ? TYPE_NAME : 0;
    if (type) memcpy(ADDR(TYPE_NAME), type, strlen(type) + 1);
    MEM32(FRAME + 0x50) = model ? MODEL_NAME : 0;
    if (model) memcpy(ADDR(MODEL_NAME), model, strlen(model) + 1);
#define fp_pop() (_st[0])
''' + SCALE_MASS + MASS + r'''
#undef fp_pop
    float stored;
    memcpy(&stored, ADDR(FRAME + 0x54), sizeof(stored));
    return stored;
}

static void destroy_body(uint32_t body) {
    const uint32_t esi = body - 0x30;
''' + FORGET_BODY + r'''
}

static float contact_damage(unsigned body, unsigned participant_type, float strength) {
    const unsigned ebp = CAR, esp = FRAME;
    unsigned ebx;
    double _st[1];
#define fp_push(value) (_st[0] = (value))
    MEM32(CAR + 0x463c) = OWNER;
    MEM32(OWNER + 0x36c) = participant_type;
    MEM32(OWNER + 0x33c) = CAR;
    MEM32(FRAME + 0x10) = CONTACT;
    MEM32(CONTACT + 0x34) = body;
    set_real(FRAME + 0x28, 1.f);
    set_real(FRAME + 0x24, 1.f);
    set_real(FRAME + 0x5c, 1.f);
    set_real(CAR + 0x6aa0, 0.f);
    set_real(CONTACT + 0x24, strength);
''' + damage + r'''
#undef fp_push
    float accumulated;
    memcpy(&accumulated, ADDR(CAR + 0x6aa0), sizeof(accumulated));
    return accumulated;
}

int main(void) {
    const char *const poles[] = {"lightpole_metal", "metal_lightpole", "racing_streetlight",
        "metal_trafficlightpole", "metal_electricpole", "metal_electricpole_new",
        "wood_electricpole", "wood_electricpole_new", "wood_Desert_Electricpole"};
    const double masses[] = {100., 500., 500., 1400., 1500., 1500., 1500., 1500., 1500.};
    unsigned cases = 0;
    for (unsigned i = 0; i < sizeof(poles) / sizeof(*poles); ++i) {
        uint32_t body = i + 1;
        assert(load_mass(body, poles[i], NULL, masses[i]) == (float)(masses[i] * 1.3));
        assert(is_road_pole_body(body));
        cases += 2;
        for (unsigned j = 0; j < 3; ++j) {
            float strength = 0.05f + j * 0.15f;
            assert(contact_damage(body, 1, strength) == (float)(strength * 0.7 * POLE_DAMAGE_FACTOR));
            assert(contact_damage(body, 4, strength) == (float)(strength * 1.5 * POLE_DAMAGE_FACTOR));
            cases += 2;
        }
        assert(contact_damage(body, 1, 0.f) == 0.f);
        destroy_body(body);
        assert(!is_road_pole_body(body));
        assert(contact_damage(body, 1, 0.15f) == (float)(0.15f * 0.7));
        cases += 3;
    }
    const char *const excluded[] = {"wood_electricpole_crossbar", "wood_fence_pole_long",
        "metal_light", "wood_fence", "hay_bale", "cardboard_box", NULL};
    for (unsigned i = 0; i < sizeof(excluded) / sizeof(*excluded); ++i) {
        assert(load_mass(100, poles[0], NULL, 100.) == 130.f);
        assert(load_mass(100, excluded[i], NULL, 100.) == 100.f);
        assert(!is_road_pole_body(100));
        assert(contact_damage(100, 4, 0.1f) == (float)(0.1f * 1.5));
        cases += 4;
    }
    const struct { const char *type; const char *model; float mass; } generic_poles[] = {
        {"metal_obstacle", "dyn_trafficlightpole_a_i_401", 1000.f},
        {"metal_obstacle", "dyn_streetlight_largepole_2", 1000.f},
        {"metal_obstacle", "dyn_lampost_cheap_1", 1000.f},
        {"metal_light", "dyn_trafficlightpole_a_ii_0", 100.f},
        {"metal_light", "dyn_trafficlightpole_a_iii_0", 100.f},
        {"metal_light", "dyn_trafficlightpole_a_iv_0", 100.f},
        {"metal_light", "dyn_trafficlightpole_a_v_0", 100.f},
        {"metal_light", "dyn_traficlightpole_d_i_traffictraficlightpole_00", 100.f},
        {"metal_light", "dyn_traficlightpole_d_ii_traffictraficlightpole_00", 100.f},
        {"metal_light", "dyn_lightpole_a_i_wide_3", 100.f},
        {"metal_heavy", "dyn_lightpole_a_i_wide_", 2000.f},
        {"wood_heavy", "dyn_lightpoleb_18", 1200.f},
        {"metal_pipes", "dyn_lightpole_1", 100.f},
    };
    for (unsigned i = 0; i < sizeof(generic_poles) / sizeof(*generic_poles); ++i) {
        const float mass = generic_poles[i].mass;
        assert(load_mass(100, generic_poles[i].type, generic_poles[i].model, mass) == (float)(mass * 1.3));
        assert(contact_damage(100, 1, 0.1f) == (float)(0.1f * 0.7 * POLE_DAMAGE_FACTOR));
        assert(load_mass(100, "wood_fence", generic_poles[i].model, mass) == mass);
        assert(!is_road_pole_body(100));
        cases += 4;
    }
    assert(load_mass(100, "wood_heavy", "dyn_lightpoleb_bracket_2", 1200.) == 1200.f);
    assert(load_mass(100, "metal_light", "dyn_trafficlight_00", 100.) == 100.f);
    assert(load_mass(100, "metal_pipes", "dyn_traficlightpole_d_iii_lights_02", 100.) == 100.f);
    assert(load_mass(100, "metal_obstacle", "dyn_pedestrianbridge_supportpole_2", 1000.) == 1000.f);
    cases += 4;
    for (uint32_t body = 1; body <= 130; ++body) {
        assert(load_mass(body, poles[0], NULL, 100.) == 130.f);
        assert(is_road_pole_body(body));
        cases += 2;
    }
    for (uint32_t body = 130; body; --body) {
        destroy_body(body);
        assert(!is_road_pole_body(body));
        ++cases;
    }
    assert(!is_road_pole_body(0));
    assert(contact_damage(0, 1, 0.1f) == (float)(0.1f * 0.7));
    assert(load_mass(1, poles[0], NULL, 0.) == 0.f && !is_road_pole_body(1));
    cases += 3;
    printf("PASS %u exact mass, damage, scope and lifetime cases\n", cases);
}
''')
    binary = output / "road_poles_fixture"
    factor = "1.17" if args.tuned_poles else "1.3"
    subprocess.run(["cc", "-std=c11", "-O2", "-pthread", "-fno-strict-aliasing", "-ffp-contract=off",
                    "-Wall", "-Wextra", "-Werror", f"-DPOLE_DAMAGE_FACTOR={factor}", str(source), "-o", str(binary)], check=True)
    subprocess.run([str(binary)], check=True)


if __name__ == "__main__":
    main()

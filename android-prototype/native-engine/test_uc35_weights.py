"""Validate selected reference values and exercise the exact generated stores."""

import argparse
import re
import subprocess
from pathlib import Path

from contact_damage import sha
from road_pole_mass_v0710 import (GAIN_FACTOR, HALF_MASS_GAIN_FACTOR, HELPER_ANCHOR,
                                 MASS_ANCHOR, MASS_GAIN_FACTOR, MASS_HOOK, PROFILE_HOOK, mass_helper)
from road_pole_tuning_v079 import STOCK, TUNED
from road_poles import HELPER as POLE_HELPER, MASS, SCALE_MASS
from uc35_weights import HELPER, MOD_SHA, STORE_RESTITUTION, TUNE_BODY, UNIT


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("generated", type=Path)
    parser.add_argument("reference", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--tuned-poles", action="store_true")
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument("--downtown-mass", action="store_true")
    scope.add_argument("--reduced-gains", action="store_true")
    scope.add_argument("--further-mass-reduction", action="store_true")
    scope.add_argument("--half-gain", action="store_true")
    args = parser.parse_args()
    gains = int(args.reduced_gains) + 2 * int(args.further_mass_reduction) + 3 * int(args.half_gain)
    generated, reference, output = args.generated, args.reference, args.output
    bed = reference.read_bytes()
    if sha(bed) != MOD_SHA:
        raise ValueError("Expected the new v3.5 file from the supplied archive")
    data = bed.decode("latin1")
    helper = HELPER.read_text()
    staged_helper = helper.replace(STOCK, TUNED, 1) if args.tuned_poles else helper
    if args.downtown_mass or gains:
        if not args.tuned_poles:
            parser.error("Downtown fixtures require --tuned-poles")
        mass_gain = (GAIN_FACTOR, GAIN_FACTOR, MASS_GAIN_FACTOR, HALF_MASS_GAIN_FACTOR)[gains]
        downtown_helper = mass_helper(reduced_gains=bool(gains), mass_gain=mass_gain)
        downtown_hook = PROFILE_HOOK if gains else MASS_HOOK
        staged_helper = staged_helper.replace(HELPER_ANCHOR, downtown_helper + HELPER_ANCHOR, 1)
        staged_helper = staged_helper.replace(MASS_ANCHOR, downtown_hook + MASS_ANCHOR, 1)
    poles = POLE_HELPER.read_text()
    code = (generated / UNIT).read_text()
    for text in (staged_helper, poles, SCALE_MASS + MASS, TUNE_BODY + STORE_RESTITUTION):
        if code.count(text) != 1:
            raise ValueError("A generated weight hook differs from the fixture input")
    profiles = re.findall(r'\{"(\w+)", ([\d.]+)f, ([\d.]+)\}', helper)
    if len(profiles) != 26 or len({name for name, _, _ in profiles}) != len(profiles):
        raise ValueError("Unexpected selected profile count")
    for name, mass, restitution in profiles:
        block, = re.findall(rf"^{name}\s*=\s*\{{(.*?)^\}}", data, re.MULTILINE | re.DOTALL)
        for field, expected in (("Mass", mass), ("Restitution", restitution)):
            observed = re.search(rf"^\s+{field}\s*=\s*([\d.]+)", block, re.MULTILINE)
            if observed is None or float(observed[1]) != float(expected):
                raise ValueError(f"Unexpected v3.5 value for {name}.{field}")

    output.mkdir()
    source = output / "uc35_fixture.c"
    source.write_text(poles + "\n" + staged_helper + r'''
#include <assert.h>
#include <stdio.h>

#define DOWNTOWN_VALUE(v0710, v0711, v0712, v0713) \
    ((const float[]){v0710, v0711, v0712, v0713}[TEST_REDUCED_GAINS])

enum { BODY = 0x100, FRAME = 0x1000, TYPE = 0x2000, MODEL = 0x2100 };
static _Alignas(4) unsigned char memory[0x2200];
#define ADDR(offset) (memory + (offset))
#define MEM32(offset) (*(uint32_t*)ADDR(offset))

static void check(const char *type, const char *model, float mass, float restitution,
                  float want_mass, float want_restitution, int pole) {
    const uint32_t ebp = BODY - 0x30, esp = FRAME;
    double _st[] = {mass};
#define fp_pop() (_st[0])
    MEM32(FRAME + 0x3c) = type ? TYPE : 0;
    MEM32(FRAME + 0x50) = model ? MODEL : 0;
    if (type) memcpy(ADDR(TYPE), type, strlen(type) + 1);
    if (model) memcpy(ADDR(MODEL), model, strlen(model) + 1);
''' + SCALE_MASS + MASS + r'''
    _st[0] = restitution;
''' + TUNE_BODY + STORE_RESTITUTION + r'''
#undef fp_pop
    float final_mass, final_restitution;
    memcpy(&final_mass, ADDR(FRAME + 0x54), sizeof(final_mass));
    memcpy(&final_restitution, ADDR(FRAME + 0x44), sizeof(final_restitution));
#if TEST_TUNED_POLES
    if (pole) {
        if (strcmp(type, "metal_lightpole") == 0) want_mass = 12000.f;
        else if (strcmp(type, "wood_electricpole") == 0
                 || strcmp(type, "wood_electricpole_new") == 0
                 || strcmp(type, "wood_Desert_Electricpole") == 0) want_mass = 15000.f;
        else want_mass *= 0.90f;
        /* Expected fixture values are decimal points from the reference BED. */
        if (TEST_REDUCED_GAINS && strcmp(type, "racing_streetlight") == 0) {
            assert(final_restitution == 0.66f);
        } else if (want_restitution != restitution) {
            assert(fabsf(final_restitution - want_restitution * 0.90f) < 1e-7f);
        } else {
            assert(final_restitution == want_restitution);
        }
    } else
#endif
    {
        assert(final_restitution == want_restitution);
    }
#if TEST_DOWNTOWN_MASS
    if (model && strcmp(type, "metal_obstacle") == 0
        && strcmp(model, "dyn_trafficlightpole_a_i_401") == 0) want_mass = DOWNTOWN_VALUE(8260.f, 7390.f, 5563.f, 3431.5f);
    if (model && strcmp(type, "wood_heavy") == 0
        && strcmp(model, "dyn_lightpoleb_18") == 0) want_mass = DOWNTOWN_VALUE(9912.f, 8868.f, 6675.6f, 4117.8f);
#endif
    assert(fabsf(final_mass - want_mass) <= 1e-7f * fabsf(want_mass));
    assert(is_road_pole_body(BODY) == pole);
}

#if TEST_DOWNTOWN_MASS
static void check_downtown(const char *type, const char *model, float stock_mass,
                          float stock_restitution, float expected_mass, float expected_restitution) {
    const float registered = (float)road_pole_mass(BODY, type, model, stock_mass);
    float mass = registered;
    const double restitution = apply_uc35_weight(BODY, type, model, &mass, stock_restitution);
    assert(fabsf(mass - expected_mass) <= 1e-7f * expected_mass);
    assert((float)restitution == expected_restitution);
}
#endif

int main(void) {
    for (size_t i = 0; i < sizeof(uc35_weights) / sizeof(*uc35_weights); ++i) {
        const struct RoadWeight *profile = &uc35_weights[i];
        check(profile->type, NULL, 50.0f, 0.5f,
              profile->mass, (float)profile->restitution, is_road_pole_type(profile->type));
    }
#if TEST_TUNED_POLES
    check("metal_lightpole", NULL, 500.f, 0.003f, 15000.f, 0.003f, 1);
    check("metal_trafficlightpole", NULL, 1400.f, 0.01f, 14000.f, 0.01f, 1);
    check("wood_electricpole", NULL, 1500.f, 0.01f, 20000.f, 0.99f, 1);
#endif
    check("metal_obstacle", "dyn_trafficlightpole_a_i_401", 1000.f, 0.2f, 10000.f, 0.1f, 1);
    check("metal_heavy", "dyn_lightpole_a_i_wide_", 2000.f, 0.1f, 20000.f, 0.07f, 1);
    check("wood_heavy", "dyn_lightpoleb_18", 1200.f, 0.2f, 12000.f, 0.12f, 1);
    check("metal_pipes", "dyn_lightpole_01", 100.f, 0.5f, 2500.f, 0.25f, 1);
    check("metal_light", "dyn_trafficlightpole_a_ii_0", 100.f, 0.2f, 130.f, 0.2f, 1);
    check("metal_obstacle", "dyn_pedestrianbridge_supportpole_1", 1000.f, 0.2f, 1000.f, 0.2f, 0);
    check("wood_heavy", "dyn_lightpoleb_bracket_2", 1200.f, 0.2f, 1200.f, 0.2f, 0);
    check("metal_lightpole", NULL, 0.f, 0.003f, 0.f, 0.003f, 0);
    check("metal_sheet", "dyn_bistrochair_00", 100.0f, 0.25f, 100.0f, 0.25f, 0);
    check("silent_box", "dyn_bistroumbrella_00", 100.0f, 0.25f, 100.0f, 0.25f, 0);
    const char *const excluded[] = {"wood_electricpole_crossbar", "cardboard_box", "hay_bale",
        "hay_box", "rubber_cone", "metal_container", NULL};
    for (size_t i = 0; i < sizeof(excluded) / sizeof(*excluded); ++i) {
        check(excluded[i], NULL, 100.0f, 0.25f, 100.0f, 0.25f, 0);
    }
#if TEST_DOWNTOWN_MASS
    check_downtown("metal_lightpole", "dyn_streetlight_largepole_42", 500.f, 0.003f,
                   DOWNTOWN_VALUE(12130.f, 10695.f, 7681.5f, 4165.75f), 0.003f);
    check_downtown("metal_obstacle", "dyn_streetlight_largepole_13", 1000.f, 0.1f,
                   DOWNTOWN_VALUE(8260.f, 7390.f, 5563.f, 3431.5f), 0.1f);
    check_downtown("metal_lightpole", "dyn_ws_lamppost_01", 500.f, 0.003f,
                   DOWNTOWN_VALUE(12130.f, 10695.f, 7681.5f, 4165.75f), 0.003f);
    check_downtown("metal_trafficlightpole", "dyn_trafficlightpole_a_i_7", 1400.f, 0.01f,
                   DOWNTOWN_VALUE(11564.f, 10346.f, 7788.2f, 4804.1f), 0.01f);
    check_downtown("metal_obstacle", "dyn_trafficlightpole_a_i_1", 1000.f, 0.1f,
                   DOWNTOWN_VALUE(8260.f, 7390.f, 5563.f, 3431.5f), 0.1f);
    check_downtown("wood_heavy", "dyn_lightpoleb_18", 1200.f, 0.12f,
                   DOWNTOWN_VALUE(9912.f, 8868.f, 6675.6f, 4117.8f), 0.12f);
    check_downtown("wood_electricpole_new", "dyn_lightpoleb_18", 1500.f, 0.01f,
                   DOWNTOWN_VALUE(16390.f, 14585.f, 10794.5f, 6372.25f), TEST_REDUCED_GAINS ? 0.696f : 0.891f);
    check_downtown("wood_electricpole_new", "dyn_lightpole_18", 1500.f, 0.01f, 15000.f, 0.891f);
    check_downtown("metal_lightpole", "dyn_streetlight_largepole_base_1", 500.f, 0.003f, 12000.f, 0.003f);
    check_downtown("metal_lightpole", "dyn_streetlight_largepole_", 500.f, 0.003f, 12000.f, 0.003f);
    puts("PASS 10 Downtown pole model, mass and restitution cases");
#endif
    forget_road_pole_body(BODY);
    printf("PASS %d staged road weight cases and 26 source profile checks\n", 39 + 3 * TEST_TUNED_POLES);
}
''')
    binary = output / "uc35_fixture"
    tuned = int(args.tuned_poles)
    downtown = int(bool(args.downtown_mass or gains))
    subprocess.run(["cc", "-std=c11", "-O2", "-pthread", "-fno-strict-aliasing", "-ffp-contract=off",
                    f"-DTEST_TUNED_POLES={tuned}", f"-DTEST_DOWNTOWN_MASS={downtown}",
                    f"-DTEST_REDUCED_GAINS={gains}",
                    "-Wall", "-Wextra", "-Werror", str(source), "-o", str(binary)], check=True)
    subprocess.run([str(binary)], check=True)


if __name__ == "__main__":
    main()

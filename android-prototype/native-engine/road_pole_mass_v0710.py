"""Stage mass tuning for the four Downtown 2 pole models across tracks."""

import argparse
import json
from pathlib import Path

from contact_damage import PROJECT, sha
from nitro_boost import replace_file
from road_poles import insert_once
from uc35_weights import MOD_SHA, UNIT
from verify_generated import EXE_SHA

OPERATION = "downtown-pole-mass-v0710"
REDUCTION_OPERATION = "downtown-pole-mass-v0711"
MASS_ONLY_OPERATION = "downtown-pole-mass-v0712"
HALF_GAIN_OPERATION = "downtown-pole-mass-v0713"
BODY_SHA = "0ad618a2b12cb91b8bde235c89aed5deab212ebdc74a6184db2c0b3b83558f8d"
V0710_BODY_SHA = "6557574e47cb6b003e2ac8b1407176d62d7dda04bbfc1133e54a7329ff46114e"
V0711_BODY_SHA = "3bf0ecf68e5ca66543d47c766ab8985e0374edd29d974e282cce4ee73ff91098"
V0712_BODY_SHA = "0afc945dbef2726323f863cc025d51ef4f4d66044490ce79b481d306dfd6691d"
DAMAGE_SHA = "4f67c3c7c0539748bf5e4da9c05060f01ef90968068532af2e881c7eed44fbca"
PROFILES = (
    ("metal_lightpole", "dyn_streetlight_largepole_", 650, 15000, 12000),
    ("metal_obstacle", "dyn_streetlight_largepole_", 1300, 10000, 9000),
    ("metal_lightpole", "dyn_ws_lamppost_", 650, 15000, 12000),
    ("metal_trafficlightpole", "dyn_trafficlightpole_a_i_", 1820, 14000, 12600),
    ("metal_obstacle", "dyn_trafficlightpole_a_i_", 1300, 10000, 9000),
    ("wood_heavy", "dyn_lightpoleb_", 1560, 12000, 10800),
    ("wood_electricpole_new", "dyn_lightpoleb_", 1950, 20000, 15000),
)
HELPER_ANCHOR = "static double apply_uc35_weight("
MASS_ANCHOR = "    /* Compare storage precision so an unchanged UC 3.5 value stays stock. */\n"
MASS_HOOK = "    apply_downtown_pole_mass(type, model, mass, weight->mass);\n"
MASS_FORMULA = "        *mass = pre_mod_mass + 0.80f * (reference_mass - pre_mod_mass);\n"
GAIN_FACTOR = 0.70
MASS_GAIN_FACTOR = 0.49
HALF_MASS_GAIN_FACTOR = 0.245
RACING_STREETLIGHT_RESTITUTION = 0.66
PROFILE_HOOK = f"""    if (strcmp(type, "racing_streetlight") == 0) {{
        return {RACING_STREETLIGHT_RESTITUTION:.2f};
    }}
    if (apply_downtown_pole_mass(type, model, mass, weight->mass)
        && (float)weight->restitution > (float)stock_restitution) {{
        return stock_restitution + {GAIN_FACTOR:.2f} * (weight->restitution - stock_restitution);
    }}
"""
RESTITUTION_PROFILE = {
    "type": "wood_electricpole_new",
    "model_prefix": "dyn_lightpoleb_",
    "pre_mod_restitution": 0.01,
    "uc35_restitution": 0.99,
    "restitution": 0.696,
}


def mass_helper(*, reduced_gains=False, mass_gain=GAIN_FACTOR):
    table = "\n".join(
        f'        {{"{type_name}", "{model}", {previous}.0f}},'
        for type_name, model, previous, _, _ in PROFILES
    )
    result_type = "int" if reduced_gains else "void"
    unmatched = "return 0;" if reduced_gains else "return;"
    matched = "return 1;" if reduced_gains else "return;"
    default_result = "    return 0;\n" if reduced_gains else ""
    factor = f"{mass_gain:.3f}".removesuffix("0")
    formula = MASS_FORMULA.replace("0.80f", f"{factor}f") if reduced_gains else MASS_FORMULA
    return f"""static {result_type} apply_downtown_pole_mass(const char *type, const char *model, float *mass,
                                     float reference_mass) {{
    static const struct {{ const char *type; const char *prefix; float pre_mod_mass; }} profiles[] = {{
{table}
    }};
    if (!model) {unmatched}
    for (size_t i = 0; i < sizeof(profiles) / sizeof(*profiles); ++i) {{
        const char *prefix = profiles[i].prefix;
        if (strcmp(type, profiles[i].type) != 0 || !matches_numbered_model(model, prefix)
            || model[strlen(prefix)] == '\\0') continue;
        const float pre_mod_mass = profiles[i].pre_mod_mass;
{formula.rstrip()}
        {matched}
    }}
{default_result}}}

"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", type=Path)
    parser.add_argument("--backup", type=Path, required=True)
    inputs = {"0.7.10": BODY_SHA, "0.7.11": V0710_BODY_SHA, "0.7.12": V0711_BODY_SHA, "0.7.13": V0712_BODY_SHA}
    parser.add_argument("--version", choices=inputs, default="0.7.10")
    args = parser.parse_args()
    stage = args.stage.resolve()
    build = PROJECT / "android-prototype/build"
    if stage == build or not stage.is_relative_to(build):
        parser.error("stage must be below android-prototype/build")
    manifest_path = stage / "generated-manifest.json"
    body = stage / "generated" / UNIT
    if manifest_path.is_symlink() or body.resolve() != body:
        raise ValueError("Expected a regular manifest and generated body source")
    original = manifest_path.read_bytes()
    manifest = json.loads(original)
    operations = manifest["postprocessing"]
    if (manifest["exe"]["sha256"] != EXE_SHA or not operations
            or sha((stage / "generated/recomp_0043.c").read_bytes()) != DAMAGE_SHA):
        raise ValueError("Unexpected game or collision code")
    before = inputs[args.version]
    previous_stage = operations[-1]
    data = body.read_bytes()
    row, = (entry for entry in manifest["files"] if entry["path"] == body.name)
    if sha(data) != before or row["sha256"] != before or row["bytes"] != len(data):
        raise ValueError("Unexpected input pole mass source")
    operation = {
        "unit": UNIT,
        "before_sha256": before,
        "final_mass_site": "0x00591119",
    }
    mass_updates = {
        "0.7.12": (REDUCTION_OPERATION, MASS_ONLY_OPERATION, GAIN_FACTOR, 49, 100, "v0711_mass"),
        "0.7.13": (MASS_ONLY_OPERATION, HALF_GAIN_OPERATION, MASS_GAIN_FACTOR, 245, 1000, "v0712_mass"),
    }
    if args.version in mass_updates:
        previous_op, next_op, old_gain, numerator, denominator, previous_mass_key = mass_updates[args.version]
        gain_stage, = (entry for entry in operations if entry["operation"] == REDUCTION_OPERATION)
        if (previous_stage["operation"] != previous_op or previous_stage["unit"] != UNIT
                or previous_stage["after_sha256"] != before
                or gain_stage["restitution_profile"] != RESTITUTION_PROFILE
                or gain_stage["racing_streetlight_restitution"] != RACING_STREETLIGHT_RESTITUTION):
            raise ValueError("Unexpected input mass and restitution stage")
        source = data.decode()
        helper = mass_helper(reduced_gains=True, mass_gain=old_gain)
        if source.count(helper) != 1 or source.count(PROFILE_HOOK) != 1:
            raise ValueError("Unexpected input pole tuning anchors")
        mass_gain = numerator / denominator
        updated = source.replace(helper, mass_helper(reduced_gains=True, mass_gain=mass_gain), 1).encode()
        operation.update(
            operation=next_op, mass_gain_multiplier=mass_gain,
            mass_profiles=[
                dict(profile, **{previous_mass_key: profile["mass"]},
                     mass=profile["pre_mod_mass"]
                     + (profile["uc35_mass"] - profile["pre_mod_mass"]) * numerator / denominator)
                for profile in previous_stage["mass_profiles"]
            ],
        )
    elif args.version == "0.7.11":
        if (previous_stage["operation"] != OPERATION or previous_stage["unit"] != UNIT
                or previous_stage["after_sha256"] != V0710_BODY_SHA):
            raise ValueError("Expected the exact v0.7.10 pole mass stage")
        source = data.decode()
        if source.count(mass_helper()) != 1 or source.count(MASS_HOOK) != 1:
            raise ValueError("Unexpected v0.7.10 pole tuning anchors")
        updated = source.replace(mass_helper(), mass_helper(reduced_gains=True), 1)
        updated = updated.replace(MASS_HOOK, PROFILE_HOOK, 1).encode()
        operation.update(
            operation=REDUCTION_OPERATION, gain_multiplier=GAIN_FACTOR,
            mass_profiles=[
                dict(profile, v0710_mass=profile["mass"],
                     mass=profile["pre_mod_mass"] + (profile["uc35_mass"] - profile["pre_mod_mass"]) * 7 // 10)
                for profile in previous_stage["mass_profiles"]
            ],
            restitution_profile=RESTITUTION_PROFILE,
            racing_streetlight_restitution=RACING_STREETLIGHT_RESTITUTION,
        )
    else:
        if (previous_stage["operation"] != "road-pole-tuning-v079"
                or {edit["unit"]: edit["after_sha256"] for edit in previous_stage["units"]}
                != {UNIT: BODY_SHA, "recomp_0043.c": DAMAGE_SHA}):
            raise ValueError("Expected the exact v0.7.9 pole tuning stage")
        updated = insert_once(data.decode(), HELPER_ANCHOR, mass_helper(), before=True)
        updated = insert_once(updated, MASS_ANCHOR, MASS_HOOK, before=True).encode()
        operation.update(
            operation=OPERATION, source_mod_sha256=MOD_SHA, pre_mod_baseline="v0.7.4",
            mass_increase_factor=0.80,
            mass_profiles=[
                {"type": type_name, "model_prefix": model, "pre_mod_mass": previous, "uc35_mass": reference,
                 "v079_mass": current, "mass": previous + (reference - previous) * 4 // 5}
                for type_name, model, previous, reference, current in PROFILES
            ],
        )
    after = sha(updated)
    row.update(sha256=after, bytes=len(updated))
    operations.append(dict(operation, after_sha256=after))
    args.backup.mkdir(parents=True)
    (args.backup / manifest_path.name).write_bytes(original)
    (args.backup / body.name).write_bytes(data)
    replace_file(body, updated)
    replace_file(manifest_path, (json.dumps(manifest, indent=2) + "\n").encode())
    print(f"Staged pole mass tuning for v{args.version}")


if __name__ == "__main__":
    main()

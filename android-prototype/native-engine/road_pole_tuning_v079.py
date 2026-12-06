"""Stage the v0.7.9 tuning of identified dynamic road poles."""

import argparse
import json
from pathlib import Path

from contact_damage import PROJECT, sha
from nitro_boost import replace_file
from road_poles import SCALE_POLE_DAMAGE
from uc35_weights import UNIT as BODY_UNIT
from verify_generated import EXE_SHA

OPERATION = "road-pole-tuning-v079"
DAMAGE_UNIT = "recomp_0043.c"
PREVIOUS_BODY = "5f544d386ba6fa7e0d16e786eb4ffb7d815f193857b02cf59c656255215df519"
PREVIOUS_DAMAGE = "8f77ec88aef8cdaf11fa5016cf0760a64248a28295841f7950ebadfcac17f09c"
MASS_OVERRIDES = {
    "metal_lightpole": 12000,
    "wood_electricpole": 15000,
    "wood_electricpole_new": 15000,
    "wood_Desert_Electricpole": 15000,
}
STOCK = """    if (!weight) return stock_restitution;
    *mass = weight->mass;
    return weight->restitution;
"""
TUNED = """    if (weight) *mass = weight->mass;
    if (!pole) return weight ? weight->restitution : stock_restitution;
    if (strcmp(type, "metal_lightpole") == 0) {
        *mass = 12000.0f;
    } else if (strcmp(type, "wood_electricpole") == 0
               || strcmp(type, "wood_electricpole_new") == 0
               || strcmp(type, "wood_Desert_Electricpole") == 0) {
        *mass = 15000.0f;
    } else {
        *mass *= 0.90f;
    }
    if (!weight) return stock_restitution;
    /* Compare storage precision so an unchanged UC 3.5 value stays stock. */
    if ((float)weight->restitution != (float)stock_restitution) {
        return weight->restitution * 0.90;
    }
    return weight->restitution;
"""
TUNED_DAMAGE = SCALE_POLE_DAMAGE.replace("1.3", "1.17")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", type=Path)
    parser.add_argument("--backup", type=Path, required=True)
    args = parser.parse_args()
    stage = args.stage.resolve()
    build = PROJECT / "android-prototype/build"
    if stage == build or not stage.is_relative_to(build):
        parser.error("stage must be an existing generated source stage below android-prototype/build")
    manifest_path = stage / "generated-manifest.json"
    if manifest_path.is_symlink():
        raise ValueError("The generated manifest must be a regular path")

    original = manifest_path.read_bytes()
    manifest = json.loads(original)
    operations = manifest["postprocessing"]
    if (manifest["exe"]["sha256"] != EXE_SHA
            or not operations or operations[-1]["operation"] != "opponent-balance-v078"):
        raise ValueError("Expected the completed v0.7.8 source stage")
    weight, = (row for row in operations if row["operation"] == "road-weights-uc35-v075")
    pole, = (row for row in operations if row["operation"] == "road-poles-v074")
    damage_chain, = (row for row in pole["units"] if row["unit"] == DAMAGE_UNIT)
    if weight["after_sha256"] != PREVIOUS_BODY or damage_chain["after_sha256"] != PREVIOUS_DAMAGE:
        raise ValueError("Unexpected v0.7.8 pole source history")

    updates = []
    edits = []
    for unit, before, old_block, new_block in (
        (BODY_UNIT, PREVIOUS_BODY, STOCK, TUNED),
        (DAMAGE_UNIT, PREVIOUS_DAMAGE, SCALE_POLE_DAMAGE, TUNED_DAMAGE),
    ):
        path = stage / "generated" / unit
        if path.resolve() != path:
            raise ValueError(f"Expected a regular source path: {unit}")
        source = path.read_bytes()
        row, = (entry for entry in manifest["files"] if entry["path"] == unit)
        if row["sha256"] != before or row["bytes"] != len(source) or sha(source) != before:
            raise ValueError(f"Unexpected v0.7.8 source: {unit}")
        text = source.decode()
        if text.count(old_block) != 1:
            raise ValueError(f"Expected exactly one tuning block: {unit}")
        updated = text.replace(old_block, new_block, 1).encode()
        after = sha(updated)
        row.update(sha256=after, bytes=len(updated))
        edits.append({"unit": unit, "before_sha256": before, "after_sha256": after})
        updates.append((path, source, updated))

    args.backup.mkdir(parents=True)
    (args.backup / manifest_path.name).write_bytes(original)
    for path, source, _ in updates:
        (args.backup / path.name).write_bytes(source)
    operations.append({
        "operation": OPERATION, "units": edits, "final_mass_site": "0x00591119",
        "other_effective_mass_multiplier": 0.90, "mass_overrides": MASS_OVERRIDES,
        "changed_restitution_multiplier": 0.90,
        "accepted_vehicle_damage_multiplier": 1.17,
    })
    for path, _, updated in updates:
        replace_file(path, updated)
    replace_file(manifest_path, (json.dumps(manifest, indent=2) + "\n").encode())
    print("Staged v0.7.9 road-pole mass, prior restitution and contact damage tuning")


if __name__ == "__main__":
    main()

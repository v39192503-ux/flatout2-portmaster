"""Stage Ultimate Carnage mass, suspension and player deformation on v0.7.14."""

import argparse
import json
from pathlib import Path

from contact_damage import PROJECT
from stage_uc_physics import stage_sources
import uc_collision
import uc_environment_variant2 as variant

OPERATION = "stock-uc-vehicles-v0715"
BASE_MANIFEST_SHA256 = "c9f5693f2ac9bb850debcddf4a1102949c4e6bcc28cab465401e6f150aa19ae8"
PROFILE = {
    "reference": "Stock FlatOut Ultimate Carnage player and AI car records",
    "matched_models": {"player": 45, "ai": 31},
    "changed_models": {"player": 40, "ai": 31},
    "body": ["Mass", "CenterOfMass"],
    "shared_suspension_fields": 32,
    "uc_only_suspension_fields": [
        "CompressionToleranceSpeed", "CompressionMaxCorrection", "DecompressionSpeed"],
    "player_visual_damage": uc_collision.VISUAL_SETTINGS,
    "player_contact_damage_multiplier": 0.70,
    "track_object_variant": {
        "variant": 2,
        "fraction_of_stock_uc_delta": variant.MIX,
        "variant_bed_sha256": variant.VARIANT_BED_SHA256,
        "variant_bfs_sha256": variant.VARIANT_BFS_SHA256,
        "stock_uc_bed_sha256": variant.STOCK_UC_BED_SHA256,
        "mass_changes": len(variant.MASS),
        "restitution_changes": len(variant.RESTITUTION),
        "racing_streetlight_wakeup": variant.blend(*variant.STREETLIGHT_WAKEUP),
    },
}


def main():
    from uc_vehicle_mass import update_vehicle_mass
    from uc_vehicle_suspension import update_vehicle_suspension

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", type=Path)
    parser.add_argument("--backup", type=Path, required=True)
    args = parser.parse_args()
    build = PROJECT / "android-prototype/build"
    stage, backup = args.stage.resolve(), args.backup.resolve()
    if any(path == build or not path.is_relative_to(build) for path in (stage, backup)):
        parser.error("stage and new backup must be below android-prototype/build")
    edits = stage_sources(stage, backup, {
        uc_collision.UNIT: uc_collision.update_player_collision,
        "recomp_0076.c": update_vehicle_mass,
        "recomp_0077.c": update_vehicle_suspension,
        **{unit: (lambda source, name=unit: variant.update_unit(name, source)) for unit in variant.INPUTS},
    }, PROFILE, operation=OPERATION, baseline="v0.7.14", base_manifest_sha256=BASE_MANIFEST_SHA256)
    print(json.dumps(edits, indent=2))


if __name__ == "__main__":
    main()

"""Stage stock Ultimate Carnage environment and AI damage in the v0.7.13 guest."""

import argparse
import json
from pathlib import Path

from contact_damage import PROJECT, sha
from nitro_boost import replace_file
from uc_ai_durability import PAIRS, UC_DB_SHA256, UC_ZOOM_DB_SHA256, update_ai_durability
import uc_collision
from uc_stock_environment import INPUTS as ENVIRONMENT_INPUTS, update_unit as update_environment

OPERATION = "stock-uc-physics-v0714"
BASE_MANIFEST_SHA256 = "1fed3ec35aa24559af163af2fcb5edf158aaaa315f7b095477a68835ea62d800"
COLLISION_PROFILE = {
    "contact_damage": {"site": "0x00426F11", "player_multiplier": 0.70,
                       "ai_multiplier": 1.0, "pole_multiplier": 1.0},
    "ai_visual_damage": uc_collision.VISUAL_SETTINGS,
}
PROFILE = dict(COLLISION_PROFILE,
    ai_durability={
        "site": "0x00439B1C", "owner_type": 4,
        "matched_cars": len(PAIRS), "changed_cars": sum(stock != uc for _, stock, uc in PAIRS.values()),
        "uc_database_sha256": [UC_DB_SHA256, UC_ZOOM_DB_SHA256],
    },
    environment={
        "reference": "Stock FlatOut Ultimate Carnage",
        "objects_sha256": "d4754491009999bc4f2e7372827ae34cd788ee8cd670c63d97a2646ea06ae683",
        "surfaces_sha256": "53c1b55ca7842ff1190c6b47c5f27c7c98e8eb1f3cf5e82725bee51dfe63363e",
        "uc35_tuning_replaced": True,
        "mass_overrides": 9, "explosion_force_overrides": 5, "bonus_rate_overrides": 2,
        "gate_profile": "default", "crane_wakeup_threshold": 8,
    },
)


def stage_sources(stage, backup, transforms, profile, *, operation=OPERATION,
                  baseline="v0.7.13", base_manifest_sha256=BASE_MANIFEST_SHA256):
    manifest_path = stage / "generated-manifest.json"
    if manifest_path.resolve() != manifest_path:
        raise ValueError("The generated manifest must be a regular path")
    original_manifest = manifest_path.read_bytes()
    if sha(original_manifest) != base_manifest_sha256:
        raise ValueError(f"Expected the exact {baseline} generated manifest")
    manifest = json.loads(original_manifest)
    updates = []
    edits = []
    for unit, transform in sorted(transforms.items()):
        path = stage / "generated" / unit
        if path.resolve() != path:
            raise ValueError(f"Expected a regular source path: {unit}")
        original = path.read_bytes()
        row, = (entry for entry in manifest["files"] if entry["path"] == unit)
        before = sha(original)
        if row["sha256"] != before or row["bytes"] != len(original):
            raise ValueError(f"Source differs from the {baseline} manifest: {unit}")
        updated = transform(original.decode()).encode()
        after = sha(updated)
        if after == before:
            raise ValueError(f"Expected a modified source unit: {unit}")
        row.update(sha256=after, bytes=len(updated))
        edits.append({"unit": unit, "before_sha256": before, "after_sha256": after})
        updates.append((path, original, updated))

    manifest["postprocessing"].append({"operation": operation, "units": edits, "profile": profile})
    modified_manifest = (json.dumps(manifest, indent=2) + "\n").encode()
    backup.mkdir(parents=True)
    (backup / manifest_path.name).write_bytes(original_manifest)
    for path, original, _ in updates:
        (backup / path.name).write_bytes(original)

    written = []
    try:
        for path, original, updated in updates:
            written.append((path, original))
            replace_file(path, updated)
        replace_file(manifest_path, modified_manifest)
    except BaseException:
        replace_file(manifest_path, original_manifest)
        for path, original in reversed(written):
            replace_file(path, original)
        raise
    return edits


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", type=Path)
    parser.add_argument("--backup", type=Path, required=True)
    args = parser.parse_args()
    build = PROJECT / "android-prototype/build"
    stage, backup = args.stage.resolve(), args.backup.resolve()
    if any(path == build or not path.is_relative_to(build) for path in (stage, backup)):
        parser.error("stage and new backup must be below android-prototype/build")
    units = stage_sources(stage, backup, {
        uc_collision.UNIT: uc_collision.update_collision,
        "recomp_0076.c": update_ai_durability,
        **{unit: (lambda source, name=unit: update_environment(name, source)) for unit in ENVIRONMENT_INPUTS},
    }, PROFILE)
    print(json.dumps(units, indent=2))


if __name__ == "__main__":
    main()

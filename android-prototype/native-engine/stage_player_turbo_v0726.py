"""Set the existing player-only TurboAcceleration addition to 0.03."""

import argparse
import json
from pathlib import Path

from contact_damage import PROJECT
from stage_uc_physics import stage_sources

BASE_MANIFEST_SHA256 = "dee098425b2fdfcf7a0eae6fbe1aa0a5e2ac038747b69f074e47dcb74568a9c6"
OPERATION = "player-turbo-v0726"
PROFILE = {"site": "0x0044184F", "field": "TurboAcceleration", "owner_type": 1,
           "before": 0.05, "addition": 0.03}


def update(source):
    original = "        *turbo += 0.05f;\n"
    if source.count(original) != 1:
        raise ValueError("Expected the existing player TurboAcceleration addition")
    return source.replace(original, "        *turbo += 0.03f;\n", 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", type=Path)
    parser.add_argument("--backup", required=True, type=Path)
    args = parser.parse_args()
    build = (PROJECT / "android-prototype/build").resolve()
    stage, backup = args.stage.resolve(), args.backup.resolve()
    if any(path == build or not path.is_relative_to(build) for path in (stage, backup)):
        parser.error("stage and recovery must be below android-prototype/build")
    if stage == build / "v072-damage/source-v072" or backup.is_relative_to(stage):
        parser.error("use a separate stage and recovery directory")
    edits = stage_sources(stage, backup, {"recomp_0087.c": update}, PROFILE,
                          operation=OPERATION, baseline="v0.7.26 durability grades",
                          base_manifest_sha256=BASE_MANIFEST_SHA256)
    print(json.dumps(edits, indent=2))


if __name__ == "__main__":
    main()

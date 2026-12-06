"""Stage compatible UC handling and lower impact thresholds on v0.7.15."""

import argparse
import json
from pathlib import Path

from contact_damage import PROJECT
from impact_thresholds_v0716 import PROFILE as IMPACT_PROFILE, TRANSFORMS as IMPACT_TRANSFORMS
from stage_uc_physics import stage_sources
from uc_vehicle_tuning import transforms_and_profile

OPERATION = "stock-uc-tuning-and-impact-v0716"
BASE_MANIFEST_SHA256 = "1a6309e8b0e3842570a34ac7b7b42271ecf1f304882d92a0fa8c08385d6b11f5"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", type=Path)
    parser.add_argument("--backup", required=True, type=Path)
    args = parser.parse_args()
    build = PROJECT / "android-prototype/build"
    stage, backup = args.stage.resolve(), args.backup.resolve()
    if any(path == build or not path.is_relative_to(build) for path in (stage, backup)):
        parser.error("stage and new backup must be below android-prototype/build")
    tuning, profile = transforms_and_profile()
    if tuning.keys() & IMPACT_TRANSFORMS.keys():
        raise ValueError("Unexpected overlap in generated source transformations")
    edits = stage_sources(stage, backup, tuning | IMPACT_TRANSFORMS,
                          {"vehicle_tuning": profile, "impact_thresholds": IMPACT_PROFILE},
                          operation=OPERATION, baseline="v0.7.15",
                          base_manifest_sha256=BASE_MANIFEST_SHA256)
    print(json.dumps(edits, indent=2))


if __name__ == "__main__":
    main()

"""Stage Ray, Frank and player turbo tuning on v0.7.17."""

import argparse
import json
from pathlib import Path

from contact_damage import PROJECT
from opponent_balance import SITE, UNIT
from stage_ai_driving import ANCHOR, OFFSETS, word
from stage_uc_physics import stage_sources


OPERATION = "turbo-tuning-v0718"
BASE_MANIFEST_SHA256 = "5114f5b12e0c61253347e9152bdf6de4e144bd74b7be40854e65f35d45d2a323"
CHANGES = {6: (0.0, 0.15), 7: (0.50, 0.40)}
ENGINE_UNIT = "recomp_0087.c"
PLAYER_TURBO_ADDITION = 0.05
PLAYER_ANCHOR = (
    "    MEM32(ebp + 0x27C) = edx; /* 0x0044184F: mov dword ptr [ebp + 0x27c], edx */\n"
)
PROFILE = {
    "site": SITE,
    "field": "DefaultTurbo",
    "classes": [0, 1, 2],
    "changes": {str(driver): {"before": before, "after": after}
                for driver, (before, after) in CHANGES.items()},
    "player": {
        "site": "0x0044184F",
        "field": "TurboAcceleration",
        "owner_type": 1,
        "addition": PLAYER_TURBO_ADDITION,
    },
}


def turbo_code():
    target = f"MEM32(esi + 0x{OFFSETS['DefaultTurbo']:X}u)"
    lines = [
        "    /* Adjust the named driver's baseline turbo in the three regular classes. */",
        "    if (MEM32(esi + 0x97Cu) < 3u) {",
        "        switch (MEM32(esi + 0x978u)) {",
    ]
    for driver, (before, after) in CHANGES.items():
        lines.extend([
            f"        case {driver}u:",
            f"            if ({target} == 0x{word(before):08X}u)",
            f"                {target} = 0x{word(after):08X}u;",
            "            break;",
        ])
    lines.extend(["        }", "    }"])
    return "\n".join(lines) + "\n"


def update_profile_loader(source):
    if source.count(ANCHOR) != 1:
        raise ValueError("Expected a single opponent profile loader tail")
    return source.replace(ANCHOR, turbo_code() + ANCHOR, 1)


def player_turbo_code():
    return (
        "    /* Apply the player-only addition after stock engine interpolation. */\n"
        "    if (esi && MEM32(esi + 0x36Cu) == 1u) {\n"
        "        float *turbo = (float *)ADDR(ebp + 0x27Cu);\n"
        f"        *turbo += {PLAYER_TURBO_ADDITION}f;\n"
        "    }\n"
    )


def update_engine(source):
    if source.count(PLAYER_ANCHOR) != 1:
        raise ValueError("Expected a single per-vehicle TurboAcceleration store")
    return source.replace(PLAYER_ANCHOR, PLAYER_ANCHOR + player_turbo_code(), 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", type=Path)
    parser.add_argument("--backup", type=Path, required=True)
    args = parser.parse_args()
    build = PROJECT / "android-prototype/build"
    stage, backup = args.stage.resolve(), args.backup.resolve()
    if any(path == build or not path.is_relative_to(build) for path in (stage, backup)):
        parser.error("stage and new backup must be below android-prototype/build")
    transforms = {UNIT: update_profile_loader, ENGINE_UNIT: update_engine}
    edits = stage_sources(stage, backup, transforms, PROFILE,
                          operation=OPERATION, baseline="v0.7.17",
                          base_manifest_sha256=BASE_MANIFEST_SHA256)
    print(json.dumps(edits, indent=2))


if __name__ == "__main__":
    main()

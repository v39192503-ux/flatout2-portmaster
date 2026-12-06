"""Use the stock UC collision-damage settings for AI in the v0.7.13 guest."""

from contact_damage import SCALE_DAMAGE, sha
from road_pole_tuning_v079 import TUNED_DAMAGE

UNIT = "recomp_0043.c"
BEFORE_SHA256 = "4f67c3c7c0539748bf5e4da9c05060f01ef90968068532af2e881c7eed44fbca"
V0714_SHA256 = "aa6d410888d4412e37bd3e0e9cd5fd63276f347e099fe7839d99457ed96e6f5e"
VISUAL_SETTINGS = {
    "race": {"scale": 4.9, "car_durability": 0.10, "object_durability": 0.10,
             "environment_durability": 0.50},
    "derby": {"scale": 4.9, "car_durability": 0.15, "object_durability": 0.10,
              "environment_durability": 0.90},
}
AI_VISUAL_OWNER = """    /* Keep the stock guest formulas and select the UC coefficients for opponents. */
    const uint32_t damage_owner = MEM32(ebp + 0x463C);
    const int uc_ai_damage = damage_owner && MEM32(damage_owner + 0x36C) == 4
        && MEM32(damage_owner + 0x33C) == ebp;
"""
VEHICLE_VISUAL_OWNER = """    /* Select the UC coefficients for the local player and AI opponents. */
    const uint32_t damage_owner = MEM32(ebp + 0x463C);
    const uint32_t damage_role = damage_owner ? MEM32(damage_owner + 0x36C) : 0;
    const int uc_vehicle_damage = (damage_role == 1 || damage_role == 4)
        && MEM32(damage_owner + 0x33C) == ebp;
"""


def update_collision(source):
    if sha(source.encode()) != BEFORE_SHA256:
        raise ValueError("Unexpected v0.7.13 collision source")

    def replace_once(old, new):
        nonlocal source
        if source.count(old) != 1:
            raise ValueError(f"Unexpected collision anchor: {old}")
        source = source.replace(old, new, 1)

    replace_once("extern int is_road_pole_body(uint32_t body);\n", "")
    old_multiplier = "        _st[0] *= local_player ? 0.7 : 1.5;\n"
    replace_once(SCALE_DAMAGE.replace(old_multiplier, old_multiplier + TUNED_DAMAGE),
                 SCALE_DAMAGE.replace(old_multiplier, "        if (local_player) _st[0] *= 0.7;\n"))
    anchor = "    MEM32(esp + 0x10) = ecx; /* 0x00426951: mov dword ptr [esp + 0x10], ecx */\n"
    replace_once(anchor, anchor + AI_VISUAL_OWNER + "    const int derby_damage = edx == 0x008DAC20u;\n")
    for offset, site, setting in (
        ("0x8", "0x00426961", "car_durability"),
        ("0xC", "0x00426979", "object_durability"),
        ("0x10", "0x0042698D", "environment_durability"),
        ("0x4", "0x0042696E", "scale"),
        ("0x4", "0x00426982", "scale"),
        ("0x4", "0x00426996", "scale"),
    ):
        race, derby = (VISUAL_SETTINGS[mode][setting] for mode in ("race", "derby"))
        value = f"{race}f" if race == derby else f"(derby_damage ? {derby}f : {race}f)"
        stock_value = f"*(float*)ADDR(edx + {offset})"
        old = f"    _st[0] *= (double){stock_value}; /* {site}:"
        new = f"    _st[0] *= (double)(uc_ai_damage ? {value} : {stock_value}); /* {site}:"
        replace_once(old, new)
    return source


def update_player_collision(source):
    """Extend the deformation coefficients to the player with the same damage discount."""
    if sha(source.encode()) != V0714_SHA256:
        raise ValueError("Unexpected v0.7.14 collision source")
    if source.count(AI_VISUAL_OWNER) != 1 or source.count("uc_ai_damage ?") != 6:
        raise ValueError("Unexpected v0.7.14 visual damage sites")
    return source.replace(AI_VISUAL_OWNER, VEHICLE_VISUAL_OWNER, 1).replace(
        "uc_ai_damage ?", "uc_vehicle_damage ?")

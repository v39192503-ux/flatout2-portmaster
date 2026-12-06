"""Select shared UC tuning in the stock FlatOut 2 vehicle loader."""

from uc_vehicle_tuning_data import HASHES, records


# Raw loader destinations before interpolation. Pair and gear words are
# in database order. Differential curves are resolved values, not PDB indexes.
ENGINE = {
    name: (0x8DB5B0 + 8 * index, 2)
    for index, name in enumerate((
        "PeakPowerRpm", "PeakPower", "PeakTorqueRpm", "PeakTorque", "RedLineRpm",
        "RpmLimit", "ZeroPowerRpm", "IdleRpm", "NitroStorage", "NitroAcceleration",
        "TurboAcceleration", "InertiaEngine", "EngineFriction",
    ))
}
GEARBOX = {
    "GearR": (0x8DB510, 4),
    **{f"Gear{gear}": (0x8DB510 + 16 * gear, 4) for gear in range(1, 7)},
    "NumGears": (0x8DB580, 1),
    "EndRatio": (0x8DB584, 2),
    "ClutchEngageTime": (0x8DB58C, 2),
    "ClutchReleaseTime": (0x8DB594, 2),
    "ClutchTorque": (0x8DB59C, 2),
}
TIRES = {
    "FrontRadius": (0x8DB358, 1),
    "FrontWidth": (0x8DB35C, 1),
    "FrontMass": (0x8DB360, 1),
    "RearRadius": (0x8DB36C, 1),
    "RearWidth": (0x8DB370, 1),
    "RearMass": (0x8DB374, 1),
    "PneumaticTrail": (0x8DB388, 1),
    "OptimalSlipAngle": (0x8DB394, 1),
    "XFriction": (0x8DB3A0, 2),
    "ZFriction": (0x8DB3A8, 2),
}
BODY = {
    "ArcadeBrakePower": (0x8DB490, 2),
    "TireTurnAngleIn": (0x8DB4E0, 1),
    "TireTurnAngleOut": (0x8DB4E4, 1),
    "BrakeBalance": (0x8DB4E8, 2),
    "BrakeTorque": (0x8DB4F0, 2),
    "HandBrakeTorque": (0x8DB4F8, 2),
    "FrontTraction": (0x8DB500, 1),
    "RearTraction": (0x8DB504, 1),
}
OTHER_BODY_FIELDS = {
    "AeroDragLoc", "DownforceConst", "SuspensionBalance", "SlideControlBalance",
    "SlideControlFrontReduction", "SlideControlRearReduction",
}


def differential(base):
    return {
        "MaxTorque": (base, 1),
        "Inertia": (base + 4, 1),
        "Throttle.Value": (base + 8, 11),
        "Brake.Value": (base + 0x34, 11),
        "Speed.Value": (base + 0x60, 21),
    }


FIELDS = {
    "Engine": ENGINE, "Gearbox": GEARBOX, "Tires": TIRES, "Body": BODY,
    "FrontDifferential": differential(0x6D69D8),
    "RearDifferential": differential(0x6D6920),
}

# At every site the descriptor belongs to a live vehicle. Three index-only
# stock queries keep using the original entry point.
LOAD_SITES = {
    "recomp_0076.c": {0x439B0D: "edi"},
    "recomp_0077.c": {0x439EB7: "edi", 0x43A0F7: "edi"},
    "recomp_0078.c": {0x43AABE: "edi"},
    "recomp_0085.c": {0x44052D: "ecx"},
    "recomp_0087.c": {0x441825: "esi", 0x441CBE: "ecx"},
}
LOADER = "recomp_0106.c"
LOADER_DECLARATION = "void sub_00454C60(void) {\n"
LOADER_RETURN = "L_00455E3D:\n"
DECLARE_CALL = '''\
void fo2_load_uc_vehicle(uint32_t owner);
#define FO2_LOAD_UC_VEHICLE() fo2_load_uc_vehicle(tuning_owner)
#define NFS_FPD_FO2_LOAD_UC_VEHICLE NFS_FPD_sub_00454C60
#define FO2_LOAD_VEHICLE(owner) do { \\
    const uint32_t tuning_owner = (owner); \\
    RECOMP_CALL(FO2_LOAD_UC_VEHICLE); \\
} while (0)
'''


def word_changes():
    """Return ordered and fully validated per-owner edits to loader scratch."""
    result = []
    for index, role, stock, target in records():
        words = {}
        for part, fields in stock.items():
            for name, (kind, source) in fields.items():
                if part == "Body" and name in OTHER_BODY_FIELDS:
                    continue
                address, size = FIELDS[part][name]
                target_kind, replacement = target[part][name]
                if kind != target_kind or len(source) != size or len(replacement) != size:
                    raise ValueError(f"Unexpected vehicle field shape: {part}.{name}")
                for lane, (before, after) in enumerate(zip(source, replacement)):
                    word = address + lane * 4
                    if word in words:
                        raise ValueError(f"Overlapping vehicle fields at {word:#x}")
                    words[word] = before, after
        if words:
            result.append((index, role, sorted(words.items())))
    return result


def injection_code(rows):
    # Stock repopulates these scratch records before every interpolation and
    # consumption. Apply complete stock-matching fields at the last loader
    # label, after its final guest call and backedge.
    lines = [
        "static void fo2_apply_uc_vehicle(uint32_t owner, uint32_t model)",
        "{",
        "    static const struct { uint32_t address, stock, uc; } edits[] = {",
    ]
    for _, _, words in rows:
        for address, (stock, uc) in words:
            lines.append(f"        {{0x{address:08X}u, 0x{stock:08X}u, 0x{uc:08X}u}},")
    lines += [
        "    };",
        "    static const struct { uint16_t model, role, first, count; } profiles[] = {",
    ]
    first = 0
    for index, role, words in rows:
        lines.append(f"        {{{index}u, {role}u, {first}u, {len(words)}u}},")
        first += len(words)
    if first > 0xFFFF:
        raise ValueError("Vehicle edit table exceeds its index type")
    lines.extend("""\
    };
    if (!owner || model != MEM32(owner + 0x340u))
        return;
    const uint32_t role = MEM32(owner + 0x36Cu);
    for (unsigned row = 0; row < sizeof(profiles) / sizeof(profiles[0]); ++row) {
        if (profiles[row].model != model || profiles[row].role != role)
            continue;
        const unsigned first = profiles[row].first;
        const unsigned limit = first + profiles[row].count;
        for (unsigned i = first; i < limit; ++i) {
            if (MEM32(edits[i].address) != edits[i].stock)
                return;
        }
        for (unsigned i = first; i < limit; ++i)
            MEM32(edits[i].address) = edits[i].uc;
        return;
    }
}
""".splitlines())
    return "\n".join(lines) + "\n"


def replace_once(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f"Unexpected generated site: {old.strip()}")
    return source.replace(old, new, 1)


def update_calls(source, sites):
    source = replace_once(source, '#include <string.h>\n',
                          '#include <string.h>\n\n' + DECLARE_CALL)
    for address, owner in sites.items():
        comment = f" /* 0x{address:08X}: call 0x454c60 */\n"
        source = replace_once(source, "    RECOMP_CALL(sub_00454C60);" + comment,
                              f"    FO2_LOAD_VEHICLE({owner});" + comment)
    return source


def update_loader(source, rows):
    # Keep the unparameterized dispatch entry for stock callers.
    source = replace_once(source, LOADER_DECLARATION, injection_code(rows) + "\n"
                          "void fo2_load_uc_vehicle(uint32_t owner);\n\n"
                          "void sub_00454C60(void) { fo2_load_uc_vehicle(0); }\n\n"
                          "void fo2_load_uc_vehicle(uint32_t owner) {\n")
    return replace_once(source, LOADER_RETURN, LOADER_RETURN +
                        "    fo2_apply_uc_vehicle(owner, MEM32(MEM32(ebp + 8) + 0x4C));\n")


def transforms_and_profile():
    rows = word_changes()
    transforms = {
        unit: (lambda source, sites=sites: update_calls(source, sites))
        for unit, sites in LOAD_SITES.items()
    }
    transforms[LOADER] = lambda source: update_loader(source, rows)
    profile = {
        "database_sha256": HASHES,
        "fields": {part: list(fields) for part, fields in FIELDS.items()},
        "changed_models": {name: sum(role == value for _, role, _ in rows)
                           for name, value in (("player", 1), ("ai", 4))},
        "stock_vehicle_loader": "0x00454C60",
        "player_nitro_multiplier": 1.30,
    }
    return transforms, profile

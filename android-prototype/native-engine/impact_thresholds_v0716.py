"""Lower hit-grade and Points Derby damage thresholds by 1.5 percent.

Transforms only the exact v0.7.15 generated units. The score conversion scales
its input before the existing offset and division, so every cumulative damage
boundary, including the offset, is multiplied by 0.985. No game memory is
modified by this adjustment and wreck, placement and cash awards stay intact.
"""
from hashlib import sha256

FACTOR = 0.985
PROFILE = {
    "threshold_factor": FACTOR,
    "grade_thresholds_original": [9, 17, 30],
    "grade_thresholds_adjusted": [8.865, 16.745, 29.55],
    "points_derby_damage_formula": "max(0, ceil((damage_percent / 0.985 - 1) / 3))",
    "points_derby_offset_and_divisor": [1, 3],
}
INPUT_SHA256 = {
    "recomp_0149.c": "8fcf51841a2fb6c2afd3c90d06c7abfdddd4a1c7c92d7fee2fd779dda959e59e",
    "recomp_0175.c": "3919a45cd4933e3689f6c4145040c0ef559f51d27e6767b5d5ec3a088354d948",
}


def _check(source, unit):
    if sha256(source.encode("utf-8")).hexdigest() != INPUT_SHA256[unit]:
        raise ValueError("Unexpected v0.7.15 source: " + unit)


def update_grades(source):
    _check(source, "recomp_0149.c")
    for address, instruction in (("6970F0", "0046DEB6"),
                                 ("6970F8", "0046DEC7"),
                                 ("6970F4", "0046DEDD")):
        before = f'_fpu_cmp = FPU_CMP(_st[0], (double)*(float*)ADDR(0x{address})); /* 0x{instruction}:'
        after = f'_fpu_cmp = FPU_CMP(_st[0], (double)*(float*)ADDR(0x{address}) * 0.985); /* 0x{instruction}:'
        if source.count(before) != 7:
            raise ValueError("Unexpected grade comparisons at " + instruction)
        source = source.replace(before, after)
    return source


def update_derby(source):
    _check(source, "recomp_0175.c")
    before = '    fp_push(*(float*)&MEM32(eax + 0x2C)); /* 0x0047AFC1: fld dword ptr [eax + 0x2c] */\n'
    after = before + '    _st[0] /= 0.985; /* Scale scoring input only; preserve offset and divisor. */\n'
    if source.count(before) != 1:
        raise ValueError("Unexpected Points Derby score conversion")
    return source.replace(before, after)


TRANSFORMS = {"recomp_0149.c": update_grades, "recomp_0175.c": update_derby}

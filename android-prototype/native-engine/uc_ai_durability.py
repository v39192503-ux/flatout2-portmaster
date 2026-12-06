"""Patch the audited vehicle loader with exact UC AI durability pairs.

This is a pure source transform; the caller owns staging, manifest updates and
input provenance. Pairs are IEEE-754 words from the local PDB databases. Car
indices come from FlatOut2.Cars.Car in the FlatOut 2 PDB, not career class.
"""
from hashlib import sha256

INPUT_SHA256 = "6dd88893dd6f2917643d7c2d57c21c58ae7bd8a4e7d3c2ac632aebb863ccbb46"
FO2_DB_SHA256 = "8cb91fd5f709aa082847e5821b239648ef636aea7805cb5cc897db71dbd503d2"
UC_DB_SHA256 = "c53f135909b437b5d27cc6fb1f696c59e83c0d4c785cf7aeea0aff889910f54e"
UC_ZOOM_DB_SHA256 = "36fae3a717f1f97f8fa8e2d8119fd7e7b7e58a1ad5fb7c9abb94d3bf8f7b7720"

# index: (car name, stock pair words, UC AI pair words). Professional matched
# entries are included to document the verified identity, but need no writes.
PAIRS = {
    0: ('Car02', (0x3F266666, 0x3F400000), (0x3EA66666, 0x3EC00000)),
    1: ('Car06', (0x3F2E147B, 0x3F47AE14), (0x3EAE147B, 0x3EC7AE14)),
    2: ('Car23', (0x3F333333, 0x3F4CCCCD), (0x3EB33333, 0x3ECCCCCD)),
    3: ('Car13', (0x3F2E147B, 0x3F47AE14), (0x3EAE147B, 0x3EC7AE14)),
    4: ('Car20', (0x3F333333, 0x3F4CCCCD), (0x3EB33333, 0x3ECCCCCD)),
    5: ('Car08', (0x3F333333, 0x3F4CCCCD), (0x3EB33333, 0x3ECCCCCD)),
    6: ('Car14', (0x3F2E147B, 0x3F47AE14), (0x3EAE147B, 0x3EC7AE14)),
    7: ('Car17', (0x3F266666, 0x3F400000), (0x3EA66666, 0x3EC00000)),
    8: ('Car18Bonus', (0x3F333333, 0x3F4CCCCD), (0x3EB33333, 0x3ECCCCCD)),
    9: ('Car01', (0x3F0CCCCD, 0x3F333333), (0x3ED1EB85, 0x3F066666)),
    10: ('Car03', (0x3F19999A, 0x3F400000), (0x3EE66666, 0x3F100000)),
    11: ('Car05', (0x3F1C28F6, 0x3F428F5C), (0x3EEA7EFA, 0x3F11EB85)),
    12: ('Car19', (0x3F266666, 0x3F4CCCCD), (0x3EF9DB23, 0x3F19999A)),
    13: ('Car04', (0x3F1EB852, 0x3F451EB8), (0x3EEE147B, 0x3F13F7CF)),
    14: ('Car07', (0x3F147AE1, 0x3F3AE148), (0x3EDEB852, 0x3F0C49BA)),
    15: ('Car33', (0x3F0CCCCD, 0x3F333333), (0x3ED374BC, 0x3F066666)),
    16: ('Car16', (0x3F2147AE, 0x3F47AE14), (0x3EF22D0E, 0x3F15C28F)),
    17: ('Car24', (0x3F266666, 0x3F4CCCCD), (0x3EF9DB23, 0x3F19999A)),
    18: ('Car26', (0x3F0CCCCD, 0x3F333333), (0x3ED374BC, 0x3F066666)),
    19: ('Car10Bonus', (0x3F266666, 0x3F4CCCCD), (0x3EF9DB23, 0x3F19999A)),
    20: ('Car28', (0x3F000000, 0x3F333333), (0x3F000000, 0x3F333333)),
    21: ('Car30', (0x3F147AE1, 0x3F47AE14), (0x3F147AE1, 0x3F47AE14)),
    22: ('Car31', (0x3F07AE14, 0x3F3AE148), (0x3F07AE14, 0x3F3AE148)),
    23: ('Car09', (0x3F11EB85, 0x3F451EB8), (0x3F11EB85, 0x3F451EB8)),
    24: ('Car21', (0x3F19999A, 0x3F4CCCCD), (0x3F19999A, 0x3F4CCCCD)),
    27: ('Car32', (0x3F0CCCCD, 0x3F400000), (0x3F0CCCCD, 0x3F400000)),
    28: ('Car22', (0x3F19999A, 0x3F4CCCCD), (0x3F19999A, 0x3F4CCCCD)),
    29: ('Car15', (0x3F0A3D71, 0x3F3D70A4), (0x3F0A3D71, 0x3F3D70A4)),
    30: ('Car11', (0x3F0F5C29, 0x3F428F5C), (0x3F0F5C29, 0x3F428F5C)),
    31: ('Car34', (0x3F19999A, 0x3F4CCCCD), (0x3F19999A, 0x3F4CCCCD)),
    32: ('Car25', (0x3F000000, 0x3F333333), (0x3F000000, 0x3F333333)),
}
ANCHOR = "    RECOMP_CALL(sub_00455E50); /* 0x00439B1C: call 0x455e50 */\n"


def injection_code():
    lines = [
        '    /* Use matching UC AI durability pairs before the stock interpolation.',
        '     * The backlink is assigned only after initial vehicle construction. */',
        '    {',
        '        const uint32_t owner = MEM32(esi + 0x463C);',
        '        if (owner && MEM32(owner + 0x36C) == 4u) {',
        '            switch (MEM32(owner + 0x340)) {',
    ]
    for index, (name, stock, uc) in PAIRS.items():
        if stock == uc:
            continue
        lines.extend([
            f'            case {index}u: /* {name} */',
            f'                if (MEM32(edi + 0x74) == 0x{stock[0]:08X}u &&',
            f'                    MEM32(edi + 0x78) == 0x{stock[1]:08X}u) {{',
            f'                    MEM32(edi + 0x74) = 0x{uc[0]:08X}u;',
            f'                    MEM32(edi + 0x78) = 0x{uc[1]:08X}u;',
            '                }',
            '                break;',
        ])
    lines += ['            }', '        }', '    }']
    return '\n'.join(lines) + '\n'


def update_ai_durability(source: str) -> str:
    """Return the edited known source, rejecting unexpected or changed input."""
    if sha256(source.encode('utf-8')).hexdigest() != INPUT_SHA256:
        raise ValueError('Unexpected vehicle initialization source')
    before = '    edi = esp + 0x1C; /* 0x00439B18: lea edi, [esp + 0x1c] */\n'
    if source.count(before + ANCHOR) != 1:
        raise ValueError('Unexpected durability interpolation site')
    return source.replace(before + ANCHOR, before + injection_code() + ANCHOR, 1)

"""Exercise the exact inserted contact-damage code on the phone compiler."""

import subprocess
import sys
from pathlib import Path

from contact_damage import ADD_DAMAGE, SCALE_DAMAGE


def main():
    generated = Path(sys.argv[1]) / "recomp_0043.c"
    output = Path(sys.argv[2])
    output.mkdir()
    code = generated.read_text()
    if code.count(SCALE_DAMAGE + ADD_DAMAGE) != 1:
        raise ValueError("Final damage code missing from staged guest")
    start = code.index("    fp_push", code.index("L_00426EFE:"))
    stop = code.index("    _fpu_cmp", code.index(ADD_DAMAGE, start))
    delta = code[start:stop]
    source = output / "contact.c"
    source.write_text(r'''
#include <assert.h>
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

enum { CAR = 0x100, OWNER = 0x8000, CONTACT = 0x9000, FRAME = 0xa000 };
static _Alignas(4) unsigned char memory[0xb000];
#define ADDR(offset) (memory + (offset))
#define MEM32(offset) (*(uint32_t*)ADDR(offset))

static void set_float(unsigned offset, float value) {
    memcpy(ADDR(offset), &value, sizeof(value));
}

static float apply(unsigned type, unsigned linked_car, unsigned owner, float old, float contact) {
    const unsigned ebp = CAR, esp = FRAME;
    unsigned ebx;
    double _st[1];
#define fp_push(value) (_st[0] = (value))
    MEM32(CAR + 0x463c) = owner;
    MEM32(OWNER + 0x36c) = type;
    MEM32(OWNER + 0x33c) = linked_car;
    MEM32(FRAME + 0x10) = CONTACT;
    set_float(FRAME + 0x28, 0.5f);
    set_float(FRAME + 0x24, 1.f);
    set_float(FRAME + 0x5c, 2.f);
    set_float(CAR + 0x6aa0, old);
    set_float(CONTACT + 0x24, contact);
''' + delta + r'''
#undef fp_push
    float accumulated;
    memcpy(&accumulated, ADDR(CAR + 0x6aa0), sizeof(accumulated));
    return accumulated;
}

int main(void) {
    const float contacts[] = {0.001f, 0.03f, 0.09f, 0.1f, 0.5f, 1.0f};
    for (unsigned i = 0; i < sizeof(contacts) / sizeof(*contacts); ++i) {
        float hit = contacts[i];
        assert(fabsf(apply(1, CAR, OWNER, 0.2f, hit) - (0.2f + 0.7f * hit)) < 0.000001f);
        assert(fabsf(apply(4, CAR, OWNER, 0.2f, hit) - (0.2f + 1.5f * hit)) < 0.000001f);
        assert(fabsf(apply(1, CAR + 4, OWNER, 0.2f, hit) - (0.2f + 1.5f * hit)) < 0.000001f);
    }
    assert(apply(1, CAR, OWNER, 0.2f, 0.f) == 0.2f);
    assert(fabsf(apply(4, CAR, OWNER, 0.2f, -0.1f) - 0.1f) < 0.000001f);
    assert(fabsf(apply(1, CAR, 0, 0.f, 0.1f) - 0.15f) < 0.000001f);
    puts("PASS 21 exact contact-delta cases including local ownership, missing owner and zero damage");
}
''')
    binary = output / "contact"
    subprocess.run(["cc", "-std=c11", "-O2", "-fno-strict-aliasing", "-ffp-contract=off",
                    "-Wall", "-Wextra", "-Werror", str(source), "-lm", "-o", str(binary)], check=True)
    subprocess.run([str(binary)], check=True)


if __name__ == "__main__":
    main()

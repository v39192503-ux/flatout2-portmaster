"""Run the staged nitro propulsion arithmetic for local and rival cars."""

import re
import subprocess
import sys
from pathlib import Path

from nitro_boost import ADD_PROPULSION, BASE, BOOST, UNIT


def main():
    code = (Path(sys.argv[1]) / UNIT).read_text()
    original = (BASE / "generated" / UNIT).read_text()
    if code.count(BOOST + ADD_PROPULSION) != 2 or code.replace(BOOST, "") != original:
        raise ValueError("Expected only the two nitro propulsion changes")
    bodies = re.findall(r"^L_0042B365:\n(.*?)\nL_0042B379:", code, re.MULTILINE | re.DOTALL)
    if len(bodies) != 2 or bodies[0] != bodies[1] or bodies[0].count(BOOST) != 1:
        raise ValueError("Both guest entries must run the same nitro calculation")

    output = Path(sys.argv[2])
    output.mkdir()
    source = output / "nitro.c"
    source.write_text(r'''
#include <assert.h>
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

enum { CAR = 0x100, OWNER = 0x8000, FRAME = 0xa000 };
static _Alignas(4) unsigned char memory[0xb000];
#define ADDR(offset) (memory + (offset))
#define MEM32(offset) (*(uint32_t*)ADDR(offset))

static void set_float(unsigned offset, float value) {
    memcpy(ADDR(offset), &value, sizeof(value));
}

static float apply(unsigned type, unsigned linked_car, unsigned owner,
                   float throttle_force, float nitro_input, float nitro_power) {
    const unsigned edi = CAR, esp = FRAME;
    double _st[1];
#define fp_push(value) (_st[0] = (value))
#define fp_pop() (_st[0])
    MEM32(CAR + 0x463c) = owner;
    MEM32(OWNER + 0x36c) = type;
    MEM32(OWNER + 0x33c) = linked_car;
    set_float(CAR + 0x1dfc, nitro_input);
    set_float(CAR + 0x5c8, nitro_power);
    set_float(FRAME + 0x2c, throttle_force);
''' + bodies[0] + r'''
#undef fp_pop
#undef fp_push
    float result;
    memcpy(&result, ADDR(FRAME + 0x2c), sizeof(result));
    return result;
}

int main(void) {
    const float powers[] = {0.f, 1.f, 1.2f, 2.5f};
    const float inputs[] = {0.f, 0.25f, 1.f};
    unsigned cases = 0;
    for (unsigned i = 0; i < sizeof(powers) / sizeof(*powers); ++i) {
        for (unsigned j = 0; j < sizeof(inputs) / sizeof(*inputs); ++j) {
            const float power = powers[i], input = inputs[j], throttle = 2.f;
            const double stock_nitro = (double)power * input;
            const float stock_force = (float)(throttle + stock_nitro);
            const float local_force = (float)(throttle + 1.3 * stock_nitro);
            assert(apply(1, CAR, OWNER, throttle, input, power) == local_force);
            assert(apply(4, CAR, OWNER, throttle, input, power) == stock_force);
            assert(apply(1, CAR + 4, OWNER, throttle, input, power) == stock_force);
            assert(apply(1, CAR, 0, throttle, input, power) == stock_force);
            cases += 4;
        }
    }
    printf("PASS %u exact nitro propulsion cases across power, input and ownership\n", cases);
}
''')
    binary = output / "nitro"
    subprocess.run(["cc", "-std=c11", "-O2", "-fno-strict-aliasing", "-ffp-contract=off",
                    "-Wall", "-Wextra", "-Werror", str(source), "-o", str(binary)], check=True)
    subprocess.run([str(binary)], check=True)


if __name__ == "__main__":
    main()

#include "layout.h"
#include <assert.h>
#include <stdio.h>

static int near(float a, float b) { return fabsf(a - b) < 0.002f; }

int main(void) {
    const unsigned sizes[][2] = {{640, 480}, {1280, 720}, {960, 432}, {2688, 1216}, {1600, 720}};
    unsigned cases = 0;
    for (unsigned i = 0; i < sizeof(sizes) / sizeof(*sizes); ++i) {
        const float w = sizes[i][0], h = sizes[i][1];
        Fo2RosterCell cells[8];
        for (int gamepad = 0; gamepad <= 1; ++gamepad) {
            for (unsigned rank = 0; rank < 8; ++rank) {
                assert(fo2_roster_cell(w / 640.f, h / 480.f, rank, gamepad, &cells[rank]));
                const Fo2RosterCell cell = cells[rank];
                assert(cell.width > 25.f * cell.unit);
                assert(cell.left >= 285.f * cell.unit);
                assert(cell.left + cell.width <= w - (gamepad ? 283.f : 243.f) * cell.unit + 0.002f);
                assert(near(cell.top, (12.f + (rank % 2u) * 23.f) * cell.unit));
                if (rank % 2u) assert(near(cell.left, cells[rank - 1].left));
                if (rank >= 2u) assert(near(cell.left, cells[rank - 2].left + cell.width));
                ++cases;
            }
        }
    }
    Fo2RosterCell unused;
    assert(!fo2_roster_cell(NAN, 1.f, 0, 0, &unused));
    assert(!fo2_roster_cell(1.f, 0.f, 0, 0, &unused));
    assert(!fo2_roster_cell(1.f, 1.f, 8, 0, &unused));
    printf("PASS %u standings cell geometries and 3 invalid inputs\n", cases);
}

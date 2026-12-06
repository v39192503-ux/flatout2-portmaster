#include <math.h>

typedef struct {
    float left, top, width, unit;
} Fo2RosterCell;

static int fo2_roster_cell(float sx, float sy, unsigned rank, int gamepad, Fo2RosterCell *cell) {
    if (rank >= 8 || !(sx >= 0.25f && sx <= 16.f && sy >= 0.25f && sy <= 16.f)) return 0;
    const float w = 640.f * sx, h = 480.f * sy;
    const float unit = fminf(w / 932.f, h / 421.f);
    /* Between the Reset and Pause edges, inside the top status strip. */
    const float right_margin = gamepad ? 286.f : 254.f;
    const float column_width = (w - (299.f + right_margin) * unit) * 0.25f;
    *cell = (Fo2RosterCell){299.f * unit + (rank / 2u) * column_width,
                           (12.f + (rank % 2u) * 23.f) * unit, column_width, unit};
    return 1;
}

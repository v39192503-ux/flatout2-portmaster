static float fo2_roster_name_width(uint32_t frame, uint32_t font, uint32_t text) {
    const RecompCpu saved_cpu = g_cpu;
    /* Call the stock measurement routine in a temporary guest frame. */
    g_edi = frame - 8u;
    g_ecx = text;
    g_edx = font;
    g_esp = frame - 24u;
    MEM32(g_esp) = RECOMP_RETADDR;
    MEM32(g_esp + 4) = frame - 4u;
    MEM32(g_esp + 8) = 1;
    MEM32(g_esp + 12) = 0;
    sub_0054F870();
    const float width = *(float*)ADDR(frame - 8u);
    g_cpu = saved_cpu;
    return width;
}

extern int SDL_NumJoysticks(void);

static int fo2_roster_guest_cell(uint32_t hud, unsigned rank, Fo2RosterCell *cell) {
    if (!hud) return 0;
    return fo2_roster_cell(*(float*)ADDR(hud + 0xE00), *(float*)ADDR(hud + 0xE04),
                           rank, SDL_NumJoysticks() > 0, cell);
}

#define FO2_ROSTER_NUMBER() do { \
    Fo2RosterCell cell; \
    if (fo2_roster_guest_cell(MEM32(esp + 0xDC), MEM32(esp + 0x28), &cell)) { \
        *(float*)ADDR(esp + 4) = cell.left + 3.f * cell.unit; \
        *(float*)ADDR(esp + 8) = cell.top; \
    } \
    RECOMP_CALL(sub_0054E820); \
} while (0)

#define FO2_ROSTER_NAME() do { \
    Fo2RosterCell cell; \
    const uint32_t font = MEM32(esp); \
    const uint32_t text = MEM32(esp + 12); \
    const uint32_t rank = MEM32(esp + 0x24); \
    if (font && text && fo2_roster_guest_cell(MEM32(esp + 0xD8), rank, &cell)) { \
        const uint32_t stack = esp; \
        /* Derby skips the separate rank draw for some occupied slots. */ \
        if (!MEM32(esp + 0x94 + rank * 4u)) { \
            PUSH32(esp, rank + 1u); \
            PUSH32(esp, 0x00671474u); \
            esp -= 8u; \
            *(float*)ADDR(esp) = cell.left + 3.f * cell.unit; \
            *(float*)ADDR(esp + 4) = cell.top; \
            PUSH32(esp, font); \
            RECOMP_CALL(sub_0054E820); \
            RECOMP_FLAGS_IN(); \
            esp = stack; \
        } \
        const uint32_t old_scale = MEM32(font + 0x4C); \
        const float width = fo2_roster_name_width(esp, font, text); \
        const float allowed = cell.width - 25.f * cell.unit; \
        if (width > allowed && width < 32768.f) *(float*)ADDR(font + 0x4C) *= allowed / width; \
        *(float*)ADDR(esp + 4) = cell.left + 18.f * cell.unit; \
        *(float*)ADDR(esp + 8) = cell.top; \
        eax = text; \
        /* Raw UTF-16 draw leaves % literal. Caller still owns the stock 16 bytes. */ \
        RECOMP_CALL(sub_0054E880); \
        esp = stack; \
        MEM32(font + 0x4C) = old_scale; \
    } else { \
        RECOMP_CALL(sub_0054E820); \
    } \
} while (0)

#define FO2_ROSTER_VOICE() do { \
    Fo2RosterCell cell; \
    const uint32_t hud = MEM32(esp + 0xD4); \
    if (fo2_roster_guest_cell(hud, MEM32(esp + 0x20), &cell)) { \
        const float sx = *(float*)ADDR(hud + 0xE00); \
        const float sy = *(float*)ADDR(hud + 0xE04); \
        *(float*)ADDR(esp) = (cell.left + cell.width - 7.f * cell.unit) / sx; \
        *(float*)ADDR(esp + 4) = (cell.top + 1.f * cell.unit) / sy; \
        *(float*)ADDR(edi) = 6.f * cell.unit / sx; \
        *(float*)ADDR(edi + 4) = 6.f * cell.unit / sy; \
    } \
    RECOMP_CALL(sub_004B4C50); \
} while (0)

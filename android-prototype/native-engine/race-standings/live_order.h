/* The stock standings sorter writes both fields in sub_0047A0F0.
 * Rank (+8) can tie, while order (+C) is the unique target of the stock
 * name animation. The grid maps that target to a cell for the same driver.
 */
static unsigned fo2_roster_live_cell(uint32_t participant, unsigned fallback,
                                     unsigned *number) {
    if (number) *number = fallback + 1u;
    if (!participant) return fallback;

    const uint32_t standings = MEM32(0x8DA5D0u);
    if (!standings) return fallback;
    const uint32_t begin = MEM32(standings + 8u);
    const uint32_t end = MEM32(standings + 12u);
    const uint32_t bytes = end - begin;
    if (!begin || end <= begin || bytes > 32u || bytes % 4u) return fallback;

    const uint32_t id = MEM32(participant + 0x368u);
    for (uint32_t entry = begin; entry < end; entry += 4u) {
        const uint32_t row = MEM32(entry);
        if (!row || MEM32(row + 4u) + 1u != id) continue;
        const uint32_t rank = MEM32(row + 8u);
        const uint32_t order = MEM32(row + 12u);
        if (!rank || rank > order || order > bytes / 4u) return fallback;
        if (number) {
            const uint32_t flow = MEM32(0x8E8410u);
            *number = flow && MEM32(flow + 0x4ACu) == 3u ? order : rank;
        }
        return order - 1u;
    }
    return fallback;
}

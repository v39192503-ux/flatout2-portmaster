#include <assert.h>
#include <stdint.h>
#include <stdio.h>

enum {
    STANDINGS = 0x100, FLOW = 0x200, RECORDS = 0x800,
    ROWS = 0x880, DRIVERS = 0x1000,
};

static uint32_t memory[0x3000 / 4];
static uint32_t *guest_word(uint32_t address) {
    if (address == 0x8DA5D0u) address = 0;
    if (address == 0x8E8410u) address = 4;
    assert(address % 4 == 0 && address / 4 < sizeof(memory) / sizeof(*memory));
    return &memory[address / 4];
}
#define MEM32(address) (*guest_word(address))
#include "live_order.h"

static void set_record(unsigned index, unsigned id, unsigned rank, unsigned order) {
    unsigned row = ROWS + index * 16;
    MEM32(RECORDS + index * 4) = row;
    MEM32(row + 4) = id - 1;
    MEM32(row + 8) = rank;
    MEM32(row + 12) = order;
}

static void expect(unsigned driver, unsigned fallback, unsigned slot, unsigned number) {
    unsigned actual_number;
    assert(fo2_roster_live_cell(driver, fallback, &actual_number) == slot);
    assert(actual_number == number);
}

int main(void) {
    const unsigned player = DRIVERS, rival = DRIVERS + 0x400, other = DRIVERS + 0x800;
    MEM32(0x8DA5D0u) = STANDINGS;
    MEM32(0x8E8410u) = FLOW;
    MEM32(STANDINGS + 8) = RECORDS;
    MEM32(STANDINGS + 12) = RECORDS + 12;
    MEM32(player + 0x368) = 1;
    MEM32(rival + 0x368) = 2;
    MEM32(other + 0x368) = 3;

    set_record(0, 1, 1, 1);
    set_record(1, 2, 2, 2);
    set_record(2, 3, 3, 3);
    expect(player, 0, 0, 1);
    expect(rival, 1, 1, 2);

    set_record(0, 3, 1, 1);
    set_record(1, 2, 2, 2);
    set_record(2, 1, 3, 3);
    expect(player, 0, 2, 3);
    expect(other, 2, 0, 1);

    set_record(2, 1, 2, 3);
    expect(rival, 1, 1, 2);
    expect(player, 0, 2, 2);

    MEM32(FLOW + 0x4AC) = 3;
    expect(rival, 1, 1, 2);
    expect(player, 0, 2, 3);
    set_record(0, 1, 1, 1);
    set_record(2, 3, 3, 3);
    expect(player, 0, 0, 1);
    expect(other, 2, 2, 3);

    set_record(0, 1, 1, 0);
    expect(player, 2, 2, 3);
    set_record(0, 1, 4, 1);
    expect(player, 2, 2, 3);
    MEM32(RECORDS) = 0;
    expect(player, 2, 2, 3);
    MEM32(STANDINGS + 12) = RECORDS + 36;
    expect(player, 2, 2, 3);
    MEM32(STANDINGS + 12) = RECORDS - 4;
    expect(player, 2, 2, 3);
    expect(0, 2, 2, 3);
    puts("PASS 16 live standings identity, order, tie and invalid-data cases");
}

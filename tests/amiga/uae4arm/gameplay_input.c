#include <assert.h>
#include <stdio.h>
#include "live.h"

static unsigned frame, held, count;
static struct { unsigned frame, value; } events[64];
static void live_input(unsigned kind, int value)
{
    assert(kind == UL_JOY && (value & 127) < 5);
    unsigned mask = 1u << (value & 127);
    if (value & 128) {
        assert(held & mask);
        held &= ~mask;
    } else {
        assert(!(held & mask));
        held |= mask;
    }
    assert(count < 64);
    events[count].frame = frame;
    events[count++].value = (unsigned)value;
}
#include "gameplay_input.h"

int main(void)
{
    for (frame = 0; frame <= 3000; ++frame) {
        zu_compatibility_input(frame);
        if (frame < 750) assert(count == 0);
    }
    assert(held == 0);
    assert(events[0].frame == 750 && events[0].value == 4);
    assert(events[1].frame == 758 && events[1].value == 132);
    unsigned movement = 0;
    for (unsigned i = 0; i < count; ++i) {
        if (events[i].frame == 1500) { assert(events[i].value == 0); movement++; }
        if (events[i].frame == 1540) { assert(events[i].value == 128); movement++; }
        if (events[i].frame == 1600) { assert(events[i].value == 1); movement++; }
        if (events[i].frame == 1640) { assert(events[i].value == 129); movement++; }
    }
    assert(movement == 4);
    puts("PASS diagnostic input: delayed Fire, right/left protocol, paired releases");
    return 0;
}

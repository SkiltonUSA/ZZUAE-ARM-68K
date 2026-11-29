/* Diagnostic host only. Presentation-frame input is not a cycle-exact replay
 * and cannot establish matched gameplay performance between different cores. */
static void zu_compatibility_input(unsigned frame)
{
    if (frame < 750) return;
    if (frame == 750) puts("TEST_INPUT fire pulses and left/right movement active");
    unsigned phase = (frame - 750) % 240;
    if (phase == 0 || phase == 8)
        live_input(UL_JOY, 4 | (phase == 0 ? 0 : 128));
    if (frame == 1500 || frame == 1540)
        live_input(UL_JOY, 0 | (frame == 1500 ? 0 : 128));
    if (frame == 1600 || frame == 1640)
        live_input(UL_JOY, 1 | (frame == 1600 ? 0 : 128));
}

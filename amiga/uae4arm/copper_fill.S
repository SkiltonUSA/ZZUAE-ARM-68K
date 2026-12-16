/* GPL-3.0-or-later. RGB565 border runs in the private framebuffer.
 * r0: word-aligned destination, r1: colour pair, r2: 32-byte blocks.
 * The caller checks NEON availability and handles both edge pixels. */
.syntax unified
.arm
.fpu neon
.text
.global zu_fill32
.hidden zu_fill32
.type zu_fill32,%function
zu_fill32:
    cmp r2,#0
    bxeq lr
    vpush {d0-d3}
    vdup.32 q0,r1
    vdup.32 q1,r1
1:  vst1.32 {d0-d3},[r0]!
    subs r2,r2,#1
    bne 1b
    vpop {d0-d3}
    bx lr
.size zu_fill32,.-zu_fill32

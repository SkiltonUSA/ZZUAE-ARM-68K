/* GPL-3.0-or-later. Optional, bounded RGB565 -> P96 row conversion.
 * Integer NEON only. Preserve every touched D register, never call out or
 * change CPACR/FPEXC/FPSCR. Inputs are private cached RAM, not the RTG mapping.
 * A completed leaf cannot leave SIMD state across the integer setjmp boundary.
 */
.syntax unified
.arm
.fpu neon
.text
.global zu_neon_available
.hidden zu_neon_available
.type zu_neon_available,%function
zu_neon_available:
    mrc p15,0,r1,c1,c0,2
    tst r1,#0xc0000000
    bne 1f
    and r1,r1,#0x00f00000
    cmp r1,#0x00f00000
    bne 1f
    isb
    vmrs r1,fpexc
    tst r1,#0x40000000
    beq 1f
    vmrs r1,mvfr0
    and r1,r1,#15
    cmp r1,#2
    bne 1f
    vmrs r1,mvfr1
    ubfx r1,r1,#8,#12
    movw r2,#0x111
    cmp r1,r2
    moveq r0,#1
    bxeq lr
1:  mov r0,#0
    bx lr
.size zu_neon_available,.-zu_neon_available

.global zu_neon_snapshot
.hidden zu_neon_snapshot
.type zu_neon_snapshot,%function
zu_neon_snapshot:
    vstmia r0!,{d0-d15}
    vstmia r0!,{d16-d31}
    vmrs r1,fpscr
    str r1,[r0]
    bx lr
.size zu_neon_snapshot,.-zu_neon_snapshot

/* void zu_convert_neon(uint32_t *out, const uint16_t *src,
 *                      unsigned format, unsigned level);
 * Source: 640 pixels. Output: 640, or 320 even pixels in zu_convert_neon320.
 * Format 3/4, level 0..8, disjoint buffers.
 */
.global zu_convert_neon
.hidden zu_convert_neon
.type zu_convert_neon,%function
/* Select byte order and brightness once per row. No multiplication is needed
 * for full-brightness rows; alpha and dimming factor are invariant per row. */
.macro convert_loop dim, reverse, half
.if \half
    mov r12,#40
.else
    mov r12,#80
.endif
.Lrow\@:
.if \half
    /* Even source pixels match the 640 -> 320 nearest-neighbour map. */
    vld2.16 {d0-d3},[r1]!
.else
    vld1.16 {d0,d1},[r1]!
.endif
    vshr.u16 q1,q0,#11
    vshl.i16 q3,q0,#11
    vshr.u16 q3,q3,#11
    vshl.i16 q2,q0,#5
    vshr.u16 q2,q2,#10
    vshl.i16 q8,q1,#3
    vshr.u16 q1,q1,#2
    vorr q1,q1,q8
    vshl.i16 q8,q2,#2
    vshr.u16 q2,q2,#4
    vorr q2,q2,q8
    vshl.i16 q8,q3,#3
    vshr.u16 q3,q3,#2
    vorr q3,q3,q8
.if \dim
    vmul.i16 q1,q1,q9
    vmul.i16 q2,q2,q9
    vmul.i16 q3,q3,q9
    vshr.u16 q1,q1,#3
    vshr.u16 q2,q2,#3
    vshr.u16 q3,q3,#3
.endif
.if \reverse
    vmovn.i16 d21,q1
    vmovn.i16 d22,q2
    vmovn.i16 d23,q3
.else
    vmovn.i16 d20,q3
    vmovn.i16 d21,q2
    vmovn.i16 d22,q1
.endif
    vst4.8 {d20,d21,d22,d23},[r0]!
    subs r12,r12,#1
    bne .Lrow\@
    b .Ldone\half
.endm
.macro convert_function name, half
\name:
    vpush {d0-d7}
    vpush {d16-d23}
    vdup.16 q9,r3
    rsb r12,r3,r3,lsl #8
    lsr r12,r12,#3
    cmp r2,#3
    bne .Lreverse\half
    vdup.8 d23,r12
    cmp r3,#8
    bne .Ldim\half
    convert_loop 0,0,\half
.Ldim\half:
    convert_loop 1,0,\half
.Lreverse\half:
    vdup.8 d20,r12
    cmp r3,#8
    bne .Lreverse_dim\half
    convert_loop 0,1,\half
.Lreverse_dim\half:
    convert_loop 1,1,\half
.Ldone\half:
    vpop {d16-d23}
    vpop {d0-d7}
    bx lr
.size \name,.-\name
.endm
convert_function zu_convert_neon,0
.global zu_convert_neon320
.hidden zu_convert_neon320
.type zu_convert_neon320,%function
convert_function zu_convert_neon320,1

/* Private cached RGB565 row -> private cached P96 big-endian row. Same
 * even-pixel selection as ul_scale_map for 320 pixels, all pixels for 640.
 * This never writes to MMIO or uncached display memory. */
.global zu_convert_rgb565
.hidden zu_convert_rgb565
.type zu_convert_rgb565,%function
zu_convert_rgb565:
    vpush {d0-d3}
    cmp r2,#320
    beq .L565half
    mov r12,#80
.L565full_loop:
    vld1.16 {d0,d1},[r1]!
    vrev16.8 q0,q0
    vst1.16 {d0,d1},[r0]!
    subs r12,r12,#1
    bne .L565full_loop
    b .L565done
.L565half:
    mov r12,#40
.L565half_loop:
    vld2.16 {d0-d3},[r1]!
    vrev16.8 q0,q0
    vst1.16 {d0,d1},[r0]!
    subs r12,r12,#1
    bne .L565half_loop
.L565done:
    vpop {d0-d3}
    bx lr
.size zu_convert_rgb565,.-zu_convert_rgb565

/* Copy a 320/640 RGB565 or 32-bit row to a validated NORMAL, noncacheable bitmap
 * mapping (never Device/MMIO). Both addresses are word-aligned; byte count
 * must be 640, 1280 or 2560. Caller owns the locked bitmap for the whole leaf.
 * Separate section lets production links discard this experimental leaf. */
.section .text.zu_copy_rgb565,"ax",%progbits
.global zu_copy_rgb565
.hidden zu_copy_rgb565
.type zu_copy_rgb565,%function
zu_copy_rgb565:
    vpush {d0-d3}
.L565copy:
    vld1.32 {d0-d3},[r1]!
    vst1.32 {d0-d3},[r0]!
    subs r2,r2,#32
    bne .L565copy
    vpop {d0-d3}
    bx lr
.size zu_copy_rgb565,.-zu_copy_rgb565
.section .note.GNU-stack,"",%progbits

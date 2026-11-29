/* Double-backed arithmetic and guest FP register preservation, not an
 * extended-precision conformance test. No OS or external media required. */
.text
.globl _start
_start:
 move.b #2,0xbfe001
 moveq #23,%d7
repeat:
 lea 0x11000,%a0
 fmove.l #0,%fpcr
 fmove.d #0r-2.75,%fp0
 fint.x %fp0,%fp1
 fmove.l %fp1,(%a0)+
 fmove.l #0x10,%fpcr
 fint.x %fp0,%fp1
 fmove.l %fp1,(%a0)+
 fmove.l #0x20,%fpcr
 fint.x %fp0,%fp1
 fmove.l %fp1,(%a0)+
 fmove.l #0x30,%fpcr
 fint.x %fp0,%fp1
 fmove.l %fp1,(%a0)+
 fmove.l #0,%fpcr
 fmove.l #5,%fp0
 fmod.l #2,%fp0
 fmove.l %fp0,(%a0)+
 fmove.l #7,%fp0
 frem.l #2,%fp0
 fmove.l %fp0,(%a0)+
 fmove.d #0r1.5,%fp0
 fscale.l #3,%fp0
 fmove.l %fp0,(%a0)+
 fneg.x %fp0,%fp0
 fmove.l %fp0,(%a0)+
 fabs.x %fp0,%fp0
 fcmp.l #12,%fp0
 fbeq compare_ok
 move.l #0xbad,0x11024
 bra hang
compare_ok:
 fmove.l #1,%fp0
 fmove.l #2,%fp1
 fmove.l #3,%fp2
 fmove.l #4,%fp3
 fmove.l #5,%fp4
 fmove.l #6,%fp5
 fmove.l #7,%fp6
 fmove.l #8,%fp7
 fmovem.x %fp0-%fp7,0x11200
 fmove.l #-1,%fp0
 fmove.l #-1,%fp1
 fmove.l #-1,%fp2
 fmove.l #-1,%fp3
 fmove.l #-1,%fp4
 fmove.l #-1,%fp5
 fmove.l #-1,%fp6
 fmove.l #-1,%fp7
 fmovem.x 0x11200,%fp0-%fp7
 fmove.l %fp0,(%a0)+
 fmove.l %fp1,(%a0)+
 fmove.l %fp2,(%a0)+
 fmove.l %fp3,(%a0)+
 fmove.l %fp4,(%a0)+
 fmove.l %fp5,(%a0)+
 fmove.l %fp6,(%a0)+
 fmove.l %fp7,(%a0)+
 fsave 0x11400
 frestore 0x11400
 dbra %d7,repeat
 move.l #0x46505532,0x11040
hang:
 bra hang

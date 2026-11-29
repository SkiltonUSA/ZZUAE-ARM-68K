# CPU compatibility follow-up — 0.6.4

This investigation extends compatibility coverage of the released 0.6.4 ARM
payloads. It does not change production defaults or claim a speed improvement.
The interpreter remains the default; JIT and Cyclone remain experimental.

## Self-modifying code

The new guest fixture warms each routine with 1,024 calls, then tests byte,
word and longword patches, a guest-to-guest code copy, and branch retargeting.
It repeats the sequence at an aligned address and across a 64-KiB memory-bank
boundary. Every call first poisons its result register. There is no host-side
code mutation or cache flush during execution.

The 68020 interpreter, JIT and Cyclone pass in the ARM instruction model. The
JIT reports 28 translated sites. The test uses a JSR after modifying a routine;
it does **not** establish exact 68000 prefetch behaviour when rewriting an
instruction already in the prefetch queue.

## FPU arithmetic and state

The additional fixture checks negative rounding in four guest rounding modes,
modulo versus remainder, scaling, negation, absolute value, comparison/branch,
and FP0–FP7 memory save/restore. It repeats 24 times with FSAVE/FRESTORE.
Both interpreter and JIT pass under four host FPSCR settings: eight runs,
with all host VFP registers and the supported FPSCR bits restored.

These are representable double-precision cases. Extended-format register
storage remains distinct from full 68882 extended-precision arithmetic, which
is still unsupported.

## Physical checks

Hardware tests retain 800 MHz KEEP. Firmware, global audio configuration and
production settings are unchanged. The diagnostic ROMs are original test code,
not modified Kickstart images. Each guest compares its results before painting
COLOR00 green; a failed comparison paints red. A deliberately incorrect expected
result produces red in the instruction model. This tests the failure path as
well as the passing result.

All five physical diagnostic runs pass:

| Fixture | CPU path | Execution evidence |
| --- | --- | --- |
| SMC | 68020 interpreter | All 15 guest result words checked |
| SMC | JIT | All results checked; 28 translated sites |
| SMC | Cyclone | All 15 guest result words checked |
| FPU | 68020 interpreter | 720 arithmetic operations, 24 saves / 24 restores |
| FPU | JIT selected | Same arithmetic results; 1 translated site, 56 fallback sites |

Every run completes 30 guest frames, produces an entirely green 640×256 capture,
restores register/cache witnesses and releases its allocation. FPU state
mismatches are zero. The JIT-selected FPU run includes interpreter fallback;
it does not demonstrate native translation of FPU arithmetic.

The installed players also completed 3,600-frame Rick Dangerous 2 title runs
through Paula at 22,050 Hz:

| CPU path | Recorded audio gaps | Completed PCM samples |
| --- | ---: | ---: |
| Compatible 68000 | 1 | 1,588,224 |
| Cyclone | 1 | 1,588,224 |
| JIT | 289 | 1,588,224 |
| 68020 interpreter with FPU enabled | 1 | 1,588,224 |

These initial runs remained on the title screen: the earlier Fire event was
too early. They are startup/idle coverage, not gameplay acceptance. All four
returned successfully, restored register/cache witnesses and released their
allocation. FPU activity in the title run was save/restore only, with zero data
arithmetic operations. Audio accounting does not establish audible quality.

### Later-input gameplay coverage

The first diagnostic schedules input after startup using presentation-frame
counts. At 3,600 guest frames, compatible and Cyclone captures reach Rick
Dangerous 2's level introduction. The JIT run draws only 650 frames and never
reaches the first scheduled input. Its clean exit is retained, but it is **not
an input acceptance pass** (720 audio gaps). This is a limitation of that test
schedule, not a reported crash. `gameplay-hardware.json` separates clean exit
from input acceptance.

The longer checks use 6,000 guest frames, retain the original startup Fire
event and require the later Fire/right/left schedule to be reached. Their
captures are reviewed separately to distinguish gameplay from introductions.
Presentation-frame scheduling is not a cycle-matched replay and the runs do
not establish comparative game FPS or speed gains.

Rick Dangerous 1 reaches the first level with both the compatible core and
Cyclone. Both complete 6,000 guest frames, 28 input events and 2,647,040 PCM
samples, with clean shutdown. Gap counts are 2 and 1 respectively. The final
guest PC and raw framebuffer SHA-256 match; the one-gap difference is not a
measured audio improvement.

| Game | CPU path | Guest frames | Input events | Audio gaps | Final capture |
| --- | --- | ---: | ---: | ---: | --- |
| Rick Dangerous 1 | Compatible 68000 | 6,000 | 28 | 2 | First level |
| Rick Dangerous 1 | Cyclone | 6,000 | 28 | 1 | Same first-level pixels |
| Rick Dangerous 2 | JIT | 6,000 | 22 | 190 | First level |
| Rick Dangerous 2 | 68020 interpreter, FPU enabled | 6,000 | 28 | 1 | First level |

All four deliver 2,647,040 queued PCM samples and pass teardown checks. JIT
executes 58,193 translated sites in the long Rick Dangerous 2 run. The FPU-enabled
game run reports zero FPU data operations, 84 saves and 84 restores, with no
state mismatch. It establishes FPU-enabled game compatibility, not FPU
arithmetic acceleration; arithmetic is covered by the separate fixtures.

The following are raw final 640×256 framebuffers, before display aspect scaling:

![Rick Dangerous 1 first level, identical compatible/Cyclone capture](rick1-gameplay.png)
![Rick Dangerous 2 first level with JIT](rick2-jit-gameplay.png)
![Rick Dangerous 2 first level with the FPU-enabled interpreter](rick2-fpu-gameplay.png)

Raw logs, commands and build identities are retained alongside this report.
`long-gameplay.json` records the four long runs. No production player or default
was replaced by a diagnostic, and no firmware or global audio setting changed.

## Reproduction

Use `check_machine.py --smc-fixture --smc-extended --synthetic-rom --neon`
with the recorded accelerated ELF, `--allocation-mib 72 --profile 4`, and
`--engine 1` / `--engine 2`. For Cyclone use its ELF, `--allocation-mib 64
--profile 1`, and omit `--engine`. Run for 30 guest frames.

Assemble `tests/amiga/uae4arm/fpu_extended.S` with the pinned Amiga cross-tools
using `-m68020 -m68881`, then extract its raw binary. Pass it to
`check_machine.py --fpu-fixture --fpu-extended --fpu-program FILE --neon`,
with the FPU ELF, 72 MiB allocation, profile 4 and engine 1 / 2. Repeat with
`--host-fpscr` values `0`, `0x00400000`, `0x00800000`, `0x03c09f00`.

`make_cpu_fixture_rom.py` creates checksummed original A600-profile diagnostic
ROMs for physical runs. `--expect-border 0x07e0` checks their green completion
screen in the instruction model; the negative control expects `0xf800`.

`scripts/build_compatibility_host.py` builds a separately named, bounded
`ZZUAE-CompatTest` around a recorded release payload. It verifies the retained
player/ELF hashes and copies the ARM payload unchanged. Its later Fire pulses
and movement are scheduled by presentation frame, so it is a functional
gameplay diagnostic, **not a cycle-matched performance benchmark**. Never
install it as a production player.

The input schedule also passes a native sanitizer test checking delayed Fire,
the right/left event codes and paired button releases (`gameplay_input.c`).

## Remaining scope

Wider game and peripheral coverage, longer interactive sessions and listening
acceptance remain open. Passing these cases does not establish compatibility with every
self-modifying program or full 68882 precision. JIT's audio gaps remain a
reason to keep the interpreter default.

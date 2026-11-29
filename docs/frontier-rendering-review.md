# Frontier CPU and rasterisation investigation

Source review against ZZUAE 0.6.4 and watsonmw/fe2-intro commit
`29b61f12a1f543318cec44d0e3cf65d0f3c4bf27`. Isolated implementation and tests
are recorded in the [Frontier CPU experiment report](validation/frontier-cpu/README.md).
Production players, defaults and firmware remain unchanged.

## What the reference establishes

The [engine study](https://github.com/watsonmw/fe2-intro/blob/29b61f12a1f543318cec44d0e3cf65d0f3c4bf27/docs/overview.md)
describes CPU polygon rasterisation and an asynchronous Blitter backbuffer
clear. Model transforms, clipping, model-bytecode interpretation and depth-list
construction precede rasterisation. Frontier implements its maths with integer
instructions. Adding an emulated 68882 cannot accelerate those instructions.

The C reconstruction uses fixed-point matrix operations, software floating-point
helpers and clipped horizontal spans. It is a guide to probable workloads, not
an instruction trace of our supplied disk. Its chunky pixel layout and some
division choices differ from the original. Do not substitute its FPS for guest
gameplay FPS or import its raster loops as a replacement for Amiga scanout.

## Priorities grounded in the local code

1. **Compatible interpreter arithmetic.** The prepared `cpuemu_11.cpp` performs
   multiplication directly, followed by flag and guest-cycle accounting.
   `bitset_count16` already uses branch-free integer operations; there is no
   slow multiplication bit loop to remove. Signed division's cycle helper still
   ends with a 15-iteration quotient-bit loop. A population-count equivalent is
   a small candidate that need not change guest cycles, flags or exceptions.
2. **RAM callbacks and register spills.** `jit_direct.inc` explicitly runs after
   the normal callback ABI spill. Every access still checks bank identity,
   alignment, mask and bounds. A future candidate should avoid the spill on a
   proven direct path and reuse checks only while their assumptions remain
   valid. Device accesses, bank remapping, boundaries, self-modifying code and
   event deadlines must retain their existing behaviour. Chip RAM handlers are
   already simple masked loads/stores with endian conversion; changing those
   alone may save little. Profile Fast/Slow/Chip RAM separately.
3. **Longer useful JIT groups.** `jit_event_ops.h` excludes memory, control flow
   and multiply/divide from register groups. These operations can break up
   matrix and span loops even if an individual instruction has a translation.
   Runtime cycle accounting and event-bounded memory/branch groups are more
   relevant than increasing the already-large translation cache. They require
   differential CPU, interrupt and self-modification tests before game testing.
4. **Screen clear specialisation.** Investigate a bulk zero-fill only when the
   Blitter mode, masks, direction, modulo and destination range permit it.
   Preserve guest completion time, busy state, memory visibility and interrupts.
   A CPU-rendered game still depends on the clear finishing at the right time.
5. **Presentation.** Measure conversion and copy time independently. Existing
   cached rows and NEON conversion already address this stage. An unchanged
   indexed row can still change appearance when its palette changes; caching
   must account for palette and display-state changes.

NEON matrix maths would directly help a native ARM Frontier port. Applying it
to the unmodified guest needs a separately validated translation or recognised
routine; replacing individual multiplies with SIMD does not automatically
vectorise the guest's loop. Floating-point reciprocal approximations cannot be
assumed to preserve integer division results.

## Exact signed-division timing-tail candidate

The existing `getDivs68kCycles` tail counts zeroes in quotient bits 15 through 1
by shifting the quotient 15 times. Its contribution can instead be expressed:

```c
mcycles += 15 - bitset_count16((aquot >> 1) & 0x7fff);
```

An isolated Python comparison of the existing loop against the current SWAR
bit-count algorithm passed **262,144 cases**: every low-16-bit pattern with high
words `0000`, `1234`, `8000` and `ffff`. This establishes the tail's equivalence,
not complete division correctness, compiled ARM behaviour or speed. Division
by zero, overflow and sign handling precede this tail and must remain intact.
This expression has **not** been installed into production.

## Measurement plan and limits

First collect opcode/PC samples and RAM-bank access counts during the animated
intro, excluding disk boot. Separate guest CPU execution from STOP/chipset,
Blitter, conversion and presentation work. The existing sampled JIT profiler
does not provide that full separation: callbacks include chipset service, and
STOP can execute drawing and audio.

Use the interpreter as the reference. Repeat reference/candidate runs with the
same release payload lineage, disk, ROM, model, guest RAM, clock, audio rate,
display and scripted guest input. Keep 800 MHz fixed for this machine. Measure
uninstrumented builds after profiling; compare guest state, cycle totals, pixels,
PCM delivery and clean teardown. Report elapsed time, emulated frame rate and
presentations separately. A gameplay FPS claim additionally needs a validated
counter for new guest-rendered scenes, rather than counting vertical blanks.

Faster host execution helps when emulation misses real time. Once the chosen
guest CPU profile runs at full speed, raising Frontier's internal frame rate
requires a faster guest CPU configuration or a game-specific/native change;
that must be a separate benchmark and compatibility decision.

## Existing evidence to retain

- [Direct RAM experiment](amiga-uae4arm-direct-ram.md): guarded access was slower
  than callbacks with the same cache. Historical timing has a RAM-disk-stall
  caveat and is not a current performance baseline.
- [JIT profiling](amiga-uae4arm-jit-profile.md) and
  [service breakdown](amiga-uae4arm-jit-service.md): dispatch, validation and
  event service matter; a source-level matrix operation is not the whole cost.
- [Current CPU compatibility](validation/cpu-compatibility-064/README.md):
  interpreter remains default; recent JIT game runs retain substantial audio gaps.

The four CPU/memory/clear candidates now have isolated build recipes and
differential tests. Twelve matched physical runs do not establish a worthwhile
speed gain from any of the four implementations; see the linked report for
measurements, rejected candidates and build identities. Full 68882 precision remains
a separate task.

# Frontier CPU experiments against 0.6.4

Development candidates only. The installed release and interpreter default are
unchanged. No game files are patched. Full 68882 precision is outside this work.

## Implemented candidates

| Candidate | Change | Boundaries retained |
| --- | --- | --- |
| Division | Replace the 15-iteration signed-division timing tail with the existing integer population count | Sign, overflow, divide-by-zero and guest-cycle results |
| Direct RAM | Re-evaluate the existing bank-checked Chip/Slow RAM JIT emitter against current release objects | Alignment, bank identity, bounds, callback fallback and ABI register spill |
| Multiply groups | Admit fixed-cost register/immediate MULU/MULS to event-bounded JIT groups | Constant-cycle gate, event deadlines, exceptions, SMC invalidation; no memory or branch grouping |
| Zero clear | Bulk-zero a contiguous zero-minterm Blitter destination | Non-fill selection, modulo, direction, address-zero sentinel, memory mirrors and upstream DMA/completion timing |

The RAM experiment retains callbacks for Fast RAM, ROM and devices. It does not remove the callback ABI spill. Device callbacks can
need synchronised guest registers; avoiding that spill needs a separate emitter
and proof. The zero clear optimises host work inside the existing fast Blitter
path; it does not offload the Copper or alter the guest completion schedule.

The [source review](../../frontier-rendering-review.md) explains why Frontier's
integer CPU workload is the target. Enabling an emulated FPU does not turn those
integer instructions into floating-point operations.

## Correctness checks

The native C++ differential harness uses AddressSanitizer and UBSan:

- 262,144 quotient-tail cases and 1,000,000 complete signed-division helper pairs,
  plus sign, zero-divisor and overflow boundaries. The upstream `abs(INT_MIN)`
  undefined case is excluded; this experiment does not change that earlier code.
- 12,000 ascending/descending zero-clear cases: 4,211 bulk-path acceptances and
  7,789 fallbacks. Destination bytes and the Blitter zero flag match.

The ARM instruction model compares registers/CCR, Chip RAM, framebuffers,
precise guest event clocks and beam-read timestamps. It includes division,
zero-clear DMA, aligned/unaligned memory, interrupts, shifts/bit operations and
extended self-modifying-code fixtures. These are model checks, not hardware
cache coherency or audible-quality evidence.

### Cycle-counter discrepancy explained

The existing diagnostic counter divides each dispatch's raw cycle delta by 256
and discards the remainder. Wider groups change how much is discarded. This
initially looked like a timing regression, so the comparison was expanded to
check every counter write and every beam read.

In the two-frame multiply fixture, all variants finish at raw clock 72,524,033
and make the same 405 beam reads at exactly the same clock values. The old
counter reports 276,516 for the interpreter/reference JIT and 282,194 for wider
groups. Their discarded remainders are 1,735,937 and 282,369 respectively:

`raw ticks = reported cycles * 256 + discarded remainders`

The test checks that identity on every dispatch. It compares raw time rather
than treating unequal rounded counters as unequal guest timing. No production
counter or guest timing was changed to make the test pass.

## Reproduction

The builder requires the hash-recorded retained 0.6.4 objects and private media
in the development workspace. It refuses an existing output directory and
verifies retained object/archive hashes. It builds diagnostic players with a
mandatory frame limit; it does not install them or change launcher defaults.

```sh
python3 scripts/build_frontier_candidates.py --engine 000 \
  --candidate division --output .context/frontier-builds/000-division-r1 --host
python3 tests/amiga/uae4arm/test_frontier_candidates.py \
  --source /path/to/prepared/uae-source
python3 tests/amiga/uae4arm/test_frontier_machine.py \
  --builds /path/to/all-candidates --output /path/to/new-test-results
```

Build names for the model suite are `000-reference-r1`, `000-division-r1`,
`000-clear-r1`, `020-reference-r1`, `020-memory-r1` and `020-groups-r1`.
`--counters` on a combined candidate counts division calls, zero-clear attempts,
accepted bulk clears and bytes in three 2,000-frame bins. Instrumented runs must
not be used for speed comparisons.

Build output directories must be inside that development workspace so records
can use relocatable paths. The standalone repository alone does not contain the
private retained object tree or game/ROM media.

## Physical interpreter results

A600 profile, Kickstart 37.350, expanded Chip RAM, PAL, 800 MHz KEEP,
640×480 Workbench window, MAX presentation, sound/scanlines/joystick off.
Each run boots the same disk from a fresh process and completes 5,000 guest
frames. Order: reference, division, clear, clear, division, reference.
The separate 6,000-frame reference reaches the airport scene and exits cleanly.

| Build | Total elapsed seconds, two runs | Last 1,000 guest frames, mean seconds | Emulated frames/s in that interval |
| --- | --- | --- | --- |
| Reference | 95.133 / 94.684 | 22.905 | 43.66 |
| Division tail | 94.561 / 94.676 | 22.990 | 43.50 |
| Bulk zero clear | 94.718 / 94.690 | 22.918 | 43.63 |

**Neither interpreter candidate demonstrates a speed gain.** The late-intro
throughput differences are −0.37% and −0.06%; the reference interval varies by
0.53%. Both remain isolated experiments. Total boot time alone would have given
an unjustifiably favourable impression.

All six runs match 41,468,829 guest instructions, 480,073,988 reported cycles,
PC `00f8115c` and final framebuffer SHA-256
`75877a97fe0ea2ec70ed3d34dabee04d5807eabad3512c0566825539d0d22b17`.
They pass register/MMU/cache-witness restoration and owned-memory release.
Core1 is idle with fault zero after the sequence; clock remains 800 MHz KEEP.
[Measurements](interpreter-hardware.json) retain individual runs and build hashes.

These frame counts are emulated video frames, **not Frontier's internal 3D FPS**.
The final 1,000-frame interval excludes startup but still includes presentation.
Audio was disabled for this comparison; no listening acceptance is claimed.
The 32-bit ARM timer result wraps in long runs, so timings use the host's elapsed
microseconds and progress timestamps rather than that raw timer field.

![Matched Frontier intro frame](frontier-intro.png)

An earlier A500/Kickstart 1.3 attempt remained at the boot shell. Its longer live
run reached the diagnostic time limit at 5,843 frames and cleaned up; neither is
used as a Frontier rendering benchmark. The A600 profile is explicitly retained
in the results rather than presenting these as A500 performance measurements.

## Operation counts in the physical intro

A separate 6,000-frame combined build publishes counters through the existing
uncached diagnostic mailbox. Private ARM write-back globals are not read directly
by the 68K. This avoids mistaking stale cache contents for zero activity.
The instrumented run matches the 6,000-frame reference's guest instructions,
cycles, PC and final image, with clean shutdown. Its elapsed time is not used for
speed claims.

| Guest frames | Signed-division helper calls | Zero-clear attempts | Eligible bulk clears | Bytes cleared by bulk path |
| --- | ---: | ---: | ---: | ---: |
| 0–1,999 | 25 | 2 | 0 | 0 |
| 2,000–3,999 | 24,347 | 251 | 251 | 1,696,960 |
| 4,000–5,999 | 12,113 | 123 | 123 | 826,560 |

These are operation counts, not CPU-time shares. They explain why reducing the
cost of these small helpers alone need not produce a measurable emulator gain.
[Counter records](profile-counts.json).

## Physical JIT results

The accelerated 68020 core uses the same A600 ROM/profile, expanded Chip RAM,
PAL, 800 MHz, 640×480 window, sound-off/MAX settings in all six runs. Each
completes 5,000 guest frames. Order: reference, memory, groups, groups, memory,
reference. Compare these variants with their own JIT reference; the normal
68000 table above is a different guest CPU configuration.

| Build | Total elapsed seconds, two runs | Last 1,000 frames, mean seconds | Emulated frames/s | Throughput versus JIT reference |
| --- | --- | --- | --- | --- |
| Reference JIT | 143.709 / 143.929 | 37.467 | 26.69 | +0.00% |
| Guarded RAM | 147.398 / 147.212 | 38.539 | 25.95 | -2.78% |
| Multiply groups | 144.038 / 143.915 | 37.530 | 26.65 | -0.17% |

Guarded RAM is consistently slower. Multiply grouping is within reference
variation, not a demonstrated gain. It reduces dispatches from 47,122,109 to
46,634,659 (about 1.03%), but that does not translate into useful throughput.
All six match reported cycles 710,464,959, PC `000839f8`, framebuffer hash
`59b07960` and the complete captured-image SHA-256 recorded in
[jit-hardware.json](jit-hardware.json). Every run passes clean teardown.

## Disposition

All four candidates are implemented as opt-in diagnostic build transformations
and tested; **none is promoted**. The experiment does not establish a worthwhile
Frontier speed gain. The normal interpreter, released players, launcher and
installer remain 0.6.4. There is no new production binary or package to install.

The retained result is a reproducible experiment suite, exact timing checks,
operation counts and measured rejection of these particular implementations.
This does not rule out a redesigned RAM emitter that retains register state,
larger safely bounded traces, or improvements in other workloads. It does not
claim full-game, audio-listening or FPU acceptance.

Postflight verifies all five installed production binaries against the recorded
0.6.4 identities. Core1 is idle, fault zero, 800 MHz KEEP retained, 59.1°C at
that check; the bridge reservation was released. [Postflight](postflight.json).

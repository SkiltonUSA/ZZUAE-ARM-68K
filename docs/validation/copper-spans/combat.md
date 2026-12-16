# Banshee combat on the A1200

16 December 2026 · ZZUAE 1.0.2-dev · A4000TX · ZZ9000 at 800 MHz

## What changed

When the audio queue runs low, the existing display code sometimes decides
to skip a frame. On AGA, the chipset was still shifting fetched bitplanes
into a private buffer and packing pixels for lines the display would discard.
The experimental `--deferred-output` build skips that work after the first
negative draw decision. It uses the existing decision once per frame.

The shortcut applies to the scalar `toscr_1` path only. It preserves the bit
count and output offset. Bitplane DMA, data latches, pointers, modulos,
Copper writes, interrupts and audio still run. The next frame starts
undecided and the line reset clears the private shift registers and partial
words. Playfield collision checks need the pixels, so collision levels above
one retain the complete path. Bulk fetches, OCS and ECS retain their paths.

## Matched hardware runs

Both builds used the [same input sequence](presentation.md), revised Copper,
68020 interpreter, 2 MiB Chip RAM, PAL, fullscreen 320×256 RGB565, MAX,
no scanlines and Paula at 22,030 Hz. Only the candidate skips unused output.
The 6,000 guest frames include startup and gameplay. Each rate uses the
matching elapsed time from the player. Display FPS counts presentations,
including repeats. The final interval covers the last complete group of 250
presentations, so its guest boundaries can vary.

| Order | Player | Guest FPS | Display FPS | Final interval FPS | Paula gaps |
|---|---|---:|---:|---:|---:|
| 1 | Deferred output | 43.88 | 26.36 | 9.13 | 1,071 |
| 2 | Control | 42.97 | 24.36 | 8.76 | 1,154 |
| 3 | Control | 42.94 | 24.30 | 8.77 | 1,158 |
| 4 | Deferred output | 43.85 | 26.39 | 9.11 | 1,076 |

Across both pairs, display throughput rose from **24.33 to 26.38 FPS**
(+8.4%). Guest throughput rose from 42.95 to 43.86 FPS
(+2.1%). These are total frames divided by total seconds per build.
Mean Paula queue gaps fell from 1,156.0 to 1,073.5 per run (7.1% fewer).
The late interval still falls far short of 50 Hz. Gap counts measure queue
continuity. They do not establish listening quality.

All four sessions executed 104,815,461 guest dispatches and 813,865,163
cycles, reached PC `00029050` and produced final frame hash `d5d4eb80`
and RGB565 MD5 `c88d3439c15090b0fffeaf4b74e03fee`. Each completed 2,647,040
sample frames, returned zero, released its allocation and left Core1 idle.

## Separate profile of guest frames 4,000–6,000

The profiling build used the control path. The timer measured 58.642 s for
2,000 guest frames (34.11 guest FPS), with 501 screen flushes (8.54/s).
The frame counter marks the boundaries. No profiler run enters the paired
averages.

| Scope | Samples | Estimated seconds |
|---|---:|---:|
| Instruction dispatch and execution | 372,771 | 18.97 |
| Cycle and event processing | 372,771 | 38.26 |
| Post-instruction checks | 372,771 | 6.33 |
| Horizontal sync handler | 9,772 | 31.91 |
| Bitplane fetch updates | 8,940 | 12.17 |
| Copper updates | 29,212 | 1.25 |
| Finish drawing | 501 | 1.72 |
| Screen flush | 501 | 1.67 |

These timings overlap. The CPU samples one in 128 dispatches and the chipset
samples roughly one in 64 calls per scope. The estimates multiply measured
ticks by the sampling interval and divide by the calibrated timer frequency
(399,975,140 Hz). Short calls include timer overhead, and rare long events
can skew the estimates. Never add these figures or treat them as a speedup
forecast. All finish and flush calls were timed. Finish includes flush and
excludes earlier partial drawing.

The scalar loop counted 31,252,016 FMODE 2 slots, including 22,712,064 idle
slots. This excludes bulk fetches. The [earlier idle-slot experiment](../../../amiga/uae4arm/records/a1200/IDLE-FETCH.md)
did poorly, so the new path leaves those cycle decisions intact.

## Verification and reproduction

The interactive player also completed a separate 1,200-frame windowed
startup test from Amiga RAM. It presented 844 frames, matched the expected
RGB565 MD5 `72a8a6aa29b3779b0d307b040f9602e2`, completed 529,408 sample
frames with zero Paula gaps and exited cleanly. This test ends before combat.

The interactive 020 ELF matched the standard-input ARM test image byte for
byte. The diagnostic player replaces the input adapter for deterministic
gameplay. Keep it out of installations. The regular 020 player retains the
release host, mapping probe and DF1 offset. The ordinary source preparation
produced identical `drawing.cpp` and `custom.cpp` for this option.

- Ten PAL/NTSC bitplane and Copper pixel checks, 18 A1200 Copper comparisons
  and 192 NEON fill cases passed. These are ARM model tests.
- Four pressure tests cover PAL and NTSC with ordinary and wide fetches.
  They compare the guest frames selected for display, every presented image,
  CPU registers and flags, Chip RAM, event timing and stereo PCM. The wide
  fixture modifies the bitplanes during execution and checks that images
  change after the skipped frames.
- [Timing, hashes and build identities](combat.json) include the independent
  profiler run. Matching final screen and guest counters alone cannot prove
  every intermediate hardware frame or audible output was correct.

Use the [retained development environment](README.md#reproduction) with a
fresh output directory. The following builds use the same 020 compiler and
Copper settings. The source build also accepts
`build_uae4arm_a1200.py --copper-spans --deferred-output`.

```sh
set -e
repo=.context/ZZUAE-ARM-68K
out=.context/aga-combat
tests="$repo/tests/amiga/uae4arm"
py=.tools/amiga-venv/bin/python
build_aga_case() {
    name=$1
    shift
    python3 "$repo/scripts/build_frontier_candidates.py" --engine 020 \
      --candidate reference --connection nuflix-converter-root \
      --output "$out/$name" --copper wait dma palette spans neon "$@"
}
build_aga_case profile --banshee-p96 scalar --combat-profile --host
build_aga_case control --banshee-p96 scalar --host
build_aga_case trial --banshee-p96 scalar --deferred-output --host
build_aga_case 020-full
build_aga_case 020-deferred --deferred-output
cmp "$out/trial/standard.elf" "$out/020-deferred/uae.elf"
"$py" "$tests/check_deferred_output.py" "$out/020-full/uae.elf" \
  "$out/020-deferred/uae.elf" "$out/pressure"
"$py" "$tests/check_copper_spans.py" "$out" --reference full --trial deferred --aga-only --trace-fill
"$py" "$tests/check_aga_events.py" "$out/020-deferred/uae.elf" "$out/events" 72
"$py" "$tests/check_copper_fill.py" "$out/020-deferred/uae.elf"
python3 "$repo/scripts/build_copper_players.py" "$out" "$out/interactive" --deferred-output
```

For the physical comparison, use the [documented command](presentation.md#reproduction)
with `FULLSCREEN` and `FIRE`. Check the return code and Core1 idle status
after each run. Alternate trial/control and control/trial. Parse each log
with `check_banshee_p96.py LOG BUILD_DIRECTORY`. Use a separate six-thousand
frame run for the combat profiler.

# Copper experiments on Cortex-A9

16 December 2026. The 1.0.2-dev test drawer uses the revised 68020 player
and the original 68000 player. Both original players were rebuilt from
retained 0.6.4 inputs and matched the SHA-256 hashes in the 1.0.1 Beta
installer. These measurements predate packaging. The [1.0.2 Beta installer](../../release-notes.md) includes the revised 68020 player and retains the original 68000 player.

The Spectrum Next renderer groups work between visible register changes. On the
Amiga, CPU writes, sprite decisions, bitplane DMA and the blitter restrict which
operations can be grouped. ZZUAE already clips colour spans and suppresses
identical colour writes. The candidate adds the following paths.

* **wait** groups horizontal WAIT comparisons while the masked beam position
  cannot satisfy the target. Each DMA and sprite decision still runs. The
  blitter-dependent, predictive and odd-cycle paths keep their original checks.
* **dma** derives a 32-bit occupancy mask from each existing fetch diagram.
  Copper bus tests use one bit. Plane-specific lookups keep the original table.
* **palette** sends Copper palette writes to COLOR_WRITE at the same beam
  position. The normal dispatcher still handles other writes and Action Replay.
* **spans** joins border fills across unused palette changes and skips the first
  of two same-position writes to the same palette entry during pixel replay.
  Guest register writes still execute. Border-control events remain distinct.
* **neon** fills long uniform RGB565 borders in 32-byte blocks. The scalar
  code handles unaligned edge pixels, short spans and unavailable NEON.

The [Banshee combat profile and matched hardware results](combat.md)
cover the optional 020 deferred-output path and its validation.

## Results

54 matched ARM instruction-model cases passed for the full build against the rebuilt
reference for A500 OCS, A600 ECS and A1200 AGA. The full build enabled all
five options. The first 42 cases also passed with rendering changes alone and
with a further shortcut for full-width playfield lines without palette events.
The latter showed mixed instruction counts and remains diagnostic only.
The additional 12 PAL and NTSC cases exercise plane-count changes, DMA
pointer writes and blitter-dependent WAITs. They verify that the Copper
actually completed a 4,096-byte blit before accepting the blitter fixture. Each case ran 12
guest frames. The suite checks CPU registers and flags, Chip RAM, cycles,
event state, final pixels and every captured non-audio frame. The Paula
pressure cases also matched stereo PCM. Each NEON border fixture exercised
3,936 calls covering 1,954,560 pixels. Scalar controls recorded zero calls.
The isolated NEON test passed 192 alignment, colour and length combinations
per CPU build, including guard bytes, stack, FPSCR and D0–D31 checks.

The full AGA build passed ten independent PAL and NTSC pixel tests across
four fetch modes and mid-line palette changes. Corrupted samples were rejected.

The table counts complete 100,000-instruction Unicorn batches in 12 PAL
frames. It estimates instruction volume only. Border cases benefit most.
The AGA dense case does slightly more work with the full build.

| Model and fixture | Reference | Render | Full |
|---|---:|---:|---:|
| A500 border | 2460 | 2426 | 2427 |
| A1200 border | 2675 | 2641 | 2643 |
| A500 dense | 2338 | 2335 | 2336 |
| A1200 dense | 2631 | 2633 | 2638 |

### A4000TX hardware

[Run data and build hashes](hardware.json) cover 16 runs on an A4000TX at
the existing 800 MHz setting. All used PAL, MAX, scanlines off and no
joystick input. Each pair matched the CPU counters, PC, guest hash and
final RGB565 image. Every run restored the cache and registers, released
memory, returned zero and left Core1 idle without a reported fault.

#### Banshee demo on A1200

Kickstart 40.68, 68020 interpreter. Two opposite-order comparisons of the
same 1,200 guest frames in a Workbench window. Paula was set to 22,050 Hz
and the driver reported 22,030 Hz. Each run queued, submitted and completed
529,408 samples per channel with zero reported gap events.

| Order | Player | Presented | Deferred | Live seconds | Presented FPS |
|---|---|---:|---:|---:|---:|
| 1 | Reference | 726 | 474 | 24.412 | 29.74 |
| 2 | Copper diagnostic | 823 | 377 | 24.384 | 33.75 |
| 3 | Copper 1.0.2-dev | 835 | 365 | 24.370 | 34.26 |
| 4 | Reference | 712 | 488 | 24.408 | 29.17 |

The diagnostic and development builds use the same tested ARM image.
The development player retains the release host's session timeout and
allows unlimited normal play. Combined presentations divided by combined
live time increased from **29.46 to 34.01 FPS (+15.5%)**. Audio paced
the guest at approximately the same speed. This measures frames actually
presented by the host during startup and intro. It does not measure unique
gameplay frames or establish audible quality.

The [longer Banshee tests](presentation.md) break down the presentation costs. The two Copper runs spent
11.704 seconds in the Picasso96 drawing timer and 5.353 seconds in the
copy-wait timer across 1,658 presentations. That is approximately 7.06 ms
and 3.23 ms per presentation. The host and ARM can overlap work, so these
numbers cannot be added together as a predicted saving. The follow-up separates bitmap
handover, blit submission and completion.

With live display and audio off, two runs per player in Copper, reference,
reference, Copper order reduced mean time for 800 guest frames from 12.249
to 11.830 seconds (3.4%). The earlier pre-reboot pair of 12.260 and 11.833
seconds is excluded from these means.

#### A500 compatible player

Kickstart 1.3, expanded memory, no display or audio. One matched pair per
configuration. Each row has its own reference.

| Boot workload | Frames | Path | Reference (s) | Trial (s) |
|---|---:|---|---:|---:|
| Frontier | 1,100 | Full | 12.634 | 12.874 |
| Frontier | 1,100 | Rendering only | 12.619 | 12.638 |
| State of the Art | 1,000 | Full | 14.826 | 15.173 |
| State of the Art | 1,000 | Rendering only | 14.853 | 14.901 |

The full path took more time in both A500 comparisons. Keep the compatible
player unchanged. These short boots do not cover flight or the later
colour-intensive demo sequence. The earlier Slam Tilt reference freeze
remains unexplained and was not retried.

## Reproduction

Run in the development workspace with retained inputs, the original mounted
Podman toolchain and the test environment. Use a fresh directory for each
build. The reference refuses to link if either chipset object differs from
its archived hash. No commercial media is required for the model tests.

```sh
repo=.context/ZZUAE-ARM-68K
out=.context/copper-validation
tests=$repo/tests/amiga/uae4arm
for cpu in 000 020; do
  for trial in ref full render tuned; do
    case $trial in
      ref) set -- baseline ;;
      full) set -- wait dma palette spans neon ;;
      render) set -- spans neon ;;
      tuned) set -- wait dma palette spans neon plain ;;
    esac
    python3 "$repo/scripts/build_frontier_candidates.py" --engine "$cpu" \
      --connection nuflix-converter-root --candidate reference --host \
      --output "$out/$cpu-$trial" --copper "$@" || exit 1
  done
done
py=.tools/amiga-venv/bin/python
"$py" "$tests/check_copper_fill.py" "$out/000-full/uae.elf" "$out/020-full/uae.elf"
"$py" "$tests/check_aga_events.py" "$out/020-full/uae.elf" "$out/aga" 72
for trial in full render tuned; do
  "$py" "$tests/check_copper_spans.py" "$out" --trial "$trial" --trace-fill --count-batches
done
```


The regular source builds accept `--copper-spans` in `build_uae4arm.py`,
`build_uae4arm_jit.py` and `build_uae4arm_a1200.py`. Recompile both custom
and drawing together. The machine builder checks the build record and links
the context-preserving assembly routine. For the retained development
workspace, build the verified playback binaries in an isolated folder.

```sh
python3 "$repo/scripts/build_copper_players.py" "$out" "$out/players" \
  --launcher-assets "$repo/.context/layout-101-launch-button"
```

Keep the generated 68000 binary for comparison only. The test drawer uses
the original compatible, FPU and Cyclone players. Select A1200 with the
68020 interpreter and FPU off to use the tested path. The file is named
`ZZUAE-JIT` because it contains both 68020 execution modes.

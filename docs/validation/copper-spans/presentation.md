# Banshee gameplay and Picasso96

16 December 2026 · ZZUAE 1.0.2-dev · A4000TX · ZZ9000 at 800 MHz

The earlier 1,200-frame test ends before gameplay. A joystick-only follow-up
still ended on the same screen at frame 3,600. The gameplay test now clicks
the mouse at guest frames 1,800 and 2,800, fires at 3,200, 4,000 and 4,800,
and moves left and right at 3,400 and 3,600. This test input stays out of
interactive builds. The final capture shows the aircraft in combat over water.

## Results

One run per configuration. The same 6,000 guest frames include startup,
the title sequence and gameplay. Display FPS counts host presentations,
including repeated images. Guest FPS uses the ARM session's boot interval.
The last interval covers the final complete group of 250 presentations
logged before exit. Its guest boundaries differ across runs.

| Player and display | Frames shown | Guest FPS | Display FPS | Last interval FPS | Paula gaps |
|---|---:|---:|---:|---:|---:|
| Original Copper, 640×480 window | 2,652 | 42.04 | 18.56 | 8.42 | 1,176 |
| Updated Copper, 640×480 window | 2,834 | 42.20 | 19.91 | 8.54 | 1,176 |
| Updated Copper and burst stores, 640×480 window | 2,829 | 42.06 | 19.81 | 8.48 | 1,178 |
| Updated Copper, 320×256 PAL fullscreen | 3,398 | 42.91 | 24.27 | 8.76 | 1,151 |

Hardware run order was updated Copper, burst stores, original Copper, then
updated Copper fullscreen. The three windowed builds used 32-bit bitmaps.

Windowed Copper delivered 182 more presentations over the sequence, a
7.3% increase in average presentation rate. Late in the run both windowed
paths delivered about 8.5 presentations per second. Both logged 1,176
late Paula queue observations. Those counts cannot tell us exactly how
long the gaps lasted or how the result sounded.

## Where the time went

The windowed Copper run spent 6.80 ms per presentation inside
`BltBitMapRastPort` and 0.043 ms in `WaitBlit` over the first 2,500
presentations. This is host wall time and can overlap guest execution.
The host still unlocks the bitmap before drawing and waits before granting
the next ARM write. A separate conversion and handoff timer averaged 3.27 ms.

The optional `ZZUAE_NEON_P96_STORE` path reuses the existing 32-byte copy
loop on converted 32-bit rows, leaving pixel order and scaling unchanged.
It reduced the observed handoff to 3.17 ms but failed to improve the
whole run. Keep scalar stores and the existing NEON conversion and border
fills. The experiment stays behind a build flag.

For Banshee, try **Fullscreen PAL** with the 68020 interpreter. The installed
mode used a 16-bit bitmap. Host drawing fell from 6.92 to 1.56 ms per
presentation and handoff from 3.27 to 1.72 ms. Average display rate increased
21.9% over windowed Copper. This comparison changes both resolution and
colour depth. The low-resolution mode samples every other source column
and retains every PAL source row. Keep the window for high-resolution text.

The final 250-presentation interval still took 28.54 seconds in fullscreen.
The display change alone cannot recover real-time playback. The
[combat follow-up](combat.md) measures the guest CPU, event processing and
AGA work separately and tests skipping unused output on deferred frames.

## Test conditions and checks

- A1200, Kickstart 40.68, 2 MiB Chip, 68020 interpreter, PAL, MAX display
  rate, scanlines off, Banshee demo in DF0. No disk writes.
- Paula direct stereo, 22,050 Hz requested, 22,030 Hz actual. Each run
  completed 2,647,040 queued sample frames with no device error.
- Final RGB565 MD5 `c88d3439c15090b0fffeaf4b74e03fee`, guest frame hash
  `d5d4eb80`. All hardware runs returned zero, restored registers and MMU,
  released memory and left Core1 idle. [Measurements and build hashes](presentation.json).
- ARM-model tests exercise all RGB565 colours, both 32-bit formats,
  320 and 640 pixel widths, guard bytes, preserved registers and FPSCR.
  The 192-case Copper fill check also passes on both Copper binaries.

## Reproduction

Use the [Copper build environment](README.md#reproduction) with the original
mounted toolchain. The builder reproduces the retained platform and display
objects before enabling scripted input. The diagnostic builds below reject
unbounded sessions and use the normal player timeout for bounded runs.
Recorded hardware tests used the release host with the same timers and a
6,000-frame limit supplied on the command line. File paths can affect the
compiled diagnostic strings and hashes.

```sh
repo=.context/ZZUAE-ARM-68K
out=.context/banshee-validation
for variant in reference copper burst; do
  store=scalar
  set -- wait dma palette spans neon
  case "$variant" in
    reference) set -- baseline ;;
    burst) store=burst ;;
  esac
  python3 "$repo/scripts/build_frontier_candidates.py" --engine 020 \
    --candidate reference --host --connection nuflix-converter-root \
    --output "$out/$variant" --banshee-p96 "$store" --copper "$@" || exit 1
done
.tools/amiga-venv/bin/python "$repo/tests/amiga/uae4arm/neon_row.py" \
  "$out/burst/uae.elf" --accelerated --p96-store
```

Use the isolated diagnostic with a fresh launcher token, Workbench stack
262144, a local demo disk and Kickstart. Supply `FIRE` to enable guest
input. Add `FULLSCREEN` for native PAL. Save the exit code as
`PLAYER_RC=0` only on success, include the final RGB565 MD5 and post-run
clock status in the log, then validate the log with the matching build directory.

```sh
python3 "$repo/tests/amiga/uae4arm/check_banshee_p96.py" LOG BUILD_DIRECTORY
```

```text
ZZUAE-CopperTest <token> RUN <BansheeDemo.adf> 6000 ROM <Kick31.rom> MODEL A1200 RAM EXPANDED FPS MAX ENGINE INTERPRETER020 VIDEO PAL LIVE AUDIO PAULA RATE 22050 FIRE SCANLINES 0 JOY OFF
```

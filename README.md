# ZZUAE 1.0.2 Beta — Amiga OCS/ECS and experimental AGA emulation on ZZ9000

<!-- current-release -->

[**Download ZZUAE 1.0.2 Beta for AmigaOS**](https://github.com/SkiltonUSA/ZZUAE-ARM-68K/releases/download/v1.0.2-beta/ZZUAE-1.0.2-beta-amipkg.lha) · [Release notes](docs/release-notes.md) · [Changelog](CHANGELOG.md)

Choose your Amiga, Kickstart ROM and boot disk on **Quick start**, then
select **Launch**. The five sidebar pages keep the current machine, boot
media and activity log in view.

![ZZUAE 1.0.2 Beta on Workbench showing Quick start with the experimental A1200 selected](docs/screenshots/launcher-102.png)

[Launcher guide](docs/launcher-102.md) · [Installed build identities](docs/production-102.json) · [Folder layout](docs/installation-layout.md) · [Known limits](docs/remaining-work.md)

## What's new in 1.0.2 Beta

- Quick start, CPU & memory, Display, Audio & input and Settings replace the single setup form.
- The 68020 player processes Copper colour changes in groups and skips some
  pixel conversion on discarded AGA frames. The interpreter remains the default.
  [Banshee tests](docs/validation/copper-spans/combat.md) show faster presentation,
  with slowdowns and audio gaps still present in heavy combat.
- The standard 68000, FPU and Cyclone players retain their previous builds.
  [Package checksums](docs/installer-refresh-inputs.json) identify each binary.
- The installer includes the folder layout, distinct media icons, and startup
  and loading panels from the 1.0.1 builds.

<img src="amiga/uae4arm/assets/zzuae-logo.png" alt="ZZUAE" width="180">

Amiga emulation on the ZZ9000 Cortex-A9, with a native AmigaOS MUI launcher.
Based on [Chips-fr/UAE4ARM](https://github.com/Chips-fr/uae4arm-rpi), using
[Xanxi’s XACP framework](https://github.com/Xanxi-Amiga/XACP-ZZ9000) for the
68K/ARM execution model.

## Development validation

The [1.0.2-dev Copper results](docs/validation/copper-spans/README.md)
cover the A1200 interpreter at 800 MHz. In two matched Banshee demo
startup/intro comparisons with Paula sound, window presentation averaged
**29.46 FPS on the reference and 34.01 FPS with the changes**. All four
runs reported zero audio gaps. These figures count host presentations
during startup.

A [6,000-frame Banshee test including gameplay](docs/validation/copper-spans/presentation.md)
averaged **18.56 FPS on the reference and 19.91 FPS with Copper** in a
640×480 window. **Fullscreen PAL** reached **24.27 FPS** with Copper at
320×256. Late in the run all three were below 9 presentations per second
and Paula audio gaps persisted.

In [two further fullscreen comparisons](docs/validation/copper-spans/combat.md),
the experimental A1200 player skipped pixel packing on frames the display
had already declined. Average display rate rose from **24.33 to 26.38 FPS**
and guest execution from **42.95 to 43.86 FPS**. The last complete interval
averaged 9.12 displayed FPS with the change. Heavy combat still has audio
gaps. The original A500 player performed better in its tests.

[Experimental JIT, self-modifying-code and FPU checks](docs/validation/jit-fpu/README.md)
pass in the instruction model. Bounded A600 interpreter/JIT boot comparisons
also pass on hardware. A [bounded FPU diagnostic](docs/validation/jit-fpu/fpu-probe.md)
passes at 800 MHz. The [full FPU player](docs/validation/fpu-clock/README.md)
supports calibrated stock/800 MHz timing. Physical validation includes PAL/NTSC
boot, Banshee gameplay, audio delivery and clean exit. Heavy-game audio gaps remain.
Stock timing was checked in the instruction model; physical tests kept 800 MHz.
JIT remains experimental and the interpreter stays the default.

[0.6.4 CPU compatibility follow-up](docs/validation/cpu-compatibility-064/README.md)
extends self-modifying-code, FPU rounding/register restoration and game checks.
It retains the released ARM payloads and documents the remaining limits.

[Frontier CPU experiments](docs/validation/frontier-cpu/README.md) cover division
timing, guarded RAM access, multiply grouping and Blitter clears. These are
isolated test builds; the release and interpreter default remain unchanged.

[Extended CPU/audio checks](docs/validation/extended-compatibility/README.md)
pass clean exit for four further bounded runs. Banshee records zero gaps with
the interpreter and 638 with JIT; no new listening or performance gain is claimed.

With sound off, 25/30 FPS now limits drawing rather than slowing the emulated
Amiga. [Cadence and lifecycle checks](docs/validation/cadence-integration/README.md).

## Included features

- Experimental A1200/AGA profile alongside A1000, A500, A500 Plus and A600.
- A600 IDE hard-disk images, with journalled file-image writes and read-only mode.
- Read-only physical USB SD access through Poseidon, including large RDB disks.
- Optional A600 2/4/8 MiB Fast RAM alongside 2 MiB Chip RAM, including the 68020 interpreter.
- Correct missing-FPU exception recovery so A600 68020 USB boot passes SetPatch (FPU off).
- Completion-driven USB reads: **54% fewer recorded audio gaps** in the initial AGS comparison.
- USB-specific audio reserve: **30–36% fewer gaps** in follow-up 68000 tests; other media retain their previous buffering.

See the [changelog](amiga/uae4arm/CHANGELOG.md),
[hard-disk guide](amiga/uae4arm/HARD-DISKS.md) and
[AGS audio measurements](amiga/uae4arm/records/ags-audio/README.md).

## Public AmiPkg download — 1.0.2 Beta

[Download the signed AmiPkg and checksums](https://github.com/SkiltonUSA/ZZUAE-ARM-68K/releases/tag/v1.0.2-beta).
Back up your existing drawer before upgrading. Extract the **AmiPkg LHA**,
open its drawer and double-click **Install**. Choose a destination and
follow the dependency checks. Supply your own Kickstart ROMs and disks.

The installer includes Xanxi’s scanline tools, the README, credits and
licence. It leaves the firmware and board clock alone. Standard XACP works
without the optional clock service. [Installation and dependency checks](docs/amiga-uae4arm-installer.md).

### Run from Shell

From the installed ZZUAE drawer:

```text
Stack 131072
ZZUAE
```

For testing:

```text
Stack 131072
ZZUAE -test
```

`-test` enables frame limits, capture controls, the FPS counter and borders.
**F5** captures a screenshot. Select the machine, ROM and disk, then **Launch**.

## A600 and A1200 hard disks

Both profiles can mount RDB HDF images below 2 GiB. On A600, Workbench 2.0 boot, persistent writes and read-only operation
passed physical tests. [Mounting guide](amiga/uae4arm/HARD-DISKS.md) ·
[Results and screenshots](amiga/uae4arm/records/a600-hdf/README.md).
The file-image backend is limited to images below 2 GiB. Physical USB SD reads
use 64-bit byte offsets and do not have that limit. AGS Classic ECS has been
tested through this USB path; the main AGA AmigaVision image needs AGA, and
A1200 now boots AGS Classic ECS through read-only
physical USB. [Test results and setup](docs/validation/ags-a1200-usb/README.md).
Physical USB SD access is read-only. A600/A1200 support the 68020 interpreter with FPU off; the compatible A600 path is also retained.

## Model configuration

The launcher provides **2/4/8 MiB Fast RAM** to A1000, A500,
A500 Plus and A1200 alongside A600. Chip/Slow RAM follows the selected model.
Use an interpreter with FPU off; A1200 requires 68020. Sound, controllers,
RTC, display and floppy options are shared. IDE/USB SD and PCMCIA remain
A600/A1200 features. [Configuration and validation](docs/validation/model-memory/README.md).

## AGS selector audio

Completion-driven USB reads reduced recorded audio gaps **383 → 175 (54% fewer)**
in a matched 6,000-frame A600/Paula test. Both runs completed 771 reads with
zero storage errors and clean shutdown. A follow-up reserve comparison reduced
gaps **185 → 129/119**, with roughly 74 ms more initial buffering. The corrected
68020 interpreter also improved **307 → 229 (25%)** with the larger reserve.
These are separate comparisons; do not add the percentages. Some gaps remain; measurements
cover boot and selector playback. [Technical explanation and results](amiga/uae4arm/records/ags-audio/README.md).
Queue-gap totals include silent boot buffers; they are not counts of audible
interruptions. New [buffer-level diagnostics](docs/validation/extended-compatibility/ags-gap-signal/README.md)
separate silent and nonzero output without changing playback. Startup gaps
involving nonzero audio remain; listening acceptance is pending.

The packaged build supports read-only physical USB SD access and optional
A600 2/4/8 MiB Fast RAM. Select **68000 compatible** or **68020 interpreter**,
with **FPU off**. [A600 68020 boot fix](amiga/uae4arm/records/ags-audio/A600-68020.md).

Earlier USB checks confirm readable AGS media
and A1200 audio through both Paula and AHI, but delivery gaps remain. A 25 FPS display cap reduces
reported gaps from 227 to 192 in one A1200/Paula control, without eliminating
them. A low gap count from a silent boot is excluded from music comparisons.
[Current AGS checks](docs/validation/extended-compatibility/ags-followup/README.md).
Longer A600/68020/Fast8 checks complete 6,000 frames with 32 reported Paula gaps
and 43 AHI gaps, zero disk errors and clean shutdown. Listening remains pending.
[Sustained selector checks](docs/validation/extended-compatibility/ags-sustained/README.md).
[Periodic diagnostics](docs/validation/extended-compatibility/ags-audio-phases/README.md)
locate most gap events during boot/music startup. Later sampled selector playback
has no additional gaps for about 65 seconds on A600 and 80 seconds on A1200;
this is not listening acceptance.
A [USB cache experiment](docs/validation/extended-compatibility/ags-usb-cache/README.md)
reduces read-service cost but shows no repeatable audio improvement; it remains
disabled in normal builds.

## A1200 development research

A private zero-cycle blitter-service shortcut improved Banshee by **1.68–1.83%**
in repeated tests. Wider Slam Tilt tests matched guest state and pixels but showed
no useful speed gain. It remains an experimental result, not a change to the current packaged player.
[Measurements and validation](amiga/uae4arm/records/a1200/BLITTER-WIDER.md).
[Follow-up event profiling](amiga/uae4arm/records/a1200/EVENT-COSTS.md) identifies
display-state completion and line setup as larger targets than event scheduling.
These measurements are not a new speedup or audio fix.
[Display-decision tests](amiga/uae4arm/records/a1200/DECISION-COSTS.md) separate
bitplane and sprite costs. A smaller sprite DMA loop matched output but ran
0.76% slower in the test pair, so the installed build is unchanged.

[NEON sprite tests](amiga/uae4arm/records/a1200/SPRITE-NEON.md) match output across
four hardware runs but improve Banshee by only 0.33–0.36%. The candidate remains
private; audio gaps remain.
[Exact scroll caching](amiga/uae4arm/records/a1200/SCROLL-CACHE.md) passed correctness
checks but ran 2.36% slower. This local optimisation round is complete; the
installed build remains unchanged.
[Copperline review](amiga/uae4arm/records/a1200/COPPERLINE-REVIEW.md) identifies
cached DMA planning as an investigation path. Its Cranelift JIT is not compatible
with our ARM32 target; no Copperline code has been incorporated.



<details>
<summary>Earlier release: 0.5.7 Beta</summary>

- Corrected Copper WAIT prediction and CPU/register synchronization.
- Skip drawing frames that audio pressure would discard, while keeping guest CPU,
  chipset and audio timing running.
- State of the Art, 6,000 guest frames: **14.60 → 17.17–17.26 average displayed
  FPS**, about **18% higher**. Elapsed time: **148.73 → 138.50–138.55 seconds**.
- Eight Copper regression cases passed. Final guest state and pixels matched in
  the physical comparisons.

**Still unresolved:** the coloured-tile scene remains slow and audio gaps remain.
Its separate diagnostic profile reaches only about **4 displayed FPS**; the
whole-demo average above is not the slow scene's FPS. These are emulation-cost
and ordering issues, not evidence of faulty Copper hardware.
[Issues, fixes, measurements and limitations](docs/amiga-uae4arm-copper-profile.md).

The compatible-68000 player includes these changes. Experimental JIT/FPU
algorithms are unchanged. Both download packages include the updated player.

**Earlier benchmark caveat:** historical timings below may include background
RAM-disk stalls and need controlled remeasurement. The new Copper comparison was
performed after cleanup. [RAM-disk findings](docs/amiga-uae4arm-ram-disk-stall.md).

</details>

<details>
<summary>Earlier release: 0.5.5 Beta</summary>

![Earlier ZZUAE 0.5.5 Beta launcher](docs/screenshots/launcher-055.png)

The optional JIT player combines register grouping, earlier drawing/audio-pressure
selection and batched exception setup. Alien Syndrome's 3,000-frame window/AHI
run improved **75.95 → 69.99 seconds (+8.52%)** against the earlier corrected JIT
baseline. Guest state and PCM totals matched. This is throughput, not gameplay FPS.

Updated accelerated builds retain a **32 MiB translation cache** and use a
**72 MiB runtime** to accommodate the larger heap for A600 Fast RAM.
Compatible 68000 remains the default. Audio gaps and the earlier long-run timeout
remain unresolved. [Measurements, build flags and validation](docs/amiga-uae4arm-jit-batch.md).

The 0.5.5 Beta also added DF1 and independent read lights. The optimisation timings
above were recorded before those additions. Final feature-build validation took
74.74 seconds for the same 3,000-frame Alien Syndrome window/AHI check; audio gaps
remain. [Two-drive verification](docs/amiga-uae4arm-df1.md).

</details>

## Features

- A1000, A500, A500 Plus and A600 OCS/ECS profiles; experimental A1200/AGA.
- Model-specific RAM, including 2/4/8 MiB Fast RAM; file HDF mounting and read-only physical USB SD access on A600/A1200.
- 68000 emulation on Cortex-A9; Copper, Blitter, CIA, floppy and Paula emulation.
- Per-machine Kickstart selection and ADF loading.
- Startup checks for Kickstart and Workbench disks, with OK / MISSING / INVALID status.
- 4:3 Workbench window, up to 640 × 480 and fitted to smaller screens, with an ARM-written Picasso96 bitmap.
- 25, 30, 50 or MAX FPS display choices; audio-paced PAL guest timing when sound is on.
- Paula direct, AHI stereo, or sound Off.
- Keyboard, mouse and Amiga port-2 joystick input; three guest fire buttons.
- Joystick tester, saved settings, startup/error log and cooperative Stop/Amiga+F10 exit.
- Read-only disks or temporary writes to an in-memory copy.
- Test-only F5 screenshot capture to BMP; fullscreen F9 cycles Xanxi ZZScanlines; Amiga+F10 exits.
- Bundled Xanxi ZZScanlines firmware utility, with an install-missing helper.
- Saved ZZScanlines On/Off switch with Classic, Soft and Gradient styles for PAL fullscreen. No software scanlines in windows.
- Guarded NEON pixel conversion at 640-pixel width; scalar fallback for smaller windows.
- Matching colour Workbench icon and opening/loading splash screens with shortcuts.

### Display and controls

- Window, Fullscreen PAL or Fullscreen HiRes.
- Window status lights: green running, then independent red DF0 and DF1 read lights.
- Optional real-time clock, initialised from AmigaOS time; host clock remains untouched.
- Browse or eject DF0 and DF1 in Quick start. Press **Amiga+Esc** during play to swap floppies.
- Mouse capture: click the picture; menu/release: **Amiga+Esc**; exit: **Amiga+F10**. Plain Esc reaches the guest. [Mouse and HiRes details](docs/amiga-uae4arm-mouse.md).
- PAL 320 × 256 for games; **Fullscreen HiRes 640 × 512** for sharper text; 4:3 scaling in window mode.
- Test-only **ZZ9000 FPS** counter and decorative border. The counter measures completed display presentations.
- `-test` exposes bounded runs, F5 capture, FPS and border; normal play forwards F5 to the guest.
- Optional **68882 (experimental)** guest FPU in accelerated 68020 modes, backed by Cortex-A9 VFP. [Details and precision limits](docs/amiga-uae4arm-fpu.md).
- Workbench display preferences remain unchanged.

![Native PAL fullscreen with FPS counter](docs/screenshots/pal-fps.png)

The current AmiPkg includes these display controls; historical measurements
below retain their original build identities.
[Launcher settings](docs/launcher-102.md) · [Implementation and validation](docs/amiga-uae4arm-presentation.md).

[Amiberry, FS-UAE and Retro-Amiga source review](docs/amiga-uae4arm-amiberry-fsuae-review.md):
ARM32 JIT opportunities, platform constraints and interface ideas. No code from
these projects was imported by this update.

## Requirements

| Component | Requirement |
|---|---|
| Amiga | AmigaOS 3.x; 68020-compatible host executable |
| ZZ9000 | XX19c/XACP runtime used by this prototype; available application Core1 |
| Memory | 64 MiB available ZZ9000 RAM for the compatible player; 72 MiB for updated accelerated players, plus OS/UI headroom |
| Display | Picasso96 and a supported 32-bit RTG Workbench for direct window rendering |
| Launcher | MUI 3.8 or later |
| Joystick | lowlevel.library V40; available buttons depend on controller reports |
| Sound | AHI unit 0 for AHI output; native audio.device for Paula direct |
| Media | Matching Kickstart ROM and Workbench/game disk images supplied separately |

Development has been tested on an A4000TX with TF4060. The TF4060 is the tested
configuration, not a hard-coded requirement; slower host CPUs remain unmeasured.
Only one application may use Core1 at a time.

## Screenshots

[Current Quick start window on Workbench](docs/screenshots/launcher-102.png)

### Earlier multitasking comparisons

Captured on the physical A4000TX/ZZ9000, with native FinalWriter running beside
ZZUAE. Badlands shows its **demo race**; Alien Syndrome shows its **title screen**.
These historical 0.5.3 comparisons use the former software scanlines inside the game window.
0.5.4 uses FPGA scanlines exclusively; their effect cannot be captured in a framebuffer screenshot. Click an image
for the full-size Workbench capture.

| Game | Scanlines Off | Soft scanlines |
|---|---|---|
| Badlands — demo race | ![Badlands without scanlines](docs/screenshots/badlands-multitasking-clean.png) | ![Badlands with scanlines](docs/screenshots/badlands-multitasking-scanlines.png) |
| Alien Syndrome — title | ![Alien Syndrome without scanlines](docs/screenshots/alien-multitasking-clean.png) | ![Alien Syndrome with scanlines](docs/screenshots/alien-multitasking-scanlines.png) |

### Earlier startup and loading screens

| Opening splash | Loading splash |
|---|---|
| ![Opening splash](docs/screenshots/startup.png) | ![Loading splash](docs/screenshots/loading.png) |

### Three-button joystick tester

![Joystick tester](docs/screenshots/joystick.png)

### Workbench 2.0 in the A500 Plus profile

![Emulated Workbench 2.0](docs/screenshots/workbench20.png)

## Optimisation results

### Development: 32 MiB JIT cache

Repeated Alien Syndrome startup tests improved **66.14 → 68.87 emulated FPS
(+4.12%)** with a 32 MiB translation cache. This experimental JIT build requires
**64 MiB of free ZZ9000 RAM** for its runtime allocation and is included in the
experimental players in the historical 0.5.7 Beta tests. The slower guarded direct-RAM path remains disabled.
The initial cache experiment diverged in Frontier; the subsequent timing fix
resolved that recorded endpoint mismatch.
[Implementation, measurements and limits](docs/amiga-uae4arm-direct-ram.md).

**JIT timing diagnostic:** both cache sizes now match the interpreter's cycle
count, final PC and frame hash in a 3,000-frame Frontier hardware test. The
isolated mode fixes instruction/event timing and bounds JIT metadata, but is
slower than the interpreter. It is not the installed or released default.
[Causes, tests and measured results](docs/amiga-uae4arm-jit-timing.md).

**ARM constant loading:** using MOVW/MOVT instead of literal loads improved the
same Frontier diagnostic from **58.95 → 58.27 seconds (+1.17% throughput)**.
Two runs per variant matched guest cycles, final PC and frame hash. This remains
an execution-time measurement, not gameplay FPS; 0.5.5 includes this technique.
[Tests and results](docs/amiga-uae4arm-jit-constants.md).


### Development: event-bounded JIT and A9 bitfields

New isolated tests combine register-only instruction groups, chipset-event
budget checks, a shared metadata lookup and the Cortex-A9’s A32 bitfield emitter.
Two headless hardware runs per build give these changes against the
instruction-sized MOVW/MOVT JIT reference:

| Workload | Reference | Combined changes | Throughput gain |
| --- | ---: | ---: | ---: |
| Frontier intro, 3,000 guest frames | 58.33 s | 56.76 s | +2.77% |
| Alien Syndrome startup, 1,800 guest frames | 33.24 s | 32.91 s | +0.99% |
| A600 Workbench 2.0 boot, 1,800 guest frames | 22.74 s | 22.62 s | +0.53% |

Final guest cycles, PC and frame hashes matched. These are execution-time
measurements, not gameplay FPS. The corrected JIT remains slower than the interpreter on all three workloads;
these earlier results preceded the combined 0.5.5 build.
[Implementation, failed candidates and test results](docs/amiga-uae4arm-jit-events.md)
· [Z3660-AMIX review](docs/amiga-uae4arm-z3660-review.md).


### Development: precomputed JIT opcode classification

Resolving opcode aliases once during CPU setup removes repeated lookups from
the execution loop. Two matched headless hardware runs per build measured:

| Workload | Grouped JIT | Precomputed map | Throughput gain |
| --- | ---: | ---: | ---: |
| Frontier intro, 3,000 guest frames | 56.76 s | 54.43 s | +4.29% |
| Alien Syndrome startup, 1,800 guest frames | 32.92 s | 31.57 s | +4.30% |
| A600 Workbench 2.0 boot, 1,800 guest frames | 22.64 s | 21.72 s | +4.24% |

Guest results matched, with clean shutdowns. A bounded windowed AHI run also
improved **3.69%**; audio queue gaps remain. This remains an opt-in JIT
experiment; these figures are not gameplay FPS, and the corrected JIT still
trails the interpreter. These earlier measurements preceded the 0.5.5 combined build.
[Profiling, implementation and test evidence](docs/amiga-uae4arm-jit-profile.md).

### Development: register groups and audio scheduling

Expanding safe register-only JIT groups improved measured throughput by
**1.99% in Frontier**, **3.43% in Alien Syndrome**, and **3.10% in the live
window/AHI Alien Syndrome test**. Workbench changed by only 0.29%.
Guest cycles, final pixels and CPU state matched the reference.

A separate experiment skips audio-pressure frames before drawing: **1.80%**
faster in the same live workload. These gains are separate, not additive.
The earlier register-group build hit the 150-second deadline in its 6,000-frame
live test. That long-run JIT gate remains outstanding; stable audio is
not established. The combined changes are now in the optional Beta players.
[Service profiling, measurements and validation](docs/amiga-uae4arm-jit-service.md).

### 0.5.4 update

State of the Art now benefits from selecting display frames **before pixel
drawing**, keeping CPU/chipset/Paula execution intact. Two matched runs per
build at a 30 FPS cap improved average displayed FPS **18.46 → 19.74 (+6.93%)**.
Guest instruction/cycle counts, audio-sample counts and final pixels matched;
late audio-queue observations decreased. New settings default to
30 FPS, though this demo does not sustain that target: a longer windowed run
including heavier sections averaged 12.05 displayed FPS. The experimental NEON
bitplane converter was slower and remains disabled.
[Results, profiling and test evidence](docs/amiga-uae4arm-state-of-art.md).


Normal play now offers **Window / Fullscreen** and runs until stopped. Diagnostic
frame limits and capture controls are available through `ZZUAE -test`, or icon
ToolType `TEST=YES`. F9 changes fullscreen ZZScanlines and Amiga+F10 exits; F5 capture is test-only.
Fullscreen offers PAL 320 × 256 or HiRes 640 × 512 without saving Workbench display
settings. [Display options and verification](docs/amiga-uae4arm-display-testing.md).

An earlier 0.5.4 development build added about **5.3%** more startup throughput over 0.5.3:
**49.38 → 52.01 emulated FPS** with Soft scanlines in a matched Alien Syndrome run.
Audio-aware presentation reduced late queue observations **411 → 1** in a longer
run, by deferring **15% of display updates** while preserving guest CPU and PCM
results. Listening acceptance remains pending.

A600 / Workbench 2.0 desktop boots passed with both supplied Kickstart 2.05
revisions. [Audio/NEON results and evidence](docs/amiga-uae4arm-054.md).

The launcher offers **68000 compatible**, **68020 JIT
(experimental)** and a matching **68020 interpreter (test)**. The compatible
68000 player remains the default. The separate ZZUAE-FPU player provides an
optional experimental 68882; FPU instructions use the VFP-backed interpreter
rather than FPU JIT translation. The JIT port corrects
byte-register moves and validates modified RAM code before dispatch.

An earlier 512 KiB-cache comparison showed **no meaningful JIT gain over the
68020 interpreter**:

| Presentation | 68020 interpreter | 68020 JIT |
|---|---:|---:|
| Direct window, Soft scanlines | 49.00 emulated FPS | 48.76 emulated FPS |
| No live window | 68.97 emulated FPS | 69.03 emulated FPS |

These are single 1,800-frame startup comparisons, not sustained gameplay FPS.
The corrected core passes the documented endpoint comparisons, but long-run
audio and broader compatibility remain unresolved. Use **68000 compatible**
for normal play.
[JIT integration, correctness fixes and test evidence](docs/amiga-uae4arm-jit-player.md).
The Beta includes the experimental JIT/FPU players; **68000 compatible** remains the default.

The optional **68882 FPU** uses Cortex-A9 VFP through the interpreter fallback.
Physical arithmetic/rounding tests passed, with complete ARM floating-point
state restoration. It uses double precision rather than full 68882 extended
precision. The supplied Frontier intro ran successfully but recorded **zero FPU
data operations**; its state-save activity is not evidence of FPU acceleration.
[FPU setup, tests and limits](docs/amiga-uae4arm-fpu.md).

### NEON renderer (0.5.3)

Matched 1,800-frame Alien Syndrome startup runs, Direct 640 × 480, audio Off
and MAX frame rate on the A4000TX/ZZ9000:

| Scanlines | Scalar baseline | NEON | Throughput gain |
|---|---:|---:|---:|
| Off | 45.02 emulated FPS | 49.39 emulated FPS | +9.7% |
| Soft | 42.62 emulated FPS | 49.48 emulated FPS | +16.1% |

Guest instruction counts, cycles, final PC and frame hash matched. These measure
startup/title emulation throughput, not sustained gameplay FPS. Off uses the
mean elapsed time of two NEON runs.

With AHI audio and a 25 FPS display cap, a separate 3,000-frame run fell from
63.24 to 60.60 seconds; late audio-queue observations fell from 334 to 34.
PCM delivery completed without device errors; listening acceptance remains pending.
The assembly preserves SIMD state, with scalar fallback when NEON is unavailable.
[Full measurements, stage profiling, validation and JIT investigation](docs/amiga-uae4arm-neon.md).

### Earlier interpreter and renderer work (0.5.2)

Matched 1,800-frame Alien Syndrome startup runs on the A4000TX/ZZ9000,
640 × 480 Direct window, audio Off, scanlines Off and MAX frame rate:

| Build | Mean emulated FPS | Gain over baseline |
|---|---:|---:|
| 0.5.1 baseline | 29.17 | — |
| Batched interpreter exception context | 30.24 | +3.69% |
| Plus cached converted rows and specialised pixel loops (0.5.2) | 44.99 | +54.24% |

Guest instructions, cycles, final PC and frame hash matched. These are uncapped
startup measurements, not gameplay FPS or a promise of full-speed compatibility.
That earlier pass added no JIT, NEON or VFP; NEON was introduced in 0.5.3. [Method, audio results and validation](docs/amiga-uae4arm-optimisation.md).

## Current limits and remaining work

State of the Art still slows in the coloured-tile dancer section. Profiling
identifies Copper execution as the main cost (about 60% of the slow interval).
The corrected predictor and earlier drawing skips improve the full-demo average,
but the scene and audio gaps remain unresolved. State of the Art and Acid in
the House investigations are parked; the measurements are retained as evidence.
[Copper issues, fixes and measured limits](docs/amiga-uae4arm-copper-profile.md).

A1000, A500, A500 Plus and A600 desktop boot checks passed on hardware.
A600 tests used Kickstart 37.350 with 1 MiB and 37.300 with 2 MiB Chip RAM,
plus Workbench 2.0. General A600 game/peripheral compatibility remains pending.
The A1000 profile
uses a preloaded ROM rather than the original disk-bootstrap sequence.

File-backed ADF/HDF writes use a changed-block recovery journal. Physical USB SD
access is read-only on A600/A1200 with the 68020 interpreter and FPU off; the compatible A600 path is also retained.
[In-session DF0/DF1 swapping](docs/validation/session-storage/README.md) now passes
candidate checks, including journalled writes and reinsertion on compatible, FPU
and Cyclone players. These paired players are included in 0.6.4. An experimental
image-backed PCMCIA CF adapter also passes guest-driver read/write tests;
[coverage, setup and limits](docs/validation/storage-compatibility/README.md).
Broader multi-disk-game and peripheral validation remain.
Audio queue gaps are still being investigated; listening and physical joystick
acceptance remain pending. In 0.6.3, normal, accelerated and FPU players separate
sound-off display limits from PAL/NTSC guest time. The earlier slow-motion issue
is corrected in those players. Cyclone retains its separate experimental build.
[Released cadence validation](docs/validation/cadence-integration/README.md).
NEON accelerates the 640-pixel display path. The experimental JIT player
emulates a 68020 and has passed bounded game and Workbench boot checks; wider
compatibility and self-modifying-code coverage remain unfinished. Guest FPU is optional and experimental, using double precision rather than full
68882 extended precision. The OCS/ECS profiles default to the compatible 68000 interpreter. A1200/AGA
uses the experimental 68020 interpreter; its tested JIT was slower and is not
the recommended A1200 path.

ZZScanlines requires compatible FPGA firmware and a supported low-resolution
mode. ZZUAE uses its FPGA interface exclusively for PAL fullscreen, with
Off / Classic / Soft / Gradient selected in the launcher or cycled with F9.
The effect is disabled on exit. Windowed mode has no scanlines; its selectors
are disabled. Existing saved styles migrate on load. The separate bundled
control panel remains available. No firmware or startup changes are made.

## Development

- [Build instructions and implementation](amiga/uae4arm/README.md)
- [Standalone backup/build scope](docs/BUILD.md)
- [Changelog](CHANGELOG.md)
- [Bundled ZZScanlines](amiga/uae4arm/scanlines/README.md)
- [Sound and input](docs/amiga-uae4arm-audio.md)
- [Machine profiles](docs/amiga-uae4arm-profiles.md)
- [Live rendering measurements](docs/amiga-uae4arm-live.md)
- [Initial prototype and SysInfo results](docs/amiga-uae4arm-prototype.md)
- [Verification records](docs/verification/README.md)
- [Credits and licensing](NOTICE.md)

The core is pinned to `fc1cb90afd6b5c6d9bb933d111c4c99c90f37688`.
The shared version lives in `amiga/uae4arm/version.h`.

Development: Codex assisted, Amiga-Bridge MCP.

Current development update: FPS controls and the decorative border are test-only
(`ZZUAE -test`). Normal play shows neither. See [ZZScanlines and Frontier results](docs/amiga-uae4arm-zzscanlines.md).

### PCM audio rate

Sound defaults to **22 kHz PCM**, with **27 kHz PCM** also selectable. Choose **Original PCM rate** to retain about 28 kHz through Paula or 32 kHz through AHI. Paula uses its nearest hardware period (22,030 Hz with a PAL host clock; 22,095 Hz with NTSC); emulated chip clocks, DMA and interrupts retain their original timing. The choice is saved with settings.

**Optional clock control:** Settings includes ZZOverclock: 666.7 MHz or experimental 800 MHz. Standard-speed operation does not require the custom clock service. [Clock settings](docs/clock-settings.md).

[Release documentation and verification checklist](docs/release-process.md).

# ZZUAE remaining work

A4000TX production **1.0.2 Beta** · Public AmiPkg **1.0.2 Beta**. [Release notes](release-notes.md).

## Active work

- [Copper changes](validation/copper-spans/README.md) improved A1200 Banshee
  presentation at 800 MHz. [Scripted gameplay](validation/copper-spans/presentation.md)
  still shows late slowdown and Paula queue gaps. The [combat profile](validation/copper-spans/combat.md)
  identified further savings on deferred frames. Check other AGA workloads,
  playfield collisions, stock clock, AHI, audible output and NTSC on hardware
  before wider release. Keep the original A500 path.

- Broaden experimental JIT, self-modifying-code, Cyclone and FPU compatibility,
  sustained gameplay and input coverage. The interpreter remains the default;
  the tested A1200 JIT was slower. The recorded 6,000-frame Banshee interpreter/JIT
  runs reach gameplay with identical final guest pixels and clean exits, but
  retain audio gaps. [Results](validation/session-storage/README.md).
  The paired Cyclone candidate passes a writable disk-swap run at 800 MHz; the
  0.6.4 Cyclone player includes calibrated stock/800 MHz timing.
  The 0.6.4 follow-up adds first-level Rick Dangerous 1/2 captures and four
  6,000-frame input/PCM/teardown passes across compatible, Cyclone, JIT and
  FPU-enabled paths. JIT still reports audio gaps; the tested games do not
  establish FPU arithmetic acceleration.
  [CPU follow-up](validation/cpu-compatibility-064/README.md).
  The [Frontier experiments](validation/frontier-cpu/README.md) add exact event,
  memory and multiply-group checks. All four candidate hardware
  comparisons finish cleanly but establish no worthwhile speed gain; none is
  promoted. Guarded Chip/Slow RAM is about 2.8% slower in this workload.
- Continue general audio continuity and Paula/AHI listening checks. Heavy scenes
  may miss audio deadlines; clean exit or sample accounting is not listening approval.
  AGS phase diagnostics locate most gaps in boot/music startup, with subsequent
  sampled selector intervals of about 65 seconds (A600) and 80 seconds (A1200)
  without new gaps. Startup and gameplay coverage remain open.
  [Phase evidence](validation/extended-compatibility/ags-audio-phases/README.md).
  The optional USB read-cache experiment reduces I/O cost, but the final matched
  pair has identical gap counts. It is not a promoted audio fix.
  [USB experiment](validation/extended-compatibility/ags-usb-cache/README.md).
  Buffer-level diagnostics now distinguish silent boot gaps from nonzero output:
  A600 Paula has 22 silent / 10 nonzero-neighbour events; A1200 Paula has
  211 / 22 and A1200 AHI 205 / 22. Nonzero events cluster around startup with
  one late event per run. Measure their duration and obtain listening acceptance
  before selecting a buffering change; aggregate counts alone are insufficient.
  [Gap classification](validation/extended-compatibility/ags-gap-signal/README.md).
- Finish broader multi-disk-game checks. Paired session-menu players are included in 0.6.4.
  Compatible, FPU and Cyclone candidates pass guest writes, swaps, reinsertion
  and filesystem checks. Earlier 0.6.3 did not contain them.
- Complete wider PCMCIA CF image/guest-driver validation with the paired
  launcher/player included in 0.6.4. The experimental adapter passes native, ARM and physical
  A600/A1200 FAT file read/write checks. [Evidence and setup](validation/storage-compatibility/README.md).
- Broaden A1200 physical USB gameplay/controller checks.
  After reboot, AGS Classic ECS boots from USBSD:2 with zero storage errors or
  writes. The launcher now allows the 68020 interpreter/FPU-off/read-only path.
  [USB results](validation/ags-a1200-usb/README.md). Fast RAM autoconfig now passes
  on all five profiles; A1200 AGS produces audio with 8 MiB Fast RAM, with
  delivery gaps still present. [Memory results](validation/model-memory/README.md).
- Broaden A600 game/peripheral and physical USB joystick validation.
- Guest FPU remains double-backed, not full 68882 extended precision.

The earlier extension passes JIT/Cyclone self-modification and FPU instruction
checks, plus four physical startup/intro runs. Banshee records zero audio gaps
with the interpreter and 638 with JIT. Gameplay/listening acceptance remains
open. A later USB inventory probe stalled despite Ctrl-C. Reboot cleared it. With the AGS card installed, USBSD:2 now opens and reads
normally. A1200 68020 interpreter tests produce audio through Paula and AHI,
with delivery gaps still present. A600/68020/Fast8 also reaches the selector
and produces audio. Longer A600 runs complete 6,000 frames through both
Paula and AHI with zero storage errors; gaps and listening acceptance remain
open. [Sustained checks](validation/extended-compatibility/ags-sustained/README.md).
The A600 compatible-core run remains on
the AGS launcher text screen and produces silence; its low gap count is not
an audio improvement. [Results and scope](validation/extended-compatibility/README.md).

## Completed

- Extended SMC coverage (byte/word/long rewrites, guest code copies, branch
  retargeting and a 64-KiB boundary) passes the instruction model and physical
  interpreter/JIT/Cyclone runs. Additional FPU negative rounding, remainder,
  scaling and register save/restore pass both interpreter and JIT-selected
  physical runs. Full 68882 precision and all-game compatibility are not implied.
  [0.6.4 CPU follow-up](validation/cpu-compatibility-064/README.md).

- FPU-player clock scaling and bounded PAL/NTSC boot, Banshee gameplay, delivery
  and teardown checks. [Evidence](validation/fpu-clock/README.md).
- Sound-off display caps no longer slow guest time in normal, accelerated and
  FPU players. [0.6.3 validation](validation/cadence-integration/README.md).
- Signed 0.6.3 AmiPkg and matching build identities. These are not pending tasks.

## Parked

Acid in the House and State of the Art investigations; Core0 Copper/AGA and
RasterIX offloading experiments that did not establish a useful end-to-end gain.
Historical measurements remain labelled with their tested builds.

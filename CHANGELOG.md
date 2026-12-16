# ZZUAE changelog

## 1.0.2 Beta

- Replace the single setup form with [five sidebar pages](docs/launcher-102.md).
  Show the machine configuration and selected media on Quick start. Keep
  Launch, the session log and the main keyboard shortcuts visible.
- Use the new A1200 Copper and deferred-output payload in the 020 player.
  Retain the standard 68000, FPU and Cyclone binaries. The signed AmiPkg includes the
  [tested launcher and 68020 player](docs/production-102.json) and the
  folder and launch panel changes from the 1.0.1 builds.

### Development measurements for 1.0.2

- Add [late-game profiling and optional AGA output deferral](docs/validation/copper-spans/combat.md).
  The experimental 020 player skips private pixel packing after the display
  declines a frame. DMA and guest register changes continue.

- Add a [Banshee gameplay diagnostic](docs/validation/copper-spans/presentation.md)
  with guest-timed input and separate Picasso96 blit measurements. Keep the
  experimental 32-bit NEON stores disabled after the hardware comparison.
- Add an optional A1200 Copper build with grouped WAIT comparisons, bitplane
  bus occupancy masks, direct palette dispatch, combined colour spans and
  NEON border fills. The 68020 interpreter remains selected by default.
- Retain the original compatible player after A500 regressions. FPU and
  Cyclone players are unchanged. See [test scope and results](docs/validation/copper-spans/README.md).

## 1.0.1 Beta

- Enlarge the status/log pane on taller screens, retaining compact sizing on small screens.
- Place the bold ZZOverclock heading inside its frame so it remains fully visible.
- Remove the two clock explanation lines; Refresh/Apply results remain in the main log.
- Rename Start to Launch, with a wider red button and centred bold text.

- Give media folders labelled, purpose-specific icons instead of reusing the launcher logo.
- Save an icons-only Workbench drawer with aligned icons and a useful window size.
- Paint launch feedback immediately in an Intuition window, with refresh handling.

- Organise settings, players, guides, licences, logs and installation records under `Support`.
- Keep the launcher, README, licence and media folders in the main drawer.
- Preserve media paths and existing saves during same-volume upgrades; refuse collisions.
- Retain the validated player binaries and ARM payloads unchanged.
- [Installation layout](docs/installation-layout.md).


## 1.0.0 Beta

- Versioned Beta launcher and signed offline AmiPkg release; validated emulation players are retained byte-for-byte and identified separately.
- Include current README, licence, credits, changelog and documented compatibility limits. Existing settings, games and saves are preserved.


## Validation follow-up to 0.6.4

- Extend guest self-modifying-code and FPU regression fixtures; add original
  diagnostic ROMs with guest-side result checks and a bounded gameplay-input
  host builder. Production ARM payloads and defaults are unchanged.
- Record the coverage and remaining limits in the
  [CPU compatibility report](docs/validation/cpu-compatibility-064/README.md).
- Correct the historical disk-swap report to point to its 0.6.4 promotion.

## 0.6.4 Beta

- Promote the validated model-memory, A1200 read-only USB, session disk-swap,
  paired FPU/Cyclone and experimental PCMCIA image candidates.
- Keep interpreter defaults and the exact tested ARM cores. Diagnostic audio
  builds and the optional USB cache are excluded; no audio/FPS gain is claimed.
- Match production launcher/player versions and signed AmiPkg documentation.
  [Builds and installation checks](docs/validation/production-064/README.md).

## Development evidence before 0.6.4

- Add diagnostic-only gap classification using the PCM delivered to Paula/AHI.
  Three physical AGS runs separate silent boot gaps from nonzero-buffer gaps;
  native boundary/precision checks and clean hardware exits pass. Preserve raw
  totals and correct their interpretation in the README. Normal playback and
  packaged binaries are unchanged. [Evidence](docs/validation/extended-compatibility/ags-gap-signal/README.md).

- Add opt-in bounded USB read tracing and a diagnostic-only read cache. Native
  byte/bounds/error tests and four physical AGS comparisons pass; read-service
  time falls 18–20%, but the final pair has identical audio-gap counts.
  Keep the production path unchanged. [Results and limits](docs/validation/extended-compatibility/ags-usb-cache/README.md).

- Extend optional host audio diagnostics with non-silent PCM and display-deferral
  counts. Add a recorded-build verifier and interval analyser. Normal player
  output is byte-identical; the diagnostic retains its ARM payload.
- Separate AGS startup gaps from sampled selector playback: A600/A1200 traces
  show long intervals without new gaps after the initial transition. Listening
  and gameplay acceptance remain open; no production audio algorithm changes.
  [Evidence](docs/validation/extended-compatibility/ags-audio-phases/README.md).

- Extend installed A600/68020 AGS selector checks to 6,000 frames through Paula
  and AHI; record complete audio delivery and clean exits without claiming
  listening acceptance. Reconcile older storage reports with the installed
  candidate and successful USB-card checks.
  [Results](docs/validation/extended-compatibility/ags-sustained/README.md).

- Recheck the installed AGS USB card after reboot: valid RDB, successful reads,
  and bounded Paula/AHI lifecycle checks. Record silent boots separately from
  music playback; retain the interpreter default and the open audio-gap issue.
  [Evidence](docs/validation/extended-compatibility/ags-followup/README.md).

- Share Fast RAM configuration across A1000, A500, A500 Plus, A600 and A1200,
  retaining each model's Chip/Slow RAM layout and interpreter/FPU restrictions.
  Correct the expansion diagnostic to follow Exec memory lists in Slow RAM.
  [Configuration and tests](docs/validation/model-memory/README.md).

- Validate AGS Classic ECS physical USB boot on A1200 after host USB enumeration
  recovered. Allow the A1200 68020 interpreter in the candidate launcher, with
  FPU off and read-only storage enforced.
  [Evidence and limits](docs/validation/ags-a1200-usb/README.md).

- Integrate disk changes in paired FPU/Cyclone candidates. Physical guest
  write/swap/reinsert/readback and clean-filesystem checks pass on compatible,
  FPU and Cyclone players at 800 MHz.
- Add an experimental image-backed PCMCIA CF adapter and IDE/PCMCIA launcher
  selector for A600/A1200 with the 68020 interpreter. Guest CF-driver sector
  read/write/readback and A600/A1200 FAT file transfer pass; wider device coverage remains.
- Keep installed/public 0.6.3 unchanged while these candidates are validated.
  [Builds, evidence and setup](docs/validation/storage-compatibility/README.md).

- Add an opt-in DF0/DF1 session-menu candidate with ASL selection, current-media
  labels, eject/reinsert, sequenced ARM acknowledgement and DMA/write protection.
- Keep existing storage write policies and reject unavailable/in-use images before
  ejecting. Published 0.6.3 players and defaults are unchanged.
- Add linked ARM disk-command and guest self-modifying-code regressions,
  FPU/Cyclone compatibility checks and a separately named gameplay diagnostic.
  Banshee gameplay still reports audio gaps; interpreter remains the default.
  [Validation and promotion limits](docs/validation/session-storage/README.md).

## Unreleased documentation corrections

- Reconcile current features and remaining work with release/validation records;
  distinguish completed, experimental and parked work. Historical test results
  retain their original build identities.
- Documentation only: no executable, installed configuration or release archive
  changed. Published archives retain the README snapshot at their release tag.

The current release is 0.6.4 Beta (launcher build 0.6.4-dev).
Retained runtime identities are recorded in docs/installer-refresh-inputs.json.
The first package used 0.5.0-dev and tag v0.5.0-beta.
Earlier entries describe local development builds.
The product version is maintained in `version.h` and shared by the launcher,
player and build manifests. Artifact hashes distinguish rebuilds of the same
development version. Core/transport protocol identifiers remain independent.

## 0.6.3 Beta

- Integrate display-only sound-off cadence in compatible, accelerated and FPU
  players. Reduced FPS caps no longer slow guest PAL/NTSC execution.
- Keep sound-on scheduling and retained guest cores. Seventeen matched/boundary
  hardware runs and six real-disk menu/lifecycle checks pass at 800 MHz.
- Update player/launcher identities and signed AmiPkg; retain Cyclone separately.
  [Validation and limits](docs/validation/cadence-integration/README.md).

## Earlier development validation

- Add an isolated sound-off cadence candidate: lower display limits skip drawing
  instead of slowing guest PAL/NTSC time. Sixteen paired hardware runs pass;
  six additional fullscreen/rate-boundary cases pass. At that stage installed players and
  release defaults were unchanged; 0.6.3 integrates the correction.
  [Measurements and promotion limits](docs/validation/silent-cadence/README.md).
- Restore the standalone RGB565 mapping definition used by the renderer and
  validate pitch, aperture and cross-section page mapping.

## 0.6.2 Beta

- Add calibrated stock/800 MHz timing to the optional FPU player, including ARM
  pacing and host validation. Keep FPU off by default; no clock change is automatic.
- Fail an FPU run explicitly if ARM floating-point state is not restored.
- Add timer, interpreter/JIT, lifecycle and physical compatibility records.
  Heavy-game audio gaps and double-precision FPU limits remain.
- [Full FPU-player validation](docs/validation/fpu-clock/README.md).

## 0.6.1 Beta

- Correct current-release wording and A600 HDF/USB availability; retain historical benchmark identities. Documentation-only archive refresh; binaries unchanged.

- Numbered AmiPkg release and launcher with optional Settings clock controls.
  Recorded emulator runtimes are retained; normal firmware remains supported.
- Archive documentation refresh: current main README as readme.txt, about.txt
  and licence.txt in every installer/component LHA. No executable changes.
- [Release notes](docs/release-notes.md).

## 0.5.7 Beta (runtime 0.5.7-dev)

- Enable corrected Copper prediction and earlier audio-pressure drawing selection in the packaged compatible-68000 player.
- Preserve the Copper's two-cycle WAIT alignment and commit its state before returning. Synchronize pending Copper work on CPU custom-register access to prevent colour/list/restart ordering regressions.
- Skip drawing before an audio-pressure discard; continue CPU, Copper, Blitter and Paula emulation on every guest frame.
- State of the Art's 6,000-frame window/Paula comparison improved from 14.60 to 17.17–17.26 average displayed FPS (about 18%). Elapsed time fell from 148.73 to 138.50–138.55 seconds. Final guest state and pixels matched.
- Document the remaining coloured-tile slowdown and audio gaps. The profiled slow interval still presents about 4 FPS; the whole-demo average is not the scene's FPS.
- Add eight synthetic Copper regression cases and publish measurements. Original upstream fast-Copper shortcuts failed pixel tests and are not enabled unchanged.
- Refresh the manual ZIP, signed offline AmiPkg installer and matching source archive. JIT/FPU algorithms are unchanged.
- [Copper investigation, fixes and limitations](docs/amiga-uae4arm-copper-profile.md).

## 0.5.6 Beta (runtime 0.5.6-dev)

- Document the background RAM-disk usage-query stall found during Rick Dangerous testing and the confirmed cleanup remedy.
- Removing obsolete development staging reduced the largest measured completion gaps from approximately 380 ms to 88 ms windowed and 79 ms fullscreen; no gaps over 100 ms remained in either repeat. Gameplay confirmation passed.
- Flag historical hardware timings/percentage gains for controlled remeasurement; RAM-disk occupancy was not consistently controlled. Record the reported improvement in Frontier and State of the Art without inventing new FPS figures.
- Add RAM-disk troubleshooting and test-cleanup guidance to the download and installer documentation.
- Rebuild the versioned launcher and players and refresh the signed AmiPkg installer and manual ZIP. Emulation, audio, JIT and scheduling algorithms are unchanged. Installing this release does not automatically clean RAM: or fix unrelated audio issues.
- [Investigation and measurements](docs/amiga-uae4arm-ram-disk-stall.md).

## 0.5.5 Beta (runtime 0.5.5-dev)

- Size JIT metadata from remaining heap space to support larger RAM/two-drive profiles without exhausting the allocator.
- Add optional host-synchronised RTC with matching clock chips and On/Off launcher control.
- Add optional DF1 ADF selection, Browse/Eject and saved settings for a second floppy drive.
- Flash independent DF0/DF1 red read lights beside the green running light in window mode.

- Package the corrected event-bounded 68020 JIT with a 32 MiB executable cache; accelerated players require 64 MiB free ZZ9000 RAM.
- Combine MOVW/MOVT constants, A9 bitfields, precomputed opcode classification, expanded register groups and early drawing/audio-pressure decisions.
- Batch exception-context setup while preserving per-dispatch events, interrupt checks, faults and cancellation.
- Measure Alien Syndrome window/AHI throughput 75.95 → 69.99 seconds for 3,000 guest frames: +8.52% against the earlier corrected JIT baseline. This is not a gameplay-FPS comparison with 0.5.4.
- Rebuild the optional VFP-backed FPU player against the same corrected core and cache configuration.
- Update launcher memory guidance, installer requirements, build records and signed offline/manual packages.
- Add 800 native dispatcher comparisons and 64 MiB lifecycle coverage; retain CPU, chipset, PCM and state-restoration checks.
- Keep compatible 68000 as the default. JIT/FPU remain experimental; the earlier long audio timeout and listening acceptance remain unresolved.
- [Combined measurements and verification](docs/amiga-uae4arm-jit-batch.md), [service profiling](docs/amiga-uae4arm-jit-service.md), [cache investigation](docs/amiga-uae4arm-direct-ram.md).

## 0.5.4 Beta (runtime 0.5.4-dev)

- Add green running and red floppy-activity lights below the window image.
- Use Amiga+Esc for mouse capture/release and Amiga+F10 for exit; plain Esc, F8 and F10 reach the guest.
- Fix mouse timing and add click-to-capture with release on focus loss.
- Add Fullscreen HiRes 640×512 alongside PAL 320×256 and 4:3 windows.
- Use Xanxi ZZScanlines in PAL fullscreen; remove software scanlines.
- Move bounded runs, F5 capture, FPS and decorative borders to `-test`.
- Include compatible, experimental 68020 JIT and VFP-backed 68882 players in the ZIP and AmiPkg installer.
- Verify window lights, both Amiga-key shortcuts, Alien Syndrome character selection and clean shutdown on hardware.

- UB review: keep fatal recovery active through JIT cleanup and clear it on every return; add ARM lifecycle regressions and mutation-tested build instruction checks. [Review](docs/amiga-uae4arm-ub-audit.md). Source/model verified; installed binaries unchanged by this review.

- Add a separate experimental 68020 JIT player and matching interpreter, selected from the launcher; preserve the compatible 68000 default.
- Integrate bounded block dispatch with chipset events, interrupts, display and audio.
- Correct four byte-MOVE scratch-register errors and validate mutable RAM entry blocks before JIT dispatch.
- Extend CPU differential tests to 240 comparisons; model boot regression, physical Alien Syndrome and Workbench 2.0 checks pass.
- Matched startup measurements show no meaningful JIT throughput gain yet. [Report and evidence](docs/amiga-uae4arm-jit-player.md).
- The earlier isolated 216-comparison diagnostic established owned cache publication and hardware execution. Its private-BSS boundary fix avoids the initialisation hang while retaining atomic operations. [Earlier report](docs/amiga-uae4arm-guest-jit.md).

- Specialise NEON row loops for brightness and pixel byte order; hoist invariant alpha work.
- Drain bounded audio batches before display servicing; retain the two-block prebuffer.
- Defer bounded display updates when audio reserve is low; matched long-run late queue observations fell from 411 to 1, with 15% fewer display updates.
- Further matched startup throughput gain of about 5.3% over 0.5.3 with Soft scanlines.
- Verify A600 / Workbench 2.0 desktop boot with Kickstart 37.350 (1 MiB) and 37.300 (2 MiB).
- Add owned executable-cache hooks and actual ARM rewrite/publication tests.

## 0.5.3-dev

- Guarded NEON RGB565 conversion and scanline dimming for 640-pixel windows; scalar fallback for smaller windows or unavailable SIMD.
- Leaf assembly restores all touched SIMD registers; per-frame D0–D31/FPSCR verification and render counters.
- Optional stage profiler and isolated JIT compilation audit; neither enables guest JIT or guest FPU support.
- Matched hardware startup throughput improved about 9.7% with scanlines Off and 16.1% with Soft scanlines. Longer audio run reduced queue-gap observations from 334 to 34; listening acceptance remains pending.

## 0.5.2-dev

- New development Beta installer/manual packages with multitasking screenshots, with and without software scanlines.

- Separate Scanlines On/Off switch and saved style selector; both splash screens list the F9 scanline choices.

- Batch interpreter exception-context setup across up to 256 instructions; preserve guest cycle, prefetch, interrupt and fault handling.
- Convert vertically repeated display rows once in cached ARM memory.
- Specialise 640-pixel source reads, pixel byte order and scanline brightness outside pixel loops.
- Add fault/bounds tests, exhaustive RGB565 conversion checks and ARM guest-state/audio comparison reports.
- Keep the existing integer-only worker, bitmap ownership and reset-before-free contracts.

## 0.5.1-dev

- Workbench display area now uses 4:3 proportions, up to 640 × 480, fitting smaller screens automatically.
- Direct ARM and copy rendering scale the original frame without changing guest timing.
- Mouse movement follows the scaled image; native F5 screenshot dimensions are unchanged.

## 0.5.0-dev

- First development Beta release: offline AmiPkg installer and matching manual ZIP.
- Installer checks dependencies, preserves user media/settings, and installs missing scanline tools.

- Bundled Xanxi ZZScanlines utilities and an install-missing helper; launcher opens system or bundled control panel.
- Startup credits and aligned media-check columns in the dialog log, with blank rows separating ROM and Workbench checks.
- F5 captures the held game frame to a 24-bit BMP in Screenshots beside the player.
- Software scanlines adapted from ZZDosBox: Off, Soft, Smooth and Hard; F9 cycles them.
- Saved launcher scanline setting, applied by the ARM during presentation.
- Matching colour Workbench icon and startup/loading splashes with keyboard shortcuts.
- Loading splash closes on first-frame acknowledgement, cancellation or failure.
- Missing-media startup hints show the supplied RetroRoms and Turran URLs.

## 0.4.2-dev

- Startup checks Workbench 1.2/1.3/2.0 disk slots and the selected DF0 image.
- Startup log checks all four configured Kickstart slots: OK, MISSING or INVALID.
- OK requires the expected size, checksum and machine version checks to pass.
- Missing volumes do not open disk-insertion requesters during the startup check.
- Browsing to a ROM refreshes its status.
- Launcher description: Amiga OCS/ECS Emulation on ZZ9000.

## 0.4.1-dev

- Three guest fire buttons, with physical availability determined by the
  controller and `lowlevel.library` reports.
- Oval direction indicators and circular fire indicators in the joystick tester.
- Corrected reversed left/right input mapping.
- Input checks cover all directions, three fire buttons and focus-loss release.
- Unified launcher/player version metadata; removed the player's stale
  `0.1-dev` label.
- Physical 120-frame boot and clean shutdown passed. Physical button testing
  and audio listening acceptance remain pending.

## 0.4.0-dev

- Off, Paula direct and AHI sound choices with batched stereo PCM playback.
- Audio-paced PAL emulation; 25/30 FPS limits presentation when sound is enabled.
- Amiga port-2 joystick input and a launcher joystick tester.
- Saved sound/input selections and cooperative Start/Stop handling.
- Audio queue gaps remain under investigation.

## 0.3.0-dev

- Machine-specific A1000, A500, A500 Plus and A600 profiles.
- Per-machine Kickstart selection, matching chipset settings and memory choices.
- Revised ROM staging and shared-media layout; launcher and player must be
  updated together.

Earlier prototype work is described in the development reports. No additional
release numbers are assigned retrospectively.

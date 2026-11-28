# AGS audio: startup versus selector playback

Periodic host diagnostics show that most reported queue gaps occur during boot
or the transition to selector music. Aggregate totals alone overstate the
remaining steady-selector problem. This does not establish audible quality.

## Physical results

Both runs use the same diagnostic executable and retained ARM payload as the
installed model-memory candidate: 6,000 PAL guest frames, 800 MHz KEEP,
2 MiB Chip + 8 MiB Fast RAM, 68020 interpreter, FPU off, read-only USBSD:2,
Paula at requested 22,050 Hz (actual 22,030 Hz), a 50 FPS windowed display cap,
scanlines off and joystick off. The A600 and A1200 use their respective ROMs.

| Profile | Gaps at first non-silent snapshot | Final gaps | Sampled selector interval with no new gaps |
|---|---:|---:|---|
| A600 | 29 at 53.25 s | 30 | 53.25–118.00 s, about 65 seconds |
| A1200 | 224 at 37.05 s | 228 | 42.98–123.00 s, about 80 seconds |

A600 has five gaps while sampled PCM remains silent through 40.31 seconds.
The next interval contains 24 more gaps and the beginning of non-silent PCM.
The count then stays at 29 throughout the remaining periodic samples.

A1200 has 151 gaps while sampled PCM remains silent through 26.51 seconds.
It reaches 224 at the first non-silent snapshot, then 227 at 42.98 seconds.
The count stays at 227 through the last periodic sample.

Each run adds one gap in its unsampled tail. That interval includes the end
of the run and cleanup; these records cannot identify exactly when it occurred.
Likewise, the first non-silent snapshot bounds music onset but is not its exact
start time. Non-zero PCM indicates generated signal, not listening acceptance.

Both runs complete all 2,647,040 queued stereo PCM frames, with zero device
errors. A600 completes 836 USB reads; A1200 completes 828. Neither writes to the
card or reports storage errors. Fast RAM verification, register/cache witnesses
and allocation release all pass.

## What changes

No audio scheduling, synthesis, guest timing or production default changes.
The new diagnostic pairs the existing elapsed-time reports with cumulative
non-zero PCM, gap and display-deferral counts every 250 presented frames.
It reads the ARM counters from the main task outside scheduling critical
sections; the audio worker performs no diagnostic printing or shared-memory reads.
Reporting is compiled only with `ZZUAE_AUDIO_DIAGNOSTIC`.

The uninstrumented host rebuild matches the installed executable byte for byte
(SHA-256 `e1aab3fd28e69ebd51d4e255c8bf2c9036cca523ef2ed5759dcf6f119fd48a36`).
The diagnostic preserves the exact ARM payload and has SHA-256
`dbf7a04be66b03f8b4781479d9412502842f10eadf8885b90bb868e1c6116896`.
It runs only from the development drawer. The main launcher/player, preferences,
firmware and public 0.6.3 Beta package remain unchanged.

Periodic reporting can affect timing, so this is diagnostic evidence, not an
optimization benchmark. It agrees with the earlier uninstrumented A600 runs:
doubling the guest frames changed the aggregate gap count only from 30 to 32.
[Uninstrumented checks](../ags-sustained/README.md).

## Remaining work

Listen to startup and selector playback, then test game launch and gameplay
with physical controls. Startup delivery remains a separate investigation;
these results do not justify a synthesis rewrite or closing general audio
compatibility across games.

## Reproduce

Use a fresh output folder and the recorded model-memory base:

```sh
python3 scripts/build_audio_diagnostic.py --workspace /path/to/workspace \
  --base /path/to/recorded/model-memory-build --output /path/to/fresh/output
python3 scripts/analyse_audio_progress.py /path/to/physical-run.log
```

The builder verifies recorded inputs, reproduces the uninstrumented executable,
and refuses mismatches before emitting the diagnostic. Keep the diagnostic out
of release packages. The analyser checks cumulative counters and reports
interval totals plus the unsampled tail; it does not label gaps audible.

[Build identity](diagnostic-build.json), [commands and complete counts](results.json),
[periodic samples and intervals](phases.json). Complete logs are alongside.

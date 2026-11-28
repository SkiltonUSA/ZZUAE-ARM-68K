# AGS gaps: silent boot versus nonzero audio

Three physical 6,000-frame AGS tests complete with clean teardown. Most counted
gaps are between silent output buffers. Nonzero-buffer gaps remain concentrated
around music startup, with one late event in each run. This narrows the audio
investigation; it is not an audio fix or listening acceptance.

| Profile/output | All gaps | Both buffers silent | Signal transition | Both contain signal |
| --- | ---: | ---: | ---: | ---: |
| a600-paula | 32 | 22 | 0 | 10 |
| a1200-paula | 233 | 211 | 1 | 21 |
| a1200-ahi | 227 | 205 | 1 | 21 |

Tests use 800 MHz KEEP, 68020 interpreter, FPU off, 2 MiB Chip + 8 MiB Fast,
PAL, a 50 FPS window, scanlines off, joystick off and read-only USBSD:2.
Requested audio is 22,050 Hz; Paula delivers 22,030 Hz and AHI 22,050 Hz.
No gameplay input or listening judgment was collected. No trace events were lost.
All queued samples completed, with zero audio-device errors or storage writes/errors.
Register/cache witnesses and runtime allocation release passed.

The two Paula runs match their earlier phase-diagnostic guest CPU summaries
and nonzero PCM totals. Presentation counts and timing can differ; no FPS gain
or audible-quality improvement is claimed.

The bounded test writes its final screenshot before draining remaining audio.
That is a possible cause of the late event, but the trace does not prove causation.
None of these events was recorded while the audio worker closing/forced flags
were set. Do not silently subtract the last event from reported totals.

## Method and limits

The bounded host trace classifies each existing gap event using the previous
and next submitted PCM buffers: both silent, signal-to-silent, silent-to-signal,
or both containing nonzero samples. Paula checks the high byte of each signed
16-bit channel, matching its 8-bit delivery. AHI checks the full 16-bit data.
A nonzero sample is not necessarily audible, and a whole-buffer classification
does not establish the signal level at the exact interruption boundary.

Forced pause draining and final closing are marked separately, without removing
those events from the existing total. Sample positions are cumulative submitted
PCM frames, not wall-clock timestamps or gap durations. A closing event is not
proof of an audible shutdown defect. The trace is bounded to 1,024 records and
reports overflow; the analyser refuses incomplete or inconsistent traces.

The main task classifies host-local copied PCM before publishing the queue
slot. The audio worker captures the classification before releasing the slot and
records fixed-size metadata from that local value. It performs no diagnostic printing, allocation, timer calls
or ARM-memory reads. Logs are dumped after worker shutdown. Instrumentation
can affect scheduling; these runs are diagnostic evidence, not benchmarks.

The implementation is compiled only with `ZZUAE_AUDIO_GAP_TRACE`. The normal
host rebuild matches the recorded installed player byte for byte. The diagnostic
retains the same ARM payload. USB read caching is disabled. No guest timing,
synthesis, playback algorithm, installed preferences or firmware changes.

## Reproduce

```sh
clang -std=c99 -Wall -Wextra -Werror -fsanitize=address,undefined \
  -Iamiga/uae4arm tests/amiga/uae4arm/audio_gap_trace.c -o /tmp/zzuae-gap-test
/tmp/zzuae-gap-test
python3 scripts/build_audio_diagnostic.py --workspace /path/to/workspace \
  --base /path/to/recorded/model-memory-build --output /path/to/fresh/output \
  --audio-gap-trace
python3 scripts/analyse_audio_gaps.py /path/to/run.log
```

Native sanitizer checks cover backend precision, silent/signal transitions,
short final buffers, draining context and bounded trace overflow. The analyser
also rejects inconsistent accounting, invalid positions and unknown flags.


## Next work

Measure startup interruptions involving nonzero PCM and obtain listening
acceptance before choosing a buffering change. Preserve raw gap totals and
separate silent-buffer classifications when comparing candidates. Broader
gameplay, physical controller and general audio compatibility remain open.

[Build identity](build.json), [commands and results](results.json),
[validated gap analysis](gap-analysis.json), and complete logs alongside.
The diagnostic is installed only as `SD032G:Dev/UAECheck/GapSignal`.
The main player, settings and public 0.6.3 Beta release are unchanged.

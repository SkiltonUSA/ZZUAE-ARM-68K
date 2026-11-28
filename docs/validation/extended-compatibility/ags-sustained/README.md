# Sustained AGS selector delivery

The installed A600 68020 interpreter candidate completes two 6,000-frame PAL
runs from the read-only AGS USB card: Paula, then AHI. Each uses 2 MiB Chip +
8 MiB Fast RAM, FPU off, requested 22,050 Hz audio, a 50 FPS windowed display
cap, scanlines off and joystick off. The ZZ9000 stays at 800 MHz KEEP.
No binaries, saved settings, firmware or release packages are changed.

| Backend | Actual rate | Non-zero PCM frames | Audio frames completed | Gap events | Live elapsed seconds |
|---|---:|---:|---:|---:|---:|
| Paula | 22030 | 1616522 | 2647040 | 32 | 120.69 |
| AHI | 22050 | 1617652 | 2649088 | 43 | 121.01 |

Both runs perform 836 USB reads with zero writes/errors, verify the Fast RAM
bank, complete all queued/submitted audio, report no device error, restore
register/cache witnesses and release owned memory. The audio frame count is
stereo frame delivery, not display FPS.

The earlier matched A600/68020/Paula 3,000-frame run reported 30 gaps; the
6,000-frame run reports 32. Non-zero PCM grows from 296,251 to 1,616,522 frames
without additional disk reads. This suggests most gap events occur during boot
or early selector activity. These are separate runs with aggregate counters,
not timestamped proof of where each gap occurred or a guarantee of clean sound.

This extends automated selector/music delivery coverage. It does not test
navigation, game launch, physical USB-controller input or audible quality.
No listener was available. Defaults remain unchanged; the interpreter remains
the default, and the current public package remains 0.6.3 Beta.

[Commands, installed-player MD5 identity, counts and log hashes](results.json).
[Earlier A600/A1200 controls and captures](../ags-followup/README.md).
[Recorded installed candidate](../../model-memory/README.md).

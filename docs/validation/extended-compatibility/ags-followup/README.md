# Installed AGS USB card follow-up

The installed card is readable through USBSD:2. The known-unit probe reports
an RDB and 62,333,952 sectors of 512 bytes. No other units were probed and no
writes were requested. [Probe log](usb-known.log).

## Hardware checks

Each run uses the installed model-memory candidate, 800 MHz KEEP, PAL,
3,000 guest frames, 2 MiB Chip + 8 MiB Fast RAM, FPU off, windowed display,
scanlines off, joystick off and requested 22,050 Hz audio. Paula selects
22,030 Hz from the hardware period; AHI uses 22,050 Hz.
The display cap does not change PAL guest timing.

| Profile / output / display cap | USB reads | Non-zero PCM frames | Reported queue gaps |
|---|---:|---:|---:|
| A1200 / 68020 interpreter / AHI / 50 FPS | 828 | 664717 | 230 |
| A600 / compatible 68000 / Paula / 50 FPS | 728 | 0 | 5 |
| A1200 / 68020 interpreter / Paula / 50 FPS | 828 | 664330 | 227 |
| A600 / 68020 interpreter / Paula / 50 FPS | 836 | 296251 | 30 |
| A1200 / 68020 interpreter / Paula / 25 FPS | 828 | 664330 | 192 |

Every run completes queued/submitted audio, reports zero device/storage errors
and zero storage writes, verifies the Fast RAM bank, restores register/cache
witnesses and releases its allocation. This is automated boot/delivery testing,
not listening acceptance or gameplay/controller coverage.

The A600 compatible-core capture remains at the AmigaDOS AGS launcher screen
at the end of the bounded run and produces no audio. Its five gaps must not be
used as evidence of better playback. The A600 68020 interpreter reaches the
selector and generates audio. Use that accelerated A600 configuration with
8 MiB Fast RAM and FPU off for this AGS installation.

A1200 reaches the selector with both backends. Paula's 227 gap events and AHI's
230 do not establish a useful backend advantage. Different model configurations
are not matched performance comparisons. No claim of uninterrupted audio is made.

## Display-cap control

Reducing A1200/Paula display from 50 to 25 FPS changes reported gaps from
227 to 192 in this single comparison. Both runs complete 3,000 guest frames,
828 reads and 664,330 non-zero PCM frames. Presented frames fall from 2,367
to 1,233; live elapsed time changes from 65.76 to 64.22 seconds. Drawing less
helps this run modestly but does not resolve the gaps. This is not repeated
benchmark or listening acceptance, and defaults are unchanged.

## Captures

These are unscaled 640×256 guest diagnostic captures; the live window applies
its configured display aspect.

![A1200, 68020 interpreter, Paula](a1200-paula.png)

![A600, 68020 interpreter, Paula](a600-020-paula.png)

![A600 compatible-core bounded run, silent AGS launcher screen](a600-compatible.png)

## Reproduction and identities

[Commands, installed MD5 identities, counters and log SHA-256](results.json).
The complete logs are stored alongside. The installed players are the
[recorded model-memory candidate](../../model-memory/README.md), not a newly
built or substituted runtime. No saved preferences, ROMs, firmware, startup
scripts or release packages were changed. Public 0.6.3 Beta remains unchanged.

# ZZUAE 0.6.4 Beta

Application/launcher and players: **0.6.4-dev**. AmiPkg: **0.6.4-dev**.

- Promote model-specific 2/4/8 MiB Fast RAM and the A1200 read-only USB SD path.
- Add DF0/DF1 insertion/ejection in Amiga+Esc with retained write policies.
- Include the paired FPU and experimental Cyclone players; Cyclone now uses
  calibrated stock/800 MHz timing. Interpreter remains the default.
- Add the experimental image-backed PCMCIA CF option on A600/A1200.
- Retain the tested ARM payloads. Diagnostic audio tracing and speculative USB
  caching are excluded from production.

[Model/RAM setup](validation/model-memory/README.md) ·
[Disk swapping and PCMCIA setup](validation/storage-compatibility/README.md) ·
[Promotion identities and checks](validation/production-064/README.md).

Fast RAM requires a supported interpreter with FPU off. Physical USB is read-only;
PCMCIA images require guest drivers. Full 68882 extended precision, broad physical
controller coverage and listening acceptance remain unfinished. Startup audio
gaps remain; this release does not claim an audio or FPS improvement.

MUI and Picasso96 are required. AHI is optional for Paula output. Choose a writable
installation directory; settings, ROMs, games and saves are preserved. Firmware
and clock settings are not changed by installation. Every archive includes
readme.txt, about.txt, licence.txt and component notices.

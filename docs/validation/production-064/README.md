# ZZUAE 0.6.4 promotion

Promotes the tested model-RAM, session disk-swap/PCMCIA, A1200 read-only USB and calibrated Cyclone hosts. Interpreter remains the default. No audio-gap diagnostics, speculative USB cache or Core0 offload experiment is enabled.

All four 0.6.3-dev reference executables were reproduced byte-for-byte before changing their product version to 0.6.4-dev. Their embedded ARM payloads and generated hosts are unchanged. Build identities are in `builds.json`; the exact per-build recipes and compiler arguments are recorded beside it.

Earlier compatibility evidence: [model RAM](../model-memory/README.md), [session storage](../session-storage/README.md), [PCMCIA](../storage-compatibility/README.md), [A1200 USB](../ags-a1200-usb/README.md). [Fresh, repeat and production installation checks](installation.md) and all four bounded installed-player lifecycle checks pass. Listening, broader gameplay and full 68882 precision remain open.

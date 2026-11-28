# Installation acceptance

The initial fresh-install attempt stalled in the system Assign command. Production files remained unchanged. After reboot, an isolated Assign check passed and installation was repeated in a fresh test drawer.

The signed 0.6.4-dev AmiPkg passed fresh, repeat and main-drawer upgrade checks on the Amiga. Each installation verified catalogue signatures and dependencies. All five installed executable hashes and the installed README match the release payload. A test file survived repeat installation, and the production ZZUAE.cfg checksum is unchanged. Existing Xanxi scanline tools were retained; firmware/startup/clock settings were not changed. The prior binaries and package receipts are backed up separately.

Compatible, accelerated (020 interpreter), FPU and Cyclone players each completed 120 synthetic PAL guest frames at the 25 FPS display cap: 60 drawn, 60 skipped. Every run passed its machine check, restored registers/cache witnesses and released owned memory, with zero storage errors. These are installed-binary lifecycle checks with audio off, not additional listening or full gameplay acceptance. The interpreter remains the default.

[Run summary](hardware.json). Earlier game/storage tests remain linked from the promotion summary. Broader audio, physical controller and 68882 precision limits are unchanged.

The installed launcher opened its Workbench window and closed through its normal Ctrl-C signal handler. Core1 returned idle after every player run. Clock remained at 800 MHz KEEP.

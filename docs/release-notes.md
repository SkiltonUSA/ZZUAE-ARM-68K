# ZZUAE 1.0.2 Beta

[Download the offline AmiPkg](https://github.com/SkiltonUSA/ZZUAE-ARM-68K/releases/download/v1.0.2-beta/ZZUAE-1.0.2-beta-amipkg.lha) · [Launcher guide](launcher-102.md) · [Changelog](../CHANGELOG.md)

The new [Quick start window](screenshots/launcher-102.png) keeps Launch,
the selected model and the activity log visible while you adjust settings.
The 68020 player batches Copper work and avoids packing some AGA pixels
when a frame will be skipped. The standard 68000, FPU and Cyclone players
are unchanged. [Build identities](installer-refresh-inputs.json).

The A1200 remains experimental. The installed 68020 interpreter passed
a 1,200-frame Banshee intro check on the A4000TX with zero reported audio
gaps. [Longer combat runs](validation/copper-spans/combat.md) still show
slowdowns and gaps. Keep the interpreter selected for normal play.

## Installing and upgrading

Back up the current drawer. Extract the LHA, open **Install** and choose
the application drawer. The [organised layout](installation-layout.md)
from the 1.0.1 builds moves settings and runtime files under Support.
Existing ROMs, disk images and saves stay in place. Supply your own
Kickstart and boot media. No firmware update is included.

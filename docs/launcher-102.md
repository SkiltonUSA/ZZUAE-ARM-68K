# ZZUAE 1.0.2 Beta launcher

Choose a page in the left column. The arrow keys move through the list
while it has focus. The header identifies the model and boot media.
The footer shows the video standard, output and audio device.

| Page | Controls |
|---|---|
| Quick start | Choose the Amiga model, review the CPU and RAM, select Kickstart, insert or eject DF0 and DF1, attach an HDF or USB SD unit, and set disk writes. |
| CPU & memory | Choose CPU, FPU, memory and real-time clock. Available memory depends on the model. |
| Display | Choose window or fullscreen, PAL or NTSC, picture position, frame rate and scanlines. |
| Audio & input | Select Paula, AHI or silence, choose the PCM rate, and test a controller. |
| Settings | Check or apply the optional board clock. Starting with `-test` also exposes the FPS counter, run limit, capture and renderer options. |

**Launch** uses the current selections. **Save settings** writes them to
`Support/Config/ZZUAE.cfg`. While the player runs, **Close** changes to
**Stop**. The information button opens the credits. Startup checks and
player messages stay in the log below the controls.

## Starting an A1200

1. Choose **A1200 (experimental)**. Check the Kickstart path. The default
   CPU is the 68020 interpreter.
2. Insert a bootable ADF in DF0. For a hard disk boot, eject the floppies
   and choose **Mount...** or **USB SD**. Physical USB SD requires read-only
   mode. See [hard disk setup](../amiga/uae4arm/HARD-DISKS.md).
3. Choose **Display → Fullscreen** to use firmware scanlines. Window and
   Fullscreen HiRes disable this option. Choose **Launch** from any page.

The AGA player uses the measured [Copper and deferred pixel changes](validation/copper-spans/combat.md).
The board clock changes only when you explicitly choose Apply.

## A4000TX installation check

On 16 December 2026 the installed 1.0.2 Beta player completed the first
1,200 PAL frames of the Banshee demo in a window with scanlines off.
The CPU and image checksums matched the reference. Paula completed all
529,408 stereo frames and reported zero gaps. Core1 returned to idle.
This check covers the intro only. The [longer gameplay runs](validation/copper-spans/combat.md)
still show audio gaps in combat. See the [build record](production-102.json)
for the installed binaries and checksums.

For rollback, keep a backup of the entire drawer before upgrading.

# Extended CPU and audio-delivery checks

Interpreter remains the default. This round changes no installed player,
firmware, clock setting or public package.

Four physical runs at 800 MHz KEEP each complete 1,800 PAL guest frames in a
window, requested 22,050 Hz, scanlines off and joystick off:

| Workload | Engine | Audio | Reported gap events |
| --- | --- | --- | ---: |
| Banshee demo startup/intro | 68020 interpreter | Paula | 0 |
| Same Banshee sequence | JIT | Paula | 638 |
| Alien Syndrome startup/intro | 68020 + FPU candidate | AHI | 1 |
| Alien Syndrome startup/intro | Cyclone candidate | Paula | 1 |

All runs return code zero, complete queued/submitted audio, restore registers
and cache witnesses, and release their runtime allocations. No gameplay input
or listening judgment was collected. A delivery counter is not an audible
quality measurement. The JIT result argues against making it the default;
these tests are not a general FPS comparison.
[Commands, MD5 identities and counts](results.json), individual logs alongside.
[Instruction-model ELF identities](build-identities.json).

Instruction-model checks also pass:

- JIT and Cyclone warmed-site byte and word self-modification without a host
  flush; guest input, volatile disk writes, drive counters and Paula IRQ checks.
- FPU arithmetic, square root, extended-format storage, directed rounding,
  ties-to-even and host VFP restoration.

**Extended-format storage is not full 68882 precision.** Arithmetic remains
double-backed. True extended precision, sustained gameplay, physical controller
and Paula/AHI listening coverage remain outstanding.

## USB inventory interruption

After the four clean runs, a standalone read-only inventory probe of USB units
0–7 stopped returning. The bridge and Workbench remained responsive, Core1 was
idle, and the probe remained running after Ctrl-C. Its unflushed output did not
identify the exact unit or call. No USB writes were requested.

Further USB and hardware launches were stopped; reboot was requested. The
process was not forcibly removed, its I/O storage was not freed while pending,
and Poseidon was not reset. Future inventory must start with the known AGS unit
and flush a diagnostic before each open/read. This failure does not establish
that the previously validated A600/A1200 AGS path is broken, nor does it count
as a successful new multi-disk/PCMCIA/USB-controller check.

### Reboot follow-up

The user rebooted. The bridge returned, the old inventory process was absent,
Core1 was idle and 800 MHz KEEP remained active. A narrowed read-only probe of
USBSD:2 opened and closed normally, but READ CAPACITY returned sense
02/3A/00 (medium not present), with zero data bytes. No AGS run was attempted on
that result. [Known-unit diagnostic](usb-known-unit.log). No other units were probed. The subsequent installed-card check below supersedes
this medium-not-present result.


### Installed AGS card

After the card was confirmed installed, USBSD:2 reported a valid RDB and
62,333,952 sectors of 512 bytes. Bounded AGS boot and audio checks resumed
without writes. [Results, build identities and screen captures](ags-followup/README.md).
This establishes readable media; broader gameplay, physical controller and
listening acceptance remain separate checks.

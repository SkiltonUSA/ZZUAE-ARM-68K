"""Synthetic 68000 programs for Copper/CPU ordering; no external ROM required."""
import struct


def program(fixture, audio=False):
    code = bytearray.fromhex('13fc000200bfe001')  # Remove ROM overlay.

    def word(value, address):
        code.extend(struct.pack('>HHI', 0x33fc, value, address))

    if audio:
        for i in range(16):
            word(0x4040 if i < 8 else 0xc0c0, 0x2000 + i * 2)
        for channel in range(2):
            for offset, value in [(0, 0), (2, 0x2000), (4, 16),
                                  (6, 200 + channel * 200), (8, 64)]:
                word(value, 0xdff0a0 + channel * 16 + offset)

    copper = []
    if fixture == 'blitwait':
        # D-only fill in separate Chip RAM. BFD=0 waits must stall for it.
        word(2, 0xdff02e)  # COPCON permits blitter register writes on OCS.
        word(0x8040, 0xdff096)
        copper.extend([0x3001, 0xfffe, 0x040, 0x01ff, 0x042, 0,
                       0x054, 1, 0x056, 0, 0x058, (64 << 6) | 32,
                       0x3041, 0x7ffe, 0x180, 0x0f0])
    if fixture == 'wideplanes':
        # AGA 64-bit fetch. Refresh plane 0 from a non-uniform source at
        # every band. Change its contents while the host defers frames.
        word(3, 0xdff1fc)
        for i in range(64):
            word((i * 0x31a7) & 0xffff, 0x5000 + i * 2)
    if fixture in ('planes', 'wideplanes'):
        # Exercise fetch contention and the plane-specific pointer path.
        for p in range(1, 6):
            word(p + 1, 0xdff0e0 + p * 4)
            word(0, 0xdff0e2 + p * 4)

    for y in range(48, 225, 4 if fixture == 'dense' else 16):
        copper.extend([y * 256 + 1, 0xfffe])
        for x in range(0x30, 0xd0, 16):
            copper.extend([y * 256 + x + 1, 0xffae if fixture == 'masked' else 0xfffe,
                           0x180, (x * 23 + y * 13) & 0xfff])
            if fixture in ('dense','border'):
                # Invisible palette changes in a run of visible border writes.
                copper.extend([0x182, x, 0x184, y])
            if fixture == 'skip':
                # One taken SKIP and one untaken SKIP before colour MOVEs.
                copper.extend([0x0001, 0xffff, 0x180, 0xf00,
                               0xf001, 0xffff, 0x180, 0x0f0])
        if fixture in ('planes', 'wideplanes'):
            copper.extend([0x100, 0x6000 if y & 16 else 0x2000,
                           0x0e2, 0x5000, 0x182, (y * 17) & 0xfff])
        if fixture == 'lineend':
            # A horizontal target past the PAL line end must resume next line;
            # prediction must preserve the final odd Copper cycle.
            copper.extend([y * 256 + 0xff, 0xfffe, 0x180, 0x0ff])
    copper.extend([0xffff, 0xfffe])
    assert len(copper) * 2 <= 0x2000
    for i, value in enumerate(copper):
        word(value, 0x3000 + i * 2)
    for value, address in [(0x2c81, 0xdff08e), (0x2cc1, 0xdff090),
                           (0x38, 0xdff092), (0xd0, 0xdff094),
                           (0, 0xdff0e0), (0x5000, 0xdff0e2),
                           (0 if fixture == 'border' else 0x1000, 0xdff100), (0, 0xdff080),
                           (0x3000, 0xdff082),
                           (0x8383 if audio else 0x8380, 0xdff096),
                           (0, 0xdff088)]:
        word(value, address)

    if fixture == 'wideplanes':
        # ADDQ.W #1,abs.L / BRA.W. Cover several rows because the fetch
        # in progress when Copper reloads BPL1PT can hide the first word.
        loop = len(code)
        for address in range(0x5000, 0x5300, 2):
            code.extend(struct.pack('>HI', 0x5279, address))
        code.extend(struct.pack('>Hh', 0x6000, loop - len(code) - 2))
    elif fixture in ('cpuwrites', 'colorwrite', 'listtoggle', 'restart'):
        loop = len(code)
        code.extend(bytes.fromhex('4e71') * 64)
        if fixture in ('cpuwrites', 'listtoggle'):
            word(0x0fff, 0x3006)  # Change the first horizontal WAIT's mask.
        if fixture == 'listtoggle':
            code.extend(bytes.fromhex('4e71') * 64)
            word(0xfffe, 0x3006)
        if fixture in ('cpuwrites', 'colorwrite'):
            word(0x000f, 0xdff180)
        if fixture in ('cpuwrites', 'restart'):
            word(0, 0xdff088)
        code.extend(struct.pack('>Hh', 0x6000, loop - len(code) - 2))
    else:
        code.extend(bytes.fromhex('60fe'))
    return bytes(code)

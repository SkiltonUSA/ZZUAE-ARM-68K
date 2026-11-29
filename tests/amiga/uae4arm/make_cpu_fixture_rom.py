#!/usr/bin/env python3
"""Create an original diagnostic ROM for the A600 profile (no Amiga ROM data).

The guest checks every result before painting COLOR00 green. Red indicates a
failed comparison; a hang/exception cannot paint green. Hardware tests must
also verify the frame bound, translated-site count when using JIT, and teardown.
"""
import argparse
import struct
from pathlib import Path
from smc_machine import program

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('kind', choices=('smc', 'fpu'))
p.add_argument('output', type=Path)
p.add_argument('--fpu-program', type=Path)
a = p.parse_args()
if a.kind == 'smc':
    code = program('extended')
    assert code[-2:] == bytes.fromhex('60fe')
    code = bytearray(code[:-2])
    address = 0x2200
    expected = (0x534d4332,) + (1, 2, 3, 4, 5, 6, 7) * 2
else:
    assert a.fpu_program, 'Assemble fpu_extended.S first'
    code = a.fpu_program.read_bytes()
    assert code[-4:] == bytes.fromhex('6000fffe')
    code = bytearray(code[:-4])
    address = 0x11000
    expected = (-3,-2,-3,-2,1,-1,12,-12,1,2,3,4,5,6,7,8,0x46505532)
branches = []
for index, value in enumerate(expected):
    code.extend(struct.pack('>HII', 0x0cb9, value & 0xffffffff, address + index * 4))
    branches.append(len(code))
    code.extend(bytes.fromhex('66000000'))
code.extend(bytes.fromhex('33fc00f000dff18060fe'))  # green, stop
failure = len(code)
code.extend(bytes.fromhex('33fc0f0000dff18060fe'))  # red, stop
for branch in branches:
    struct.pack_into('>h', code, branch + 2, failure - branch - 2)
rom = bytearray(512 * 1024)
struct.pack_into('>II', rom, 0, 0x20000, 0xf80040)
# Header values satisfy the player's A600 profile gate; this is not Kickstart.
struct.pack_into('>HH', rom, 12, 37, 350)
rom[64:64 + len(code)] = code
checksum = 0
for (word,) in struct.iter_unpack('>I', rom):
    checksum += word
    checksum = (checksum & 0xffffffff) + (checksum >> 32)
struct.pack_into('>I', rom, len(rom) - 4, checksum ^ 0xffffffff)
a.output.write_bytes(rom)
print(a.kind, 'diagnostic:', len(code), 'code bytes,', len(expected), 'guest comparisons')

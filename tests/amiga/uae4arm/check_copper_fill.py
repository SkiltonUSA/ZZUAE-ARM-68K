"""Test the actual ARMv7 fill leaf in the linked Copper payload."""
from pathlib import Path
import struct
import subprocess
import sys

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import (UC_CPU_ARM_CORTEX_A9, UC_ARM_REG_C1_C0_2,
    UC_ARM_REG_D0, UC_ARM_REG_FPEXC, UC_ARM_REG_FPSCR, UC_ARM_REG_SP,
    UC_ARM_REG_LR, UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2)

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'amiga/uae4arm'))
from elf import unpack


def check(elf):
    symbols = subprocess.check_output(['/opt/homebrew/opt/llvm/bin/llvm-nm', elf], text=True)
    offset, = [int(line.split()[0], 16) for line in symbols.splitlines() if line.endswith(' zu_fill32')]
    payload, _, _ = unpack(elf.read_bytes(), allocation_size=72 << 20)
    # This leaf has no external references or relocations.
    u = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A9)
    u.mem_map(0x10000, 0x4000)
    u.mem_write(0x10000, bytes(payload[offset:offset + 64]))
    u.reg_write(UC_ARM_REG_C1_C0_2, 0xf00000)
    u.reg_write(UC_ARM_REG_FPEXC, 0x40000000)
    u.reg_write(UC_ARM_REG_FPSCR, 0x01000000)
    registers = [0xabcde12345678900 + i for i in range(32)]
    for i, value in enumerate(registers):
        u.reg_write(UC_ARM_REG_D0 + i, value)
    count = 0
    for blocks in (0, 1, 3, 4, 5, 19, 39, 40):
        for dest in range(32, 64, 4):
            for colour in (0, 0xffffffff, 0x1234abcd):
                want = bytearray([0x9d] * 1408)
                u.mem_write(0x11000, bytes(want))
                want[dest:dest + blocks * 32] = struct.pack('<I', colour) * (8 * blocks)
                u.reg_write(UC_ARM_REG_R0, 0x11000 + dest)
                u.reg_write(UC_ARM_REG_R1, colour)
                u.reg_write(UC_ARM_REG_R2, blocks)
                u.reg_write(UC_ARM_REG_SP, 0x13ff0)
                u.reg_write(UC_ARM_REG_LR, 0x10100)
                u.emu_start(0x10000, 0x10100, count=256)
                assert u.mem_read(0x11000, len(want)) == want
                assert u.reg_read(UC_ARM_REG_SP) == 0x13ff0
                assert u.reg_read(UC_ARM_REG_FPSCR) == 0x01000000
                assert [u.reg_read(UC_ARM_REG_D0 + i) for i in range(32)] == registers
                count += 1
    print('PASS', elf, count, 'fill lengths, colours and alignments with guard bytes and D0-D31')


if __name__ == '__main__':
    for name in sys.argv[1:]:
        check(Path(name))

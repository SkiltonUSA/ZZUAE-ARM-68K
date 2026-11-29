"""Guest-written Chip RAM code: warm a site, then patch bytes and words.

No host cache flush or direct host mutation is used after guest execution starts.
"""
import struct

def program(suite='basic'):
    if suite == 'extended':
        return extended_program()
    assert suite == 'basic', suite
    code = bytearray.fromhex('13fc000200bfe001')  # ROM overlay off
    code.extend(bytes.fromhex('23fc70014e7500010000'))  # MOVEQ #1,D0; RTS
    for value in (1, 2, 3):
        if value == 2:
            code.extend(bytes.fromhex('13fc000200010001'))  # patch immediate byte
        elif value == 3:
            code.extend(bytes.fromhex('33fc700300010000'))  # patch instruction word
        code.extend(bytes.fromhex('323c03ff'))  # 1024 calls to the same site
        loop = len(code)
        code.extend(bytes.fromhex('4eb900010000'))
        branch = len(code)
        code.extend(struct.pack('>Hh', 0x51c9, loop - branch - 2))
        code.extend(struct.pack('>HI', 0x23c0, 0x2120 + value * 4))
    code.extend(bytes.fromhex('23fc534d43310000212060fe'))
    return bytes(code)

def verify(machine, symbols, suite='basic'):
    chip = struct.unpack('<I', machine.mem_read(symbols['chipmem_bank'] + 32, 4))[0]
    if suite == 'extended':
        expected = (0x534d4332,) + (1, 2, 3, 4, 5, 6, 7) * 2
        values = struct.unpack('>15I', machine.mem_read(chip + 0x2200, 60))
        assert values == expected, (values, expected)
        print('PASS guest SMC: byte/word/long patches, guest copy, branch retarget; aligned and 64-KiB crossing', values)
        return
    assert suite == 'basic', suite
    values = struct.unpack('>4I', machine.mem_read(chip + 0x2120, 16))
    assert values == (0x534d4331, 1, 2, 3), values
    print('PASS guest self-modifying code: warmed site, byte patch, word patch; no host flush', values)


def extended_program():
    """Warm each code shape before modification; all writes are guest instructions.

    Repeat at a normal address and across a 64-KiB bank boundary. The patched
    routine is entered by JSR after each write, avoiding a claim about the
    68000's in-flight prefetch queue. D0 is poisoned before every call so a
    skipped instruction cannot accidentally satisfy the expected result.
    """
    code = bytearray.fromhex('13fc000200bfe001')
    result = 0x2204

    def write(size, value, address):
        op = {'byte': 0x13fc, 'word': 0x33fc, 'long': 0x23fc}[size]
        code.extend(struct.pack('>H', op))
        code.extend(struct.pack('>I' if size == 'long' else '>H', value))
        code.extend(struct.pack('>I', address))

    def calls(address):
        nonlocal result
        code.extend(bytes.fromhex('323c03ff'))
        loop = len(code)
        code.extend(bytes.fromhex('70ff'))  # MOVEQ #-1,D0
        code.extend(struct.pack('>HI', 0x4eb9, address))
        branch = len(code)
        code.extend(struct.pack('>Hh', 0x51c9, loop - branch - 2))
        code.extend(struct.pack('>HI', 0x23c0, result))
        result += 4

    # Keep clear of the synthetic ROM's stack at $20000.
    for address in (0x10000, 0x2fffe):
        write('long', 0x70014e75, address)
        calls(address)
        write('byte', 2, address + 1)
        calls(address)
        write('word', 0x7003, address)
        calls(address)
        write('long', 0x70044e75, address)
        calls(address)
        write('long', 0x70054e75, 0x18000)
        # MOVE.L absolute source to absolute destination (guest copy).
        code.extend(struct.pack('>HII', 0x23f9, 0x18000, address))
        calls(address)
        # BRA +2; NOP; MOVEQ #6,D0; RTS; MOVEQ #7,D0; RTS.
        for offset, value in enumerate((0x60024e71, 0x70064e75, 0x70074e75)):
            write('long', value, address + offset * 4)
        calls(address)
        write('byte', 6, address + 1)
        calls(address)
    write('long', 0x534d4332, 0x2200)
    code.extend(bytes.fromhex('60fe'))
    return bytes(code)

"""Tests for the reference model (tb/riscv_model.py), without the CPU.

The instruction words come from the RISC-V assembler, and the expected values
are worked out by hand from the spec.
"""

from riscv_model import RiscvModel

# (instruction, machine code, register written, expected value)
MATH = [
    ("addi x1, x0, -5",       0xFFB00093, 1, 0xFFFFFFFB),   # -5
    ("addi x2, x0, 3",        0x00300113, 2, 3),
    ("add x3, x1, x2",        0x002081B3, 3, 0xFFFFFFFE),   # -5 + 3 = -2
    ("add x4, x1, x1",        0x00108233, 4, 0xFFFFFFF6),   # -10: must stay 32 bits
    ("sub x5, x2, x1",        0x401102B3, 5, 8),   # 3 - (-5)
    ("sll x6, x2, x2",        0x00211333, 6, 24),   # 3 << 3
    ("slt x7, x1, x2",        0x0020A3B3, 7, 1),   # signed: -5 < 3
    ("sltu x8, x1, x2",       0x0020B433, 8, 0),   # unsigned: -5 is a huge number
    ("xor x9, x1, x2",        0x0020C4B3, 9, 0xFFFFFFF8),
    ("srl x10, x1, x2",       0x0020D533, 10, 0x1FFFFFFF),   # fills with 0s
    ("sra x11, x1, x2",       0x4020D5B3, 11, 0xFFFFFFFF),   # fills with the sign bit
    ("or x12, x1, x2",        0x0020E633, 12, 0xFFFFFFFB),
    ("and x13, x1, x2",       0x0020F6B3, 13, 3),
    ("addi x14, x2, -1024",   0xC0010713, 14, 0xFFFFFC03),   # bit 30 is 1 here, but this is not a sub
    ("slti x15, x1, 0",       0x0000A793, 15, 1),
    ("sltiu x16, x2, -1",     0xFFF13813, 16, 1),   # -1 is sign-extended, then compared as unsigned
    ("xori x17, x2, -1",      0xFFF14893, 17, 0xFFFFFFFC),   # flips every bit
    ("ori x18, x2, 8",        0x00816913, 18, 11),
    ("andi x19, x1, 255",     0x0FF0F993, 19, 0xFB),
    ("slli x20, x2, 31",      0x01F11A13, 20, 0x80000000),
    ("srli x21, x1, 28",      0x01C0DA93, 21, 0xF),
    ("srai x22, x1, 1",       0x4010DB13, 22, 0xFFFFFFFD),   # -5 / 2, rounded down = -3
    ("addi x0, x0, 7",        0x00700013, None, None),   # x0 is never written
    ("add x23, x0, x0",       0x00000BB3, 23, 0),   # x0 is still 0
]


def run(name, program):
    code = b"".join(word.to_bytes(4, "little") for _, word, _, _ in program)
    model = RiscvModel(code)
    for i, (asm, word, rd, want) in enumerate(program):
        commit = model.step()
        assert commit.pc == 4 * i, f"{asm}: pc expected {4 * i:#x}, got {commit.pc:#x}"
        assert commit.instr == word, f"{asm}: instr expected {word:#010x}, got {commit.instr:#010x}"
        assert commit.rd == rd, f"{asm}: register expected {rd}, got {commit.rd}"
        if rd is not None:
            assert commit.rd_data == want, f"{asm}: expected {want:#010x}, got {commit.rd_data:#010x}"
    print(f"{name}: PASS ({len(program)} instructions)")


# One instruction at a time, at pc = 0x100, with x2 = -5, x3 = 3, x4 = 0x205
# (instruction, machine code, register written, expected value, expected next pc)
CONTROL = [
    ("lui x5, 0x12345",         0x123452B7, 5, 0x12345000, 0x104),
    ("lui x5, 0xFFFFF",         0xFFFFF2B7, 5, 0xFFFFF000, 0x104),
    ("auipc x5, 1",             0x00001297, 5, 0x1100, 0x104),   # 0x100 + 0x1000
    ("auipc x5, 0xFFFFF",       0xFFFFF297, 5, 0xFFFFF100, 0x104),   # 0x100 - 0x1000
    ("jal x1, .+0x40",          0x040000EF, 1, 0x104, 0x140),
    ("jal x1, .-0x20",          0xFE1FF0EF, 1, 0x104, 0xE0),   # backward
    ("jal x1, .+0x800",         0x001000EF, 1, 0x104, 0x900),   # uses imm[11]
    ("jal x0, .+8",             0x0080006F, None, None, 0x108),   # x0 is never written
    ("jalr x1, 0(x4)",          0x000200E7, 1, 0x104, 0x204),   # 0x205 with bit 0 cleared
    ("jalr x1, -5(x4)",         0xFFB200E7, 1, 0x104, 0x200),
    ("jalr x4, 8(x4)",          0x00820267, 4, 0x104, 0x20C),   # the target uses the old x4
    ("beq x3, x3, .+16",        0x00318863, None, None, 0x110),
    ("beq x2, x3, .+16",        0x00310863, None, None, 0x104),
    ("bne x2, x3, .+16",        0x00311863, None, None, 0x110),
    ("bne x3, x3, .+16",        0x00319863, None, None, 0x104),
    ("blt x2, x3, .+16",        0x00314863, None, None, 0x110),   # -5 < 3
    ("blt x3, x2, .+16",        0x0021C863, None, None, 0x104),
    ("blt x3, x3, .+16",        0x0031C863, None, None, 0x104),   # equal is not less
    ("bge x3, x2, .+16",        0x0021D863, None, None, 0x110),   # 3 >= -5
    ("bge x3, x3, .+16",        0x0031D863, None, None, 0x110),   # or equal
    ("bge x2, x3, .+16",        0x00315863, None, None, 0x104),
    ("bltu x3, x2, .+16",       0x0021E863, None, None, 0x110),   # unsigned: -5 is a huge number
    ("bltu x2, x3, .+16",       0x00316863, None, None, 0x104),
    ("bgeu x2, x3, .+16",       0x00317863, None, None, 0x110),
    ("bgeu x3, x3, .+16",       0x0031F863, None, None, 0x110),   # or equal
    ("bgeu x3, x2, .+16",       0x0021F863, None, None, 0x104),
    ("beq x0, x0, .-0x20",      0xFE0000E3, None, None, 0xE0),   # backward
    ("beq x0, x0, .+0x7E0",     0x7E000063, None, None, 0x8E0),   # uses imm[10:5]
    ("beq x0, x0, .+0x1E",      0x00000F63, None, None, 0x11E),   # uses imm[4:1]
    ("beq x0, x0, .+0x800",     0x000000E3, None, None, 0x900),   # uses imm[11]
]


def run_control(name, tests):
    for asm, word, rd, want, want_pc in tests:
        model = RiscvModel(bytes(0x100) + word.to_bytes(4, "little"))
        model.pc = 0x100
        model.regs[2], model.regs[3], model.regs[4] = 0xFFFF_FFFB, 3, 0x205
        commit = model.step()
        assert commit.rd == rd, f"{asm}: register expected {rd}, got {commit.rd}"
        if rd is not None:
            assert commit.rd_data == want, f"{asm}: expected {want:#010x}, got {commit.rd_data:#010x}"
        assert model.pc == want_pc, f"{asm}: next pc expected {want_pc:#x}, got {model.pc:#x}"
    print(f"{name}: PASS ({len(tests)} instructions)")


# Memory starts with the array_stats.S bytes at address 32: 0A FD 07 EC
# x2 = 32, x3 = 0x89ABCDEF, x4 = 36
ARRAY = bytes([0x0A, 0xFD, 0x07, 0xEC])

# (instruction, machine code, register written, expected value)
LOADS = [
    ("lb x5, 33(x0)",     0x02100283, 5, 0xFFFFFFFD),
    ("lbu x5, 33(x0)",    0x02104283, 5, 0xFD),
    ("lh x5, 34(x0)",     0x02201283, 5, 0xFFFFEC07),
    ("lhu x5, 34(x0)",    0x02205283, 5, 0xEC07),
    ("lw x5, 32(x0)",     0x02002283, 5, 0xEC07FD0A),
    ("lb x5, 34(x0)",     0x02200283, 5, 7),   # positive: the upper bits are 0
    ("lh x5, 0(x2)",      0x00011283, 5, 0xFFFFFD0A),
    ("lw x5, -4(x4)",     0xFFC22283, 5, 0xEC07FD0A),   # negative offset
    ("lb x0, 33(x0)",     0x02100003, None, None),   # x0 is never written
]

# (instruction, machine code, first address written, expected bytes)
STORES = [
    ("sb x3, 1(x2)",      0x003100A3, 33, "EF"),
    ("sh x3, 2(x2)",      0x00311123, 34, "EF CD"),
    ("sw x3, 0(x2)",      0x00312023, 32, "EF CD AB 89"),
    ("sw x3, -4(x4)",     0xFE322E23, 32, "EF CD AB 89"),
    ("sb x3, 31(x0)",     0x00300FA3, 31, "EF"),
    ("sw x3, 1024(x0)",   0x40302023, 1024, "EF CD AB 89"),
]


def memory_model(word):
    model = RiscvModel(word.to_bytes(4, "little"))
    model.regs[2], model.regs[3], model.regs[4] = 32, 0x89AB_CDEF, 36
    model.mem[32:36] = ARRAY
    return model


def run_loads(name, tests):
    for asm, word, rd, want in tests:
        commit = memory_model(word).step()
        assert commit.rd == rd, f"{asm}: register expected {rd}, got {commit.rd}"
        if rd is not None:
            assert commit.rd_data == want, f"{asm}: expected {want:#010x}, got {commit.rd_data:#010x}"
    print(f"{name}: PASS ({len(tests)} instructions)")


def run_stores(name, tests):
    for asm, word, addr, data in tests:
        model = memory_model(word)
        want = bytearray(model.mem)
        data = bytes.fromhex(data)
        want[addr : addr + len(data)] = data
        commit = model.step()
        assert commit.rd is None, f"{asm}: a store must not write a register"
        for i, (got, exp) in enumerate(zip(model.mem, want)):
            assert got == exp, f"{asm}: address {i} expected {exp:02X}, got {got:02X}"
        assert len(model.mem) == len(want), f"{asm}: the memory changed size"
    print(f"{name}: PASS ({len(tests)} instructions)")


if __name__ == "__main__":
    run("math", MATH)
    run_control("jumps and branches", CONTROL)
    run_loads("loads", LOADS)
    run_stores("stores", STORES)

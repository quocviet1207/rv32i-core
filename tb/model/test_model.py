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


if __name__ == "__main__":
    run("math", MATH)

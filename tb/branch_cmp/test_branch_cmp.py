"""cocotb tests for rtl/branch_cmp.sv.

Combinational: compares two register values and says whether the branch is
taken. funct3 picks the comparison.
"""

import cocotb
import random
from cocotb.triggers import Timer

BEQ, BNE, BLT, BGE, BLTU, BGEU = 0b000, 0b001, 0b100, 0b101, 0b110, 0b111

MINUS_1 = 0xFFFF_FFFF  # as unsigned, the largest value
MOST_NEG = 0x8000_0000
MOST_POS = 0x7FFF_FFFF


async def check_taken(dut, name, funct3, a, b, want):
    dut.funct3.value = funct3
    dut.rs1_data.value = a
    dut.rs2_data.value = b
    await Timer(1, unit="ns")
    got = int(dut.taken.value)
    assert got == want, f"{name} rs1={a:#010x} rs2={b:#010x}: taken expected {want}, got {got}"


@cocotb.test()
async def test_beq_bne(dut):
    for a, b, equal in [
        (5, 5, 1),
        (0, 0, 1),
        (MINUS_1, MINUS_1, 1),
        (5, 6, 0),
        (0, MOST_NEG, 0),  # only the top bit differs
        (0, 1, 0),  # only the bottom bit differs
    ]:
        await check_taken(dut, "beq", BEQ, a, b, equal)
        await check_taken(dut, "bne", BNE, a, b, 1 - equal)


@cocotb.test()
async def test_blt_bge(dut):
    """Signed: 0xffffffff is -1."""
    for a, b, less in [
        (3, 5, 1),
        (5, 3, 0),
        (5, 5, 0),  # equal is not less, so bge is taken
        (MINUS_1, 1, 1),
        (1, MINUS_1, 0),
        (MOST_NEG, MOST_POS, 1),
        (MOST_POS, MOST_NEG, 0),
    ]:
        await check_taken(dut, "blt", BLT, a, b, less)
        await check_taken(dut, "bge", BGE, a, b, 1 - less)


@cocotb.test()
async def test_bltu_bgeu(dut):
    """Unsigned: 0xffffffff is the largest value."""
    for a, b, less in [
        (3, 5, 1),
        (5, 3, 0),
        (5, 5, 0),
        (MINUS_1, 1, 0),
        (1, MINUS_1, 1),
        (MOST_NEG, MOST_POS, 0),
        (MOST_POS, MOST_NEG, 1),
    ]:
        await check_taken(dut, "bltu", BLTU, a, b, less)
        await check_taken(dut, "bgeu", BGEU, a, b, 1 - less)


def to_signed(x):
    return x - (1 << 32) if x >> 31 else x


@cocotb.test()
async def test_random(dut):
    for _ in range(2000):
        a = random.randrange(1 << 32)
        b = random.choice([a, random.randrange(1 << 32)])
        sa, sb = to_signed(a), to_signed(b)
        await check_taken(dut, "beq", BEQ, a, b, a == b)
        await check_taken(dut, "bne", BNE, a, b, a != b)
        await check_taken(dut, "blt", BLT, a, b, sa < sb)
        await check_taken(dut, "bge", BGE, a, b, sa >= sb)
        await check_taken(dut, "bltu", BLTU, a, b, a < b)
        await check_taken(dut, "bgeu", BGEU, a, b, a >= b)

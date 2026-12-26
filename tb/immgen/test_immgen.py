"""cocotb tests for rtl/immgen.sv.

The immediate generator is combinational: instruction in, 32-bit immediate out.

The instruction words come from the RISC-V assembler (riscv64-unknown-elf-as),
so the expected values do not depend on our own reading of the bit layouts.
"""

import cocotb
import random
from cocotb.triggers import Timer

MASK = 0xFFFF_FFFF


async def check_imm(dut, instr, expected, asm):
    dut.instr.value = instr
    await Timer(1, unit="ns")
    actual = int(dut.imm.value)
    expected &= MASK
    assert actual == expected, (
        f"{asm} ({instr:#010x}): expected {expected:#010x}, got {actual:#010x}"
    )


@cocotb.test()
async def test_i_type(dut):
    await check_imm(dut, 0x0051_0093, 5, "addi x1, x2, 5")
    await check_imm(dut, 0xFFF1_0093, -1, "addi x1, x2, -1")
    await check_imm(dut, 0x7FF1_0093, 2047, "addi x1, x2, 2047")
    await check_imm(dut, 0x8001_0093, -2048, "addi x1, x2, -2048")
    await check_imm(dut, 0xFFC1_2083, -4, "lw x1, -4(x2)")
    await check_imm(dut, 0x0081_00E7, 8, "jalr x1, 8(x2)")


@cocotb.test()
async def test_s_type(dut):
    await check_imm(dut, 0x0011_2423, 8, "sw x1, 8(x2)")
    await check_imm(dut, 0xFE11_2E23, -4, "sw x1, -4(x2)")
    await check_imm(dut, 0x7E11_2FA3, 2047, "sw x1, 2047(x2)")
    await check_imm(dut, 0x8011_2023, -2048, "sw x1, -2048(x2)")


@cocotb.test()
async def test_b_type(dut):
    await check_imm(dut, 0x0020_8463, 8, "beq x1, x2, +8")
    await check_imm(dut, 0xFE20_8EE3, -4, "beq x1, x2, -4")
    await check_imm(dut, 0x0020_80E3, 2048, "beq x1, x2, +2048")
    await check_imm(dut, 0x7E20_8FE3, 4094, "beq x1, x2, +4094")
    await check_imm(dut, 0x8020_8063, -4096, "beq x1, x2, -4096")


@cocotb.test()
async def test_u_type(dut):
    await check_imm(dut, 0x1234_50B7, 0x1234_5000, "lui x1, 0x12345")
    await check_imm(dut, 0xFFFF_F0B7, 0xFFFF_F000, "lui x1, 0xfffff")
    await check_imm(dut, 0x8000_0097, 0x8000_0000, "auipc x1, 0x80000")


@cocotb.test()
async def test_j_type(dut):
    await check_imm(dut, 0x0080_00EF, 8, "jal x1, +8")
    await check_imm(dut, 0xFFDF_F0EF, -4, "jal x1, -4")
    await check_imm(dut, 0x0010_00EF, 2048, "jal x1, +2048")
    await check_imm(dut, 0x7FFF_F0EF, 1048574, "jal x1, +1048574")
    await check_imm(dut, 0x8000_00EF, -1048576, "jal x1, -1048576")


@cocotb.test()
async def test_random_i(dut):
    for i in range(2000):
        imm = random.randint(-2048, 2047)      # smallest and largest I-type constant
        rs1 = random.randrange(32)
        rd = random.randrange(32)
        funct3 = random.randrange(8)
        opcode = random.choice([0b0010011, 0b0000011, 0b1100111])
        instr = (imm & 0xFFF) << 20 | rs1 << 15 | funct3 << 12 | rd << 7 | opcode
        await check_imm(dut, instr, imm, f"random I-type imm={imm}")

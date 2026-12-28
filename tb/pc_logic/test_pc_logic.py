"""cocotb tests for rtl/pc_logic.sv.

Combinational: chooses the address of the next instruction.
"""

import cocotb
from cocotb.triggers import Timer

MASK = 0xFFFF_FFFF


async def check_next(dut, name, want, *, pc=0x100, imm=0x20, alu_result=0x500,
                     branch=0, taken=0, jump=0, jalr=0):
    dut.pc.value = pc
    dut.imm.value = imm & MASK
    dut.alu_result.value = alu_result
    dut.branch.value = branch
    dut.taken.value = taken
    dut.jump.value = jump
    dut.jalr.value = jalr
    await Timer(1, unit="ns")
    got = int(dut.next_pc.value)
    assert got == want, f"{name}: next_pc expected {want:#x}, got {got:#x}"
    got = int(dut.pc_plus4.value)
    want = (pc + 4) & MASK
    assert got == want, f"{name}: pc_plus4 expected {want:#x}, got {got:#x}"


@cocotb.test()
async def test_normal(dut):
    await check_next(dut, "normal", 0x104)
    # An add can have equal registers, so taken may be 1. It must be ignored.
    await check_next(dut, "normal, taken=1", 0x104, taken=1)


@cocotb.test()
async def test_branch(dut):
    await check_next(dut, "branch not taken", 0x104, branch=1, taken=0)
    await check_next(dut, "branch taken, forward", 0x120, branch=1, taken=1)
    await check_next(dut, "branch taken, backward", 0xF0, branch=1, taken=1, imm=-16)


@cocotb.test()
async def test_jal(dut):
    await check_next(dut, "jal forward", 0x120, jump=1)
    await check_next(dut, "jal backward", 0xF0, jump=1, imm=-16)


@cocotb.test()
async def test_jalr(dut):
    await check_next(dut, "jalr", 0x500, jump=1, jalr=1)
    # The spec says the lowest bit of a jalr target is cleared.
    await check_next(dut, "jalr odd target", 0x500, jump=1, jalr=1, alu_result=0x501)

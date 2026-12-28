"""cocotb test for rtl/imem.sv, the instruction memory.

imem.sv loads program.hex when the simulation starts. Reads are combinational.
"""

import cocotb
from cocotb.triggers import Timer

PROGRAM = [0x0050_0093, 0x0070_0113, 0x0020_81B3, 0x0030_2023]


@cocotb.test()
async def test_read_program(dut):
    """The PC counts bytes, so instruction i is at address 4 * i."""
    for i in [0, 1, 2, 3, 0, 2]:  # in order, then jumping around
        dut.addr.value = 4 * i
        await Timer(1, unit="ns")
        got = int(dut.instr.value)
        assert got == PROGRAM[i], f"addr {4 * i:#x}: expected {PROGRAM[i]:#010x}, got {got:#010x}"

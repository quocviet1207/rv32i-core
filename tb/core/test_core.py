"""cocotb test for rtl/core.sv, the single-cycle CPU.

Runs program.hex, then looks inside the register file and the data memory.
The instance names in core.sv must be u_regfile and u_dmem.
"""

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge


@cocotb.test()
async def test_first_program(dut):
    dut.rst.value = 1
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await FallingEdge(dut.clk)
    await FallingEdge(dut.clk)
    assert int(dut.pc.value) == 0, "reset must set the PC to 0"
    dut.rst.value = 0

    # One instruction per cycle, so the PC goes up by 4 each time.
    for i in range(4):
        got = int(dut.pc.value)
        assert got == 4 * i, f"cycle {i}: PC expected {4 * i:#x}, got {got:#x}"
        await FallingEdge(dut.clk)

    # TODO(viet): replace each ____ with the value you worked out by hand.
    for reg, want in [(1, ____), (2, ____), (3, ____)]:
        got = int(dut.u_regfile.regs[reg].value)
        assert got == want, f"x{reg}: expected {want}, got {got}"

    want = ____
    got = int(dut.u_dmem.mem[0].value)
    assert got == want, f"memory address 0: expected {want}, got {got}"

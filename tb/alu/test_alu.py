"""cocotb tests for rtl/alu.sv.

The ALU is combinational: there is no clock. Drive the inputs, wait a moment
for the logic to settle, then read the output.
"""

import cocotb
from cocotb.triggers import Timer

MASK = 0xFFFF_FFFF

# op = {funct7[5], funct3}, taken straight from the RISC-V instruction encoding.
ADD  = 0b0000
SUB  = 0b1000
SLL  = 0b0001
SLT  = 0b0010
SLTU = 0b0011
XOR  = 0b0100
SRL  = 0b0101
SRA  = 0b1101
OR   = 0b0110
AND  = 0b0111


async def check_op(dut, op, a, b, expected, what):
    """Apply one operation and compare the result."""
    dut.op.value = op
    dut.a.value = a & MASK  # & MASK lets tests pass negative Python ints
    dut.b.value = b & MASK
    await Timer(1, unit="ns")
    actual = int(dut.result.value)
    expected &= MASK
    assert actual == expected, (
        f"{what}: a={a & MASK:#010x} b={b & MASK:#010x} "
        f"expected {expected:#010x}, got {actual:#010x}"
    )


@cocotb.test()
async def test_add(dut):
    await check_op(dut, ADD, 2, 3, 5, "simple add")
    await check_op(dut, ADD, 0xFFFF_FFFF, 1, 0, "carry out is dropped")
    await check_op(dut, ADD, 5, -3, 2, "negative operand")


# TODO(viet): one test per row A2-A7 of docs/test_plan.md.
@cocotb.test()
async def test_sub(dut):
    await check_op(dut, SUB, 4, 1, 3, "simple sub")
    await check_op(dut, SUB, 2, 5, -3, "negative result")
    await check_op(dut, SUB, 5, -3, 8, "negative operand")
    await check_op(dut, SUB, 1, 1, 0, "equal operand")
    
# TODO(viet): test_random_vs_model (row A8), after the directed tests pass.

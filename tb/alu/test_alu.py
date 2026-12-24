"""cocotb tests for rtl/alu.sv.

The ALU is combinational: there is no clock. Drive the inputs, wait a moment
for the logic to settle, then read the output.
"""

import cocotb
import random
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

@cocotb.test()
async def test_sub(dut):
    await check_op(dut, SUB, 4, 1, 3, "simple sub")
    await check_op(dut, SUB, 2, 5, -3, "negative result")
    await check_op(dut, SUB, 5, -3, 8, "negative operand")
    await check_op(dut, SUB, 1, 1, 0, "equal operand")
    
@cocotb.test()
async def test_and(dut):
    await check_op(dut, AND, 0, 1, 0, "0 AND 1 = 0")
    await check_op(dut, AND, 0, 0, 0, "0 AND 0 = 0")
    await check_op(dut, AND, 1, 0, 0, "1 AND 0 = 0")
    await check_op(dut, AND, 1, 1, 1, "1 AND 1 = 1")
    await check_op(dut, AND, 0x3, 0xC, 0, "0011 AND 1100 = 0")
    await check_op(dut, AND, 0x5, 0xD, 0x5, "0101 AND 1101 = 0101")
    
@cocotb.test()
async def test_or(dut):
    await check_op(dut, OR, 0, 1, 1, "0 OR 1 = 1")
    await check_op(dut, OR, 0, 0, 0, "0 OR 0 = 0")
    await check_op(dut, OR, 1, 0, 1, "1 OR 0 = 1")
    await check_op(dut, OR, 1, 1, 1, "1 OR 1 = 1")
    await check_op(dut, OR, 0x3, 0xC, 0xF, "0011 OR 1100 = 1111")
    await check_op(dut, OR, 0x5, 0xD, 0xD, "0101 OR 1101 = 1101")
    
@cocotb.test()
async def test_xor(dut):
    await check_op(dut, XOR, 0, 1, 1, "0 XOR 1 = 1")
    await check_op(dut, XOR, 0, 0, 0, "0 XOR 0 = 0")
    await check_op(dut, XOR, 1, 0, 1, "1 XOR 0 = 1")
    await check_op(dut, XOR, 1, 1, 0, "1 XOR 1 = 0")
    await check_op(dut, XOR, 0x3, 0xC, 0xF, "0011 XOR 1100 = 1111")
    await check_op(dut, XOR, 0x5, 0xD, 0x8, "0101 OR 1101 = 1000")
    
@cocotb.test()
async def test_sll(dut):
    await check_op(dut, SLL, 0, 1, 0, "0 << 1 = 0")
    await check_op(dut, SLL, 1, 8, 256, "1 << 8 = 256")
    await check_op(dut, SLL, 0x6, 6, 0x180, "0110 << 6 = 01 1000 000")
    await check_op(dut, SLL, 0xFFFF_FFFF, 12, 0xFFFF_F000, "shifting")
    await check_op(dut, SLL, 1, 33, 2, "shift by 33 acts like 1")
    
@cocotb.test()
async def test_srl(dut):
    await check_op(dut, SRL, 0xF, 1, 0x7, "1111 >> 1 = 0111")
    await check_op(dut, SRL, 133, 8, 0, "10000101 >> 8 = 256")
    await check_op(dut, SRL, 0xFFFF_FFFF, 12, 0x000F_FFFF, "shifting right")
    await check_op(dut, SRL, 2, 33, 1, "shift by 33 acts like 1")
    

@cocotb.test()
async def test_sra(dut):
    await check_op(dut, SRA, 0x8000_0000, 4, 0xF800_0000, "negative fills with 1s")
    await check_op(dut, SRA, 0x4000_0000, 4, 0x0400_0000, "positive fills with 0s")
    await check_op(dut, SRA, 0x8000_0000, 33, 0xC000_0000, "shift by 33 acts like 1")

@cocotb.test()
async def test_slt(dut):
    await check_op(dut, SLT, 0xFFFF_FFFF, 1, 1, "-1 < 1")
    await check_op(dut, SLT, 1, 0xFFFF_FFFF, 0, "1 < -1")
    await check_op(dut, SLT, 5, 5, 0, "equal is not less than")
    
@cocotb.test()
async def test_sltu(dut):
    await check_op(dut, SLTU, 0xFFFF_FFFF, 1, 0, "max unsigned < 1")
    await check_op(dut, SLTU, 1, 0xFFFF_FFFF, 1, "1 < max unsigned")
    await check_op(dut, SLTU, 5, 5, 0, "equal is not less than")
    

def to_signed(x):
    """Read a 32-bit value as a signed number."""
    return x - (1 << 32) if x & 0x8000_0000 else x


def alu_model(op, a, b):
    """What the ALU should do, written from the RISC-V spec."""
    shamt = b % 32
    if op == ADD:  return a + b
    if op == SUB:  return a - b
    if op == SRA:  return to_signed(a) >> shamt
    if op == SLT:  return int(to_signed(a) < to_signed(b))
    
    if op == AND:  return a & b
    if op == OR:   return a | b
    if op == XOR:  return a ^ b
    if op == SLL:  return a << shamt
    if op == SRL:  return a >> shamt
    
    if op == SLTU:  return int(a < b)
    
    raise ValueError(f"unknown op {op}")


@cocotb.test()
async def test_random_vs_model(dut):
    ops = [ADD, SUB, SLL, SLT, SLTU, XOR, SRL, SRA, OR, AND]
    corners = [0, 1, 0x7FFF_FFFF, 0x8000_0000, 0xFFFF_FFFF]
    for i in range(5000):
        op = random.choice(ops)
        a = random.choice(corners + [random.getrandbits(32)])
        b = random.choice(corners + [random.getrandbits(32)])
        await check_op(dut, op, a, b, alu_model(op, a, b), f"random {i} op={op:04b}")

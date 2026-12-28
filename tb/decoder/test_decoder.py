"""cocotb tests for rtl/decoder.sv.

The decoder is combinational: instruction in, control signals out.
The instruction words come from the RISC-V assembler (see docs/design.md).

A test only lists the signals that matter for its instruction. For example, a
store writes no register, so its wb_sel is a "don't care" and is not checked.
"""

import cocotb
from cocotb.triggers import Timer

# wb_sel values
WB_ALU, WB_MEM, WB_PC4 = 0, 1, 2

# alu_op values, the same codes as rtl/alu.sv
ADD, SUB, SLL, SLT, SLTU = 0b0000, 0b1000, 0b0001, 0b0010, 0b0011
XOR, SRL, SRA, OR, AND = 0b0100, 0b0101, 0b1101, 0b0110, 0b0111


async def check_ctrl(dut, asm, instr, **expected):
    """Decode one instruction and compare the signals given by name."""
    dut.instr.value = instr
    await Timer(1, unit="ns")
    for name, want in expected.items():
        got = int(getattr(dut, name).value)
        assert got == want, f"{asm} ({instr:#010x}): {name} expected {want}, got {got}"


@cocotb.test()
async def test_r_type(dut):
    for asm, instr, op in [
        ("add x3, x1, x2", 0x0020_81B3, ADD),
        ("sub x3, x1, x2", 0x4020_81B3, SUB),
        ("sll x3, x1, x2", 0x0020_91B3, SLL),
        ("slt x3, x1, x2", 0x0020_A1B3, SLT),
        ("sltu x3, x1, x2", 0x0020_B1B3, SLTU),
        ("xor x3, x1, x2", 0x0020_C1B3, XOR),
        ("srl x3, x1, x2", 0x0020_D1B3, SRL),
        ("sra x3, x1, x2", 0x4020_D1B3, SRA),
        ("or x3, x1, x2", 0x0020_E1B3, OR),
        ("and x3, x1, x2", 0x0020_F1B3, AND),
    ]:
        await check_ctrl(dut, asm, instr, reg_write=1, alu_src=0, alu_a_sel=0, mem_read=0,
                         mem_write=0, wb_sel=WB_ALU, branch=0, jump=0, jalr=0, alu_op=op)


@cocotb.test()
async def test_i_alu(dut):
    for asm, instr, op in [
        ("addi x1, x2, 5", 0x0051_0093, ADD),
        ("addi x1, x2, -1", 0xFFF1_0093, ADD),  # bit 30 is 1, but it is still an add
        ("slti x1, x2, 5", 0x0051_2093, SLT),
        ("sltiu x1, x2, 5", 0x0051_3093, SLTU),
        ("xori x1, x2, -1", 0xFFF1_4093, XOR),
        ("ori x1, x2, 15", 0x00F1_6093, OR),
        ("andi x1, x2, 15", 0x00F1_7093, AND),
        ("slli x1, x2, 3", 0x0031_1093, SLL),
        ("srli x1, x2, 3", 0x0031_5093, SRL),
        ("srai x1, x2, 3", 0x4031_5093, SRA),
    ]:
        await check_ctrl(dut, asm, instr, reg_write=1, alu_src=1, alu_a_sel=0, mem_read=0,
                         mem_write=0, wb_sel=WB_ALU, branch=0, jump=0, jalr=0, alu_op=op)


@cocotb.test()
async def test_load(dut):
    for asm, instr in [
        ("lb x1, -4(x2)", 0xFFC1_0083),
        ("lh x1, 2(x2)", 0x0021_1083),
        ("lw x1, 8(x2)", 0x0081_2083),
        ("lbu x1, 3(x2)", 0x0031_4083),
        ("lhu x1, 6(x2)", 0x0061_5083),
    ]:
        await check_ctrl(dut, asm, instr, reg_write=1, alu_src=1, alu_a_sel=0, mem_read=1,
                         mem_write=0, wb_sel=WB_MEM, branch=0, jump=0, jalr=0, alu_op=ADD)


@cocotb.test()
async def test_store(dut):
    for asm, instr in [
        ("sb x1, 3(x2)", 0x0011_01A3),
        ("sh x1, 6(x2)", 0x0011_1323),
        ("sw x1, -4(x2)", 0xFE11_2E23),
    ]:
        await check_ctrl(dut, asm, instr, reg_write=0, alu_src=1, alu_a_sel=0, mem_read=0,
                         mem_write=1, branch=0, jump=0, jalr=0, alu_op=ADD)


@cocotb.test()
async def test_branch(dut):
    for asm, instr in [
        ("beq x1, x2, 8", 0x0020_8463),
        ("bne x1, x2, -4", 0xFE20_9EE3),
        ("blt x1, x2, 16", 0x0020_C863),
        ("bge x1, x2, -16", 0xFE20_D8E3),
        ("bltu x1, x2, 2048", 0x0020_E0E3),
        ("bgeu x1, x2, -4096", 0x8020_F063),
    ]:
        await check_ctrl(dut, asm, instr, reg_write=0, mem_read=0, mem_write=0,
                         branch=1, jump=0, jalr=0)


@cocotb.test()
async def test_unknown_opcode(dut):
    """An opcode we do not support must not change any state."""
    for instr in (0x0000_0000, 0xFFFF_FFFF):
        await check_ctrl(dut, "unknown", instr, reg_write=0, mem_read=0,
                         mem_write=0, branch=0, jump=0, jalr=0)


@cocotb.test()
async def test_jump(dut):
    await check_ctrl(dut, "jal x1, 2048", 0x0010_00EF, reg_write=1, mem_read=0,
                     mem_write=0, wb_sel=WB_PC4, branch=0, jump=1, jalr=0)
    await check_ctrl(dut, "jalr x1, 8(x2)", 0x0081_00E7, reg_write=1, mem_read=0,
                     mem_write=0, wb_sel=WB_PC4, branch=0, jump=1,
                     alu_src=1, alu_a_sel=0, alu_op=ADD,jalr=1)
                     

@cocotb.test()
async def test_upper(dut):
    await check_ctrl(dut, "lui x1, 0x12345", 0x1234_50B7, reg_write=1, alu_src=1,
                     alu_a_sel=2, mem_read=0, mem_write=0, wb_sel=WB_ALU,
                     branch=0, jump=0, jalr=0, alu_op=ADD)
    await check_ctrl(dut, "auipc x1, 0x1", 0x0000_1097, reg_write=1, alu_src=1,
                     alu_a_sel=1, mem_read=0, mem_write=0, wb_sel=WB_ALU,
                     branch=0, jump=0, jalr=0, alu_op=ADD)

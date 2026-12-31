"""cocotb test for rtl/core.sv, the single-cycle CPU.

Runs small programs, then looks inside the register file and the data memory.
The instance names in core.sv must be u_imem, u_regfile and u_dmem.
"""

from pathlib import Path

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, ReadOnly

from commit_log import collect_commits
from riscv_model import RiscvModel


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

    for reg, want in [(1, 5), (2, 7), (3, 12)]:
        got = int(dut.u_regfile.regs[reg].value)
        assert got == want, f"x{reg}: expected {want}, got {got}"

    want = 12
    got = int(dut.u_dmem.mem[0].value)
    assert got == want, f"memory address 0: expected {want}, got {got}"


PROGRAM_DIR = Path(__file__).parent / "programs"
DATA_START = 0x100       # where a C program's globals start: see c_support/link.ld


def read_program(name):
    """The code of a program, and the starting values of its globals (C only)."""
    code = (PROGRAM_DIR / f"{name}.bin").read_bytes()
    data_file = PROGRAM_DIR / f"{name}.data"
    data = data_file.read_bytes() if (PROGRAM_DIR / f"{name}.c").exists() else b""
    return code, data


def load_program(dut, name):
    """Write a program into the core's memories, one word at a time."""
    code, data = read_program(name)
    for i in range(0, len(code), 4):
        dut.u_imem.mem[i // 4].value = int.from_bytes(code[i : i + 4], "little")
    for i in range(0, len(data), 4):
        dut.u_dmem.mem[(DATA_START + i) // 4].value = int.from_bytes(data[i : i + 4], "little")


def new_model(name):
    """A reference model with the same program loaded."""
    code, data = read_program(name)
    model = RiscvModel(code)
    model.mem[DATA_START : DATA_START + len(data)] = data
    return model


async def run_until_done(dut, max_cycles=200):
    """Run until an instruction jumps to itself. Returns the PC of every cycle."""
    trace = []
    for _ in range(max_cycles):
        pc = int(dut.pc.value)
        if trace and trace[-1] == pc:
            return trace
        trace.append(pc)
        await FallingEdge(dut.clk)
    raise AssertionError(f"not finished after {max_cycles} cycles, last PCs: {[hex(p) for p in trace[-8:]]}")


# Keep this after test_first_program, because it replaces program.hex in the
# instruction memory.
@cocotb.test()
async def test_loop_call(dut):
    dut.rst.value = 1
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await FallingEdge(dut.clk)
    load_program(dut, "loop_call")
    await FallingEdge(dut.clk)
    dut.rst.value = 0

    trace = await run_until_done(dut)

    # The exact path through the program: see programs/loop_call.S
    want = [0x00, 0x04, 0x08]                    # setup
    want += [0x0C, 0x10, 0x14] * 5               # the loop, 5 times
    want += [0x18, 0x1C, 0x20]                   # sw, addi, jal
    want += [0x40, 0x44]                         # the function
    want += [0x24, 0x28, 0x2C, 0x30, 0x34]       # back: sw, lw, lui, auipc, beq
    want += [0x3C]                               # 0x38 is skipped
    for i, (got, exp) in enumerate(zip(trace, want)):
        assert got == exp, f"cycle {i}: PC expected {exp:#x}, got {got:#x}"
    assert len(trace) == len(want), f"expected {len(want)} cycles, got {len(trace)}"

    for reg, exp in [
        (1, 0x24),           # return address: the instruction after jal
        (5, 0),              # the loop counter ended at 0
        (6, 15),             # 5+4+3+2+1
        (7, 30),             # lw
        (8, 0x12335000),     # lui
        (9, 0x1030),         # auipc: its own PC (0x30) + 0x1000
        (10, 30),            # the function's result
        (12, 0),             # the skipped instruction must not run
    ]:
        got = int(dut.u_regfile.regs[reg].value)
        assert got == exp, f"x{reg}: expected {exp:#x}, got {got:#x}"

    for addr, exp in [(0, 15), (4, 30)]:
        got = int(dut.u_dmem.mem[addr // 4].value)
        assert got == exp, f"memory address {addr}: expected {exp}, got {got}"
        
@cocotb.test()
async def test_array_stats(dut):
    dut.rst.value = 1
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await FallingEdge(dut.clk)
    load_program(dut, "array_stats")
    await FallingEdge(dut.clk)
    dut.rst.value = 0

    await run_until_done(dut)

    # Worked out by hand from the values 10, -3, 7, -20
    for name, reg, want in [("max", 7, 10), ("sum", 6, -6), ("average", 11, -2)]:
        got = dut.u_regfile.regs[reg].value.to_signed()
        assert got == want, f"{name} (x{reg}): expected {want}, got {got}"

    # The four bytes, packed into the word at address 32
    got = int(dut.u_dmem.mem[8].value)
    want = 0xEC07FD0A
    assert got == want, f"array: expected {want:#010x}, got {got:#010x}"


@cocotb.test()
async def test_commit_log(dut):
    """The commit log of loop_call.S must say what each instruction did."""
    dut.rst.value = 1
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await FallingEdge(dut.clk)
    load_program(dut, "loop_call")
    await FallingEdge(dut.clk)
    await ReadOnly()
    assert int(dut.commit_valid.value) == 0, "nothing may commit during reset"
    await FallingEdge(dut.clk)
    dut.rst.value = 0

    log = await collect_commits(dut)
    for commit in log:
        dut._log.info(str(commit))

    assert len(log) == 29, f"expected 29 instructions, got {len(log)}"

    # (position in the log, pc, instr, rd, rd_data), worked out from loop_call.S
    for i, pc, instr, rd, data in [
        (0, 0x00, 0x00500293, 5, 5),                # addi x5, x0, 5
        (3, 0x0C, 0x00530333, 6, 5),                # add: sum = 5
        (4, 0x10, 0xFFF28293, 5, 4),                # addi: i = 4
        (5, 0x14, 0xFE029CE3, None, None),          # bne writes no register
        (18, 0x18, 0x00602023, None, None),         # sw writes no register
        (20, 0x20, 0x020000EF, 1, 0x24),            # jal saves the return address
        (21, 0x40, 0x00A50533, 10, 30),             # add in the function
        (22, 0x44, 0x00008067, None, None),         # jalr x0: x0 is never written
        (24, 0x28, 0x00402383, 7, 30),              # lw
    ]:
        got = (log[i].pc, log[i].instr, log[i].rd, log[i].rd_data)
        assert got == (pc, instr, rd, data), f"instruction {i}: got {log[i]}"

    # The program has two stores: sw x6, 0(x0) and sw x10, 4(x0)
    stores = [(c.pc, c.mem_addr, c.mem_data) for c in log if c.mem_addr is not None]
    assert stores == [(0x18, 0, 15), (0x24, 4, 30)], f"got {stores}"


@cocotb.test()
async def test_all_ops(dut):
    """The 23 instructions in all_ops.S, with results worked out by hand."""
    dut.rst.value = 1
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await FallingEdge(dut.clk)
    load_program(dut, "all_ops")
    await FallingEdge(dut.clk)
    dut.rst.value = 0

    await run_until_done(dut)

        # x1 = -20, x2 = 5. Worked out by hand.
    for name, reg, want in [
        ("sub", 10, -25),
        ("sll", 11, 0xFFFFFD80),
        ("slt", 12, 1),
        ("sltu", 13, 1),
        ("xor", 14, 0xFFFFFFE9),
        ("srl", 15, 0x07FFFFFF),
        ("sra", 16, 0xFFFFFFFF),
        ("or", 17, 0xFFFFFFED),
        ("and", 18, 0x00000004),
        ("slti", 19, 1),
        ("sltiu", 20, 1),
        ("xori", 21, 0xFFFFFFFA),
        ("ori", 22, 0xFFFFFFEF),
        ("andi", 23, 0x0000000C),
        ("slli", 24, 0x00000050),
        ("srli", 25, 0x0000000F),
        ("lh", 26, 0xFFFFFFEC),
        ("lhu", 27, 0x0000FFEC),
        ("lbu", 28, 0x000000FF),
        ("branches that should be taken but were not", 30, 0),
        ("branches not taken", 31, 3),
    ]:
        got = int(dut.u_regfile.regs[reg].value)
        want &= 0xFFFFFFFF      # so that -25 and 0xFFFFFFE7 mean the same
        assert got == want, f"{name} (x{reg}): expected {want:#010x}, got {got:#010x}"

    # The two halfwords saved by sh, packed into the word at address 64
    got = int(dut.u_dmem.mem[16].value)
    want = 0x0005FFEC
    assert got == want, f"sh: expected {want:#010x}, got {got:#010x}"


def clear_registers_and_memory(dut):
    """Start from zeros, like the model. Earlier tests leave old values behind."""
    for i in range(1, 32):
        dut.u_regfile.regs[i].value = 0
    for i in range(1024):
        dut.u_dmem.mem[i].value = 0


@cocotb.test()
async def test_sort(dut):
    """The first C program: sort.c must sort 5, -3, 9, 0, -8, 2."""
    dut.rst.value = 1
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await FallingEdge(dut.clk)
    clear_registers_and_memory(dut)
    load_program(dut, "sort")
    await FallingEdge(dut.clk)
    dut.rst.value = 0

    log = await collect_commits(dut)

    want = [-8, -3, 0, 2, 5, 9]           # fill in: the sorted list
    assert want is not ..., "fill in the sorted list"
    got = [dut.u_dmem.mem[DATA_START // 4 + i].value.to_signed() for i in range(6)]
    assert got == want, f"numbers: expected {want}, got {got}"

    # main returns the number of swaps. A C function returns its result in a0 (x10).
    want = 9           # fill in: count the swaps by hand
    assert want is not ..., "fill in the number of swaps"
    got = int(dut.u_regfile.regs[10].value)
    assert got == want, f"swaps: expected {want}, got {got}"

    # The stack pointer (x2) must be back where it started.
    got = int(dut.u_regfile.regs[2].value)
    assert got == 4096, f"stack pointer: expected 4096, got {got}"
    dut._log.info(f"sort.c: {len(log)} instructions")


# Every program in programs/ is run here automatically.
PROGRAMS = sorted(path.stem for path in PROGRAM_DIR.iterdir() if path.suffix in (".S", ".c"))


@cocotb.test()
@cocotb.parametrize(program=PROGRAMS)
async def test_against_model(dut, program):
    """The core and the reference model must agree after every instruction."""
    dut.rst.value = 1
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await FallingEdge(dut.clk)
    clear_registers_and_memory(dut)
    load_program(dut, program)
    await FallingEdge(dut.clk)
    dut.rst.value = 0

    log = await collect_commits(dut)

    model = new_model(program)
    for i, got in enumerate(log):
        want = model.step()
        assert got == want, f"{program}, instruction {i}:\n  core:  {got}\n  model: {want}"

    # The model must also be at the jump to itself. Otherwise the core got stuck
    # early, and only the first part of the program was compared.
    assert model.pc == log[-1].pc, (
        f"{program}: the core stopped at {log[-1].pc:#x} after {len(log)} instructions, "
        f"but the model goes on to {model.pc:#x}")

    # The log shows what the core sends to the memory. Comparing the whole memory
    # at the end checks that the memory saved it correctly.
    for i in range(1024):
        got = int(dut.u_dmem.mem[i].value)
        want = int.from_bytes(model.mem[4 * i : 4 * i + 4], "little")
        assert got == want, f"{program}, memory address {4 * i}: core {got:#010x}, model {want:#010x}"

    dut._log.info(f"{program}: {len(log)} instructions match the model")


def instruction_kind(instr):
    """The fields that tell one instruction from another."""
    opcode = instr & 0x7F
    funct3 = (instr >> 12) & 7
    if opcode in (0x37, 0x17, 0x6F):                          # lui, auipc, jal
        return (opcode,)
    if opcode == 0x33 or (opcode == 0x13 and funct3 == 5):    # add/sub, srl/sra, srli/srai
        return (opcode, funct3, instr >> 30 & 1)
    return (opcode, funct3)


@cocotb.test()
async def test_programs_use_all_instructions(dut):
    """Together, the programs must run all 37 instructions of the core.

    Counted with the model. test_against_model checks that the core does the same.
    """
    seen = set()
    for program in PROGRAMS:
        model = new_model(program)
        last_pc = None
        while model.pc != last_pc:                            # stop at the jump to itself
            last_pc = model.pc
            seen.add(instruction_kind(model.step().instr))
    dut._log.info(f"{len(seen)} of 37 instructions used by the programs")
    assert len(seen) == 37, f"only {len(seen)} of 37 instructions are used"

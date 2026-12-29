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


def load_program(dut, name):
    """Write programs/<name>.bin into the instruction memory, one word at a time."""
    data = (Path(__file__).parent / "programs" / f"{name}.bin").read_bytes()
    for i in range(0, len(data), 4):
        dut.u_imem.mem[i // 4].value = int.from_bytes(data[i : i + 4], "little")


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


def clear_registers_and_memory(dut):
    """Start from zeros, like the model. Earlier tests leave old values behind."""
    for i in range(1, 32):
        dut.u_regfile.regs[i].value = 0
    for i in range(1024):
        dut.u_dmem.mem[i].value = 0


# Every programs/*.S file is run here automatically.
PROGRAMS = sorted(path.stem for path in (Path(__file__).parent / "programs").glob("*.S"))


@cocotb.test()
@cocotb.parametrize(program=PROGRAMS)
async def test_against_model(dut, program):
    """The core and the reference model must agree after every instruction."""
    dut.rst.value = 1
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await FallingEdge(dut.clk)
    load_program(dut, program)
    clear_registers_and_memory(dut)
    await FallingEdge(dut.clk)
    dut.rst.value = 0

    log = await collect_commits(dut)

    code = (Path(__file__).parent / "programs" / f"{program}.bin").read_bytes()
    model = RiscvModel(code)
    for i, got in enumerate(log):
        want = model.step()
        assert got == want, f"{program}, instruction {i}:\n  core:  {got}\n  model: {want}"

    # The log does not show stores yet, so compare the whole memory at the end.
    for i in range(1024):
        got = int(dut.u_dmem.mem[i].value)
        want = int.from_bytes(model.mem[4 * i : 4 * i + 4], "little")
        assert got == want, f"{program}, memory address {4 * i}: core {got:#010x}, model {want:#010x}"

    dut._log.info(f"{program}: {len(log)} instructions match the model")

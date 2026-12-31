"""Loads the programs in tb/programs and checks a core against the model.

Shared by both cores. The instance names in the core must be u_imem, u_regfile
and u_dmem.
"""

from pathlib import Path

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge

from commit_log import collect_commits
from riscv_model import RiscvModel

PROGRAM_DIR = Path(__file__).parent / "programs"
DATA_START = 0x100       # where a C program's globals start: see programs/c_support/link.ld

# Every program in programs/ is run on both cores automatically.
PROGRAMS = sorted(path.stem for path in PROGRAM_DIR.iterdir() if path.suffix in (".S", ".c"))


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


def clear_registers_and_memory(dut):
    """Start from zeros, like the model. Earlier tests leave old values behind."""
    for i in range(1, 32):
        dut.u_regfile.regs[i].value = 0
    for i in range(1024):
        dut.u_dmem.mem[i].value = 0


async def check_against_model(dut, program, count=None):
    """The core and the reference model must agree after every instruction,
    or only for the first `count` instructions."""
    dut.rst.value = 1
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await FallingEdge(dut.clk)
    clear_registers_and_memory(dut)
    load_program(dut, program)
    await FallingEdge(dut.clk)
    dut.rst.value = 0

    log = await collect_commits(dut, count=count)

    model = new_model(program)
    for i, got in enumerate(log):
        want = model.step()
        assert got == want, f"{program}, instruction {i}:\n  core:  {got}\n  model: {want}"

    # The model must also be at the jump to itself. Otherwise the core got stuck
    # early, and only the first part of the program was compared.
    assert count or model.pc == log[-1].pc, (
        f"{program}: the core stopped at {log[-1].pc:#x} after {len(log)} instructions, "
        f"but the model goes on to {model.pc:#x}")

    # The log shows what the core sends to the memory. Comparing the whole memory
    # at the end checks that the memory saved it correctly.
    for i in range(1024):
        got = int(dut.u_dmem.mem[i].value)
        want = int.from_bytes(model.mem[4 * i : 4 * i + 4], "little")
        assert got == want, f"{program}, memory address {4 * i}: core {got:#010x}, model {want:#010x}"

    dut._log.info(f"{program}: {len(log)} instructions match the model")

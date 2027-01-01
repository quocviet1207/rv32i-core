"""Loads the programs in tb/programs and checks a core against the model.

Shared by both cores. The instance names in the core must be u_imem, u_regfile
and u_dmem.
"""

import os
import subprocess
from pathlib import Path

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge

from commit_log import NotFinished, collect_commits
from random_program import random_program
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
    """Write a program from programs/ into the core's memories."""
    load_code(dut, *read_program(name))


def load_code(dut, code, data=b""):
    """Write machine code and data into the core's memories, one word at a time."""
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
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    code, data = read_program(program)
    length = await run_and_compare(dut, program, code, data, new_model(program), count)
    dut._log.info(f"{program}: {length} instructions match the model")


async def run_and_compare(dut, program, code, data, model, count=None):
    """Reset the core, run the code, and compare it with the model. The clock must
    be running. Returns the number of instructions."""
    dut.rst.value = 1
    await FallingEdge(dut.clk)
    clear_registers_and_memory(dut)
    load_code(dut, code, data)
    await FallingEdge(dut.clk)
    dut.rst.value = 0

    not_finished = None
    try:
        log = await collect_commits(dut, count=count)
    except NotFinished as error:
        not_finished = error          # first look for the instruction that went wrong
        log = error.log

    for i, got in enumerate(log):
        want = model.step()
        assert got == want, f"{program}, instruction {i}:\n  core:  {got}\n  model: {want}"

    if not_finished:
        raise not_finished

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

    return len(log)


async def check_random_programs(dut):
    """Run many random programs. Each one has its own seed.

    SEED is the first seed and N is the number of programs: see `make random`.
    """
    first = int(os.environ.get("SEED") or 1)
    number = int(os.environ.get("N") or 100)
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    total = 0
    for seed in range(first, first + number):
        code = random_program(seed)
        try:
            total += await run_and_compare(dut, f"seed {seed}", code, b"", RiscvModel(code))
        except AssertionError as error:
            listing = save_listing(f"random_{seed}", code)
            raise AssertionError(
                f"{error}\n"
                f"The program: {listing}\n"
                f"Run only this seed: make random M={dut._name} SEED={seed} N=1") from None
    dut._log.info(f"seeds {first} to {first + number - 1}: {number} random programs, "
                  f"{total} instructions match the model")


def save_listing(name, code):
    """Save machine code as readable assembly, next to the build output."""
    binary = Path("sim_build") / f"{name}.bin"
    binary.write_bytes(code)
    listing = binary.with_suffix(".dis")
    with listing.open("w") as file:
        subprocess.run(["riscv64-unknown-elf-objdump", "-D", "-b", "binary", "-m", "riscv:rv32",
                        "-M", "no-aliases,numeric", str(binary)], stdout=file, check=True)
    return listing.resolve()

"""cocotb test for rtl/core_pipelining.sv.

These tests use only the commit log and the final memory, never the PC of a
given cycle, because a pipeline finishes instructions some cycles later.
"""

import cocotb

from program_tools import PROGRAMS, check_against_model, check_random_programs, read_program


@cocotb.test()
async def test_spaced(dut):
    """A program with no hazards. The first one to pass on the connected pipeline.

    It stops before the jump at the end, because jumps need a flush.
    """
    code, _ = read_program("spaced")
    await check_against_model(dut, "spaced", count=len(code) // 4 - 1)


@cocotb.test()
@cocotb.parametrize(program=PROGRAMS)
async def test_against_model(dut, program):
    """The core and the reference model must agree after every instruction."""
    await check_against_model(dut, program)


@cocotb.test()
async def test_random_programs(dut):
    """Random programs must match the model too. Always the same 100 seeds, unless
    it is started with `make random`."""
    await check_random_programs(dut)

"""cocotb test for rtl/core_pipelining.sv.

These tests use only the commit log and the final memory, never the PC of a
given cycle, because a pipeline finishes instructions some cycles later.
"""

import cocotb

from program_tools import PROGRAMS, check_against_model


@cocotb.test()
@cocotb.parametrize(program=PROGRAMS)
async def test_against_model(dut, program):
    """The core and the reference model must agree after every instruction."""
    await check_against_model(dut, program)

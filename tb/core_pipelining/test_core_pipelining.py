"""cocotb test for rtl/core_pipelining.sv.

These tests use only the commit log and the final memory, never the PC of a
given cycle, because a pipeline finishes instructions some cycles later.
"""

import os
from pathlib import Path

import cocotb

from pipeline_coverage import PipelineCoverage
from program_tools import PROGRAMS, check_against_model, check_random_programs, read_program

# Coverage is collected only by `make coverage`, because watching every cycle is slow.
MEASURE = os.environ.get("MEASURE") == "1"
COVERAGE = PipelineCoverage()                # shared by all the tests below


def watch(dut, kind):
    if MEASURE:
        cocotb.start_soon(COVERAGE.monitor(dut, kind))


@cocotb.test()
async def test_spaced(dut):
    """A program with no hazards. The first one to pass on the connected pipeline.

    It stops before the jump at the end, because jumps need a flush.
    """
    watch(dut, "directed")
    code, _ = read_program("spaced")
    await check_against_model(dut, "spaced", count=len(code) // 4 - 1)


@cocotb.test()
@cocotb.parametrize(program=PROGRAMS)
async def test_against_model(dut, program):
    """The core and the reference model must agree after every instruction."""
    watch(dut, "directed")
    await check_against_model(dut, program)


@cocotb.test()
async def test_random_programs(dut):
    """Random programs must match the model too. Always the same 100 seeds, unless
    it is started with `make random`."""
    watch(dut, "random")
    await check_random_programs(dut)


# Keep this last: it reports what the tests above reached.
@cocotb.test(skip=not MEASURE)
async def test_coverage_report(dut):
    report = COVERAGE.report()
    Path("sim_build/functional_coverage.txt").write_text(report + "\n")
    dut._log.info("\n" + report)

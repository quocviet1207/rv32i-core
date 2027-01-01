"""Runs the official RISC-V tests (rv32ui) on a core: `make riscv-tests`.

Each test is checked in two ways:
  1. against the reference model, after every instruction
  2. by the test itself: it compares its results with values written by the RISC-V
     authors, and leaves the answer in gp (see riscv_test.h)

The second check does not use our model. If the model and the core were both wrong
in the same way, only the second check would notice.
"""

from pathlib import Path

import cocotb
from cocotb.clock import Clock

from program_tools import DATA_START, run_and_compare
from riscv_model import RiscvModel

HERE = Path(__file__).parent
GP = 3                   # the register with the result

# These two are not for this core. They are also listed in build.mk.
NOT_SUPPORTED = {
    "fence_i": "changes its own code, but this core cannot write to its instruction memory "
               "(and fence.i is an extension, Zifencei)",
    "ma_data": "loads and stores at addresses that are not aligned, which this core does not support",
}

ALL_TESTS = sorted(path.stem for path in (HERE / "src/isa/rv32ui").glob("*.S"))
TESTS = [name for name in ALL_TESTS if name not in NOT_SUPPORTED]


@cocotb.test()
@cocotb.parametrize(name=TESTS)
async def test_official(dut, name):
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    code = (HERE / f"build/{name}.bin").read_bytes()
    data = (HERE / f"build/{name}.data").read_bytes()
    model = RiscvModel(code)
    model.mem[DATA_START : DATA_START + len(data)] = data

    length = await run_and_compare(dut, name, code, data, model)

    result = int(dut.u_regfile.regs[GP].value)
    listing = HERE / f"build/{name}.dis"
    assert result & 1, f"{name}: ended without a result (gp = {result})"
    assert result == 1, f"{name}: case {result >> 1} failed. Look for <test_{result >> 1}> in {listing}"
    dut._log.info(f"{name}: passed, {length} instructions")


# Keep this last.
@cocotb.test()
async def test_not_supported(dut):
    """Say clearly which official tests were not run, and why."""
    for name, reason in NOT_SUPPORTED.items():
        assert name in ALL_TESTS, f"{name} is not an official test any more"
        dut._log.info(f"not run: {name}, because it {reason}")
    dut._log.info(f"{len(TESTS)} of the {len(ALL_TESTS)} official rv32ui tests were run")

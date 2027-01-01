# rv32i-core

A 5-stage pipelined RV32I core in SystemVerilog with a cocotb verification environment. Work in progress.

## Single-cycle datapath

The single-cycle version runs all 37 supported RV32I instructions, including compiled C. The pipeline is in progress in `rtl/core_pipelining.sv` ([plan](docs/pipeline.md)).

![Single-cycle datapath](docs/datapath_single_cycle.svg)

## Quick start (Ubuntu 24.04 / WSL2)

    bash scripts/install_tools.sh
    source .venv/bin/activate
    make check
    make test M=counter
    make riscv-tests      # the official RISC-V tests, on both cores

## Layout

| Path | Contents |
|------|----------|
| rtl/core_single_cycle.sv | Single-cycle core, finished |
| rtl/core_pipelining.sv | 5-stage pipeline, in progress |
| rtl/ (other files) | Modules that both cores use |
| tb/ | cocotb tests, one directory per module |
| tb/programs/ | Assembly and C programs that run on both cores |
| tb/riscv_tests/ | Runs the official RISC-V tests (rv32ui): 41 of 43, [two do not apply](docs/test_plan.md) |
| fpga/ | Tang Nano 20K build |
| docs/ | [Design](docs/design.md), [test plan](docs/test_plan.md) and [bug log](docs/bug_log.md) |

## How this was built

I wrote the RTL and most of the directed tests, working with Claude (an AI assistant) as a mentor. Claude set up the build tooling and testbench scaffolding, drafted the design document and much of the test plan, explained concepts, suggested code patterns and reviewed my work.

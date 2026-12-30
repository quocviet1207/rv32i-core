# rv32i-core

A 5-stage pipelined RV32I core in SystemVerilog with a cocotb verification environment. Work in progress.

## Single-cycle datapath

The single-cycle version runs all 37 supported RV32I instructions, including compiled C. The pipeline is next.

![Single-cycle datapath](docs/datapath.svg)

## Quick start (Ubuntu 24.04 / WSL2)

    bash scripts/install_tools.sh
    source .venv/bin/activate
    make check
    make test M=counter

## Layout

| Path | Contents |
|------|----------|
| rtl/ | Synthesizable SystemVerilog |
| tb/ | cocotb tests, one directory per module |
| sw/ | Assembly and C programs for the core |
| fpga/ | Tang Nano 20K build |
| docs/ | [Design](docs/design.md), [test plan](docs/test_plan.md) and [bug log](docs/bug_log.md) |

## How this was built

I wrote the RTL and most of the directed tests, working with Claude (an AI assistant) as a mentor. Claude set up the build tooling and testbench scaffolding, drafted the design document and much of the test plan, explained concepts, suggested code patterns and reviewed my work.

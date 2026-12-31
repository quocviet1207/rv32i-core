# 5-stage pipeline

The core is in `rtl/core_pipelining.sv`.

Status: the cut is planned. Next: add the pipeline registers.

## 1. Stages

| Stage | Name | Job |
|---|---|---|
| IF | fetch | read the instruction at the PC |
| ID | decode | decode it, read registers, build the immediate |
| EX | execute | ALU, decide branches, compute the jump or branch target |
| MEM | memory | load or store |
| WB | write back | write `rd` in the register file |

## 2. Which stage each block belongs to

| Block | Stage |
|---|---|
| PC register, `imem` | IF |
| `decoder` | ID |
| `immgen` | ID |
| `regfile`, reading rs1 and rs2 | ID |
| `regfile`, writing rd | WB |
| ALU input muxes, `alu` | EX |
| `branch_cmp` | EX |
| `pc_logic`: PC + 4 | IF |
| `pc_logic`: branch and jump target | EX |
| `dmem` | MEM |
| write-back mux (`wb_sel`) | WB |

## 3. What each pipeline register carries

Rule: a signal goes through every pipeline register between the stage that
makes it and the last stage that uses it.

```
IF --[IF/ID]-- ID --[ID/EX]-- EX --[EX/MEM]-- MEM --[MEM/WB]-- WB
```

- First yes: the register whose name starts with the "made in" stage.
- Last yes: the register whose name ends with the "last used in" stage.
- Everything between them is also yes.

| Signal | Made in | Last used in | IF/ID | ID/EX | EX/MEM | MEM/WB |
|---|---|---|---|---|---|---|
| `instr` | IF | WB (`rd` number, commit log) | yes | yes | yes | yes |
| `alu_src` | ID | EX (ALU input b mux) | no | yes | no | no |
| `pc` | IF | WB (commit log) | yes | yes | yes | yes |
| `pc_plus4` | IF | WB (write-back mux, for `jal` and `jalr`) | yes | yes | yes | yes |
| `rs1_data` | ID | EX (ALU input a, `branch_cmp`) | no | yes | no | no |
| `imm` | ID | EX (ALU input b, branch target) | no | yes | no | no |
| `alu_op`, `alu_a_sel` | ID | EX (`alu` and its input a mux) | no | yes | no | no |
| `branch`, `jump`, `jalr` | ID | EX (branch and jump target) | no | yes | no | no |
| `mem_read` | ID | MEM (`dmem`) | no | yes | yes | no |
| `mem_write` | ID | WB (commit log) | no | yes | yes | yes |
| `rs2_data` | ID | WB (commit log) | no | yes | yes | yes |
| `reg_write` | ID | WB (register file write enable) | no | yes | yes | yes |
| `wb_sel` | ID | WB (write-back mux) | no | yes | yes | yes |
| `alu_result` | EX | WB (write-back mux) | no | no | yes | yes |
| `rd_data` | MEM | WB (write-back mux) | no | no | no | yes |

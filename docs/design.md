# RV32I core design

How the core is built: what it executes, how instructions are encoded, and what each module does. Sections marked *planned* are not built yet and may change.

## 1. Overview

| Property | Value |
|---|---|
| ISA | RV32I, the RISC-V 32-bit base integer instruction set |
| Instruction size | 32 bits |
| Data word | 32 bits |
| Registers | 32, `x0` to `x31`; `x0` always reads as 0 |
| Memory | Byte-addressed, little-endian, 32-bit addresses |
| Memory access | Load-store: only loads and stores access memory |
| Next instruction | PC + 4, unless a branch is taken or a jump executes |
| Microarchitecture | Single-cycle first, then a 5-stage pipeline (*planned*) |

### Status

| Module | File | Status |
|---|---|---|
| ALU | `rtl/alu.sv` | Built and tested |
| Register file | `rtl/regfile.sv` | Built and tested |
| Immediate generator | `rtl/immgen.sv` | Built and tested |
| Decoder (control unit) | `rtl/decoder.sv` | Built and tested |
| Branch compare | `rtl/branch_cmp.sv` | Built and tested |
| PC logic | `rtl/pc_logic.sv` | Built and tested |
| Instruction memory | `rtl/imem.sv` | Built and tested |
| Data memory | `rtl/dmem.sv` | Built and tested |
| Single-cycle core | `rtl/core_single_cycle.sv` | Built and tested |
| Pipelining core | `rtl/core_pipelining.sv` | In progress, see the [pipeline plan](pipeline.md) |

## 2. Instruction formats

```
      31        25 24    20 19   15 14    12 11       7 6      0
R     [  funct7  ] [ rs2  ] [ rs1 ] [funct3] [   rd   ] [opcode]
I     [    imm[11:0]      ] [ rs1 ] [funct3] [   rd   ] [opcode]
S     [imm[11:5] ] [ rs2  ] [ rs1 ] [funct3] [imm[4:0]] [opcode]
B     [imm pieces] [ rs2  ] [ rs1 ] [funct3] [imm bits] [opcode]
U     [            imm[31:12]              ] [   rd   ] [opcode]
J     [            imm pieces              ] [   rd   ] [opcode]
```

| Field | Bits | Meaning |
|---|---|---|
| `opcode` | 6:0 | Instruction group; also decides the format |
| `rd` | 11:7 | Destination register |
| `funct3` | 14:12 | Operation within the group |
| `rs1` | 19:15 | Source register 1 |
| `rs2` | 24:20 | Source register 2 |
| `funct7` | 31:25 | Tells apart ADD/SUB and SRL/SRA |

`rs1`, `rs2` and `rd` never move between formats, so the register file can be addressed directly from the instruction, with no destination mux.

### Immediates

Each row shows which instruction bits form the immediate, from its highest bit to its lowest.

| Format | Immediate bits | Extension | Range |
|---|---|---|---|
| I | `[31:20]` | Sign | -2048 to 2047 |
| S | `[31:25]`, `[11:7]` | Sign | -2048 to 2047 |
| B | `[31]`, `[7]`, `[30:25]`, `[11:8]`, then a 0 | Sign | -4096 to 4094, even only |
| U | `[31:12]`, then twelve 0s | None needed | Upper 20 bits |
| J | `[31]`, `[19:12]`, `[20]`, `[30:21]`, then a 0 | Sign | -1048576 to 1048574, even only |

The sign is always instruction bit 31, so sign extension does not depend on the format.

## 3. Instruction set

`sext` means sign-extended and `zext` means zero-extended. Unless noted, the PC moves to PC + 4.

### Register-register (R-type)

| Instruction | opcode | funct3 | funct7 | Operation |
|---|---|---|---|---|
| `add` | 0110011 | 000 | 0000000 | rd = rs1 + rs2 |
| `sub` | 0110011 | 000 | 0100000 | rd = rs1 - rs2 |
| `sll` | 0110011 | 001 | 0000000 | rd = rs1 << rs2[4:0] |
| `slt` | 0110011 | 010 | 0000000 | rd = (rs1 < rs2, signed) ? 1 : 0 |
| `sltu` | 0110011 | 011 | 0000000 | rd = (rs1 < rs2, unsigned) ? 1 : 0 |
| `xor` | 0110011 | 100 | 0000000 | rd = rs1 ^ rs2 |
| `srl` | 0110011 | 101 | 0000000 | rd = rs1 >> rs2[4:0], fill with 0 |
| `sra` | 0110011 | 101 | 0100000 | rd = rs1 >> rs2[4:0], fill with the sign |
| `or` | 0110011 | 110 | 0000000 | rd = rs1 \| rs2 |
| `and` | 0110011 | 111 | 0000000 | rd = rs1 & rs2 |

### Register-immediate (I-type)

The shifts keep their amount in bits 24:20 and use bits 31:25 like `funct7`.

| Instruction | opcode | funct3 | funct7 | Operation |
|---|---|---|---|---|
| `addi` | 0010011 | 000 | - | rd = rs1 + imm |
| `slti` | 0010011 | 010 | - | rd = (rs1 < imm, signed) ? 1 : 0 |
| `sltiu` | 0010011 | 011 | - | rd = (rs1 < imm, unsigned) ? 1 : 0 |
| `xori` | 0010011 | 100 | - | rd = rs1 ^ imm |
| `ori` | 0010011 | 110 | - | rd = rs1 \| imm |
| `andi` | 0010011 | 111 | - | rd = rs1 & imm |
| `slli` | 0010011 | 001 | 0000000 | rd = rs1 << shamt |
| `srli` | 0010011 | 101 | 0000000 | rd = rs1 >> shamt, fill with 0 |
| `srai` | 0010011 | 101 | 0100000 | rd = rs1 >> shamt, fill with the sign |

### Loads (I-type) and stores (S-type)

The address is rs1 + imm.

| Instruction | opcode | funct3 | funct7 | Operation |
|---|---|---|---|---|
| `lb` | 0000011 | 000 | - | rd = sext(8-bit value at address) |
| `lh` | 0000011 | 001 | - | rd = sext(16-bit value at address) |
| `lw` | 0000011 | 010 | - | rd = 32-bit value at address |
| `lbu` | 0000011 | 100 | - | rd = zext(8-bit value at address) |
| `lhu` | 0000011 | 101 | - | rd = zext(16-bit value at address) |
| `sb` | 0100011 | 000 | - | Store rs2[7:0] |
| `sh` | 0100011 | 001 | - | Store rs2[15:0] |
| `sw` | 0100011 | 010 | - | Store rs2 |

### Branches (B-type)

If the condition is true, PC = PC + imm. The offset counts from the branch itself, and there is no delay slot.

| Instruction | opcode | funct3 | funct7 | Operation |
|---|---|---|---|---|
| `beq` | 1100011 | 000 | - | Branch if rs1 == rs2 |
| `bne` | 1100011 | 001 | - | Branch if rs1 != rs2 |
| `blt` | 1100011 | 100 | - | Branch if rs1 < rs2, signed |
| `bge` | 1100011 | 101 | - | Branch if rs1 >= rs2, signed |
| `bltu` | 1100011 | 110 | - | Branch if rs1 < rs2, unsigned |
| `bgeu` | 1100011 | 111 | - | Branch if rs1 >= rs2, unsigned |

### Jumps and upper immediates

| Instruction | opcode | funct3 | funct7 | Operation |
|---|---|---|---|---|
| `jal` | 1101111 | - | - | rd = PC + 4; PC = PC + imm |
| `jalr` | 1100111 | 000 | - | rd = PC + 4; PC = (rs1 + imm) with bit 0 cleared |
| `lui` | 0110111 | - | - | rd = imm |
| `auipc` | 0010111 | - | - | rd = PC + imm |

RV32I also has `fence`, `ecall` and `ebreak`. How the core handles them is not decided yet.

### Decoded examples

One example per instruction, encoded by the RISC-V assembler. Fields are in the same order as in the instruction, highest bits first.

**R-type.** All use rd = x3, rs1 = x1, rs2 = x2 and have no immediate.

| Assembly | Hex | 31:25 funct7 | 24:20 rs2 | 19:15 rs1 | 14:12 funct3 | 11:7 rd | 6:0 opcode |
|---|---|---|---|---|---|---|---|
| `add x3, x1, x2` | `002081b3` | 0000000 | 00010 | 00001 | 000 | 00011 | 0110011 |
| `sub x3, x1, x2` | `402081b3` | 0100000 | 00010 | 00001 | 000 | 00011 | 0110011 |
| `sll x3, x1, x2` | `002091b3` | 0000000 | 00010 | 00001 | 001 | 00011 | 0110011 |
| `slt x3, x1, x2` | `0020a1b3` | 0000000 | 00010 | 00001 | 010 | 00011 | 0110011 |
| `sltu x3, x1, x2` | `0020b1b3` | 0000000 | 00010 | 00001 | 011 | 00011 | 0110011 |
| `xor x3, x1, x2` | `0020c1b3` | 0000000 | 00010 | 00001 | 100 | 00011 | 0110011 |
| `srl x3, x1, x2` | `0020d1b3` | 0000000 | 00010 | 00001 | 101 | 00011 | 0110011 |
| `sra x3, x1, x2` | `4020d1b3` | 0100000 | 00010 | 00001 | 101 | 00011 | 0110011 |
| `or x3, x1, x2` | `0020e1b3` | 0000000 | 00010 | 00001 | 110 | 00011 | 0110011 |
| `and x3, x1, x2` | `0020f1b3` | 0000000 | 00010 | 00001 | 111 | 00011 | 0110011 |

**I-type.** Bits 31:20 are the immediate.

| Assembly | Hex | 31:20 imm | 19:15 rs1 | 14:12 funct3 | 11:7 rd | 6:0 opcode | Immediate |
|---|---|---|---|---|---|---|---|
| `addi x1, x2, -1` | `fff10093` | 111111111111 | 00010 | 000 | 00001 | 0010011 | -1 |
| `slti x1, x2, 5` | `00512093` | 000000000101 | 00010 | 010 | 00001 | 0010011 | 5 |
| `sltiu x1, x2, 5` | `00513093` | 000000000101 | 00010 | 011 | 00001 | 0010011 | 5 |
| `xori x1, x2, -1` | `fff14093` | 111111111111 | 00010 | 100 | 00001 | 0010011 | -1 |
| `ori x1, x2, 15` | `00f16093` | 000000001111 | 00010 | 110 | 00001 | 0010011 | 15 |
| `andi x1, x2, 15` | `00f17093` | 000000001111 | 00010 | 111 | 00001 | 0010011 | 15 |
| `slli x1, x2, 3` | `00311093` | 000000000011 | 00010 | 001 | 00001 | 0010011 | shift by 3 |
| `srli x1, x2, 3` | `00315093` | 000000000011 | 00010 | 101 | 00001 | 0010011 | shift by 3 |
| `srai x1, x2, 3` | `40315093` | 010000000011 | 00010 | 101 | 00001 | 0010011 | shift by 3 (bit 30 = 1 selects `srai`) |
| `lb x1, -4(x2)` | `ffc10083` | 111111111100 | 00010 | 000 | 00001 | 0000011 | -4 |
| `lh x1, 2(x2)` | `00211083` | 000000000010 | 00010 | 001 | 00001 | 0000011 | 2 |
| `lw x1, 8(x2)` | `00812083` | 000000001000 | 00010 | 010 | 00001 | 0000011 | 8 |
| `lbu x1, 3(x2)` | `00314083` | 000000000011 | 00010 | 100 | 00001 | 0000011 | 3 |
| `lhu x1, 6(x2)` | `00615083` | 000000000110 | 00010 | 101 | 00001 | 0000011 | 6 |
| `jalr x1, 8(x2)` | `008100e7` | 000000001000 | 00010 | 000 | 00001 | 1100111 | 8 |

**S-type.** The immediate is bits 31:25 followed by bits 11:7. rs2 holds the value to store and rs1 the base address.

| Assembly | Hex | 31:25 imm | 24:20 rs2 | 19:15 rs1 | 14:12 funct3 | 11:7 imm | 6:0 opcode | Immediate |
|---|---|---|---|---|---|---|---|---|
| `sb x1, 3(x2)` | `001101a3` | 0000000 | 00001 | 00010 | 000 | 00011 | 0100011 | 0000000 00011 = 3 |
| `sh x1, 6(x2)` | `00111323` | 0000000 | 00001 | 00010 | 001 | 00110 | 0100011 | 0000000 00110 = 6 |
| `sw x1, -4(x2)` | `fe112e23` | 1111111 | 00001 | 00010 | 010 | 11100 | 0100011 | 1111111 11100 = -4 |

**B-type.** The immediate is bits 31, 7, 30:25, 11:8, then a 0. The number in the assembly is the offset from the branch.

| Assembly | Hex | 31:25 imm | 24:20 rs2 | 19:15 rs1 | 14:12 funct3 | 11:7 imm | 6:0 opcode | Immediate |
|---|---|---|---|---|---|---|---|---|
| `beq x1, x2, 8` | `00208463` | 0000000 | 00010 | 00001 | 000 | 01000 | 1100011 | 0 0 000000 0100 0 = 8 |
| `bne x1, x2, -4` | `fe209ee3` | 1111111 | 00010 | 00001 | 001 | 11101 | 1100011 | 1 1 111111 1110 0 = -4 |
| `blt x1, x2, 16` | `0020c863` | 0000000 | 00010 | 00001 | 100 | 10000 | 1100011 | 0 0 000000 1000 0 = 16 |
| `bge x1, x2, -16` | `fe20d8e3` | 1111111 | 00010 | 00001 | 101 | 10001 | 1100011 | 1 1 111111 1000 0 = -16 |
| `bltu x1, x2, 2048` | `0020e0e3` | 0000000 | 00010 | 00001 | 110 | 00001 | 1100011 | 0 1 000000 0000 0 = 2048 |
| `bgeu x1, x2, -4096` | `8020f063` | 1000000 | 00010 | 00001 | 111 | 00000 | 1100011 | 1 0 000000 0000 0 = -4096 |

**U-type.** Bits 31:12 become the upper 20 bits of the immediate.

| Assembly | Hex | 31:12 imm | 11:7 rd | 6:0 opcode | Immediate (hex) |
|---|---|---|---|---|---|
| `lui x1, 0x12345` | `123450b7` | 00010010001101000101 | 00001 | 0110111 | `12345000` |
| `auipc x1, 0x1` | `00001097` | 00000000000000000001 | 00001 | 0010111 | `00001000` |

**J-type.** The immediate is bits 31, 19:12, 20, 30:21, then a 0.

| Assembly | Hex | 31:12 imm | 11:7 rd | 6:0 opcode | Immediate |
|---|---|---|---|---|---|
| `jal x1, 2048` | `001000ef` | 00000000000100000000 | 00001 | 1101111 | 0 00000000 1 0000000000 0 = 2048 |

## 4. Modules

### ALU (`rtl/alu.sv`)

Combinational. Takes `a`, `b` and a 4-bit `op`, and gives a 32-bit `result`. Any other `op` gives 0.

`op` is instruction bit 30 (from `funct7`) followed by `funct3`, so the decoder can pass those bits almost straight through.

| op | Operation | op | Operation |
|---|---|---|---|
| 0000 | ADD | 0100 | XOR |
| 1000 | SUB | 0101 | SRL |
| 0001 | SLL | 1101 | SRA |
| 0010 | SLT | 0110 | OR |
| 0011 | SLTU | 0111 | AND |

### Register file (`rtl/regfile.sv`)

32 registers of 32 bits, with two combinational read ports and one write port.

| Port | Direction | Width | Purpose |
|---|---|---|---|
| `clk` | in | 1 | Clock |
| `wr_en`, `wr_addr`, `wr_data` | in | 1, 5, 32 | Write on the rising edge when `wr_en` is 1 |
| `rs1_addr`, `rs2_addr` | in | 5 | Registers to read |
| `rs1_data`, `rs2_data` | out | 32 | Values read, available in the same cycle |

- Reading `x0` gives 0 whatever the array holds. Blocking writes alone is not enough, because the array has no reset and `x0` would stay unknown.
- A read in the same cycle as a write gives the old value; the new value appears after the clock edge.

### Immediate generator (`rtl/immgen.sv`)

Combinational. Takes `instr` and gives the 32-bit immediate `imm`, choosing the format from the opcode.

### Decoder (`rtl/decoder.sv`)

Turns the instruction into control signals.

| Signal | Job |
|---|---|
| `reg_write` | Write the result to `rd` |
| `alu_src` | ALU input `b`: `rs2` or the immediate |
| `alu_a_sel` | ALU input `a`: 0 = `rs1`, 1 = PC (`auipc`), 2 = zero (`lui`) |
| `alu_op` | Operation for the ALU |
| `mem_read`, `mem_write` | Load, store |
| `wb_sel` | Value written back: 0 = ALU result, 1 = memory data, 2 = PC + 4 |
| `branch` | This is a branch: change the PC if `taken` |
| `jump` | This is `jal` or `jalr`: always change the PC |
| `jalr` | The target is the ALU result instead of PC + imm |

### Branch compare (`rtl/branch_cmp.sv`)

Combinational. Compares `rs1` and `rs2` as `funct3` asks and sets `taken`. It is separate from the ALU, so the ALU needs no flag outputs.

### PC logic (`rtl/pc_logic.sv`)

Combinational. Gives `pc_plus4` and the address of the next instruction:

| Instruction | Next PC |
|---|---|
| `jalr` | ALU result (`rs1` + imm) with bit 0 cleared |
| `jal`, or a branch that is taken | PC + imm |
| Anything else | PC + 4 |

### Instruction memory (`rtl/imem.sv`)

1024 words (4 KB), read combinationally. The program is a hex file, loaded when the simulation starts with `+IMEM=<file>`.

### Data memory (`rtl/dmem.sv`)

1024 words (4 KB), little-endian. Writes on the rising edge, reads combinationally.

| Address bits | Use |
|---|---|
| `[31:12]` | Ignored |
| `[11:2]` | Word number |
| `[1:0]` | Byte within the word |

`funct3` gives the size, and for loads whether to sign-extend. Misaligned addresses are not supported.

## 5. Single-cycle datapath

Every instruction finishes in one clock cycle:

1. Fetch the instruction at the PC.
2. Decode it, read the registers and generate the immediate.
3. Compute the result or the memory address in the ALU.
4. Load from or store to data memory, if needed.
5. Write the result to `rd` and update the PC at the clock edge.

![Single-cycle datapath](datapath_single_cycle.svg)

The diagram is drawn from `rtl/core_single_cycle.sv` and uses its signal names.

## 6. Design decisions

| Decision | Reason |
|---|---|
| Single-cycle core before the pipeline | Instruction bugs are found before hazards can hide them, and both cores must retire the same instructions |
| No reset on the register file | Programs write a register before reading it, and resetting 1024 bits costs hardware |
| Shifts use only `b[4:0]` | Required by RISC-V (see BUG-001 in the [bug log](bug_log.md)) |
| ALU `op` built from instruction bits | Keeps the decoder small |

See also the [test plan](test_plan.md) and [bug log](bug_log.md).

# Test plan

## counter

| ID | Feature | What could go wrong | Stimulus | Checker | Test |
|----|---------|---------------------|----------|---------|------|
| C1 | Counts when enabled | Wrong increment | en=1 for 10 cycles | Expected value each cycle | test_counts_up |
| C2 | Reset beats enable | Priority reversed, reset missing | rst=1 while en=1, from nonzero | count == 0 | test_reset_beats_enable |
| C3 | Holds when disabled | en ignored | Count to 5, then en=0 for 20 cycles | count == 5 after 10 cycles, then on each of the next 10 | test_hold |
| C4 | Wraps at maximum | Saturates | en=1 from 0 up to the maximum, then one more cycle | Expected value each cycle, then maximum goes to 0 | test_wrap |
| C5 | Any rst/en mix | Unexpected interaction | 500 random cycles | Reference model | test_random_vs_model |

### Injected bugs: which test catches which?

| Mutant | counts_up | reset_beats_enable | hold | wrap | random |
|--------|-----------|--------------------|------|------|--------|
| A: ignore en (always count) | missed | missed | caught | missed | caught |
| B: en has priority over rst | missed | caught | missed | missed | caught |
| C: saturate at maximum instead of wrapping | missed | missed | missed | caught | missed |

## alu

| ID | Feature | What could go wrong | Stimulus | Checker | Test |
|----|---------|---------------------|----------|---------|------|
| A1 | ADD | Wrong carry, overflow not wrapped | 2+3, 0xFFFFFFFF+1, 5+(-3) | Hand-computed result | test_add |
| A2 | SUB | Operands swapped, negative result wrong | 4-1, 2-5, 5-(-3), 1-1 | Hand-computed result | test_sub |
| A3 | AND, OR, XOR | Wrong operator used | All four 1-bit input pairs, plus two 4-bit patterns | Hand-computed result | test_and, test_or, test_xor |
| A4 | SLL, SRL | More than 5 bits of b used (BUG-001), SRL fills with 1s | Shifts by 1 to 12, a = 0xFFFFFFFF, shift by 33 | Hand-computed result; 33 acts like 1 | test_sll, test_srl |
| A5 | SRA | Fills with 0s ($signed missing), more than 5 bits of b used | Negative and positive a shifted by 4, negative a shifted by 33 | Hand-computed result; 33 acts like 1 | test_sra |
| A6 | SLT | Compared as unsigned, equal counted as less | -1 vs 1, 1 vs -1, 5 vs 5 | 1, 0, 0 | test_slt |
| A7 | SLTU | Compared as signed, equal counted as less | 0xFFFFFFFF vs 1, 1 vs 0xFFFFFFFF, 5 vs 5 | 0, 1, 0 | test_sltu |
| A8 | Any op, any operands | Unexpected interaction | 5000 random ops, operands biased toward 0, 1, 0x7FFFFFFF, 0x80000000, 0xFFFFFFFF | Reference model | test_random_vs_model |

## regfile

| ID | Feature | What could go wrong | Stimulus | Checker | Test |
|----|---------|---------------------|----------|---------|------|
| R1 | Write, then read back | Data lost, wrong register read | Write x5, read it on both ports | Same value on both ports | test_write_read |
| R2 | x0 is always 0 | A write to x0 is stored and read back, or x0 is unknown before any write | Write a nonzero value to x0, read it on both ports | 0 on both ports | test_x0 |
| R3 | No write when wr_en=0 | wr_en ignored, so every cycle writes | Write x5, then drive new data to x5 with wr_en=0 | x5 keeps the old value | test_wr_en_low |
| R4 | 31 separate registers, two independent ports | Two registers share storage, port 2 uses the port 1 address | Write a different value to each of x1-x31, then read them all back, a different register on each port | Each register has its own value | test_all_regs |
| R5 | Any mix of writes and reads | Unexpected interaction | Random wr_en, wr_addr, wr_data, rs1_addr, rs2_addr | Reference model (a Python list) | test_random_vs_model |

## immgen

Instruction words in I1-I5 come from the RISC-V assembler.

| ID | Feature | What could go wrong | Stimulus | Checker | Test |
|----|---------|---------------------|----------|---------|------|
| I1 | I-type (addi, loads, jalr) | No sign extension, an opcode missing | 5, -1, 2047, -2048, one load, one jalr | Assembler's immediate | test_i_type |
| I2 | S-type (stores) | Two halves joined in the wrong order | 8, -4, 2047, -2048 | Assembler's immediate | test_s_type |
| I3 | B-type (branches) | Bits 11 and 12 swapped, bit 0 not 0 | 8, -4, 2048, 4094, -4096 | Assembler's immediate | test_b_type |
| I4 | U-type (lui, auipc) | Sign-extended or placed in the low bits | 0x12345, 0xFFFFF, 0x80000 | Value in the upper 20 bits, low 12 bits 0 | test_u_type |
| I5 | J-type (jal) | Scrambled bit order, bit 0 not 0 | 8, -4, 2048, 1048574, -1048576 | Assembler's immediate | test_j_type |
| I6 | Any I-type immediate | Register fields leak into the immediate | Random immediate, rd, rs1 and funct3 | The immediate that was encoded | test_random_i |

## decoder

Instruction words come from the RISC-V assembler. Signals that do not matter for an instruction are not checked.

| ID | Feature | What could go wrong | Stimulus | Checker | Test |
|----|---------|---------------------|----------|---------|------|
| D1 | R-type | Wrong alu_op, immediate used instead of rs2 | All 10 instructions | Control table | test_r_type |
| D2 | Register-immediate | Bit 30 of a constant turns addi into SUB; srai decoded as srli | All 9 instructions, addi also with -1 | Control table | test_i_alu |
| D3 | Loads | ALU result written back instead of memory data | All 5 loads | Control table | test_load |
| D4 | Stores | Register written, or memory not written | All 3 stores | Control table | test_store |
| D5 | Branches | Register or memory written | All 6 branches | Control table | test_branch |
| D6 | Unknown opcodes | Garbage changes a register or memory | All zeros, all ones | All write, branch and jump signals 0 | test_unknown_opcode |
| D7 | Jumps | Return address not saved | jal, jalr | Control table | test_jump |
| D8 | Upper immediates | Wrong ALU input a: rs1 used instead of zero or the PC | lui, auipc | Control table | test_upper |

## branch_cmp

| ID | Feature | What could go wrong | Stimulus | Checker | Test |
|----|---------|---------------------|----------|---------|------|
| C1 | beq, bne | Only some bits compared, or the two swapped | Equal pairs, pairs that differ in one bit | Expected values | test_beq_bne |
| C2 | blt, bge | Compared as unsigned, equal values handled wrongly | Mixed signs, equal, most negative and most positive | Expected values | test_blt_bge |
| C3 | bltu, bgeu | Compared as signed, equal values handled wrongly | Same pairs as C2 | Expected values | test_bltu_bgeu |
| C4 | All branches | Bugs the directed pairs miss | Random values, often equal | Python model | test_random |

## pc_logic

| ID | Feature | What could go wrong | Stimulus | Checker | Test |
|----|---------|---------------------|----------|---------|------|
| N1 | Normal instructions | taken used without branch, so an add jumps | taken 0 and 1 with branch 0 | PC + 4 | test_normal |
| N2 | Branches | Jumps when not taken, backward offset wrong | Not taken, taken forward and backward | PC + 4 or PC + imm | test_branch |
| N3 | jal | Wrong target | Forward and backward | PC + imm | test_jal |
| N4 | jalr | PC + imm used, lowest bit not cleared | Even and odd target | ALU result with bit 0 cleared | test_jalr |

## dmem

Addresses are aligned: multiples of 2 for halfwords, multiples of 4 for words.

| ID | Feature | What could go wrong | Stimulus | Checker | Test |
|----|---------|---------------------|----------|---------|------|
| M1 | sw, lw | Neighboring words overlap, write without mem_write | Two words, then a cycle with mem_write 0 | Expected values | test_word |
| M2 | sb | Wrong byte written, other bytes changed | Each of the 4 bytes, over a word of all ones | Read back the word | test_store_byte |
| M3 | sh | Wrong half written, other half changed | Both halves, over a word of all ones | Read back the word | test_store_half |
| M4 | lb, lbu | Wrong byte, wrong extension | All 4 bytes, positive and negative | Expected values | test_load_byte |
| M5 | lh, lhu | Wrong half, wrong extension | Both halves, positive and negative | Expected values | test_load_half |
| M6 | All sizes together | Bugs the directed tests miss | Random stores and loads | Python bytearray model | test_random |

## imem

| ID | Feature | What could go wrong | Stimulus | Checker | Test |
|----|---------|---------------------|----------|---------|------|
| P1 | Program load and read | File not loaded, byte address used as word number | 4-instruction program, in order and jumping around | Words in program.hex | test_read_program |

## Cores

The single-cycle core runs all of these. The pipelining core runs T5, T9 and T10. Programs are in tb/programs/.

| ID | Feature | What could go wrong | Stimulus | Checker | Test |
|----|---------|---------------------|----------|---------|------|
| T1 | First program | Modules connected wrongly, PC not advancing or not reset | program.hex: addi, addi, add, sw | PC every cycle, final registers and memory | test_first_program |
| T2 | Loop and function call | Branch or jump goes to the wrong place, wrong return address, lui/auipc/load picks the wrong mux input | programs/loop_call.S: bne loop, jal, jalr, beq, sw, lw, lui, auipc | PC every cycle against the expected path, final registers and memory | test_loop_call |
| T3 | Signed bytes | lb not sign-extending, blt comparing as unsigned, srai shifting in zeros, sb writing the wrong byte | programs/array_stats.S: sb, lb, blt, srai on 10, -3, 7, -20 | Hand-calculated max, sum and average, and the stored word | test_array_stats |
| T4 | Commit log | Wrong instruction reported, a write to x0 reported, commits during reset, a store missing or wrong | loop_call.S | Number of commits, 9 log entries and both stores worked out by hand | test_commit_log |
| T5 | Core against the reference model | Any instruction with a wrong result, wrong next PC or wrong store | Every program in programs/ | tb/riscv_model.py: pc, instruction, rd and value, store address and data after every instruction, whole memory at the end | test_against_model |
| T6 | The 23 instructions not used by T1 to T3 | Signed and unsigned swapped, wrong shift, wrong halfword or byte, wrong branch decision | programs/all_ops.S: x1 = -20, x2 = 5 | 21 register values and one stored word, worked out by hand | test_all_ops |
| T7 | Instruction coverage | An instruction that no program uses | Every program in programs/ | All 37 instructions used at least once | test_programs_use_all_instructions |
| T8 | Compiled C | Function calls, stack, globals, compiler-made instruction sequences | programs/sort.c: bubble sort of 6 signed numbers | Sorted array, number of swaps, stack pointer restored; T5 also checks every instruction | test_sort |
| T9 | Random programs | Hazards and instruction sequences nobody thought of | tb/random_program.py: 100 programs with fixed seeds, about 190 instructions each. `make random` runs new seeds. Most sources were just written, to hit forwarding and stalls | Same as T5 | test_random_programs |
| T10 | Official RISC-V tests (rv32ui) | We misread the spec, so the core and our model are wrong in the same way | 41 of the 43 tests in riscv-software-src/riscv-tests, version 7cd98fb. Run with `make riscv-tests` | The tests check themselves with values written by the RISC-V authors; also the same as T5 | test_official |

Two official tests are not run:

- **fence_i** changes its own code. This core cannot write to its instruction memory, and fence.i is an extension (Zifencei), not part of RV32I.
- **ma_data** uses addresses that are not aligned, which this core does not support.

The official test files are not changed. Only the start and end of a test are ours (tb/riscv_tests/riscv_test.h), because the usual ones need CSRs and ecall. `fence` runs as an instruction that does nothing.

### Coverage of the pipelining core

`make coverage` runs the directed programs and 500 random programs (seeds 1 to 500). Measured on 2027-01-01.

| | Directed | Random | Total |
|---|---|---|---|
| Functional coverage (126 bins) | 118 | 121 | 126 (100%) |
| RTL line coverage | | | 116 of 120 (96.7%) |

- Functional bins are listed in tb/core_pipelining/pipeline_coverage.py: instructions, forwarding paths by use, load-use stalls, branches, flushes, and memory access sizes and positions.
- The first run reached 125 bins. The hole was WB to ID forwarding into jalr, closed by part 9 of forwarding.S.
- RTL lines never run: the default cases in alu.sv and dmem.sv, which legal instructions cannot reach, and the "no program given" message in imem.sv.

### Injected bugs: random programs against directed programs

Each bug was put into a copy of the pipelining core. "Directed" counts how many of the 8 directed tests failed.

| Mutant | Directed | Random (100 seeds) |
|--------|----------|--------------------|
| MEM forwards from a bubble (valid_mem missing) | 3 | caught |
| WB forwards from a bubble (valid_wb missing) | 1 | caught |
| WB forwards x0 to EX | 1 | caught |
| WB forwards x0 to ID | 2 | caught |
| WB forwards to ID from an instruction that writes no register | 1 | caught |
| Stall ignores rs1 | 2 | caught |
| Flush does not clear ID/EX | 7 | caught |
| Flush from a bubble (valid_ex missing) | 7 | caught |
| jal and jalr save the ALU result instead of PC + 4 | 3 | caught |
| jalr does not clear bit 0 of the target | missed | caught |
| sltu compares as signed | 1 | caught |
| lhu sign-extends | 2 | caught |

### Injected bugs: the official tests

The 12 bugs above and 3 more, judged only by the official tests' own result, without our model. 13 of 15 were caught.

| Mutant | Official tests that failed (of 41) |
|--------|------------------------------------|
| MEM forwards from a bubble (valid_mem missing) | 14 |
| WB forwards from a bubble (valid_wb missing) | 1 |
| WB forwards x0 to EX | 16 |
| WB forwards x0 to ID | 2 |
| WB forwards to ID from an instruction that writes no register | missed |
| Stall ignores rs1 | 6 |
| Flush does not clear ID/EX | 41 |
| Flush from a bubble (valid_ex missing) | 41 |
| jal and jalr save the ALU result instead of PC + 4 | 3 |
| jalr does not clear bit 0 of the target | missed |
| sltu compares as signed | 2 |
| lhu sign-extends | 1 |
| No WB to ID forwarding of rs1 into jalr | 1 (jalr) |
| No load-use stall | 6 |
| WB checked before MEM when forwarding rs1 | 22 |

Random programs catch both missed bugs.

## Reference model

These check tb/riscv_model.py by itself, without the core. Machine code comes from the assembler.

| ID | Feature | What could go wrong | Stimulus | Checker | Test |
|----|---------|---------------------|----------|---------|------|
| M1 | Math | addi with bit 30 set read as sub, result not cut to 32 bits, x0 written | 24 instructions | Values worked out by hand | math |
| M2 | Jumps, branches, lui, auipc | Signed and unsigned swapped, wrong immediate bits, jalr bit 0 not cleared | 30 instructions, forward and backward | Register written and next PC, worked out by hand | jumps and branches |
| M3 | Loads | Wrong byte order, missing sign extension | 9 instructions on the bytes 0A FD 07 EC | Values worked out by hand | loads |
| M4 | Stores | Wrong byte written, neighbours changed, wrong S-type offset | 6 instructions | Whole memory | stores |

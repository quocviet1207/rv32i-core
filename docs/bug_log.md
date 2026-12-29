# Bug log

Only real bugs, newest first. Deliberately injected bugs go in test_plan.md.

<!-- Copy this template:
## BUG-001: short title
- Date / commit:
- Found by: test name and seed
- Symptom: what the failure looked like
- Root cause: why the RTL (or testbench) was wrong
- Fix: commit
- Why it wasn't caught earlier / test added:
-->
## BUG-002: blt and bge compared as unsigned
- Date / commit: 2026-12-28, found and fixed before the first commit of branch_cmp (4e8b330)
- Found by: test_blt_bge
- Symptom: `blt rs1=0xffffffff rs2=0x00000001: taken expected 1, got 0`
- Root cause: `$unsigned` was used on bltu and bgeu, but blt and bge had no `$signed`. `logic` is unsigned by default, so all four compared as unsigned. 0xffffffff was read as 4,294,967,295 instead of -1.
- Fix: use `$signed(...)` on both values for blt and bge. If only one side is signed, SystemVerilog still compares both as unsigned.
- Why it wasn't caught earlier / test added: the first test run caught it. Signed and unsigned compares only differ when the two values have different signs, so a test with only small positive numbers would have passed. Lint can't see it because an unsigned compare is valid code. Added test_random with 2,000 random pairs, and array_stats.S checks blt with negative numbers on the full core.

## BUG-001: ALU shifts used all 32 bits of the shift amount
- Date / commit: 2026-12-24
- Found by: test_sll, "shift by 33 acts like 1"
- Symptom: 1 << 33 gave 0x00000000, expected 0x00000002
- Root cause: the RTL shifted by all 32 bits of b, but RISC-V uses only the low 5 bits as the shift amount.
- Fix: use b[4:0] as the shift amount for SLL and SRL.
bit number:   7   6   5  |  4   3   2   1   0
bit value:  128  64  32  | 16   8   4   2   1
                ignored  |        kept
                
ex: b=33 (32+1) the 32 is ignored
0 0 1 | 0 0 0 0 1      kept: 1
- Why it wasn't caught earlier / test added: the other shift tests only used amounts below 32, where b and b[4:0] are equal. Lint can't see it because a << b is valid code. Added shift-by-33 checks to test_sll and test_srl.

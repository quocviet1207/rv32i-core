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

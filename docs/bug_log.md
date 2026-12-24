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
- Root cause: ___
- Fix: ___
- Why it wasn't caught earlier / test added: ___

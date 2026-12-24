# Test plan

## counter

| ID | Feature | What could go wrong | Stimulus | Checker | Test |
|----|---------|---------------------|----------|---------|------|
| C1 | Counts when enabled | Wrong increment | en=1 for 10 cycles | Expected value each cycle | test_counts_up |
| C2 | Reset beats enable | Priority reversed, reset missing | rst=1 while en=1, from nonzero | count == 0 | test_reset_beats_enable |
| C3 | Holds when disabled | en ignored | TODO | TODO | test_hold |
| C4 | Wraps at maximum | Saturates | TODO | TODO | test_wrap |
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
| A2 | SUB | TODO | TODO | TODO | test_sub |
| A3 | AND, OR, XOR | TODO | TODO | TODO | test_logic |
| A4 | SLL, SRL | TODO | TODO | TODO | test_shift_logical |
| A5 | SRA | TODO | TODO | TODO | test_sra |
| A6 | SLT | TODO | TODO | TODO | test_slt |
| A7 | SLTU | TODO | TODO | TODO | test_sltu |
| A8 | Any op, any operands | Unexpected interaction | Random op, a, b | Reference model | test_random_vs_model |

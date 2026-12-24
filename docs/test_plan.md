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

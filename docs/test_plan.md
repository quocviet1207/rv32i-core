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

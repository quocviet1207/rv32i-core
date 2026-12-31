# Second program for the core: a loop, a function call, and a skipped instruction.
# Uses real instructions only (no pseudo-instructions), so each line is one word.

        .globl _start
_start:
        addi x5, x0, 5          # i = 5
        addi x6, x0, 0          # sum = 0
        addi x12, x0, 0         # stays 0 if the beq below works

loop:
        add  x6, x6, x5         # sum = sum + i
        addi x5, x5, -1         # i = i - 1
        bne  x5, x0, loop       # taken 4 times, not taken the 5th

        sw   x6, 0(x0)          # memory address 0 = 5+4+3+2+1

        addi x10, x6, 0         # argument for the function
        jal  x1, double         # call: x1 gets the return address
        sw   x10, 4(x0)         # the function returns to here
        lw   x7, 4(x0)          # read the result back

        # lui has no rs1, but the bits where rs1 would be say x6 (which is 15) here,
        # so the result is wrong if the core adds rs1 instead of 0.
        lui   x8, 0x12335       # x8 = 0x12335000
        auipc x9, 1             # x9 = PC + 0x1000

        beq  x7, x10, done      # always taken
        addi x12, x0, 99        # must be skipped

done:
        jal  x0, done           # jump to itself: the program is finished

double:
        add  x10, x10, x10      # result = argument * 2
        jalr x0, 0(x1)          # return (this is what "ret" means)

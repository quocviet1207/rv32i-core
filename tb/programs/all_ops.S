# Runs the 23 instructions that the other programs do not use.
# Two values are used everywhere:
#   x1 = -20 = 0xFFFFFFEC  (negative, but a huge number when unsigned)
#   x2 = 5
# Fill in every ____ with one instruction. The comment says what it must do.
        .globl _start
_start:
        addi x1, x0, -20
        addi x2, x0, 5
        addi x5, x0, 64         # x5 = an address in data memory
        addi x30, x0, 0         # errors: must stay 0
        addi x31, x0, 0         # counts the branches that are not taken

        # Part 1: two registers
        sub  x10, x1, x2        # x10 = x1 - x2
        sll  x11, x1, x2        # x11 = x1 << x2
        slt  x12, x1, x2        # x12 = is x1 < x2, signed?
        sltu x13, x2, x1        # x13 = is x2 < x1, unsigned?
        xor  x14, x1, x2        # x14 = x1 ^ x2
        srl  x15, x1, x2        # x15 = x1 >> x2, fill with zeros
        sra  x16, x1, x2        # x16 = x1 >> x2, fill with the sign bit
        or   x17, x1, x2        # x17 = x1 | x2
        and  x18, x1, x2        # x18 = x1 & x2

        # Part 2: one register and a constant
        slti  x19, x1, 3        # x19 = is x1 < 3, signed?
        sltiu x20, x2, -1       # x20 = is x2 < -1, unsigned?
        xori  x21, x2, -1      # x21 = x2 ^ -1 (flips every bit)
        ori   x22, x1, 3        # x22 = x1 | 3
        andi  x23, x1, 15       # x23 = x1 & 15
        slli  x24, x2, 4        # x24 = x2 << 4
        srli  x25, x1, 28       # x25 = x1 >> 28, fill with zeros

        # Part 3: halfwords and unsigned loads
        sh   x1, 0(x5)          # save the low half of x1 at address 64
        sh   x2, 2(x5)          # save the low half of x2 at address 66
        lh   x26, 0(x5)         # x26 = halfword at 64, signed
        lhu  x27, 0(x5)         # x27 = halfword at 64, unsigned
        lbu  x28, 1(x5)         # x28 = byte at 65, unsigned
        sw   x2, -32(x5)        # save the whole word x2 at address 32, using x5

        # Part 4a: these branches must be taken, so they skip the error line
        bltu x2, x1, t1         # to t1 if x2 < x1, unsigned
        addi x30, x30, 1
t1:     bge  x2, x1, t2         # to t2 if x2 >= x1, signed
        addi x30, x30, 1
t2:     bgeu x1, x2, t3         # to t3 if x1 >= x2, unsigned
        addi x30, x30, 1
t3:     bge x1, x1, t4          # to t4 if x1 >= x1: equal counts as >=
        addi x30, x30, 1
t4:
        # Part 4b: the same comparisons the other way round. These must NOT be
        # taken, so every counting line runs.
        bltu x1, x2, n1         # to n1 if x1 < x2, unsigned
        addi x31, x31, 1
n1:     bge  x1, x2, n2         # to n2 if x1 >= x2, signed
        addi x31, x31, 1
n2:     bgeu x2, x1, done       # to done if x2 >= x1, unsigned
        addi x31, x31, 1
done:
        jal  x0, done

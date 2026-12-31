# Finds the maximum, sum and average of four signed bytes.
        .globl _start
_start:
        addi x1, x0, 32         # x1 = address of the array
        addi x4, x0, 4          # x4 = number of values

        addi x2, x0, 10         # store the 4 values, one byte each
        sb   x2, 0(x1)
        addi x2, x0, -3
        sb   x2, 1(x1)
        addi x2, x0, 7
        sb   x2, 2(x1)
        addi x2, x0, -20
        sb   x2, 3(x1)

        addi x5, x0, 0          # i = 0
        addi x6, x0, 0          # sum = 0
        lb   x7, 0(x1)          # max = the first value

loop:
        add  x8, x1, x5         # x8 = address of value i
        lb x9, 0(x8)          # x9 = value i (signed byte)
        add  x6, x6, x9     # sum = sum + value
        blt  x9, x7, skip   # value < max? then keep the old max
        addi x7, x9, 0          # max = value
skip:
        addi x5, x5, 1       # i = i + 1
        blt  x5, x4, loop   # repeat while i < 4

        srai x11, x6, 2      # average = sum / 4
        sw   x7, 0(x0)          # save max
        sw   x6, 4(x0)          # save sum
        sw   x11, 8(x0)         # save average
done:
        jal  x0, done

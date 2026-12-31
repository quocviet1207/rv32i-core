# First program for the connected pipeline. It avoids every hazard:
#   - 3 nops between writing a register and reading it
#   - no branches or jumps before the end
# So it needs no forwarding, no stalls and no flushes.

        .macro wait
        nop
        nop
        nop
        .endm

        addi  x1, x0, 5         # x1 = 5
        addi  x2, x0, -3        # x2 = -3
        lui   x3, 0x12345       # x3 = 0x12345000
        auipc x4, 1             # x4 = its own PC + 0x1000
        wait
        add   x5, x1, x2        # x5 = 2
        sub   x6, x1, x2        # x6 = 8
        sw    x3, 0(x0)         # memory address 0 = 0x12345000
        sb    x2, 5(x1)         # memory address 10 = 0xFD
        wait
        lw    x7, 0(x0)         # x7 = 0x12345000
        lb    x8, 10(x0)        # x8 = -3
        slt   x9, x2, x5        # x9 = 1
        wait
        add   x10, x7, x8       # x10 = 0x12344FFD
        wait
        sw    x10, 4(x0)        # memory address 4 = 0x12344FFD
done:
        jal   x0, done          # jump to itself: the program is finished

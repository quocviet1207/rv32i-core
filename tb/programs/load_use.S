# Uses loaded values right away, so the pipeline must stall for one cycle and then
# forward. Each loaded value is different from its address, so using the address
# by mistake gives a wrong result.

        # Setup: put values in memory.
        addi  x1, x0, 64        # x1 = base address 64
        addi  x2, x0, 11
        sw    x2, 0(x1)         # memory address 64 = 11
        addi  x2, x0, 80
        sw    x2, 4(x1)         # memory address 68 = 80, an address used in part 4
        addi  x2, x0, -3
        sw    x2, 16(x1)        # memory address 80 = -3

        # Part 1: used as rs1 only.
        lw    x3, 0(x1)         # x3 = 11
        addi  x4, x3, 1         # x4 = 12

        # Part 2: used as rs2 only.
        lw    x5, 0(x1)         # x5 = 11
        sub   x6, x0, x5        # x6 = -11

        # Part 3: used as both.
        lw    x7, 0(x1)         # x7 = 11
        add   x8, x7, x7        # x8 = 22

        # Part 4: loads in a row. Each one needs the one before it.
        lw    x9, 4(x1)         # x9 = 80
        lw    x10, 0(x9)        # x10 = -3: x9 is the address
        add   x11, x10, x0      # x11 = -3

        # Part 5: the loaded value is the data of a store, then the address.
        lw    x12, 0(x1)        # x12 = 11
        sw    x12, 32(x1)       # memory address 96 = 11
        lw    x13, 4(x1)        # x13 = 80
        sw    x2, 4(x13)        # memory address 84 = -3

        # Part 6: one instruction in between. Forwarding from WB is enough.
        lw    x14, 0(x1)        # x14 = 11
        nop
        add   x15, x14, x14     # x15 = 22

        # Part 7: an older instruction writes the same register. The load must win.
        addi  x16, x0, 500
        lw    x16, 0(x1)        # x16 = 11
        add   x17, x16, x0      # x17 = 11, not 500

        # Part 8: a load into x0 loads nothing.
        lw    x0, 0(x1)
        add   x18, x0, x0       # x18 = 0

        # Part 9: byte and half loads, signed and unsigned.
        lb    x19, 16(x1)       # x19 = -3
        add   x20, x19, x0      # x20 = -3
        lhu   x21, 16(x1)       # x21 = 0x0000fffd
        add   x22, x21, x0      # x22 = 0x0000fffd

        # Part 10: a branch waits for a load. First taken, then not taken.
        addi  x23, x0, 11
        lw    x24, 0(x1)        # x24 = 11
        beq   x24, x23, taken   # taken: stall first, then flush
        addi  x25, x0, 99       # must be skipped
taken:
        lw    x26, 0(x1)        # x26 = 11
        bne   x23, x26, bad     # not taken: 11 = 11
        addi  x27, x0, 1        # must run

        # Part 11: a jump to a loaded address.
        la    x28, target
        sw    x28, 8(x1)        # memory address 72 = address of target
        lw    x29, 8(x1)
        jalr  x30, 0(x29)       # jump to target
bad:
        addi  x25, x0, 99       # must be skipped
target:
        addi  x31, x0, 1
done:
        jal   x0, done          # jump to itself: the program is finished

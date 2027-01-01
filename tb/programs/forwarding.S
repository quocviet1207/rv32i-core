# Uses results 1, 2 and 3 instructions after they are made, so the pipeline needs
# forwarding. No loaded value is used right away, so it needs no stalls.

        # Part 1: a result used 3 instructions later (writer in WB, reader in ID)
        addi  x1, x0, 5         # x1 = 5
        nop
        nop
        add   x2, x1, x1        # x2 = 10: both rs1 and rs2

        # Part 2: used 2 instructions later (writer in WB, reader in EX)
        addi  x3, x0, 7         # x3 = 7
        nop
        add   x4, x3, x3        # x4 = 14

        # Part 3: used by the next instruction (writer in MEM, reader in EX)
        addi  x5, x0, 9         # x5 = 9
        add   x6, x5, x5        # x6 = 18

        # Part 4: two writers of the same register. The newest one must win.
        addi  x7, x0, 1
        addi  x7, x0, 2
        add   x8, x7, x7        # x8 = 4, not 2 or 3

        # Part 5: x0 is always 0, even right after an instruction "writes" it.
        addi  x0, x0, 99
        add   x9, x0, x0        # x9 = 0
        add   x10, x0, x0       # x10 = 0
        add   x11, x0, x0       # x11 = 0

        # Part 6: the forwarded value is the data, then the address, of a store.
        addi  x12, x0, 77
        sw    x12, 0(x0)        # memory address 0 = 77
        addi  x13, x0, 8
        sw    x12, 0(x13)       # memory address 8 = 77

        # Part 7: these write no register, but the bits where rd would be say x8.
        # Forwarding from them would give the store's address (40).
        addi  x14, x0, 32
        sw    x12, 8(x14)       # memory address 40 = 77. Bits 11:7 are 8.
        add   x15, x8, x0       # x15 = 4, not 40

        # Part 8: a branch that compares values made just before it.
        addi  x16, x0, 3
        addi  x17, x0, 3
        beq   x16, x17, same    # taken
        addi  x18, x0, 99       # must be skipped
same:
        addi  x19, x0, 1

        # Part 9: a jump to an address made 3 instructions earlier (writer in WB,
        # jalr in ID).
        la    x20, target       # auipc, then addi: the addi is the writer
        nop
        nop
        jalr  x21, 0(x20)       # jump to target
        addi  x22, x0, 99       # must be skipped
target:
        addi  x23, x0, 1
done:
        jal   x0, done          # jump to itself: the program is finished

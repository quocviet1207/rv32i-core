# The first code that runs in every C program. It prepares the CPU for C,
# then calls main.
        .section .text.start
        .globl _start
_start:
        lui  sp, 1                    # stack pointer (sp, which is x2) = 4096, the end of data memory
        jal  ra, main                    # call main, and save the return address in ra (x1)
done:
        jal  x0, done           # main returned: stop here. Its result is in a0 (x10)

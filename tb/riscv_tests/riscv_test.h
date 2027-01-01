/* The environment for the official riscv-tests: how a test starts and ends.
 *
 * The tests themselves are not changed. Each one includes "riscv_test.h", and every
 * CPU brings its own version. The usual version needs CSRs and ecall, which
 * this core does not have, so this one ends with a jump to itself.
 *
 * The result is in gp (x3), the same as in the usual version:
 *   1          every case passed
 *   2 * N + 1  case N failed
 */
#ifndef RISCV_TEST_H
#define RISCV_TEST_H

#define TESTNUM gp

#define RVTEST_RV32U
#define RVTEST_RV64U           /* the rv32ui tests reuse the rv64ui files */

#define RVTEST_CODE_BEGIN       \
        .section .text.start;   \
        .globl _start;          \
_start:                         \
        li TESTNUM, 0;

#define RVTEST_CODE_END

#define RVTEST_PASS             \
        fence;                  \
        li TESTNUM, 1;          \
1:      j 1b;

#define RVTEST_FAIL             \
        fence;                  \
        slli TESTNUM, TESTNUM, 1; \
        ori TESTNUM, TESTNUM, 1;  \
1:      j 1b;

#define RVTEST_DATA_BEGIN .align 4;
#define RVTEST_DATA_END   .align 4;

#endif

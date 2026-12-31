/* Tells the linker where to put a C program.
 *
 * The core has two separate 4 KB memories, and both start at address 0:
 *   IMEM  the code
 *   DMEM  global variables from 0x100 up, and the stack from 0x1000 down
 */
MEMORY {
  IMEM (rx) : ORIGIN = 0x000, LENGTH = 4K
  DMEM (rw) : ORIGIN = 0x100, LENGTH = 4K - 0x100
}

ENTRY(_start)

SECTIONS {
  .text : { *(.text.start) *(.text .text.*) } > IMEM     /* start.S comes first */
  .data : { *(.rodata .rodata.* .srodata .srodata.*)     /* constants */
            *(.data .data.* .sdata .sdata.*) } > DMEM    /* globals with a value */
  .bss  : { *(.sbss .sbss.* .bss .bss.* COMMON) } > DMEM /* globals that start at 0 */

  ASSERT(. <= 0x1000 - 512, "the globals leave less than 512 bytes for the stack")
}

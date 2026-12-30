RTL                 := core.sv imem.sv decoder.sv regfile.sv immgen.sv alu.sv branch_cmp.sv pc_logic.sv dmem.sv
COCOTB_TOPLEVEL     := core
COCOTB_TEST_MODULES := test_core

# The program that imem.sv loads when the simulation starts
COCOTB_PLUSARGS     := +IMEM=$(CURDIR)/program.hex

# Programs: programs/<name>.S (assembly) or programs/<name>.c (C) is built into
# programs/<name>.bin, which test_core.py loads. Each program starts at address 0.
# A C program also gets programs/<name>.data, the starting values of its globals.
PROGRAMS            := $(patsubst %.S,%.bin,$(wildcard programs/*.S)) $(patsubst %.c,%.bin,$(wildcard programs/*.c))
CUSTOM_SIM_DEPS     += $(PROGRAMS)

include ../common.mk

%.bin: %.S
	riscv64-unknown-elf-gcc -march=rv32i -mabi=ilp32 -nostdlib -Wl,-Ttext=0 -Wl,--no-relax -o $*.elf $<
	riscv64-unknown-elf-objcopy -O binary -j .text $*.elf $@
	riscv64-unknown-elf-objdump -d -M no-aliases,numeric $*.elf > $*.dis

# -fno-inline keeps every C function a real call, so it is easy to find in the .dis file.
# --no-check-sections allows code and data to use the same addresses: they are in
# separate memories.
%.bin: %.c c_support/start.S c_support/link.ld
	riscv64-unknown-elf-gcc -march=rv32i -mabi=ilp32 -O1 -Wall -ffreestanding -fno-inline -nostdlib \
	  -T c_support/link.ld -Wl,--no-relax -Wl,--no-check-sections -Wl,--no-warn-rwx-segments \
	  -o $*.elf c_support/start.S $<
	riscv64-unknown-elf-objcopy -O binary -j .data $*.elf $*.data
	riscv64-unknown-elf-objdump -d -M no-aliases,numeric $*.elf > $*.dis
	riscv64-unknown-elf-objcopy -O binary -j .text $*.elf $@

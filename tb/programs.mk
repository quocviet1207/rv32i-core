# Shared by both cores: builds the programs in tb/programs. A core's Makefile
# includes this file before common.mk.
#
# programs/<name>.S (assembly) or programs/<name>.c (C) is built into
# programs/<name>.bin, which the tests load. Each program starts at address 0.
# A C program also gets programs/<name>.data, the starting values of its globals.
PROGRAM_DIR     := $(abspath $(dir $(lastword $(MAKEFILE_LIST)))/programs)
PROGRAMS        := $(patsubst %.S,%.bin,$(wildcard $(PROGRAM_DIR)/*.S)) $(patsubst %.c,%.bin,$(wildcard $(PROGRAM_DIR)/*.c))
CUSTOM_SIM_DEPS += $(PROGRAMS)

# The program that imem.sv loads when the simulation starts
COCOTB_PLUSARGS := +IMEM=$(PROGRAM_DIR)/program.hex

ifeq ($(RISCV_TESTS),1)
include $(PROGRAM_DIR)/../riscv_tests/build.mk
endif

%.bin: %.S
	riscv64-unknown-elf-gcc -march=rv32i -mabi=ilp32 -nostdlib -Wl,-Ttext=0 -Wl,--no-relax -o $*.elf $<
	riscv64-unknown-elf-objcopy -O binary -j .text $*.elf $@
	riscv64-unknown-elf-objdump -d -M no-aliases,numeric $*.elf > $*.dis

# -fno-inline keeps every C function a real call, so it is easy to find in the .dis file.
# --no-check-sections allows code and data to use the same addresses: they are in
# separate memories.
%.bin: %.c $(PROGRAM_DIR)/c_support/start.S $(PROGRAM_DIR)/c_support/link.ld
	riscv64-unknown-elf-gcc -march=rv32i -mabi=ilp32 -O1 -Wall -ffreestanding -fno-inline -nostdlib \
	  -T $(PROGRAM_DIR)/c_support/link.ld -Wl,--no-relax -Wl,--no-check-sections -Wl,--no-warn-rwx-segments \
	  -o $*.elf $(PROGRAM_DIR)/c_support/start.S $<
	riscv64-unknown-elf-objcopy -O binary -j .data $*.elf $*.data
	riscv64-unknown-elf-objdump -d -M no-aliases,numeric $*.elf > $*.dis
	riscv64-unknown-elf-objcopy -O binary -j .text $*.elf $@

RTL                 := core.sv imem.sv decoder.sv regfile.sv immgen.sv alu.sv branch_cmp.sv pc_logic.sv dmem.sv
COCOTB_TOPLEVEL     := core
COCOTB_TEST_MODULES := test_core

# The program that imem.sv loads when the simulation starts
COCOTB_PLUSARGS     := +IMEM=$(CURDIR)/program.hex

# Assembly programs: programs/<name>.S is built into programs/<name>.bin,
# which test_core.py loads. Each program starts at address 0.
PROGRAMS            := $(patsubst %.S,%.bin,$(wildcard programs/*.S))
CUSTOM_SIM_DEPS     += $(PROGRAMS)

include ../common.mk

%.bin: %.S
	riscv64-unknown-elf-gcc -march=rv32i -mabi=ilp32 -nostdlib -Wl,-Ttext=0 -Wl,--no-relax -o $*.elf $<
	riscv64-unknown-elf-objcopy -O binary -j .text $*.elf $@
	riscv64-unknown-elf-objdump -d -M no-aliases,numeric $*.elf > $*.dis

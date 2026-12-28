RTL                 := core.sv imem.sv decoder.sv regfile.sv immgen.sv alu.sv branch_cmp.sv pc_logic.sv dmem.sv
COCOTB_TOPLEVEL     := core
COCOTB_TEST_MODULES := test_core

# The program that imem.sv loads when the simulation starts
COCOTB_PLUSARGS     := +IMEM=$(CURDIR)/program.hex

include ../common.mk

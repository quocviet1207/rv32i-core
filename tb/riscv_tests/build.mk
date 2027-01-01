# Builds the official rv32ui tests and runs them instead of a core's own tests.
# Included by programs.mk when RISCV_TESTS=1 (from `make riscv-tests`).
RISCV_TESTS_DIR := $(PROGRAM_DIR)/../riscv_tests
OFFICIAL        := $(RISCV_TESTS_DIR)/src/isa
RISCV_TESTS_OUT := $(RISCV_TESTS_DIR)/build

# Not for this core. The reasons are in test_riscv_tests.py.
NOT_SUPPORTED   := fence_i ma_data
OFFICIAL_TESTS  := $(filter-out $(NOT_SUPPORTED),$(basename $(notdir $(wildcard $(OFFICIAL)/rv32ui/*.S))))

COCOTB_TEST_MODULES := test_riscv_tests
CUSTOM_SIM_DEPS     += $(OFFICIAL_TESTS:%=$(RISCV_TESTS_OUT)/%.bin)
export PYTHONPATH   := $(RISCV_TESTS_DIR):$(PYTHONPATH)

# The code and the data are in separate memories: see programs/c_support/link.ld.
$(RISCV_TESTS_OUT)/%.bin: $(OFFICIAL)/rv32ui/%.S $(RISCV_TESTS_DIR)/riscv_test.h $(PROGRAM_DIR)/c_support/link.ld
	@mkdir -p $(RISCV_TESTS_OUT)
	riscv64-unknown-elf-gcc -march=rv32i -mabi=ilp32 -nostdlib -I$(RISCV_TESTS_DIR) -I$(OFFICIAL)/macros/scalar \
	  -T $(PROGRAM_DIR)/c_support/link.ld -Wl,--no-relax -Wl,--no-check-sections -Wl,--no-warn-rwx-segments \
	  -o $(@:.bin=.elf) $<
	riscv64-unknown-elf-objcopy -O binary -j .data $(@:.bin=.elf) $(@:.bin=.data)
	riscv64-unknown-elf-objdump -d -M no-aliases,numeric $(@:.bin=.elf) > $(@:.bin=.dis)
	riscv64-unknown-elf-objcopy -O binary -j .text $(@:.bin=.elf) $@

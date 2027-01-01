# Shared cocotb settings. A module's Makefile sets RTL, COCOTB_TOPLEVEL and
# COCOTB_TEST_MODULES, then includes this file.
REPO_ROOT := $(abspath $(dir $(lastword $(MAKEFILE_LIST)))/..)

SIM   ?= verilator
WAVES ?= 0
TOPLEVEL_LANG := verilog
VERILOG_SOURCES += $(addprefix $(REPO_ROOT)/rtl/,$(RTL))

# One build directory per configuration, so switching simulator or waves
# never reuses a stale binary.
SIM_BUILD := sim_build/$(SIM)-waves$(WAVES)

export PYTHONPATH := $(CURDIR):$(REPO_ROOT)/tb:$(PYTHONPATH)

# MEASURE=1 (from `make coverage`): count how often each line and branch of the RTL runs (coverage.dat)
ifeq ($(SIM)-$(MEASURE),verilator-1)
SIM_BUILD := $(SIM_BUILD)-coverage
# With coverage on, Verilator cannot split an always_comb into parts, so it reports
# loops that are not real. The normal build and `make lint` still check for real ones.
EXTRA_ARGS += --coverage-line -Wno-UNOPTFLAT
endif

ifeq ($(SIM)-$(WAVES),verilator-1)
EXTRA_ARGS += --trace --trace-fst --trace-structs
endif

include $(shell cocotb-config --makefiles)/Makefile.sim

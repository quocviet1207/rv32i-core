# Run from the repo root. The project's venv is used automatically, so there is
# no need to activate it first.
export PATH := $(CURDIR)/.venv/bin:$(PATH)

M     ?= counter
SIM   ?= verilator
WAVES ?= 0
TESTS := $(notdir $(patsubst %/Makefile,%,$(wildcard tb/*/Makefile)))

.PHONY: help check test test-all random coverage lint waves clean save
help:
	@echo "make check             verify every tool is installed"
	@echo "make test M=counter    run one module's tests (SIM=icarus, WAVES=1 optional)"
	@echo "make random M=core_pipelining   run new random programs (N=500 SEED=1 optional)"
	@echo "make coverage          what the pipelining core's tests reach (N=500 optional)"
	@echo "make test-all          run every module's tests"
	@echo "make lint              strict Verilator lint on all RTL"
	@echo "make waves M=counter   run with waves and open GTKWave (Verilator)"
	@echo "make save m='message'  git add, commit and push"
	@echo "make clean             remove build output"

check:
	@bash scripts/check_tools.sh

test:
	$(MAKE) -C tb/$(M) sim SIM=$(SIM) WAVES=$(WAVES)

test-all:
	@set -e; for t in $(TESTS); do $(MAKE) test M=$$t; done

# New random programs on a core: different seeds every time, unless SEED is given.
N ?= 500
random: SEED ?= $(shell date +%s)
random:
	SEED=$(SEED) N=$(N) $(MAKE) -C tb/$(M) sim SIM=$(SIM) WAVES=$(WAVES) COCOTB_TEST_FILTER=random_programs

# Functional coverage: see tb/core_pipelining/pipeline_coverage.py.
# Code coverage: the annotated RTL is in sim_build/rtl_coverage. Lines that start
# with % were never run.
PIPE := tb/core_pipelining
coverage:
	SEED=$(SEED) N=$(N) MEASURE=1 $(MAKE) -C $(PIPE) sim SIM=verilator MEASURE=1
	rm -rf $(PIPE)/sim_build/rtl_coverage
	verilator_coverage --annotate-min 1 --annotate $(PIPE)/sim_build/rtl_coverage $(PIPE)/coverage.dat
	@grep -n '^%' $(PIPE)/sim_build/rtl_coverage/*.sv || echo "Every RTL line was run."

# Checks every file, even after one has warnings.
lint:
	@failed=0; for f in $(wildcard rtl/*.sv); do \
	  echo "lint $$f"; \
	  verilator --lint-only -Wall -Irtl --top-module $$(basename $$f .sv) $$f || failed=1; \
	done; exit $$failed

# The leading '-' opens the waves even when a test fails, which is when you want them.
waves:
	-$(MAKE) test M=$(M) SIM=verilator WAVES=1
	gtkwave tb/$(M)/dump.fst

clean:
	rm -rf tb/*/sim_build tb/*/results.xml tb/*/*.fst tb/*/*.vcd tb/*/coverage.dat tb/*/__pycache__
	rm -f tb/programs/*.elf tb/programs/*.bin tb/programs/*.dis tb/programs/*.data

save:
	@test -n "$(m)" || { echo "usage: make save m='what changed'"; exit 1; }
	git add -A
	git diff --cached --quiet || git commit -m "$(m)"
	git push

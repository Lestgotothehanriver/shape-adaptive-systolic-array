PYTHON ?= python3
MODES = fixed adaptive wide
.PHONY: all test synth plots benchmark pilot report paper
all: test synth plots report banks
	$(PYTHON) scripts/efficiency.py
	$(PYTHON) scripts/audit.py
pilot:
	$(PYTHON) models/pilot.py
build/cases.bin: testbench/vectors.py
	$(PYTHON) $<
build/%/Vengine: rtl/engine.sv rtl/mesh.sv testbench/driver.cpp testbench/compile.py
	@mkdir -p build/$*
	$(PYTHON) testbench/compile.py $@ $(mode)
build/fixed/Vengine: mode=0
build/adaptive/Vengine: mode=1
build/wide/Vengine: mode=2
results/raw/%.csv: build/%/Vengine build/cases.bin
	@mkdir -p results/raw
	$< build/cases.bin $(if $(filter adaptive,$*),results/raw/example.vcd) > build/$*.csv
	cp build/$*.csv $@
.PRECIOUS: build/%/Vengine
test: $(foreach m,$(MODES),results/raw/$(m).csv)
	$(PYTHON) models/check.py > build/verification.txt
	cat build/verification.txt
	cp build/verification.txt results/raw/verification.txt
benchmark: test pilot
	$(PYTHON) models/grid.py
synth:
	$(PYTHON) synthesis/run.py
plots: benchmark synth
	$(PYTHON) models/plots.py
report: plots
	$(MAKE) paper
paper:
	cd docs && pdflatex -halt-on-error -interaction=nonstopmode technical-report.tex
	cd docs && bibtex technical-report
	cd docs && pdflatex -halt-on-error -interaction=nonstopmode technical-report.tex
	cd docs && pdflatex -halt-on-error -interaction=nonstopmode technical-report.tex

.PHONY: banks check-banks
banks:
	@mkdir -p build results/raw
	@echo 'mode,stripes,m,k,n,stress,cycles,replays,reads,waits,checked' > build/banks.csv
	@set -e; for mode in 0 1 2; do \
	  verilator --cc --exe --build -j 3 --top-module banked \
	    --Mdir build/bank$$mode -GKIND=$$((mode!=0)) -CFLAGS "-DMODE=$$mode" \
	    rtl/banked.sv rtl/engine.sv rtl/mesh.sv "$$(pwd)/testbench/banked.cpp"; \
	  build/bank$$mode/Vbanked >> build/banks.csv; \
	done
	$(PYTHON) models/frontier.py
	$(PYTHON) models/banks.py build/banks.csv
	cp build/banks.csv results/raw/banks.csv
check-banks:
	$(PYTHON) models/frontier.py
	$(PYTHON) models/banks.py results/raw/banks.csv

.PHONY: bundle
bundle: paper
	$(PYTHON) scripts/paper_bundle.py

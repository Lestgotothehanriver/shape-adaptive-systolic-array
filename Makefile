PYTHON ?= python3
MODES = fixed adaptive wide
.PHONY: all test synth plots benchmark pilot report paper
all: test synth plots report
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

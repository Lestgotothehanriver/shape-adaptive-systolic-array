# Shape-adaptive systolic array

Can a short Transformer projection use idle rows without widening the input bus? This SystemVerilog engine turns an **8 × 8 array into two synchronized 4-row slabs**. Four input lanes switch from activations to weights, so the slabs cover 8 + 4 output columns with the same 64 MACs and 16-byte input.

At batch one, hidden width 128 and length four, **Verilator measured 2,352 → 1,657 cycles** (−29.55%). Useful utilization rose from 43.54% to 61.80%. Seven of ten tested lengths tied. Across all ten, the geometric speedup was **1.114×**, while the ratio of total cycles was **1.006×**. The design costs 5.51% more LUT4s and has lower internal clock estimates. These are command cycles under a packed-stream contract.

[Technical report](docs/technical-report.pdf) · [RTL contract](docs/architecture.md) · [Measured pairs](results/processed/pairs.csv) · [Reproduce](#reproduction)

![Actual lane assignments and mesh boundaries](results/figures/architecture.png)

## Motivation and architecture

The row dimension of a projection is batch times tokens. When a row band contains four or fewer tokens or token rows, an ordinary mesh can leave at least half its rows unused. Permanently splitting the mesh also repeats weight reads on tall products. That policy lost on 28 of 40 [pilot shapes](docs/selection.md).

The [controller](rtl/engine.sv) owns tiling, split selection, stall handling and output addresses. The [mesh](rtl/mesh.sv) skews signed INT8 inputs, propagates operands between registered neighbors and accumulates INT32 locally. All designs serialize four outputs per beat. Each job starts with a single command. The memory responder supplies requested packed inputs.

| KIND | Top | Input | Last 1–4 rows if N > 8 |
|---:|---|---:|---|
| 0 | Fixed | 16 B | Ordinary 8-column tiles |
| 1 | Adaptive | 16 B | Two slabs, 8 + 4 columns |
| 2 | Wide control | 20 B | Two slabs, 8 + 8 columns |

The variant parameter is compile-time. The decision to split is made by RTL during each tile clear. Set `force_fixed` for compatibility. The physical geometry is fixed.

## Mathematical model

For a tile of u rows and v columns, predicted cycles equal **1 + K + u + min(v, 8) − 2 + u ceil(v/4) + stalls**. The terms are clear, feed, remaining propagation, serialized output and external waits. The two halves share a wavefront start. The longest useful local path sets propagation time. Sum over tiles to get T. Useful utilization is MKN / (64T). See the [derivation](docs/mathematical-model.md) and [model](models/cost.py).

## Experimental setup and functional verification

The [NumPy reference](testbench/vectors.py) computes in INT64 and wraps to INT32. The [Verilator scoreboard](testbench/driver.cpp) times accepted start to done and checks every output. Each of the three tops passed **1,141 jobs** (1,100 randomized) and 443,702 output checks. Directed tests cover signs, overflow, reset during a job, mode switching, irregular tiles and backpressure.

The cycle model had zero error on 865 deterministic schedules per top. On 276 additional cases the residual was zero after including observed stalls. The latter tests isolate internal timing. [Case list](results/raw/cases.csv) · [Trace](results/raw/example.vcd) · [Log](results/raw/verification.txt) · [Verification records](results/processed/measurements.csv)

## Performance results

All rows below are individual RTL jobs. The last column spends 25% more peak input bandwidth. Clock counts include output serialization.

| Job (M, K, N) | Fixed | Adaptive | Wide |
|---|---:|---:|---:|
| Projection (1, 128, 128) | 2,208 | 1,528 | 1,120 |
| Projection (2, 128, 128) | 2,256 | 1,571 | 1,160 |
| Projection (4, 128, 128) | 2,352 | 1,657 | 1,240 |
| Projection (8, 128, 128) | 2,544 | 2,544 | 2,544 |
| Projection (4, 512, 512) | 33,984 | 23,001 | 17,248 |
| Attention score (4, 64, 4) | 75 | 75 | 75 |
| FFN expansion (4, 128, 512) | 9,408 | 6,489 | 4,960 |

![Measured utilization and latency](results/figures/projection.png)

**Key findings.** For the ten lengths 1 through 512 by powers of two, only 1, 2 and 4 improve. The arithmetic mean cycle reduction is 9.07%. Executing each once saves 2,060 of 329,904 cycles (0.62%). Across the broader 26 sampled kernels, 11 improve, 15 tie and none regress at the same clock. The 400 modeled GEMM collections give geometric speedups of 1.060× for encoder self-attention blocks and 1.345× for cached decode blocks. These projections exclude non-GEMM work.

[Summary](results/processed/summary.csv) · [Model grid](results/processed/grid.csv) · [Bandwidth](results/figures/bandwidth.png) · [Model vs. RTL and heatmap](results/figures/validation.png) · [Methodology](docs/methodology.md)

## Hardware resource analysis

Yosys ECP5 synthesis and nextpnr out-of-context routing, LFE5U-85F speed 6, CABGA756, 50 MHz goal, seeds 1–3. All nine final routes met that internal target.

| Top | Cells | LUT4 | FF | DSP | Median internal estimate |
|---|---:|---:|---:|---:|---:|
| Fixed | 6,748 | 1,888 | 3,518 | 64 | 79.51 MHz |
| Adaptive | 6,857 | 1,992 | 3,521 | 64 | 62.29 MHz |
| Wide | 7,084 | 2,033 | 3,696 | 64 | 68.75 MHz |

The mode register increased the adaptive median from 56.65 to 62.29 MHz. At separate final median estimates the ten-projection geometric speed ratio would be 0.873×. Use common-clock comparisons only when that operating assumption is justified.

[Cell counts](results/raw/cells.json) · [Routing](results/raw/timing.csv) · [Initial version](results/pre-register) · [Trade-off](results/figures/resources.png)

## Limitations

The interface budget is real at the module pins. The testbench assumes packed data can be supplied on demand. For the four-row example, half an extra cycle of packing per adaptive read would erase the measured gain. Bus beats cannot establish DRAM traffic. There is no board measurement, end-to-end model run, energy measurement or translation-quality result. [More limitations](docs/limitations.md)

## Reproduction

Tested on x86-64 Ubuntu 22.04 under WSL2 with Python 3.13.2, NumPy 2.2.4, Matplotlib 3.10.0, GNU Make 4.3, g++ 11.4, TeX Live (Ubuntu 22.04) and OSS CAD Suite 2026-06-01. The CAD build contains Verilator 5.049 devel, Yosys 0.65+71 and nextpnr-ecp5 0.10-75. Use a fresh checkout and an executable, space-free temporary directory. Install Make, g++, curl, Python with venv and a TeX distribution with newtx, microtype and booktabs.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
bash scripts/cad.sh "$HOME/shape-cad"
export PATH="$HOME/shape-cad/oss-cad-suite/bin:$PATH"
make test         # build and run three Verilator simulations
make benchmark    # pilot, RTL pairs, grid and sensitivity
make synth        # three syntheses and nine routes
make plots        # includes benchmark and synthesis
make all          # full pipeline including report and aggregate checks
```

The targets above can be used separately. For a complete rebuild, run only `make all` after setup. Use `make -B test` to force recompilation. With archived data, `python scripts/audit.py` checks headline aggregates without CAD tools. Regenerate figures alone with `python models/plots.py`. The LaTeX [source](docs/technical-report.tex) reads the generated graphics. Numerical prose and tables require review after design changes.

## References and provenance

See the [annotated sources](references/README.md) for TPU, SCALE-Sim, Transformer workloads, scale-out designs, FlexSA, ReDas and SISA. Horizontal partitioning is established prior work. This implementation evaluates a specific shared-input mapping. AI assistance was used for coding, experimentation, analysis and documentation. This is an engineering artifact without peer review.

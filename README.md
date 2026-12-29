# Reassigning Input Lanes in a Systolic Array for Short Transformer Projections

[Paper (PDF)](docs/technical-report.pdf) · [LaTeX](docs/technical-report.tex) · [BibTeX](docs/refs.bib) · [Architecture](docs/architecture.md) · [RTL](rtl/engine.sv) · [Measurements](results/processed/pairs.csv) · [Reproduction](#reproduction)

An 8 × 8 systolic array uses at most 32 of its 64 processing elements for a four-row matrix product. The design studied here routes four unused activation lanes to the weight inputs of the lower half. This allows both halves to compute 12 output columns together while retaining a 128-bit input port.

For a batch-one, four-token projection of width 128, the adaptive mapping reduced simulated latency from 2,352 to 1,657 cycles. Only three of the ten tested lengths improved. The geometric mean speedup was 1.114×, while the ratio of total cycles was 1.006×. ECP5 synthesis required 5.51% more LUT4s, and internal timing estimates were lower than for the fixed array.

## Does the adaptive core actually run faster?

**For the ten projections executed once each, estimated throughput falls to 0.788× at the separate median internal clocks.** The short subset still wins. The following ratios use the same work on each core, with the ideal packed input service. Above 1 means the adaptive core is faster.

| Width 128, batch one | Fixed cycles | Adaptive cycles | Same clock | Median clocks | Range across 3 × 3 route combinations |
|---|---:|---:|---:|---:|---:|
| Four tokens | 2,352 | 1,657 | 1.419× | 1.112× | 1.006–1.328× |
| One each of 1, 2, 4 | 6,816 | 4,756 | 1.433× | 1.123× | 1.016–1.341× |
| One each of 1, 2, 4, …, 512 | 329,904 | 327,844 | 1.006× | **0.788×** | 0.714–0.942× |

Rate ratio = (fixed cycles / adaptive cycles) × (adaptive MHz / fixed MHz). With the archived 62.29 and 79.51 MHz estimates, the full sequence takes an estimated 5.264 vs 4.149 ms (+26.86% latency). Pooled PE utilization is 79.88% vs 79.38%. Relative performance per LUT4 is 0.747×. No power measurements are available. Route extrema are sensitivity bounds over observed samples. All designs met the 50 MHz internal target.

For repetitions of the short triplet mixed with the seven longer lengths, the median-clock break-even point is **71.68% of baseline cycles** spent on short jobs. The ten-job sequence spends 2.07%. Figure 4 of the paper derives this dependence. [Calculation](scripts/efficiency.py) · [Per-length estimates](results/processed/efficiency.csv) · [Raw routing data](results/raw/timing.csv)

## Can four single-port banks supply the split array?

The [scratchpad RTL](rtl/banked.sv) adds four synchronous 32-bit banks to each 128-bit core. We change the placement of weight groups while holding memory capacity, ports and input values fixed. These simulations include synchronous read latency and conflicts. They exclude loading. The core frequency estimates above do not apply to this wrapper.

| Resident weights, K = N = 128 | Fixed | Adaptive | Change in cycles |
|---|---:|---:|---:|
| 4 rows, striped over two banks | 2,368 | 2,948 | +24.49% |
| 4 rows, striped over three banks | 2,368 | 1,668 | −29.56% |
| 8 rows, striped over two banks | 2,560 | 2,560 | 0% |
| 8 rows, striped over three banks | 3,840 | 3,840 | 0% |

The third weight bank also holds the second activation group. At eight rows this causes 1,280 extra cycles on both cores. Section VII proves a lower bound on conflicts for one static layout shared across short and full bands. An [exhaustive check](models/frontier.py) covers 4,096 placements at N = 24.

The [host selector](models/banks.py) predicts both command paths for the resident layout and sets force_fixed when splitting would cost more. With two weight banks this prevents all 55 regressions in 486 unstalled comparisons. With three banks, 210 improve and 276 tie. These are offline decisions against both measured paths. [Scoreboard](testbench/banked.cpp) · [3,012 RTL commands](results/raw/banks.csv) · [Model and protocol](docs/banks.tex)

## Motivation and architecture

The row dimension of a projection is batch times tokens. When a row band contains four or fewer rows, an ordinary mesh can leave at least half its rows unused. Permanently splitting the mesh also repeats weight reads on tall products. That policy lost on 28 of 40 [pilot shapes](docs/selection.md).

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

The interface budget is real at the module pins. The original core testbench assumes packed data can be supplied on demand. The new banked experiment isolates one resident storage design. For the four-row example, half an extra cycle of packing per adaptive read would erase the measured gain. Bus beats cannot establish DRAM traffic. There is no board measurement, end-to-end model run, energy measurement or translation-quality result. [More limitations](docs/limitations.md)

## Reproduction

Run `make paper` from the repository root to build the eight-page manuscript from the archived data without installing the CAD tools. It uses pdfLaTeX, BibTeX, IEEEtran, newtx, TikZ, PGFPlots 1.18, balance, cite, microtype and booktabs. Figure 3 reads [the paired measurements](results/processed/pairs.csv) directly. The schematic and timing diagram are drawn in TikZ.

Tested on x86-64 Ubuntu 22.04 under WSL2 with Python 3.13.2, NumPy 2.2.4, Matplotlib 3.10.0, GNU Make 4.3, g++ 11.4, TeX Live (Ubuntu 22.04) and OSS CAD Suite 2026-06-01. The CAD build contains Verilator 5.049 devel, Yosys 0.65+71 and nextpnr-ecp5 0.10-75. Use a fresh checkout and an executable, space-free temporary directory. Install Make, g++, curl, Python with venv and a TeX distribution with newtx, microtype and booktabs.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
bash scripts/cad.sh "$HOME/shape-cad"
export PATH="$HOME/shape-cad/oss-cad-suite/bin:$PATH"
make test         # build and run three Verilator simulations
make banks        # Verilator 5.054, banked cores, forced mode and model checks
make check-banks  # archived scoreboard and placement enumeration, Python only
python scripts/efficiency.py  # clock, workload and utilization audit
make benchmark    # pilot, RTL pairs, grid and sensitivity
make synth        # three syntheses and nine routes
make plots        # includes benchmark and synthesis
make all          # full pipeline including paper and aggregate checks
```

The resident experiments were run with Verilator 5.054 on x86-64 macOS. Rebuilding the three original cores with that version reproduced the archived command CSVs byte for byte. The manuscript also builds with Tectonic from docs using `tectonic technical-report.tex`.

The targets above can be used separately. For a complete rebuild, run only `make all` after setup. Use `make -B test` to force recompilation. With archived data, `python scripts/audit.py` checks headline aggregates without CAD tools. Regenerate figures alone with `python models/plots.py`. The LaTeX [source](docs/technical-report.tex) includes the diagrams and reads the archived projection data. Numerical prose and tables require review after design changes.

## References and provenance

See the [annotated sources](references/README.md) for TPU, SCALE-Sim, Transformer workloads, scale-out designs, FlexSA, ReDas and SISA. Horizontal partitioning is established prior work. This implementation evaluates a specific shared-input mapping. This work has not undergone peer review.

## AI use and author responsibility

I used AI tools to assist with experiments, code development, mathematical analysis, and drafting this manuscript. I retain final decision-making authority over the manuscript and its submission. I take full responsibility for the methods, results, interpretations, citations, and any errors.

Run `make bundle` to package the manuscript, bibliography, diagrams and CSV as `build/paper-source.tar.gz`. The author line currently points to the project. Confirm authorship, affiliations and citation details before submission.

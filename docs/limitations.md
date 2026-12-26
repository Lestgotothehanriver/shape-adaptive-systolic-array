# Interpretation boundaries

* The stream width controls peak traffic at the core. A zero-latency gather service can favor the split design. A measured 4-row projection saves 695 cycles, so just half an extra cycle per split read erases the gain. A blocked memory implementation remains open.
* The fixed comparator clips both drain and output but cannot co-schedule unrelated jobs. Alternative shapes, fusing QKV, concurrent requests, buffered tile overlap, and alternative weight layouts could change the ranking.
* The synthetic grid is neither a workload trace nor a translation benchmark. The encoder and decode scenarios exclude nonlinear operations, embedding, cross-attention, cache management, control overhead outside each command and quantization error. D=512 with eight heads and 4D expansion is an architecture example. No private weights, text, model implementation or evaluation data are required.
* Timing estimates cover only internal paths. Reported ratios assume a common clock. No physical measurement, power measurement, formal proof, exhaustive coverage or claim of invention is intended.

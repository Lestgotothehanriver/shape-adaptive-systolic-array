# Pilot decision and evaluation plan

Forty Cartesian triples in models/pilot.py use only off-grid M and K. Each candidate has 64 physical MACs. The 12-column mode uses 48 of them. Slabs stream the same four activations. Full packets carry padding, clipped drain and short output beats are credited to every candidate.

| Candidate | Peak input B/cycle | geometric speedup | worst | losses /40 |
|---|---:|---:|---:|---:|
| 8 by 8 fixed |16|1|1|0|
| Always two slabs, 8+4 |16|0.840|0.541|28|
| Always two slabs, 8+8 |20|1.082|0.541|8|
| Tail switch, 8+4 |16|1.064|1|0|
| Tail switch, 8+8 |20|1.153|1|0|

Select the 16-byte tail switch. Always splitting repeats B across more bands. Full-width splitting spends 25% more peak read bandwidth and will be built as a sensitivity control. Keep eight rows whenever possible, switching only on the last one to four rows and N above eight. The heuristic can miss opportunities. Test a complete encoder grid at lengths 1 to 512 by powers of two, five hidden sizes, four batches and a one-token self-attention decoder grid separately. In RTL test one projection at D=128 for all ten lengths at B=1, plus attention, FFN and D=512 samples. Report equal-weight geometric ratios and ratios of total cycles separately. No selection by observed speedup.

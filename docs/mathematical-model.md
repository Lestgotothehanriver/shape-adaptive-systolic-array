# Cost model quick reference

See [the report](technical-report.pdf), especially the analytical model, and [cost.py](../models/cost.py).

For positive M,K,N, form successive bands of at most eight rows. In band u select width w=12 for the tail design when u≤4 and N>8, or w=16 under the same condition in wide mode. Otherwise w=8. For each full or residual tile with v≤w columns,

```
D = u + min(v,8) - 2
T = 1 + K + D + u ceil(v/4) + stalls
T_job = sum(T)
useful_MACs = M K N
ideal = ceil(useful_MACs / 64)
idle_PE_slots = 64 T_job - useful_MACs
U = useful_MACs / (64 T_job)
```

Local row i and local column j receive product index z on advance z+i+j. The two slabs start simultaneously. The last useful product determines D. Serial writes are explicit. If read starts are spaced p clocks and the first beat is immediate, insert (K−1)(p−1) waits per tile.

Each tile reads K full packets and writes u ceil(v/4) packets. Useful input bytes equal K(u+v). Each accepted input contributes two operand uses per useful MAC, so aggregate reuse is 2MKN divided by total useful input bytes. Distinguish useful data, full bus traffic, and unique tensors. Bandwidth and split break-even inequalities appear in the report.

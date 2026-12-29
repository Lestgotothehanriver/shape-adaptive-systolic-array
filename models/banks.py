"""Predict resident scratchpad service and choose a command for a fixed layout."""
import csv
import sys
from collections import Counter
from itertools import product

from cost import cost


def predict(m, k, n, stripes, adaptive):
    if not (1 <= m <= 16 and 1 <= k <= 128 and 1 <= n <= 128 and stripes in (2, 3)):
        raise ValueError("unsupported scratchpad shape or layout")
    base = cost(m, k, n, 'adaptive' if adaptive else 'fixed')
    conflicts = 0
    # Count logical four-byte groups per bank, independent of RTL arbitration.
    for row in range(0, m, 8):
        height = min(m-row, 8)
        width = 12 if adaptive and height <= 4 and n > 8 else 8
        for x in range(0, n, width):
            demand = Counter(range((height+3)//4))
            for col in range(x, min(x+width, n), 4):
                demand[(2, 3, 1)[(col//4) % stripes]] += 1
            conflicts += max(demand.values()) - 1
    extra = k*conflicts
    return base['cycles'] + base['tiles'] + extra, extra, base['read_beats']


def force_fixed(m, k, n, stripes):
    """Before start, suppress splitting if it increases predicted latency."""
    return predict(m, k, n, stripes, False)[0] < predict(m, k, n, stripes, True)[0]


def audit(path):
    expected = set(product(range(3), (2, 3), (1,2,4,5,8,9,12,13,16),
                           (1,7,128), (1,4,5,8,9,11,12,13,16,17,20,23,24,25,31,64,127,128), (0,)))
    expected.update((mode,s,m,13,5+7*m,1)
                    for mode,s,m in product(range(3), (2,3), range(1,17)))
    records = {}
    outputs = 0
    with open(path) as f:
        for row in csv.DictReader(f):
            key = tuple(int(row[c]) for c in ('mode','stripes','m','k','n','stress'))
            mode,s,m,k,n,stress = key
            expected.remove(key)
            cycles,extra,reads = predict(m,k,n,s,mode==1)
            waits = int(row['waits'])
            assert stress or not waits, key
            assert (cycles+waits,extra,reads,m*n) == tuple(
                int(row[c]) for c in ('cycles','replays','reads','checked')), key
            records[key] = int(row['cycles'])
            outputs += m*n
    assert not expected
    print(len(records), "jobs,", outputs, "outputs, zero residual")
    for s in (2,3):
        stats = Counter()
        for (mode,layout,m,k,n,stress),fixed in records.items():
            if mode or layout != s:
                continue
            assert records[2,s,m,k,n,stress] == fixed
            if stress:
                continue
            split = records[1,s,m,k,n,0]
            choice = 2 if force_fixed(m,k,n,s) else 1
            assert records[choice,s,m,k,n,0] == min(fixed,split)
            stats['win' if split<fixed else 'loss' if split>fixed else 'tie'] += 1
            if k == n == 128:
                print(s,m,fixed,split,records[choice,s,m,k,n,0])
        print(s, dict(stats))


if __name__ == '__main__':
    audit(sys.argv[1])

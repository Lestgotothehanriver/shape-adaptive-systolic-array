"""Closed-form band count, independent of RTL state or testbench traces."""
from math import ceil
from collections import Counter

def groups(size,step):
    q,r=divmod(size,step)
    if q:
        yield step,q
    if r:
        yield r,1

def cost(m,k,n,policy='adaptive',period=1):
    # period is the spacing in cycles of complete read words, first at t=0.
    assert min(m,k,n,period)>0
    d=Counter()
    h=4 if policy in ('always12','always16') else 8
    for u,ny in groups(m,h):
        split=(policy.startswith('always') or
               (policy in ('adaptive','wide') and u<=4 and n>8))
        width=(16 if policy in ('wide','always16') else 12) if split else 8
        packet=20 if width==16 else 16
        for v,nx in groups(n,width):
            t=nx*ny
            d['tiles']+=t
            d['split_tiles']+=t*int(split)
            d['clear']+=t
            d['feed']+=t*k
            d['wait']+=t*(k-1)*(period-1)
            d['drain']+=t*(u+min(8,v)-2)
            d['writes']+=t*u*ceil(v/4)
            d['read_bytes']+=t*k*packet
            d['payload']+=t*k*(u+v)
    cycles=sum(d[x] for x in ['clear','feed','wait','drain','writes'])
    mac=m*k*n
    traffic=d['read_bytes']+16*d['writes']
    d.update(cycles=cycles,mac=mac,ideal=ceil(mac/64),idle_slots=64*cycles-mac,
             utilization=mac/(64*cycles),throughput=mac/cycles,
             read_beats=d['feed'],bus_bytes=traffic,bytes_per_cycle=traffic/cycles,
             reuse=2*mac/d['payload'],peak_read=20 if policy=='always16' or
             (policy=='wide' and d['split_tiles']) else 16)
    return dict(d)

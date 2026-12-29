"""Compute core-only speed ratios from raw RTL counts and archived nextpnr estimates."""
import csv
from statistics import geometric_mean, median
from pathlib import Path
from itertools import product
from math import isclose


def raw(name):
    with open(Path('results/raw') / (name+'.csv')) as f:
        return list(csv.DictReader(f))


def clocks(name):
    values = {int(r['seed']):float(r['estimate']) for r in raw('timing')
              if r['policy']==name}
    assert set(values)=={1,2,3} and min(values.values()) >= 50
    return values


def cycles(name):
    readings = {r['id']:int(r['cycles']) for r in raw(name)}
    series = {int(r['m']):readings[r['id']] for r in raw('cases')
              if r['tag']=='projection128' and r['k']==r['n']=='128'
              and r['force']==r['stress']=='0' and r['period']=='1'}
    assert sorted(series)==[2**i for i in range(10)]
    return series


f,a = cycles('fixed'),cycles('adaptive')
ff,fa = clocks('fixed'),clocks('adaptive')
mf,ma = median(ff.values()),median(fa.values())
lut = {r['policy']:int(r['lut4']) for r in raw('synth')}
print('Median MHz:',mf,ma,'ratio',ma/mf)
rows = []
for label, lengths in [(str(i),[i]) for i in sorted(f)]+[('short',[1,2,4]),('all',sorted(f))]:
    x,y = sum(f[i] for i in lengths), sum(a[i] for i in lengths)
    macs = sum(lengths)*128*128
    speed = (x/mf)/(y/ma)
    envelope = [x*af/(y*bf) for af,bf in product(fa.values(),ff.values())]
    assert isclose(speed, x/y*ma/mf)
    rows.append(dict(lengths=label,fixed_cycles=x,adaptive_cycles=y,
                     fixed_util=macs/(64*x),adaptive_util=macs/(64*y),
                     common_clock_ratio=x/y,break_even_freq_ratio=y/x,
                     fixed_us_est=x/mf,adaptive_us_est=y/ma,
                     median_clock_ratio_of_rates=speed,
                     latency_change_pct=100*(1/speed-1),
                     rate_per_lut4_ratio=speed*lut['fixed']/lut['adaptive'],
                     min_rate_ratio=min(envelope),max_rate_ratio=max(envelope)))
    print(label, x,y, 'common',round(x/y,5),'median',round(speed,5),
          'latency %', round(100*(1/speed-1),3),'envelope',round(min(envelope),5),round(max(envelope),5))
geo = geometric_mean(f[i]/a[i] for i in f)
print('Geometric mean:', geo, geo*ma/mf)
print('All observed combinations favor fixed for full mix:', rows[-1]['max_rate_ratio'] < 1)
print('All observed combinations favor adaptive for short mix:', rows[-2]['min_rate_ratio'] > 1)
with open('results/processed/efficiency.csv','w',newline='') as out:
    w = csv.DictWriter(out,rows[0],lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
short,all_lengths = rows[-2:]
saving = 1 - short['break_even_freq_ratio']
print('Break-even baseline short cycle share:',(1-ma/mf)/saving)
print('Observed baseline short cycle share:',short['fixed_cycles']/all_lengths['fixed_cycles'])

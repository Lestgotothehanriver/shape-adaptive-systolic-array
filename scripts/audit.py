"""Check the published aggregates directly from paired cycle logs."""
from pathlib import Path
from statistics import geometric_mean, mean, median
from math import isclose
import csv
def read(file):
    with open(Path('results')/(file+'.csv')) as f:
        return list(csv.DictReader(f))
def raw(policy):
    return {int(x['id']):int(x['cycles']) for x in read('raw/'+policy)}
baseline=raw('fixed')
assert len(baseline)==1141
for name in ('adaptive','wide'):
    run=raw(name)
    for key,ids in [('rtl_primary',range(1111,1121)),('rtl_all_kernels',range(1111,1137))]:
        record=next(x for x in read('processed/summary') if x['source']==key and x['policy']==name)
        ratios=[baseline[i]/run[i] for i in ids]
        for k,x in dict(mean=mean(ratios),maximum=max(ratios),geomean=geometric_mean(ratios),
                        average_cycle_cut=mean(1-1/s for s in ratios),
                        pooled=sum(baseline[i] for i in ids)/sum(run[i] for i in ids)).items():
            assert isclose(x,float(record[k]))
        print(name,key,len(ids),geometric_mean(ratios),mean(1-1/s for s in ratios))
assert len(read('processed/grid'))==9600 and len(read('processed/layers'))==400
assert len(read('processed/measurements'))==3*1141
for row in read('raw/synth'):
    times=[float(r['estimate']) for r in read('raw/timing') if r['policy']==row['policy']]
    assert len(times)==3 and int(row['dsp'])==64
    print(row['policy'],row['lut4'],'LUT4',median(times),'MHz internal estimate')
print('Artifact checks passed')

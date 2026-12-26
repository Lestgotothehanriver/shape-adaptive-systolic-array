"""Equal-weight workload summaries, never substitute predictions for RTL."""
import csv, itertools, statistics as st
from cost import cost
from check import save
policies=['fixed','adaptive','wide']
grid=[]
totals=[]
summary=[]
def summarize(source,rows):
    for policy in policies[1:]:
        ratios=[r['fixed']/r[policy] for r in rows]
        summary.append(dict(source=source,policy=policy,count=len(rows),
            wins=sum(x>1 for x in ratios),losses=sum(x<1 for x in ratios),
            minimum=min(ratios),maximum=max(ratios),mean=st.mean(ratios),
            geomean=st.geometric_mean(ratios),average_cycle_cut=st.mean(1-1/x for x in ratios),
            pooled=sum(r['fixed'] for r in rows)/sum(r[policy] for r in rows)))

for stage,L,D,B in itertools.product(['encoder','decode'],[2**i for i in range(10)],
                                     [128,256,512,768,1024],[1,2,4,8]):
    T=L if stage=='encoder' else 1
    heads=8
    w=D//heads
    meta=dict(stage=stage,L=L,D=D,B=B)
    total=dict(**meta,**dict.fromkeys(policies,0))
    jobs=[(op,B*T,D,D,1) for op in ('q','k','v','out')]
    jobs.extend([('up',B*T,D,4*D,1),('down',B*T,4*D,D,1),
                 ('score',T,w,L,B*heads),('value',T,L,w,B*heads)])
    for op,m,k,n,reps in jobs:
        for policy in policies:
            result=cost(m,k,n,policy)
            total[policy]+=reps*result['cycles']
            grid.append(dict(**meta,op=op,m=m,k=k,n=n,reps=reps,policy=policy,**result))
    totals.append(total)
for stage in ('encoder','decode'):
    summarize('model_'+stage,[x for x in totals if x['stage']==stage])
save('grid',grid)
save('layers',totals)
with open('results/processed/measurements.csv') as f:
    rtl=list(csv.DictReader(f))
pairs={}
for r in rtl:
    if r['tag'] not in ('projection128','projection512','score','value','ffn_up','ffn_down',
                        'decode_score','decode_value','throttle'): continue
    row=pairs.setdefault(r['id'],{x:r[x] for x in ('id','tag','m','k','n','period')})
    row[r['policy']]=int(r['cycles'])
for row in pairs.values():
    for p in policies[1:]:
        row[p+'_speedup']=row['fixed']/row[p]
save('pairs',list(pairs.values()))
summarize('rtl_primary',[x for x in pairs.values() if x['tag']=='projection128'])
summarize('rtl_all_kernels',[x for x in pairs.values() if x['tag']!='throttle'])
save('summary',summary)
for r in summary: print(r)

# Extra packing cost charged only to each split input vector, as a sensitivity.
penalty=[]
for L in [1,2,4]:
    for delay in [0,0.125,0.25,0.375,0.5,1]:
        f=cost(L,128,128,'fixed')
        a=cost(L,128,128)
        penalty.append(dict(length=L,extra_cycles_per_split_read=delay,
            speedup=f['cycles']/(a['cycles']+delay*a['feed']),
            break_even=(f['cycles']-a['cycles'])/a['feed']))
save('packing',penalty)

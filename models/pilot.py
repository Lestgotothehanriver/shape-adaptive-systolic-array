from cost import cost
import csv, statistics, itertools, pathlib
pathlib.Path('results/raw').mkdir(parents=True,exist_ok=True)
rows=[]
for p in ['fixed','always12','always16','adaptive','wide']:
    ratios=[]
    for m,k,n in itertools.product([3,6,11,19,37],[23,96],[7,15,47,96]):
        d=cost(m,k,n,p)
        ratios.append(cost(m,k,n,'fixed')['cycles']/d['cycles'])
        rows.append(dict(policy=p,m=m,k=k,n=n,speedup=ratios[-1],**d))
    print(p, 'geomean, worst, best, losses',statistics.geometric_mean(ratios),
          min(ratios),max(ratios),sum(x<1 for x in ratios))
with open('results/raw/pilot.csv','w',newline='') as f:
    w=csv.DictWriter(f,rows[0],lineterminator='\n')
    w.writeheader()
    w.writerows(rows)

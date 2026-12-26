import csv
from pathlib import Path
from cost import cost

def read(name):
    with open('results/raw/'+name+'.csv') as f:
        return [{k:(int(v) if k!='tag' else v) for k,v in row.items()} for row in csv.DictReader(f)]

def save(name,rows):
    Path('results/processed').mkdir(parents=True,exist_ok=True)
    with open('results/processed/'+name+'.csv','w',newline='') as f:
        w=csv.DictWriter(f,rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

if __name__=='__main__':
    cases=read('cases')
    assert len(cases)==1141
    measurements=[]
    for policy in ['fixed','adaptive','wide']:
        sim=read(policy)
        assert len(sim)==len(cases)
        for i,(c,s) in enumerate(zip(cases,sim)):
            m,k,n=c['m'],c['k'],c['n']
            d=cost(m,k,n,'fixed' if c['force'] else policy,c['period'])
            assert c['id']==s['id']==i and m*n==s['checked']
            assert s['reads']==d['feed'] and s['writes']==d['writes']
            assert s['split_reads']==d['split_tiles']*k
            # Random external stalls are accounted for separately from predictions.
            if not c['stress']: assert d['wait']==s['stalls']
            pred=d['cycles']+(s['stalls'] if c['stress'] else 0)
            assert pred==s['cycles'],(policy,c,s,d)
            mac=m*n*k
            # Wide top physically has 20 lanes even on compatibility tiles.
            bus=s['reads']*(20 if policy=='wide' else 16)+s['writes']*16
            measurements.append(dict(**c,policy=policy,**{x:y for x,y in s.items() if x!='id'},
                predicted=pred,error=s['cycles']-pred,mac=mac,util=mac/(64*s['cycles']),
                mac_per_cycle=mac/s['cycles'],idle_slots=64*s['cycles']-mac,
                bus_bytes=bus,bytes_per_cycle=bus/s['cycles']))
        print(policy,len(sim),'passed, outputs',sum(x['checked'] for x in sim),
              'fully predicted',sum(not c['stress'] for c in cases))
    save('measurements',measurements)

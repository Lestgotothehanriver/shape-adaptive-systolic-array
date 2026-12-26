"""Synthesize the complete streaming top. No board IO or external packer."""
import csv, json, subprocess as sp, collections, pathlib, concurrent.futures
P=pathlib.Path
P('build').mkdir(exist_ok=True)
P('results/raw').mkdir(parents=True,exist_ok=True)

def run(cmd,log):
    with open(log,'w') as f:
        sp.run(cmd,stdout=f,stderr=sp.STDOUT,check=True)

def counts(path):
    cells=json.loads(P(path).read_text())['modules']['engine']['cells']
    return collections.Counter(x['type'] for x in cells.values() if x['type']!='$scopeinfo')

def synth(item):
    i,name=item
    path='build/'+name
    script=(f'read_verilog -sv rtl/mesh.sv rtl/engine.sv; chparam -set KIND {i} engine; '
            f'hierarchy -top engine; proc; flatten; opt; check -assert; write_json {path}.pre.json; '
            f'synth_ecp5 -top engine -json {path}.json; check -assert')
    run(['yosys','-p',script],path+'.log')
    pre=counts(path+'.pre.json')
    c=counts(path+'.json')
    print(name,pre,c,flush=True)
    assert pre['$mul']==64 and c['MULT18X18D']==64
    row=dict(policy=name,cells=sum(c.values()),lut4=c['LUT4'],ff=c['TRELLIS_FF'],
             carry=c['CCU2C'],pfumx=c['PFUMX'],l6mux=c['L6MUX21'],
             dsp=c['MULT18X18D'],rtl_mux=pre['$mux'],rtl_pmux=pre['$pmux'])
    return row,dict(generic=pre,ecp5=c)

def route(job):
    name,seed=job
    tag=f'build/{name}-{seed}'
    run(['nextpnr-ecp5','--85k','--package','CABGA756','--speed','6','--out-of-context',
         '--json',f'build/{name}.json','--freq','50','--timing-allow-fail',
         '--seed',str(seed),'--report',tag+'.json'],tag+'.log')
    report=json.loads(P(tag+'.json').read_text())
    freq=next(iter(report['fmax'].values()))
    u=report['utilization']
    print(name,seed,freq,flush=True)
    return dict(policy=name,seed=seed,target=freq['constraint'],estimate=freq['achieved'],
                comb=u['TRELLIS_COMB']['used'],ff=u['TRELLIS_FF']['used'],dsp=u['MULT18X18D']['used'])

def save(name,rows):
    with open('results/raw/'+name+'.csv','w',newline='') as f:
        w=csv.DictWriter(f,rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

names=['fixed','adaptive','wide']
with concurrent.futures.ThreadPoolExecutor(3) as pool:
    data=list(pool.map(synth,enumerate(names)))
    save('synth',[x[0] for x in data])
    P('results/raw/cells.json').write_text(json.dumps(dict(zip(names,[x[1] for x in data])),indent=2,sort_keys=True)+'\n')
    save('timing',list(pool.map(route,[(n,s) for s in (1,2,3) for n in names])))

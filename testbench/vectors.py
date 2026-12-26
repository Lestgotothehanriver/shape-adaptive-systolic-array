"""Generate deterministic little-endian matrices and a NumPy int64 oracle."""
import csv, struct
from pathlib import Path
import numpy as np
Path('build').mkdir(exist_ok=True)
Path('results/raw').mkdir(parents=True,exist_ok=True)
manifest=[]
def case(tag,m,k,n,force=0,period=1,stress=0,seed=None):
    idx=len(manifest)
    seed=38129+idx if seed is None else seed
    rng=np.random.default_rng(seed)
    a=rng.integers(-128,128,(m,k),dtype=np.int8)
    b=rng.integers(-128,128,(k,n),dtype=np.int8)
    if tag=='zero': a.fill(0)
    if tag=='identity': b=np.eye(k,n,dtype=np.int8)
    if tag=='negative': a.fill(-7); b.fill(11)
    if tag=='extrema':
        a[:,::2]=-128; a[:,1::2]=127
        b[::2,:]=127; b[1::2,:]=-128
    if tag.startswith('overflow'):
        a.fill(-128); b.fill(-128 if tag.endswith('pos') else 127)
    c=a.astype(np.int64) @ b.astype(np.int64)
    manifest.append([idx,tag,m,k,n,force,period,stress,seed,int(c.min()),int(c.max())])
    out.write(struct.pack('<7I',idx,m,k,n,force,period,stress))
    for mat in (a,b,c.astype('<i4')): out.write(mat.tobytes())

with open('build/cases.bin','wb') as out:
    case('wave',2,5,13,stress=1)
    case('tiny',1,1,1)
    case('zero',4,13,24)
    case('identity',12,23,23)
    case('negative',13,7,21)
    case('extrema',4,67,33)
    case('overflow_pos',1,131072,1)
    case('overflow_neg',1,132105,9)
    case('long',513,17,15)
    case('compat',4,31,29,force=1,seed=823)
    case('auto',4,31,29,seed=823)
    for i in range(1100):
        r=np.random.default_rng(80000+i)
        case('random',int(r.integers(1,27)),int(r.integers(1,75)),int(r.integers(1,38)),
             force=int(i%11==0),stress=int(i%4==0))
    for length in (1,2,4,8,16,32,64,128,256,512):
        case('projection128',length,128,128)
    for length in (1,4,8,16):
        case('projection512',length,512,512)
        case('score',length,64,length)
        case('value',length,length,64)
    case('ffn_up',4,128,512)
    case('ffn_down',4,512,128)
    case('decode_score',1,64,128)
    case('decode_value',1,128,64)
    for period in (1,2,4,8):
        case('throttle',4,128,128,period=period,seed=7900)
with open('results/raw/cases.csv','w',newline='') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow('id tag m k n force period stress seed min64 max64'.split())
    w.writerows(manifest)

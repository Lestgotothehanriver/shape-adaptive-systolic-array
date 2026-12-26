"""Regenerate paired raster and vector figures from the checked tables."""
from pathlib import Path
import csv
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle
from cost import cost
OUT=Path('results/figures')
OUT.mkdir(parents=True,exist_ok=True)
mpl.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,
    'axes.edgecolor':'#9babb8','axes.labelcolor':'#24354d','text.color':'#152e46',
    'axes.titleweight':'bold','axes.titlelocation':'left','pdf.fonttype':42})
def read(name):
    with open('results/'+name+'.csv') as f: return list(csv.DictReader(f))
def save(fig,name):
    for ext in ['png','pdf']:
        fig.savefig(OUT/(name+'.'+ext),bbox_inches='tight',pad_inches=.09,dpi=240,
                    metadata={'CreationDate':None} if ext=='pdf' else {})
    plt.close(fig)
navy,teal,red='#284569','#008477','#c45228'
colors=[navy,teal,red]
policies=['fixed','adaptive','wide']
labels=['Fixed / 16 B','Tail / 16 B','Tail / 20 B']
def panels(w=10,h=3.2):
    fig,ax=plt.subplots(1,2,figsize=(w,h),layout='constrained')
    for a in ax: a.grid(axis='y',color='#d7e1e7',lw=.6); a.set_axisbelow(True)
    return fig,ax
def seq(a):
    a.set_xscale('log',base=2)
    a.set_xticks(L,L)
    a.set_xlabel('Sequence length (tokens)')
pairs=read('processed/pairs')
primary=[r for r in pairs if r['tag']=='projection128']
L=np.array([int(r['m']) for r in primary])
fig,(a,b)=panels()
fig2,(c,d)=panels()
for i,p in enumerate(policies):
    y=np.array([int(r[p]) for r in primary])
    style=dict(label=labels[i],color=colors[i],marker='os^'[i],ms=6-i,ls=['-','--',':'][i])
    a.plot(L,100*L*128*128/(64*y),**style)
    b.plot(L,y,**style)
    c.plot(L,np.array([int(r['fixed']) for r in primary])/y,**style)
    t=[r for r in pairs if r['tag']=='throttle']
    d.plot([16/int(r['period']) for r in t],[int(r[p]) for r in t],**style) if i<2 else None
for ax in (a,b,c): seq(ax)
a.set(title='Useful PE utilization',ylabel='Useful MAC slots (%)',ylim=(0,90))
b.set(title='Start to done',ylabel='Cycles (log scale)',yscale='log')
c.set(title='Cycle speedup vs. fixed',ylabel='Fixed cycles / design cycles',ylim=(.9,2.08))
d.set(title='Spaced input beats at length 4',xlabel='Nominal input service (B/cycle)',ylabel='Cycles',xticks=[2,4,8,16])
for ax in (a,c,d): ax.legend(frameon=False,fontsize=9)
save(fig,'projection')
save(fig2,'bandwidth')

fig,(a,b)=panels()
rows=read('processed/measurements')
for i,p in enumerate(policies):
    r=[x for x in rows if x['policy']==p and x['stress']=='0']
    a.scatter([int(x['predicted']) for x in r],[int(x['cycles']) for x in r],
              s=18-6*i,label=labels[i],color=colors[i])
a.set(xscale='log',yscale='log',xlabel='Predicted cycles',ylabel='RTL cycles',title='865 schedules per design')
a.plot([2,300000],[2,300000],color='black',lw=.65,ls='--')
a.text(.04,.87,'Max. absolute error = 0',transform=a.transAxes)
b.grid(False)
Z=np.array([[cost(m,128,n,'fixed')['cycles']/cost(m,128,n)['cycles']
             for n in range(1,129)] for m in range(1,25)])
im=b.imshow(Z,aspect='auto',cmap='viridis',interpolation='nearest',origin='lower',
            extent=[.5,128.5,.5,24.5],vmin=1,vmax=2)
fig.colorbar(im,ax=b,label='Cycle speedup')
b.set(xlabel='Output columns N',ylabel='Rows M',title='Tail / 16 B model at K = 128',
      yticks=[1,4,8,12,16,20,24],xticks=[1,16,32,64,96,128])
save(fig,'validation')

s=read('raw/synth')
fig,(a,b)=panels()
for i,p in enumerate(policies):
    values=[int(s[i][k]) for k in ('lut4','ff','carry','dsp')]
    a.bar(np.arange(4)+.23*(i-1),values,width=.22,label=labels[i],color=colors[i])
    x=100*(values[0]/int(s[0]['lut4'])-1)
    ratios=[1 if i==0 else float(r[p+'_speedup']) for r in primary]
    g=np.exp(np.mean(np.log(ratios)))
    b.scatter(x,g,color=colors[i],s=75)
    b.annotate(labels[i],(x,g),xytext=(6,6) if i==0 else (-78,5),
               textcoords='offset points',color=colors[i])
a.set(xticks=range(4),xticklabels=['LUT4','FF','CCU2C','DSP'],title='ECP5 primitives',ylabel='Mapped cells')
a.legend(frameon=False,fontsize=9)
b.set(xlabel='Extra LUT4 vs. fixed (%)',ylabel='Geometric cycle speedup',title='Ten RTL projections',ylim=(.96,1.27),xlim=(-.5,7.5))
save(fig,'resources')

# Draw the actual two data paths. Squares are physical MACs.
fig,axes=plt.subplots(1,2,figsize=(10.4,4.1),layout='constrained')
for split,ax in enumerate(axes):
    ax.set(xlim=(-4.7,9),ylim=(-1.9,10.3),aspect='equal')
    ax.axis('off')
    ax.set_title(['Full band   /   8 rows × 8 columns','Tail band   /   4 rows × 12 columns'][split],fontsize=12)
    def arrow(x,y,X,Y,col=navy):
        ax.annotate('',(X,Y),(x,y),arrowprops=dict(arrowstyle='->',color=col,lw=1.1,shrinkA=0,shrinkB=0))
    for i in range(8):
        y=7-i-(.65 if i>=4 else 0)
        for j in range(8):
            col=navy if i<4 else (teal if not split or j<4 else '#dae2e6')
            ax.add_patch(Rectangle((j+.06,y+.06),.88,.88,facecolor=col))
            if i==0: arrow(j+.5,8.85,j+.5,8.02)
            if i==4 and (not split or j<4): arrow(j+.5,3.98,j+.5,3.35,teal if split else navy)
        arrow(-.88,y+.5,0,y+.5,teal if i>=4 else navy)
    ax.text(4,9.1,'B[0:7]   ·   lanes 8–15',ha='center',weight='bold')
    ax.text(-1.05,6,'A[0:3]\nlanes 0–3',ha='right',va='center',fontsize=9)
    ax.text(-1.05,1.4,'A[0:3]\nreused' if split else 'A[4:7]\nlanes 4–7',ha='right',va='center',color=teal,fontsize=9)
    if split:
        ax.text(-.25,3.65,'B[8:11] from 4–7',ha='right',va='center',fontsize=8,color=teal,weight='bold')
        ax.text(6,1.2,'Idle',ha='center')
    ax.text(4,-1.42,'INT32 sums → 4 words per output beat',ha='center',fontsize=9)
save(fig,'architecture')

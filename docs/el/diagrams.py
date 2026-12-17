import schemdraw, schemdraw.elements as elm
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
schemdraw.config(fontsize=11, lw=1.3)
# --- chain schematic: 6 nodes, show nodes 1,2 ... 6
with schemdraw.Drawing(show=False) as d:
    d.config(unit=2.2)
    xs=[0,4.0,8.0,14.0]
    labels=['Node 1\n(soma end)','Node 2','Node 3','Node 6\n(tip end)']
    tops=[]
    for i,x in enumerate(xs):
        top=(x,0)
        d.add(elm.Dot().at(top))
        d.add(elm.Label().at((x,-2.75)).label(labels[i],fontsize=9))
        # LDR + Rs up to 5V
        d.add(elm.Resistor().at(top).up().length(1.6))
        d.add(elm.Label().at((x-0.85,1.05)).label('100 kΩ',fontsize=9))
        d.add(elm.Photoresistor().up().length(1.6))
        d.add(elm.Label().at((x+0.75,2.45)).label('LDR',fontsize=9))
        d.add(elm.Vdd().label('5 V',fontsize=9))
        # C and Rleak down to REST
        d.add(elm.Line().at(top).down().length(0.5))
        p=d.here
        d.add(elm.Line().at(p).left().length(0.55))
        d.add(elm.Capacitor(polar=True).down().length(1.6))
        d.add(elm.Label().at((x-1.5,-1.3)).label('0.47 µF',fontsize=9))
        d.add(elm.Line().right().length(1.1))
        d.add(elm.Resistor().up().length(1.6))
        d.add(elm.Label().at((x+1.45,-1.3)).label('100 kΩ',fontsize=9))
        d.add(elm.Line().left().length(0.55))
        tops.append(top)
    for a,b in zip(tops[:-1],tops[1:]):
        if b[0]-a[0]>5:
            d.add(elm.Resistor().at(a).to((a[0]+2.0,0)).label('27 kΩ',fontsize=9,ofst=0.15))
            d.add(elm.Line().at((a[0]+2.0,0)).to((b[0]-2.0,0)).linestyle(":"))
            d.add(elm.Resistor().at((b[0]-2.0,0)).to(b).label('27 kΩ',fontsize=9,ofst=0.15))
        else:
            d.add(elm.Resistor().at(a).to(b).label('27 kΩ',fontsize=9,ofst=0.15))
    d.add(elm.Line().at((-0.55,-2.1)).to((14.55,-2.1)).linewidth(2.2))
    d.add(elm.Label().at((14.7,-2.1)).label('REST (0.9 V)',loc='right',fontsize=10))
    d.save('fig_schematic.png',dpi=220)
# --- architecture block diagram
fig,ax=plt.subplots(figsize=(7.2,3.6)); ax.axis('off'); ax.set_xlim(0,10); ax.set_ylim(0,5)
def box(x,y,w,h,t,s,fc,ec):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.02,rounding_size=0.12',fc=fc,ec=ec,lw=1))
    ax.text(x+w/2,y+h*0.64,t,ha='center',va='center',fontsize=9.5,weight='bold',color='#1d2430')
    ax.text(x+w/2,y+h*0.3,s,ha='center',va='center',fontsize=7.6,color='#3a4454')
bl=('#e6f1fb','#185fa5'); gr=('#e1f5ee','#0f6e56'); am=('#faeeda','#854f0b')
box(0.1,3.4,2.2,1.2,'1. Stimulus','Moving bar of light',*am)
box(2.7,3.4,2.2,1.2,'2. Input layer','6 LDRs (synapses)',*gr)
box(5.3,3.4,2.2,1.2,'3. RC dendrite','C, leak, 27 kΩ links',*gr)
box(7.9,3.4,2.0,1.2,'4. Read-out','Arduino Uno A0–A5',*bl)
box(7.9,1.6,2.0,1.2,'5. Logging','CSV at 200 Hz',*bl)
box(5.3,1.6,2.2,1.2,'6. Analysis','Sweeps, peaks, DSI',*bl)
box(2.7,1.6,2.2,1.2,'7. Comparison','Model vs measured',*bl)
box(0.1,1.6,2.2,1.2,'Simulator','Python RC model',*am)
box(2.7,0.05,4.8,1.1,'Digital twin','3D browser model of the same circuit',*am)
A=dict(arrowstyle='-|>',color='#444',lw=1)
for (x1,y1,x2,y2) in [(2.3,4.0,2.7,4.0),(4.9,4.0,5.3,4.0),(7.5,4.0,7.9,4.0),(8.9,3.4,8.9,2.8),(7.9,2.2,7.5,2.2),(5.3,2.2,4.9,2.2),(2.3,2.2,2.7,2.2),(5.1,1.15,5.1,1.6)]:
    ax.annotate('',xy=(x2,y2),xytext=(x1,y1),arrowprops=A)
ax.text(3.8,4.75,'signal path: no computation',ha='center',fontsize=8,style='italic',color='#0f6e56')
fig.tight_layout(); fig.savefig('fig_arch.png',dpi=220)

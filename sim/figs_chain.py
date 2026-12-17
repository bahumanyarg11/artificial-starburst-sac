import json, numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False})
R=json.load(open('chain_results.json')); T=np.load('chain_traces.npz')
OUT='/home/claude/el/'
cols=plt.cm.viridis(np.linspace(0.05,0.85,6))
# traces
t=T['t']; fig,ax=plt.subplots(1,2,figsize=(7.2,3.1),sharey=True)
for k,(V,b,ttl) in enumerate(((T['Vo'],T['bo'],'Bar moves soma → tip'),(T['Vn'],T['bn'],'Bar moves tip → soma'))):
    m=(t>-0.05)&(t<0.55)
    for c in range(6): ax[k].plot(t[m]*1e3,(V[m,c]-b[c])*1e3,color=cols[c],lw=1.6 if c in (0,5) else 1.0,label=f'Node {c+1}')
    ax[k].set_title(ttl,fontsize=10); ax[k].set_xlabel('Time (ms)')
ax[0].set_ylabel('Voltage above dark level (mV)')
fig.legend(*ax[0].get_legend_handles_labels(),fontsize=8,frameon=False,ncol=6,loc='lower center')
fig.tight_layout(rect=(0,0.08,1,1)); fig.savefig(OUT+'fig_traces.png',dpi=220); plt.close()
# DSI vs speed
v=np.array([r['v'] for r in R['speed']]); d6=np.array([r['dsi6'] for r in R['speed']])
fig,ax=plt.subplots(figsize=(5.6,3.2))
ax.plot(v,d6,'o-',color='#0f6e56',lw=2,label='As built (0.47 µF, CdS LDRs)')
ax.plot(v,R['dsi6_C1uF'],'s--',color='#534ab7',lw=1.3,ms=4,label='1 µF capacitors')
ax.plot(v,R['dsi6_ideal'],'^:',color='#d85a30',lw=1.3,ms=4,label='Ideal (instant) light sensors')
mc=R['mc']; ax.errorbar([mc['v']],[mc['mean6']],yerr=[[mc['mean6']-mc['p5']],[mc['p95']-mc['mean6']]],fmt='none',ecolor='#0f6e56',capsize=4,lw=1.2)
ax.set_xscale('log'); ax.set_xlabel('Bar speed (mm/s)'); ax.set_ylabel('Direction selectivity index'); ax.axhline(0,color='k',lw=0.5)
ax.legend(fontsize=8,frameon=False); fig.tight_layout(); fig.savefig(OUT+'fig_dsi.png',dpi=220); plt.close()
# peaks bar
fig,ax=plt.subplots(figsize=(4.2,3.0))
r=[x for x in R['speed'] if x['v']==480][0]
ax.bar([0,1],[r['n6_out'],r['n6_in']],color=['#0f6e56','#9fe1cb'],width=0.55)
ax.bar([2.6,3.6],[r['n1_in'],r['n1_out']],color=['#534ab7','#cecbf6'],width=0.55)
ax.set_xticks([0,1,2.6,3.6]); ax.set_xticklabels(['Tip\noutward','Tip\ninward','Soma end\ninward','Soma end\noutward'],fontsize=8)
for x,y in zip([0,1,2.6,3.6],[r['n6_out'],r['n6_in'],r['n1_in'],r['n1_out']]): ax.text(x,y+5,f'{y:.0f}',ha='center',fontsize=8)
ax.set_ylabel('Peak above dark level (mV)'); ax.set_title('480 mm/s',fontsize=10); fig.tight_layout(); fig.savefig(OUT+'fig_peaks.png',dpi=220); plt.close()
print(r)

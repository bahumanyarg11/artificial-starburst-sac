"""Make synthetic_run.csv: a simulated 6-node chain recording (ping-pong sweeps at 240/480/960 mm/s)
in the logger format, then run:  python analyze.py synthetic_run.csv --bins 240,480,960
This lag model differs from sim/hw.py, so its DSI (~0.16 at 480 mm/s) is only a pipeline test."""
import numpy as np
N=6;C=1e-6;Rl=1e5;Rs=1e5;Rax=27e3;VR=0.9;R10,g=1e4,0.7;ton,toff=0.02,0.03;Eon,Eoff=200,1
x=np.arange(N)*15.0; dt=2.5e-4; w=15; ap=5
Rd=R10*(Eoff/10)**-g; V=np.full(N,(5/(Rd+Rs)+VR/Rl)/(1/(Rd+Rs)+1/Rl)); lE=np.full(N,np.log(Eoff))
rng=np.random.default_rng(1); rows=[]; t=0.0; peaks={}
def step(cpos):
    global V,lE
    if cpos is None: cov=np.zeros(N)
    else: cov=np.clip((np.minimum(cpos+w/2,x+ap/2)-np.maximum(cpos-w/2,x-ap/2))/ap,0,1)
    tgt=np.log(Eoff+(Eon-Eoff)*cov); tau=np.where(tgt>lE,ton,toff); lE+=(tgt-lE)*dt/tau
    R=R10*(np.exp(lE)/10)**-g; I=(5-V)/(R+Rs)-(V-VR)/Rl
    ax_=np.zeros(N); d=np.diff(V)/Rax; ax_[:-1]+=d; ax_[1:]-=d; V=V+dt*(I+ax_)/C
k=0
def run(T,pos_fn):
    global t,k
    n=int(T/dt); out=[]
    for i in range(n):
        step(pos_fn(i*dt)); t+=dt; k+=1
        if k%20==0: rows.append([int(t*1000)]+list(np.round(V*1000+rng.normal(0,2,N))))
        out.append(V.copy())
    return np.array(out)
run(2.0,lambda s:None)
for v in [240,480,960]:
    for rep in range(4):
        for d in (+1,-1):
            L=x[-1]+w+ap+20; start=-w/2-ap-10 if d>0 else x[-1]+w/2+ap+10
            b=V.copy(); tr=run(L/v,lambda s:start+d*v*s); tr2=run(0.8,lambda s:None)
            pk=np.vstack([tr,tr2]).max(0)-b
            peaks.setdefault((v,d),[]).append(pk)
with open("synthetic_run.csv","w") as f:
    f.write('# synthetic\nt_ms,n1_mV,n2_mV,n3_mV,n4_mV,n5_mV,n6_mV\n')
    for r in rows: f.write(','.join(str(int(z)) for z in r)+'\n')
for v in [240,480,960]:
    po=np.mean(peaks[(v,1)],0); pi=np.mean(peaks[(v,-1)],0)
    print(v,'true DSI N6 %.3f  N1 %.3f'%((po[5]-pi[5])/(po[5]+pi[5]),(pi[0]-po[0])/(pi[0]+po[0])))

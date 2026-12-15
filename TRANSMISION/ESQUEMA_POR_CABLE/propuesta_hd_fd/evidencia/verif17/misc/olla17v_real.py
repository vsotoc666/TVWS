"""verif17: OLLA + HARQ a nivel de trama FD tras cada VS1 (70 tramas, 4 de silencio). Lazo propio; usa solo las curvas PER y umbrales de ESQ/olla.py.
Perfil de perdida de SINR por trama desde T_on: medido (media de r152.jsonl, peor CFO) en cuatro puntos; mas un caso pesimista: el perfil de +10 dB a cualquier SNR."""
import os,sys,json,numpy as np
E="/tmp/claude-1000/s/890697729072/scratchpad/esquema"; sys.path.insert(0,E); os.chdir(E)
from olla import per,THR,CAP
pf={}
for l in open("ia17/logs/r152.jsonl"):
    if l[0]!="{":continue
    r=json.loads(l)
    if r["op"] or r["ldb"]<0: continue
    D={int(k):np.mean(v) for k,v in r["dat"].items()}; pre=np.mean([D[k] for k in D if 20<=k<30])
    pf.setdefault((r["lado"],r["sir"]),[]).append((D[r["w2"]]-pre,pre,[min(0,D[k]-pre) for k in sorted(D) if k>=r["w2"]][:22]))
pf={k:min(v)for k,v in pf.items()}
def corre(base,perf,olla_desde=0,n=70*400,s=0,ret=3):
    r=np.random.default_rng([91,s]); ew=base; d=0.; m=max([i for i in range(10) if THR[i]<=base-.0]+[0]); rep=[]; good=0; e1=n1=0; baj=0; rtx=[]; mh=[]; vs1baj=0; m0=m; pe=[]
    for t in range(n):
        f=t%70
        if f<4: continue
        i=f-6; s_=base+(perf[i] if 0<=i<len(perf) else (perf[0] if i<0 else 0))
        rep.append((t,s_)); 
        while rep and rep[0][0]<=t-ret:
            x=rep.pop(0)[1]+.3*r.standard_normal(); x=np.round((x+3)/1.5)*1.5-3; ew+=(x-ew)/8
        ef=ew-d; a=m
        while m<9 and ef>=THR[m+1]+2: m+=1
        while m>0 and ef<THR[m]-1: m-=1
        if m<a and f<34: vs1baj+=1
        if m<a: baj+=1
        mh.append(m)
        l=[q for q in rtx if q[0]<=t]; rtx=[q for q in rtx if q[0]>t]
        if l:
            _,b,acc,k=l[0]; rtx+=l[1:]; acc+=10**(s_/10)
            if r.random()>per(min(m,k[1]),10*np.log10(acc)): good+=b
            elif k[0]<3: rtx.append((t+5,b,acc,(k[0]+1,k[1])))
            else: pe.append(t)
            continue
        n1+=1
        if r.random()>per(m,s_): good+=CAP[m]; d=max(-3,d-.056)
        else: e1+=1; d=min(10,d+.5); rtx.append((t+5,CAP[m],10**(s_/10),(2,m)))
    return good*8/n/2.1533e-3/1e6, e1/n1, np.mean(mh), vs1baj/(n/70), len(pe)/(n/70)
print("umbrales",{k:round(v,1) for k,v in THR.items()})
for k,(a,pre,p) in sorted(pf.items()): print("perfil",k,"base %.1f"%pre,[round(x,1) for x in p[:12]])
cero=[0]*22
for k in (("cli",-27.),("cli",-10.),("cli",10.),("gw",10.)):
    _,b,p=pf[k]; print("real",k,"base %.1f"%b,"| con perfil: Mbit/s %.2f BLER1 %.3f MCS %.2f bajadas/VS1 %.2f perdidos/VS1 %.3f"%corre(b,p),"| sin: %.2f %.3f %.2f %.2f %.3f"%corre(b,cero))
print("realista: el error de estimacion de la H_SI se suma al ruido del enlace (potencias), SNR de enlace variable")
for k in (("cli",10.),("cli",-10.),("gw",10.)):
    _,pre,q=pf[k]; ex=[10**(-(pre+x)/10)-10**(-pre/10) for x in q]; mx=0
    for b in np.arange(6,36,1.):
        p=[-10*np.log10(10**(-b/10)+e)-b for e in ex]
        A=np.mean([corre(b,p,s=s) for s in range(3)],0); B=np.mean([corre(b,cero,s=s) for s in range(3)],0); c=100*(1-A[0]/B[0]); mx=max(mx,c)
        if b>=15: print("  ",k,"base %4.1f 1.a trama %.1f dB | %.2f Mb/s BLER1 %.3f baj/VS1 %.2f perd %.3f | sin %.2f %.3f %.2f | costo %.1f %%"%(b,p[0],A[0],A[1],A[3],A[4],B[0],B[1],B[3],c))
    print("  costo maximo",k,"%.1f %%"%mx)

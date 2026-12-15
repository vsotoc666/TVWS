def runfd(j, perd, T=300, dmax=5):
    dl=[t for t in range(T) if not (j<=t<j+4)]
    rec={t for t in dl if t not in perd}; ul={t+1 for t in rec}
    pend=[];carr={}
    for c in range(T):
        if c-2 in rec: pend.append(c-2)
        while pend and c-(pend[0]+2)>dmax: carr[pend.pop(0)]=None
        if c in ul and pend: carr[pend.pop(0)]=c
    return dl,carr
def runhd(j,perd,T=300,dmax=2):
    dl=[t for t in range(T) if t!=j]; rec={t for t in dl if t not in perd}; ul=set(rec)
    pend=[];carr={}
    for c in range(T):
        if c-1 in rec: pend.append(c-1)
        while pend and c-(pend[0]+1)>dmax: carr[pend.pop(0)]=None
        if c in ul and pend: carr[pend.pop(0)]=c
    return dl,carr
for modo in ("fd","hd"):
  for excl in (True,False):
    best=(0,0,[])
    for q in [99]+list(range(-8,12)):
        j=100; perd=set() if q==99 else {j+q}
        dl,carr=(runfd if modo=="fd" else runhd)(j,perd); dls=set(dl)
        for k in range(80,120):
            if k not in dls or k in perd: continue
            t=k; seq=[k]
            for _ in range(2):
                c=carr.get(t)
                r=((c if c is not None else t+2+5)+3) if modo=="fd" else ((c if c is not None else t+1+2)+2)
                while r not in dls: r+=1
                seq.append(r); t=r
            if excl and any(s in perd for s in seq): continue
            best=max(best,(seq[2]-seq[0],q,seq))
    print(modo,"excluye tx perdidas" if excl else "tx2 perdida permitida","(span, q[99=ninguno], seq)",best)

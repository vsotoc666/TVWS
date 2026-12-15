def run(j,perd,T=300,dmax=2):
    dl=[t for t in range(T) if t!=j]; rec={t for t in dl if t not in perd}; ul=set(rec)  # UL k tras DL k
    pend=[];carr={}
    for c in range(T):
        if c-1 in rec: pend.append(c-1)
        while pend and c-(pend[0]+1)>dmax: carr[pend.pop(0)]=None
        if c in ul and pend: carr[pend.pop(0)]=c
    return dl,carr
for qs in ([None],list(range(-5,7))):
  best=(0,)
  for q in qs:
    j=100; perd=set() if q is None else {j+q}; dl,carr=run(j,perd); dls=set(dl)
    for k in range(85,110):
        if k not in dls or k in perd: continue
        t=k; seq=[k]
        for _ in range(2):
            c=carr.get(t); r=(c if c is not None else t+1+2)+2   # ACK en UL c -> RTX DL c+2 (k->k+1->k+3)
            while r not in dls: r+=1
            seq.append(r); t=r
        if any(s in perd for s in seq): continue
        best=max(best,(seq[2]-seq[0],q,seq))
  print(qs[:1],best)

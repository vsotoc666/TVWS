"""Peor intervalo tx1->tx3 (FD, DL datos, ACK en UL d=2, RTX >= ACK+3 en DL no omitido), FIFO v4, VS1 4 tramas + 0/1 preambulo DL perdido."""
def run(j, perd, T=300, dmax=5):
    vs=lambda t: j<=t<j+4
    dl=[t for t in range(T) if not vs(t)]
    rec={t for t in dl if t not in perd}
    ul={t+1 for t in rec}
    # FIFO DL->UL: carrier per detected slot
    pend=[];carr={}
    for c in range(T):
        if c-2 in rec: pend.append(c-2)
        while pend and c-(pend[0]+2)>dmax: carr[pend.pop(0)]=None
        if c in ul and pend: carr[pend.pop(0)]=c
    return dl,carr
best=(0,)
for q in [None]+list(range(-8,12)):
    j=100; dl,carr=run(j,set() if q is None else {j+q})
    dls=set(dl)
    for k in range(80,120):
        if k not in dls: continue
        t=k; seq=[k]
        for _ in range(2):
            c=carr.get(t)
            base=(c if c is not None else t+2+5)+3   # NACK por vencimiento: TX lo sabe en nominal+Dmax
            r=base
            while r not in dls: r+=1
            seq.append(r); t=r
        if seq[2]-seq[0]>best[0]: best=(seq[2]-seq[0],q,seq)
print("peor tx1->tx3 (tramas), q preambulo perdido, secuencia:",best)

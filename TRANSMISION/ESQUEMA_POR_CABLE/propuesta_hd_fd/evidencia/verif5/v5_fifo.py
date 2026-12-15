"""Modelo propio FIFO de ACK (ESPEC v4 §6.3), independiente de ESQ/fifo_ack.py.
FD: trama t. DL t existe salvo VS1 (4 tramas desde j par, cada 70). Cliente transmite UL t+1 si recibio preambulo DL t.
HD: ciclo t. DL t salvo VS1 (1 ciclo cada 35); UL t si recibio preambulo DL t.
Dir DL->ACK UL: d=2 (FD) / 1 (HD). Dir UL->ACK DL: d=3 (FD) / 2 (HD).
Receptor de datos encola ACK al nominal (t+d) si detecto el slot (regla v4) o siempre que se transmitio (regla v3).
Cada portador transmitido saca el mas viejo con nominal<=actual. Espurio: ACK de slot detectado no enviado hasta nominal+Dmax."""
import sys, numpy as np
def corre(modo, T, perd_dl, perd_ul, regla, dmax, vs1_per, vs1_len, j0=0):
    if modo=="FD": d_dl,d_ul,ulgap=2,3,1
    else: d_dl,d_ul,ulgap=1,2,0
    vs=lambda t: (t-j0)%vs1_per < vs1_len
    dl={t for t in range(T) if not vs(t)}
    rec_dl={t for t in dl if t not in perd_dl}
    ul={t+ulgap for t in rec_dl}
    det_ul={t for t in ul if t not in perd_ul}
    out={}
    for nombre,datos,det,port,d in (("DL->UL",dl,rec_dl,ul,d_dl),("UL->DL",ul,det_ul,dl,d_ul)):
        gen = det if regla else datos
        pend=[]; maxref=0; esp=0; refs=[]
        for c in range(T+d+dmax+2):
            if c-d in gen: pend.append(c)
            while pend and c-pend[0]>dmax:
                    n0=pend.pop(0)
                    if 20<=n0<=T-20: esp+=1
            if c in port and pend and pend[0]<=c:
                r=c-pend.pop(0); maxref=max(maxref,r); refs.append(r)
        out[nombre]=(maxref,esp,len(pend))
    return out
for modo,per,ln,dmax,rng_q in (("FD",70,4,5,range(-8,12)),("HD",35,1,2,range(-5,7))):
    T=400; j=140
    for regla in (True,False):
        base=corre(modo,T,set(),set(),regla,dmax,per,ln,j)
        peor={}
        for q in rng_q:
            o=corre(modo,T,{j+q},set(),regla,dmax,per,ln,j)
            peor[q]=(o["DL->UL"][0],o["UL->DL"][0],o["DL->UL"][1]+o["UL->DL"][1])
        print(modo,"regla v4" if regla else "regla v3","Dmax",dmax,"| solo VS1:",base,"| VS1+1 preambulo DL perdido en j+q -> (maxref DL->UL, maxref UL->DL, espurios):",peor)
    # tambien preambulo UL perdido
    o=max((corre(modo,T,set(),{j+q},True,dmax,per,ln,j)["DL->UL"][0],corre(modo,T,set(),{j+q},True,dmax,per,ln,j)["UL->DL"][0]) for q in rng_q)
    print(modo,"VS1 + 1 preambulo UL perdido: peor maxref",o)
# Monte Carlo largo: perdidas aleatorias 1 %
rg=np.random.default_rng(5)
for modo,per,ln,dmax in (("FD",70,4,5),("HD",35,1,2)):
    T=200000
    pdl={t for t in range(T) if rg.random()<0.01}; pul={t for t in range(T) if rg.random()<0.01}
    for regla in (True,False):
        o=corre(modo,T,pdl,pul,regla,dmax,per,ln,0)
        print(f"MC {modo} perdidas 1% {'v4' if regla else 'v3'}: (maxref, espurios, pendientes finales) {o}")

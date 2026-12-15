import sys; sys.path.insert(0,"tr"); sys.dont_write_bytecode=True
from tr17v import *
for e,q in {"T1 arranque libre":dict(nver=1),"T1 arranque ocupado":dict(nver=1,arr=1),"T3 no oye/viejo arranque ocupado 9 canales, 10 sordos":dict(arr=1,sordos=10),"T3 |L_G| 17":dict(arr=1,nver=4,sordos=10),"T3 |L_G| 29":dict(arr=1,nver=7,sordos=10)}.items():
    r=np.random.default_rng([5,len(e)]); R=[z for z in (caso(r,**q) for _ in range(4000)) if z]
    v=np.array([z[0] for z in R if z[1]<4]); print(e,"max fases 1-3 %.0f ms"%v.max(),"lista fija",sum(z[1]==4 for z in R),"sin",sum(z[0] is None for z in R))
# ventana de 20-23 tramas propias entre VS1 con VS2 maximas (d=2, G=12 ciclos)
def propias(lado,ph):
    ok=0; n=[]
    for f in range(4 if lado=="gw" else 5,70):
        v=False
        for c in range(ph,36,14):
            a,b=(2*c,2*(c+2)-1) if lado=="gw" else (2*c-3,2*(c+2)+1)
            if a<=f<=b and 2*c>=4 and 2*(c+2)<=70: v=True
        if not v: n.append(f)
    return n
for l in("gw","cli"):
    w=[propias(l,p) for p in range(2,16)]; print(l,"tramas propias minimas entre VS1:",min(map(len,w)),"; trama j+x en que cae la 23.a:",max(x[22] for x in w),"(sin VS2:",(4 if l=="gw" else 5)+22,")")
print("fuga del Cliente tras rafaga de 20 ms (t desde inicio de rafaga): ultimo DL decodificable termina",4*C+DL,"; DL faltante detectado",5*C+DL,"; silencio con T_off 1.05 / 4.31:",5*C+DL+1.05,5*C+DL+4.31,"; captura del canal siguiente desde",20+3.6+1.05,"(T_off 1.05) /",20+3.6+4.31)

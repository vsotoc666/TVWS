"""§30-5, regla final: el salto que entra con n = 4 (le tocaria H = 1120 ciclos = 4.8 s) deja FD deshabilitado: HD hasta rearme manual.
Mismo modelo que back18.py (parte B), con salto por geometrica para las VS1 limpias en el caso de Pfa."""
import numpy as np
C=2*13230/6.144e6; INF=10**12
def corre(T_s,sig_fd,sig_hd,rng,M=3,R=30):
    """sig_x(r): cuantas VS1 limpias seguidas hay antes de la proxima fallida (INF = nunca)."""
    T=int(T_s/C); t=0; n=rac=m=lim=0; nmax=0; S=0; tfd=0; H=20; tope=cese=None; gf=sig_fd(rng); gh=sig_hd(rng)
    while t<T:
        fin=t+H if tope is None else INF; a=t+int(rng.integers(2,36)); nv=max(0,-(-(min(fin,T)-a)//35)); fal=False
        if gh<nv:
            if lim+gh>=R: m=0
            lim=0; m+=1; t=a+35*gh; gh=sig_hd(rng); fal=True
        else:
            gh-=nv if gh<INF else 0; lim+=nv; m=0 if lim>=R else m; t=min(fin,T)
        if not fal:
            if tope is not None or t>=T: break
            e=t+2; a=e+int(rng.integers(2,36)); nv=max(0,-(-(T-a)//35)); q=min(gf,nv)
            for _ in range((rac+q)//R if (rac+q)//R<n else n): n-=1
            rac=(rac+q)%R
            if gf>=nv: tfd+=max(0,T-e); break
            t=a+35*gf; tfd+=min(t+27,T)-e; gf=sig_fd(rng); rac=0
        if m>=M: cese=t*C; break
        S+=1
        if n>=4 and tope is None: tope=(t+28)*C
        H=70*2**n; n=min(n+1,4); nmax=max(nmax,n); t+=28
    return S,tfd*C,tope,cese,nmax
no=lambda r:INF; si=lambda r:0; cada=lambda k:(lambda r:k-1); geo=lambda p:(lambda r:int(r.geometric(p))-1)
def fila(nom,f,h,Ts,N):
    for T in Ts:
        Z=[corre(T,f,h,np.random.default_rng([18400,int(T),x])) for x in range(N)]; s=[z[0] for z in Z]; tp=[z[2] for z in Z if z[2]]; ce=[z[3] for z in Z if z[3]]
        print(f"{nom:36s} {T:6.0f} s x{N}: saltos {min(s)}/{np.median(s):.0f}/{max(s)} | FD {np.mean([z[1] for z in Z]):9.1f} s ({100*np.mean([z[1] for z in Z])/T:.1f} %) | HD fijo {len(tp)}"+(f" a los {np.median(tp):.1f} s ({min(tp):.1f}-{max(tp):.1f})" if tp else "")+f" | cese {len(ce)}"+(f" a los {np.median(ce):.1f} s" if ce else "")+f" | n max {max(z[4] for z in Z)}",flush=True)
D=(60,600)
fila("cumple",no,no,D,400); fila("falla 1 de cada 11",cada(11),no,D,400); fila("falla p=1/11",geo(1/11),no,D,400)
fila("nunca calla en FD",si,no,D,400); fila("nunca calla, tambien HD",si,si,D,400); fila("1 de cada 11, tambien HD",cada(11),cada(11),D,400)
for k in (20,30,31,40): fila(f"falla 1 de cada {k}",cada(k),no,D,400)
fila("falla p=1/40",geo(1/40),no,D,400)
print("cumple, 24 h; toda falsa alarma arruina la extension (pesimista)")
for p in (1e-4,3e-4,1e-3): fila(f"Pfa {p:g} por VS1",geo(p),geo(p),(86400,),2000)

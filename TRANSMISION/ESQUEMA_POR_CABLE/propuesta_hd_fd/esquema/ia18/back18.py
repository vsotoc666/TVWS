"""§30-5 con R11-5 restaurado: D1 directo + espera en HD en el canal nuevo. Ciclos de 4.3066 ms, dos partes.
(A) trama a trama: muestras de UL dentro del silencio de la VS1, en HD y FD, por tipo de Cliente, con DL perdidos al azar.
(B) saltos y tiempo en FD en 60 s y 10 min. Salto: Formato A en j+14 (7 ciclos) + 20 ciclos + re-sintonia (1 ciclo)."""
import numpy as np
P=13230; SLOT=12800; U=430; C=2*P/6.144e6
def parteA(modo,cli,pdl,adel=0,nT=4000,seed=0):
    r=np.random.default_rng([18300,seed]); peor=0; cont=0; nv=0
    for v in range(nT):
        j=200; sil=range(j,j+4) if modo=="FD" else (j,j+2); ul=[]
        for f in range(j-8,j+12):
            if modo=="HD":
                if f%2==0: dl=f not in sil and r.random()>=pdl; continue
                ok=dl or cli=="siempre_HD"                      # UL k solo tras DL k
                calla=False
            else: ok=True; calla=cli=="cumple" and j<=f-0<j+4
            if ok and not calla: ul.append((f*P+(0 if modo=="HD" else 0)-adel,f*P+SLOT+(P//2 if modo=="FD" else 0)-adel))
        a,b=j*P+(P//2 if modo=="FD" else 0),j*P+4*P             # silencio de la VS1 (FD: hasta j+4; HD: 2 ciclos)
        s=sum(max(0,min(y,b)-max(x,a)) for x,y in ul); peor=max(peor,s); cont+=s>0; nv+=1
    return cont,nv,peor/6144
def parteB(T_s,fd,hd,rng,back=True,M=3,RACHA=30):
    """fd(i), hd(i): la i-esima VS1 FD / HD sale con la extension fallida. Devuelve saltos, s en FD, t de cese, n max."""
    T=int(T_s/C); t=0; n=racha=0; S=[]; tfd=0; m=lim=0; i=k=0; H=20; cese=None
    while t<T and cese is None:
        fin=t+H; t+=int(rng.integers(2,36)); falla=False         # HD: VS1 cada 35 ciclos mientras dura la espera
        while t<fin and t<T:
            k+=1
            if hd(k,rng): falla=True; m+=1; lim=0; break
            lim+=1; m=0 if lim>=RACHA else m; t+=35
        if not falla:
            t=fin+2; e=t; t+=int(rng.integers(2,36))             # 2 cabeceras concordantes y FD
            while t<T:
                i+=1
                if fd(i,rng): falla=True; racha=0; break
                racha+=1
                if racha>=RACHA: n=max(n-1,0); racha=0
                t+=35
            tfd+=min(t+(27 if falla else 0),T)-min(e,T)
        if not falla: break
        if t>=T: break
        if m>=M: cese=t*C; break                                 # 3.er salto por esta causa en HD: cesa en vez de saltar
        S.append(t*C); H=70*2**n if back else 20; n=min(n+1,4); t+=28
    return S,tfd*C,cese
print("(A) VS1 con UL dentro del silencio / total, peor solape en ms")
for modo,cli in (("HD","cumple"),("HD","ignora_calendario"),("HD","siempre_HD"),("FD","cumple"),("FD","ignora_calendario")):
    for p in (0.,.1,.5):
        c,nv,w=parteA(modo,cli,p); print(f"  {modo} {cli:18s} DL perdidos {p:.0%}: {c}/{nv}, {w:.2f} ms")
no=lambda i,r:False; si=lambda i,r:True; c11=lambda i,r:i%11==0; p11=lambda i,r:r.random()<1/11; fa=lambda i,r:r.random()<1e-4
casos=[("cumple",no,no),("cumple, detector a 1e-4 por VS1",fa,fa),("falla 1 de cada 11 (FD)",c11,no),("falla con p=1/11 (FD)",p11,no),("nunca calla (FD; limpio en HD)",si,no),("nunca calla, tambien en HD",si,si),("1 de cada 11, tambien en HD",c11,c11),("p=1/11, tambien en HD",p11,p11)]
print("(B) 400 corridas: saltos min/med/max | % del tiempo en FD (media) | cese")
for back in (True,False):
    print("con backoff R11-5, n sobrevive al salto, y cese al 3.er evento en HD" if back else "SIN backoff ni cese (texto anterior de §30-5)")
    for nom,f,h in casos:
        o=[]
        for T in (60,600):
            R=[parteB(T,f,h,np.random.default_rng([18310,T,x]),back,3 if back else 10**9) for x in range(400)]
            s=[len(z[0]) for z in R]; ce=[z[2] for z in R if z[2]]
            o.append(f"{T:3d} s: {min(s)}/{np.median(s):.0f}/{max(s)} | FD {100*np.mean([z[1] for z in R])/T:5.1f} %"+(f" | cese {len(ce)}/400 a los {np.median(ce):.1f} s (max {max(ce):.1f})" if ce else ""))
        print(f"  {nom:34s} "+"   ".join(o))

"""verif18: espera, tope y cese de §9.2 punto 8, ciclo a ciclo de VS1, con destinos finitos (confirmacion 30 s) y primarios que aparecen.
Propio. falla(i_fd, i_hd, modo, r) -> extension fallida. Destinos: 36 canales; desde cada A son decidibles 14 al azar (fijos por A)."""
import numpy as np
C=4.306640625e-3; LST=[*range(14,37),*range(38,51)]
def corre(T,falla,r,dest=True,refresco=2.0,on=1/600.,off=1/300.,M=3):
    rr=np.random.default_rng(5); dec={a:set(rr.choice([c for c in LST if c!=a],14,replace=False)) for a in LST}
    occ={c:rr.random()<.3 for c in LST}; conf={}; t=0.; A=LST[0]; occ[A]=False
    n=rac=m=lim=0; modo='HD'; tFD=t+20*C; deshab=None; cese=None; S=[]; sindest=0; emOcc=0; maxocc=0.; tprim=None; ifd=ihd=0; tf=0.; prim=0; saltoNoConf=0; ult=-1e9
    for c in LST:
        if not occ[c]: conf[c]=0.
    tv=t+r.integers(2,36)*C
    while t<T:
        dt=tv-t; t=tv
        for c in LST:                                          # primarios (exacto a nivel de intervalo)
            if occ[c]:
                if r.random()<dt*off: occ[c]=False
            elif r.random()<dt*on: occ[c]=True; tprim=t if c==A else tprim
        if modo=='FD': tf+=dt
        if t-ult>refresco:                                     # VS2/VS1 limpias confirman los decidibles desde A
            ult=t
            for c in dec[A]:
                if occ[c]: conf.pop(c,None)
                else: conf[c]=t
        if modo=='FD': ifd+=1
        else: ihd+=1
        f=falla(ifd,ihd,modo,r)
        D1=False; ext=False
        if f: ext=True; D1=True
        elif occ[A]: D1=True; prim+=1
        if ext: conf.pop(A,None)
        if f and modo=='HD':
            if lim>=30: m=0
            m+=1; lim=0
        elif modo=='HD' and not f: lim+=1; m=0 if lim>=30 else m
        if modo=='FD':
            if f: rac=0
            else:
                rac+=1
                if rac>=30: n=max(0,n-1); rac=0
        if m>=M: cese=t; break
        if D1:
            if occ[A]: conf.pop(A,None)
            ok=[c for c,x in conf.items() if t-x<30 and c!=A]
            t+=.12
            H=20
            if ext:
                S.append(t); H=70*2**n
                if n>=4 and deshab is None: deshab=t
                n=min(4,n+1)
            if ok or not dest: A=ok[int(r.integers(len(ok)))] if ok else A
            else:
                sindest+=1; t+=.5; L=[c for c in LST if not occ[c]]
                if not L: t+=5; tv=t; continue
                A=L[int(r.integers(len(L)))]
            modo='HD'; tFD=t+H*C; tv=t+r.integers(2,36)*C
            if occ[A]: emOcc+=1                                # llega a un canal ocupado desde su confirmacion (< 30 s)
            continue
        if modo=='HD' and deshab is None and t>=tFD: modo='FD'
        tv=t+35*C
    return len(S),tf,deshab,cese,sindest,emOcc,prim
no=lambda a,b,m,r:False
P={'cumple 24 h, Pfa 1e-4 toda arruina':(lambda a,b,m,r:r.random()<1e-4,86400,40),
 '1/11 FD':(lambda a,b,m,r:m=='FD' and a%11==0,600,300),'1/30 FD':(lambda a,b,m,r:m=='FD' and a%30==0,600,300),'1/31 FD':(lambda a,b,m,r:m=='FD' and a%31==0,600,300),
 'nunca calla FD':(lambda a,b,m,r:m=='FD',600,300),'nunca calla FD y HD':(lambda a,b,m,r:True,600,300),
 '1/11 FD y HD':(lambda a,b,m,r:(a if m=='FD' else b)%11==0,600,300),'1/31 FD y HD':(lambda a,b,m,r:(a if m=='FD' else b)%31==0,600,300),
 '1/31 solo HD tras deshab (1/11 FD)':(lambda a,b,m,r:(a%11 if m=='FD' else b%31)==0,600,300)}
if __name__=='__main__':
  for prim in (0,1):
    print('primarios dinamicos' if prim else 'sin primarios nuevos')
    for i,(e,(f,T,N)) in enumerate(P.items()):
        Z=[corre(T,f,np.random.default_rng([918,prim,i,x]),on=prim/600.,off=prim/300.) for x in range(N)]
        s=np.array([z[0] for z in Z]); d=[z[2] for z in Z if z[2]]; c=[z[3] for z in Z if z[3]]
        print(f"{e:38s} {T} s: saltos ext {s.min()}/{np.median(s):.0f}/{s.max()} | FD {100*np.mean([z[1] for z in Z])/T:.1f} % | FD deshab {len(d)}/{N} a {np.median(d) if d else 0:.1f} s | cese {len(c)}/{N} a {np.median(c) if c else 0:.1f} s | saltos sin destino {sum(z[4] for z in Z)} | llega a canal que se ocupo tras confirmar {sum(z[5] for z in Z)} | D1 por primario {sum(z[6] for z in Z)}",flush=True)

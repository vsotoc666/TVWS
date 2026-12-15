"""verif17: modelo de eventos propio del Targeted Rendezvous v16, con Gateway reactivo.
Diferencias con tr17.py: (1) t_DL distinto en cada nodo (el Cliente pierde el enlace antes: 'adel' ms), (2) deriva de reloj por nodo,
(3) el encuentro exige 2 UL recibidos en ciclos seguidos; si tras el 1.er UL el Cliente se va, el Gateway vence a 12 ciclos sin UL y
reinicia el recorrido con L_G = arranque + Top 4 (la especificacion no define este caso), (4) perdidas en rafaga (Gilbert), (5) registro
de seguridad: cada emision lleva la edad de su ultima captura. uso: tr17v.py n semilla"""
import numpy as np, sys
C=4.306640625; DL=12800/6144; U0=C/2; CAP=4.17; LP=4.40; B=list(range(14,52)); C0=14
def tc(k): return k["TOO"]+k["TR"]+CAP+LP+20
def dw(n,k): return max(600.,(n+2)*tc(k)+20+k["TR"])
class GW:
    def __init__(s,k,r): s.k,s.r=k,r; s.ini(0.,k["LG"]); s.edad=0.; s.mal=0
    def ini(s,t0,LG): s.t=t0+s.r.uniform(0,5); s.t0=t0; s.LG=LG; s.seg=[]; s.g=s.gen()
    def conf(s,c):
        k=s.k; s.t+=(k["TOO"]+k["TR"]+CAP+LP)*k["dg"]
        return c in k["libre"] and s.r.random()>=k["pfa"]
    def emite(s,c,d,f):
        t=s.t; fin=t+d*s.k["dg"]; m=33
        while t+m*C<fin:
            if s.r.random()<s.k["pfa"]: fin=t+m*C; break
            m+=35
        if c not in s.k["libre"]: s.mal+=1
        s.edad=max(s.edad,LP+s.k["TOO"]+min(fin-t,35*C)); s.seg.append((t,fin,c,f)); s.t=fin
    def gen(s):
        k=s.k; tex=k["TEX"]+s.t0
        for c in k["tg"]:
            if not s.conf(c): continue
            if c in k["exc"] and s.t<tex:
                s.t=tex
                if not s.conf(c): continue
            s.emite(c,300,1); yield; break
        if s.conf(C0): s.emite(C0,600,2)
        yield
        TF=s.t0+(292+k["N"]*5*dw(len(s.LG),k))*k["dg"]
        while 1:
            for c in (B if s.t>=TF else s.LG):
                if s.conf(c): s.emite(c,20,4 if s.t>=TF else 3)
                yield
    def hasta(s,t):
        while s.t<=t: next(s.g)
class Canal:                       # perdidas: independientes (p) o Gilbert (rafagas de media L ms)
    def __init__(s,k,r): s.k,s.r=k,r; s.malo=False; s.tc=0.
    def ok(s,t):
        k=s.k
        if not k["raf"]: return s.r.random()>=k["per"]
        while s.tc<t:
            s.malo=not s.malo; s.tc+=s.r.exponential(k["raf"]*(k["per"]/(1-k["per"]) if s.malo else 1.))
        return not s.malo
def corrida(k,r):
    g=GW(k,r); ch=Canal(k,r); k1=dict(par=0,caidas=0)
    def escucha(c,x,y):
        """devuelve (t_enlace|None, t_salida)"""
        t=x+k["TR"]*k["dc"]; on=None
        while t<y:
            g.hasta(y+10)
            s=next((z for z in g.seg if z[2]==c and z[1]>t+DL and z[0]<y),None)
            if s is None or c in k["sordo"]: return None,y
            a,b,_,_=s; m=max(0,int(np.ceil((t-a)/C-1e-9))); on=None; ul=None; enl=False
            while 1:
                td=a+m*C
                if not enl and td+DL>b: t=b; break
                if on is None and td+DL>y:
                    if enl: g.ini(ul+12*C,[C0]+k["tg"]); k1["caidas"]+=1     # el Gateway quedo solo en c
                    return None,y
                if m%35>=33: m+=1; continue
                if ch.ok(td):
                    if on is None: on=td+DL+k["TON"]
                    if on<=td+U0 and (enl or td+U0+DL<=b) and ch.ok(td+U0):
                        if enl and m-mu==1 or enl and m-mu==3 and (m%35)==0: return td+U0+DL,0
                        enl=True; ul=td+U0+DL; mu=m; g.seg=[z for z in g.seg if z[0]<=a]
                else:
                    if on is not None: k1["par"]+=1
                    on=None
                if enl and td-ul>12*C: g.ini(td,[C0]+k["tg"]); k1["caidas"]+=1; t=td+C; break
                m+=1
            on=None
        return None,y
    t=-k["adel"]+k["TO"]*k["dc"]
    def vuelta(L,D):
        nonlocal t
        for c in L:
            z,_=escucha(c,t,t+D*k["dc"])
            if z: return z
            t+=D*k["dc"]
    for _ in range(3):
        z=vuelta(k["tcl"],20.)
        if z: return z,1,g,k1
    v=0
    while t<k["TMAX"]:
        z=vuelta([C0]+k["tcl"],k["DC"]) if v<k["N"] else vuelta(B,dw(38,k))
        if z: return z,(3 if v<k["N"] else 4),g,k1
        v+=1
    return None,0,g,k1
def caso(r,**q):
    k=dict(TR=3.6,TOO=4.313,TON=4.313,pfa=0.,per=0.,raf=0.,N=2,adel=0.,dppm=0.,nver=2,TMAX=900e3,dis=False,arr=False,solo=None,sordos=0,falt=0); k.update(q)
    o=[int(x) for x in r.permutation([c for c in B if c!=C0])]; V=[o[4*i:4*i+4] for i in range(9)]
    k["tg"]=V[0]; k["LG"]=[C0]+sum(V[:k["nver"]],[]); k["tcl"]=V[k["nver"]] if k["dis"] else V[int(r.integers(0,k["nver"]))]
    k["libre"]=set(B)-({C0} if k["arr"] else set())-set(V[0][:int(r.integers(0,4))])
    k["sordo"]=set(int(x) for x in r.choice(B,k["sordos"],replace=False))
    if k["solo"]=="azar": k["libre"]={int(r.choice(B))}; k["sordo"]=set()
    elif k["solo"]: k["libre"]={k["solo"]}; k["sordo"]=set()
    if "pocos" in q: k["libre"]=set(int(x) for x in r.choice(B,q["pocos"],replace=False))
    k["exc"]=set(V[0][:2]); k["TEX"]=75.; k["TO"]=float(r.choice([51.68,60.3,68.9])); k["adel"]=float(r.uniform(0,k["adel"]))
    k["dg"]=1+r.choice([-1,1])*k["dppm"]*1e-6; k["dc"]=1+r.choice([-1,1])*k["dppm"]*1e-6
    k["DC"]=dw(len(k["LG"])-k["falt"],k)
    aud=k["libre"]-k["sordo"]
    if not aud: return None
    z,f,g,k1=corrida(k,r); return z,f,g.edad,g.mal,k1["par"],k1["caidas"]
if __name__=="__main__":
    n,s=int(sys.argv[1]),int(sys.argv[2]); L=dict(pfa=.05,per=.3)
    E={"nominal":{}, "arranque ocupado":dict(arr=1),"L_C fuera de L_G":dict(dis=1,arr=1),"solo 51":dict(solo=51),"solo azar":dict(solo="azar"),
     "solo azar, adelanto<=30 s":dict(solo="azar",adel=30e3),"L_C fuera, adelanto<=10 s":dict(dis=1,arr=1,adel=10e3),
     "3 libres, 10 sordos, adel 5 s, 1000 ppm":dict(pocos=3,sordos=10,adel=5e3,dppm=1000),
     "|L_G| 29, faltan 10, arr. ocupado":dict(nver=7,falt=10,arr=1),"|L_G| 29, 3 libres":dict(nver=7,pocos=3),
     "perdidas 30 %+Pfa 5 %":L,"idem, arranque ocupado":dict(arr=1,**L),"idem, L_C fuera de L_G":dict(dis=1,arr=1,**L),"idem, solo azar, adel 30 s, 25 ppm":dict(solo="azar",adel=30e3,dppm=25,**L),
     "idem, solo 51":dict(solo=51,**L),"rafagas 50 ms 30 %, Pfa 5 %, 3 libres":dict(pocos=3,raf=50.,**L),"rafagas 50 ms, solo azar":dict(solo="azar",raf=50.,**L),
     "Pfa 18 %, perdidas 30 %, 3 libres":dict(pocos=3,pfa=.18,per=.3),"T_retune 28, solo azar":dict(solo="azar",TR=28.),"T_on 4.5, solo azar":dict(solo="azar",TON=4.5,TOO=4.5)}
    for i,(e,q) in enumerate(E.items()):
        r=np.random.default_rng([s,i]); R=[z for z in (caso(r,**q) for _ in range(n)) if z]
        v=np.array([z[0] for z in R if z[0]]); fx=sum(z[1]==4 for z in R)
        print(f"{e:42s} n {len(R)} SIN ENCUENTRO {sum(z[0] is None for z in R)} | TTR med {np.median(v):7.0f} p99 {np.quantile(v,.99):7.0f} max {v.max():7.0f} ms | lista fija {fx} | edad max conf {max(z[2] for z in R):5.1f} ms | emis. en no libre {sum(z[3] for z in R)} | parc {max(z[4] for z in R)} caidas {sum(z[5] for z in R)}",flush=True)

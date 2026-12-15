"""verif18: Targeted Rendezvous de §30, simulador propio dirigido por el DL del Gateway; Cliente perezoso.
Registra: SEG = capturas que se solapan con el TX del Cliente habilitado en un canal que esa geometria excluye.
TTR_G = 2 UL seguidos en el Gateway; TTR_2 = los dos dan el enlace por hecho. uso: tr_v.py n semilla"""
import numpy as np, sys
C=4.306640625; DL=12800/6144; CAP=4.17; LP=4.4; C0=14; LST=[*range(14,37),*range(38,51)]
def exc(c,x): d=abs(c-x); return d<=1 or d%3 in(0,1)
class K: pass
def tc(k): return max(k.TOO+k.TR,4*C+C+DL+.1+k.TOFF-20)+CAP+LP+20
def dw(k,n): return max(600.,(n+2)*tc(k)+20+k.TR)
class Cli:
    def __init__(s,k):
        s.k=k; s.hecho=False; s.on=None; s.lock=None; s.falsos=0; s.parc=0
        s.tx=[(k.A,-1e9,k.TO+k.TOFF)]; s.start(k.TO)
    def start(s,t): s.g=s.gen(); s.t=t; s.sig()
    def gen(s):
        for _ in range(3):
            for c in s.k.TCL: yield c,20.
        v=0
        while 1:
            for c in ([C0]+s.k.TCL if v<2 else LST): yield c,(s.k.DC if v<2 else dw(s.k,len(LST)))
            v+=1
    def sig(s): s.c,D=next(s.g); s.ini=s.t+s.k.TR; s.fin=s.t+D
    def silencio(s):                      # instante en que silencia si no llega otro DL
        return s.last+((12+(2 if s.vs else 0)) if s.hecho else 1+s.gap)*C+(0 if s.hecho else DL)
    def adv(s,t):
        while 1:
            if s.on is not None:
                q=s.silencio()
                if t<q: return
                s.tx.append((s.c,s.on0,q+s.k.TOFF)); s.on=None; s.seg=0
                if s.hecho: s.hecho=False; s.falsos+=1; s.start(q); continue
                s.parc+=1
                if s.fin<q: s.t=q; s.sig()
                continue
            if t<s.fin: return
            s.t=s.fin; s.sig()
    def dl(s,t,c,gap,vs):                 # DL [t,t+DL] en c; gap: ciclos de VS1 antes del DL siguiente. True si responde UL
        s.adv(t+DL-1e-6 if s.on is not None else t)
        if s.on is None and t<s.ini: return False
        if c!=s.c or c in s.k.sordo or s.k.r.random()>=s.k.pdl.get(c,s.k.p): 
            if s.hecho: s.seg=0
            return False
        if s.on is None: s.on0=t+DL; s.on=t+DL+s.k.TON; s.seg=0
        s.last=t; s.gap=gap; s.vs=vs
        if s.on<=t+C/2:
            s.seg+=1
            if s.seg>=6 and not s.hecho: s.hecho=True; s.th=t
            return True
        return False
def corrida(k):
    r=k.r; cl=Cli(k); t=r.uniform(0,5); lim=[(k.A,(14+k.d)*C+k.TOFF if k.HD else k.TO+k.TOFF)]; seg=0; caidas=0; ttrg=None; emal=0; LG=k.LG; t0=0.
    ultimo=[None]
    def conf(c):
        nonlocal t,seg
        i=t+k.TOO+k.TR
        for x,l in (lim if k.todos else lim[:1]+lim[1:][-1:]):
            if exc(c,x): i=max(i,l)
        cl.adv(i+CAP)
        for x,a,b in cl.tx[-6:]+([(cl.c,cl.on0,cl.silencio()+k.TOFF)] if cl.on is not None else []):
            if exc(c,x) and a<i+CAP and b>i+1e-6: seg+=1
        t=i+CAP+LP; return c in k.libre and r.random()>=k.pfa
    def emite(c,D):
        """'ok' | 'caida' | None"""
        nonlocal t,caidas,ttrg
        a=t; m=0; prov=False; sin=0; cons=0; hechoG=False; last=a
        while True:
            td=a+m*C
            if m%35==33:
                if r.random()<k.pfa: res='caida' if prov else None; break
                m+=2; continue
            if not prov and td+DL>a+D+1e-9: res=None; break
            last=td; v=(m+12)//35>m//35 or m%35>=21
            ul=cl.dl(td,c,2 if m%35==32 else 0,v) and r.random()<k.pul.get(c,k.q)
            if ul:
                prov=True; sin=0; cons+=1
                if cons>=2 and not hechoG: hechoG=True; ttrg=ttrg or td+C
            else:
                cons=0; sin+=prov
                if sin>=12: res='caida'; break
            if hechoG and cl.hecho: return 'ok',td+C
            m+=1
        t=last+C if prov else max(a+D,last+DL) if res is None and D==20 else last+C
        largo=(prov or D>20)
        lim.append((c,last+(14*C if largo else C+DL+.1)+k.TOFF))
        if res=='caida': caidas+=1
        return res,None
    while t<k.TM:
        caida=False; TF=t0+292+10*dw(k,len(LG))
        def plan():
            for c in k.TG: 
                z=yield c,300
                if z: break
            yield C0,600
            while 1:
                for c in (LST if t>=TF else LG): yield c,20
        g=plan(); p=next(g)
        while t<k.TM:
            c,D=p; z=conf(c)
            if z:
                if c not in k.libre: emal+=1
                q,x=emite(c,D)
                if q=='ok': return ttrg,x,seg,caidas,cl,emal
                if q=='caida': LG=[C0]+k.TG; t0=t; break
            p=g.send(z)
    return ttrg,None,seg,caidas,cl,emal
def caso(r,**q):
    k=K(); k.r=r; k.TR=3.6;k.TOO=k.TOFF=k.TON=4.313;k.pfa=0.;k.p=k.q=1.;k.TM=900e3;k.todos=True;k.HD=True;k.nver=2;k.pdl={};k.pul={}; k.arr=False;k.esc='ok';k.d=None;k.mudo=0
    k.__dict__.update(q)
    o=[int(x) for x in r.permutation([c for c in LST if c!=C0])]; V=[o[4*i:4*i+4] for i in range(8)]
    k.TG=V[0]; k.LG=[C0]+sum(V[:k.nver],[]); k.TCL=list(V[0]); k.libre=set(LST)-set(V[0][:r.integers(0,4)]); k.sordo=set()
    if k.arr: k.libre.discard(C0)
    if k.esc=='noOye': k.sordo={next(c for c in V[0] if c in k.libre)}
    if k.esc=='viejo': k.TCL=V[k.nver-1]
    if k.esc=='ajeno': k.TCL=V[7]
    if k.esc=='solo50':
        k.libre={50}
        if 50 in k.LG+k.TCL: return None
    k.A=int(r.choice([c for c in LST if c not in V[0] and c!=C0])); k.libre.discard(k.A)
    if k.d is None: k.d=int(r.choice([0,0,1,2,3,4,8]))
    v=int(r.integers(0,2)); k.TO=(12+2*v+k.d)*C-r.uniform(0,C)
    if k.mudo: # UL muerto (o casi) en el 1.er destino libre y en k.mudo-1 canales mas: el Cliente oye, el Gateway no
        z=[c for c in k.TG if c in k.libre][:1]+([C0] if k.mudo>1 else [])
        for c in z: k.pul[c]=k.pm
    k.DC=dw(k,len(k.LG))
    if not(k.libre-k.sordo): return None
    return corrida(k)
if __name__=='__main__':
    n,sd=int(sys.argv[1]),int(sys.argv[2]); L=dict(p=.7,q=.7,pfa=.05)
    E={'T1':{},'T1 arr ocupado':dict(arr=1),'T1 d=16':dict(d=16),'T2 no oye':dict(esc='noOye'),'T2 viejo':dict(esc='viejo'),'T2 viejo d=16':dict(esc='viejo',d=16),
     'T3 no oye+arr':dict(esc='noOye',arr=1),'T3 viejo+arr':dict(esc='viejo',arr=1),'T4 LG13':dict(esc='viejo',arr=1,nver=3),'T4 LG17':dict(esc='viejo',arr=1,nver=4),'T4 LG29':dict(esc='viejo',arr=1,nver=7),
     'T5 ajeno+arr':dict(esc='ajeno',arr=1),'T6 solo 50':dict(esc='solo50'),
     'perd T1':L,'perd viejo+arr':dict(esc='viejo',arr=1,**L),'perd ajeno+arr':dict(esc='ajeno',arr=1,**L),'perd solo 50':dict(esc='solo50',**L),'Pfa18+30% viejo+arr':dict(esc='viejo',arr=1,p=.7,q=.7,pfa=.18),
     'UL muerto en X':dict(mudo=1,pm=0.),'UL muerto en X, arr':dict(mudo=1,pm=0.,arr=1),'UL muerto en X y C0':dict(mudo=2,pm=0.),'UL 10% en X y C0':dict(mudo=2,pm=.1),'UL 10% en X, arr, perdidas':dict(mudo=1,pm=.1,arr=1,**L),
     'UL muerto X y C0, excl solo ultimo X':dict(mudo=2,pm=0.,todos=False),'perd viejo+arr, excl solo ultimo X':dict(esc='viejo',arr=1,todos=False,**L)}
    sel=sys.argv[3:] 
    for i,(e,q) in enumerate(E.items()):
        if sel and not any(x==e for x in sel): continue
        N=n//4 if 'solo' in e and '50' in e else n
        r=np.random.default_rng([sd,i]); R=[z for z in (caso(r,**q) for _ in range(N)) if z]
        a=np.array([z[0] for z in R if z[1]]); b=np.array([z[1] for z in R if z[1]])
        print(f"{e:38s} n {len(R)} SIN {sum(z[1] is None for z in R)} | TTR_G med {np.median(a):.0f} p99 {np.quantile(a,.99):.0f} max {a.max():.0f} | TTR_2 med {np.median(b):.0f} p99 {np.quantile(b,.99):.0f} max {b.max():.0f} | SEG {sum(z[2] for z in R)} | caidas {sum(z[3] for z in R)} falsos {sum(z[4].falsos for z in R)} parc {sum(z[4].parc for z in R)} emis ocupado {sum(z[5] for z in R)}",flush=True)

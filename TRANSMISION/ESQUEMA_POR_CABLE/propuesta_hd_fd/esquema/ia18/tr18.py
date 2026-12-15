"""Targeted Rendezvous (v16 corregida, §30): Gateway reactivo, enlace provisional, exclusion por A y por el ultimo X, lista fija de 36.
t=0: ultimo DL en A. ms. Cliente: timeout (12+2v+d) ciclos; Gateway: exclusion (14+d) ciclos + T_off.
Gateway: con un UL queda en X (provisional); confirma con 2 UL en ciclos seguidos; 12 ciclos sin UL -> recorrido nuevo.
Cliente: parcial hasta 6 ciclos seguidos con DL decodificado y UL enviado; despues, 12 ciclos sin DL -> recorrido nuevo.
uso: tr18.py n '<json>'"""
import numpy as np, sys, json
C=4.306640625; DL=12800/6144; U0=C/2; CAP=4.17; LP=4.40; C0=14
FIJA=[c for c in range(14,51) if c!=37]
def exc(c,x): d=abs(c-x); return d<=1 or d%3 in(0,1)
def tc(k): return max(k["TOO"]+k["TR"],4*C+C+DL+k["TOFF"]+.1-20)+CAP+LP+20
def dw(n,k): return max(600.,(n+2)*tc(k)+20+k["TR"])
class Gw:
    def __init__(s,k,r): s.k,s.r=k,r; s.ult=[]; s.lim=[(k["A"],(14+k["d"])*C+k["TOFF"])]; s.emis={}; s.n=0; s.ini(r.uniform(0,5),k["LG"],0.)
    def ini(s,t,LG,t0): s.t,s.LG,s.t0=t,LG,t0; s.g=s.gen()
    def conf(s,c):
        k=s.k; i=s.t+k["TOO"]+k["TR"]                                   # inicio de la captura
        for x,l in s.lim:
            if exc(c,x): i=max(i,l)
        s.t=i+CAP+LP; return c in k["libre"] and s.r.random()>=k["pfa"]
    def emite(s,c,d,f):
        a=s.t; fin=a+d
        for m in range(33,int(d/C),35):
            if s.r.random()<s.k["pfa"]: fin=a+m*C; break
        s.n+=1; s.seg=[a,fin,c,f]; s.emis.setdefault(c,[]).append(s.seg); s.t=fin
        m=int((fin-a-DL)/C); s.lim=[z for z in s.lim if z[1]>a]+[(c,a+m*C+(C+DL+.1 if f>2 else 14*C)+s.k["TOFF"])]
    def gen(s):
        k=s.k
        for c in k["tg"]:
            if s.conf(c): s.emite(c,300,1); yield; break
        if s.conf(C0): s.emite(C0,600,2)
        yield
        TF=s.t0+292+k["N"]*5*dw(len(s.LG),k)
        while 1:
            for c in (FIJA if s.t>=TF else s.LG):
                if s.conf(c): s.emite(c,20,4 if s.t>=TF else 3)
                yield
    def hasta(s,t):
        while s.t<=t: next(s.g)
def corrida(k,r):
    g=Gw(k,r); st=dict(par=0,caidas=0,falso=0); k["st"]=st
    def escucha(c,x,y):
        """(resultado, t): 'ok', 'sigue' (agoto la escucha) o 'perdido' (el Cliente dio el enlace por hecho y vencio)"""
        t=x+k["TR"]
        while t<y:
            g.hasta(y+10); s=next((z for z in g.emis.get(c,[]) if z[1]>t+DL),None)
            if c in k["sordo"] or s is None or s[0]>=y: return "sigue",y
            a,b,f=s[0],s[1],s[3]; m=max(0,int(np.ceil((t-a)/C-1e-9)))
            on=None; seg=0; hecho=False; prov=False; u=mu=None; sinu=sind=0
            while 1:
                td=a+m*C
                vs=m%35>=33
                if prov and not vs:
                    sinu+=1
                    if sinu>12:                                            # el Gateway se va: recorrido nuevo
                        st["caidas"]+=1; g.lim=[(c,td-C+14*C+k["TOFF"])]; g.emis={}; g.ini(td,[C0]+k["tg"],td); prov=False; b=td
                hay=td+DL<=b or prov
                if not prov and not hay and not hecho:
                    if on is not None: st["par"]+=1
                    t=max(t,td); break                                     # sin DL: silencia y sigue en el mismo canal
                if not hecho and on is None and td+DL>y:
                    if prov: m+=1
                    if prov:                                               # el Cliente se fue: corre el plazo del Gateway
                        while sinu<=12:
                            if m%35<33: sinu+=1
                            m+=1
                        te=a+m*C; st["caidas"]+=1; g.lim=[(c,te-C+14*C+k["TOFF"])]; g.emis={}; g.ini(te,[C0]+k["tg"],te)
                    return "sigue",y
                if vs: m+=1; continue
                if hay and r.random()<k["p_dec"]:
                    sind=0
                    if on is None and not hecho: on=td+DL+k["TON"]
                    if hecho or on<=td+U0:
                        seg+=1
                        if seg>=k['SEG']: hecho=True
                        if (prov or td+U0+DL<=b) and r.random()<k["p_ul"]:
                            if prov and (m-mu==1 or (m-mu==3 and m%35==0)): st["f"]=f; return "ok",td+U0+DL
                            prov=True; mu=m; sinu=0
                else:
                    sind+=1; seg=0
                    if hecho and sind>=12:
                        st["falso"]+=1
                        if prov:
                            while sinu<=12:
                                if m%35<33: sinu+=1
                                m+=1
                            te=a+m*C; st["caidas"]+=1; g.lim=[(c,te-C+14*C+k["TOFF"])]; g.emis={}; g.ini(te,[C0]+k["tg"],te)
                        return "perdido",td+C
                    if not hecho and on is not None: on=None; st["par"]+=1
                m+=1
        return "sigue",y
    t=k["t0"]+k["TO"]
    while t<k["TMAX"]:
        reinicia=False
        def recorre(L,D,ph):
            nonlocal t,reinicia
            for c in L:
                q,x=escucha(c,t,t+D)
                if q=="ok": return x
                if q=="perdido": t=x; reinicia=True; return None
                t=max(x,t+D)
        for _ in range(3):
            z=recorre(k["tcl"],20.,1)
            if z: return z,g,st
            if reinicia: break
        v=0
        while not reinicia and t<k["TMAX"]:
            z=recorre([C0]+k["tcl"],k["DC"],3) if v<k["N"] else recorre(FIJA,dw(36,k),4)
            if z: return z,g,st
            v+=1
    return None,g,st
def caso(esc,r,q):
    k=dict(TR=3.6,TOO=4.313,TOFF=4.313,TON=4.313,pfa=0.,p_dec=1.,p_ul=1.,N=2,nver=2,SEG=6,faltan=0,TMAX=900e3); k.update(q)
    o=[int(x) for x in r.permutation([c for c in FIJA if c!=C0])]; V=[o[4*i:4*i+4] for i in range(8)]
    k["tg"]=V[0]; k["LG"]=[C0]+sum(V[:k["nver"]],[]); k["tcl"]=list(V[0])
    if "viejo" in esc: k["tcl"]=V[k["nver"]-1]
    if "mezcla" in esc: k["tcl"]=[V[r.integers(0,k["nver"])][i] for i in range(4)]
    if "vencido" in esc: k["tcl"]=V[k["nver"]]
    k["libre"]=set(FIJA)-set(V[0][:int(r.integers(0,4))]); k["sordo"]=set()
    if "no_oye" in esc: k["sordo"]={next(c for c in V[0] if c in k["libre"])}
    if "arr" in esc: k["libre"].discard(C0)
    if "uno" in esc: k["libre"]={k["tcl"][-1]}
    if "solo_50" in esc:
        k["libre"]={50}
        if 50 in k["LG"] or 50 in k["tcl"]: return None
    if "nada" in esc: k["libre"]=set()
    k["A"]=int(r.choice([c for c in FIJA if c not in V[0] and (c!=C0 or "arr" in esc)])); k["libre"].discard(k["A"])
    v=int(r.integers(0,2)); k["d"]=k["dfijo"] if "dfijo" in k else int(r.choice([0,0,0,1,2,3,4,8]))
    k["TO"]=(12+2*v+k["d"])*C; k["t0"]=-r.uniform(0,C); k["DC"]=dw(len(k["LG"])-k["faltan"],k)
    aud=k["libre"]-k["sordo"]; com3=bool(aud&set(k["LG"])&set([C0]+k["tcl"]))
    z,g,st=corrida(k,r); return z,st,com3,bool(aud),g.n,k["DC"],len(k["LG"])
if __name__=="__main__":
    n=int(sys.argv[1]); q=json.loads(sys.argv[2]) if len(sys.argv)>2 else {}
    E=q.pop("escs",["ok","arr","uno","no_oye","viejo","mezcla","vencido","no_oye+arr","viejo+arr","mezcla+arr","vencido+arr","solo_50"])
    print("##",json.dumps(q))
    for e in E:
        r=np.random.default_rng([18100,sum(map(ord,e))*len(e),sum(map(ord,json.dumps(q)))]); R=[z for z in (caso(e,r,q) for _ in range(n)) if z]
        for et,S in (("con canal comun",[z for z in R if z[2]]),("sin canal comun",[z for z in R if not z[2]])):
            if not S: continue
            v=np.array([z[0] for z in S if z[0]]); x=(lambda a:f"{np.quantile(v,a):7.0f}") if len(v) else (lambda a:"-")
            print(f"{e:12s} {et} n {len(S):5d} |L_G| {S[0][6]} D_C {S[0][5]:5.0f} | SIN ENCUENTRO {sum(z[0] is None and z[3] for z in S)} | TTR med {x(.5)} p99 {x(.99)} max {x(1)} | fase max {max(z[1].get('f',0) for z in S)} lista fija {sum(z[1].get('f')==4 for z in S)} | parciales {sum(z[1]['par'] for z in S)} caidas GW {sum(z[1]['caidas'] for z in S)} enlace falso Cli {sum(z[1]['falso'] for z in S)}",flush=True)

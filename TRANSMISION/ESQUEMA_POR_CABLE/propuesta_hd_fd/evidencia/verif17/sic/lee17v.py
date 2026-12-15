"""verif17: analisis propio. Control de profundidad (tramas propias 20-23 desde T_on vs 10 tramas previas), ventana creciente, histeresis."""
import json,numpy as np
L=lambda v:10*np.log10(np.mean(10**(np.array(v)/10)))
R=[json.loads(l) for l in open("logs/sic.jsonl")]; I=lambda d:{int(k):v for k,v in d.items()}
print("lado SIR CFO op | disparos (max exceso) | control pre->post (min) fallos W>=2 falsas | datos pre; dif en 1.a, 5-7, 10-12, >=20 | idem tramo 20-23")
for r in sorted((r for r in R if r["o"]["geom"]=="vs1"),key=lambda r:(r["lado"],r["sir"],r["o"]["hg"],r["cfo"])):
    c=r["lado"]=="cli"; f1=35 if c else 34; w2=37 if c else 36; ex=[]; pre=[];post=[];d0=[];D=[];fal=0;fx=0
    for q in r["r"]:
        res,ct,da=I(q["res"]),I(q["ctl"]),I(q["dat"])
        ev=[f for f in range(f1+19,f1+23) if f in res]; ex.append(L([res[f] for f in ev])-L([res[f] for f in range(20,30)]))
        pre+=[ct[f] for f in range(20,30)]; post+=[ct[f] for f in ct if f>=w2]; b=np.mean([da[f] for f in range(20,30)]); d0.append(b)
        g=lambda a,z:np.mean([da[f] for f in da if a<=f<z])-b
        D.append([g(w2,w2+1),g(f1+4,f1+7),g(f1+9,f1+12),g(f1+19,99)]); fal+=sum(f>=w2 for f in q["falls"]); fx+=q["falsas"]
    op={k:v for k,v in r["o"].items() if (k=="hg" and v) or(k=="rh" and v!=20)or(k=="cpet" and v!=1)}
    print(f"{r['lado']} {r['sir']:+4.0f} {r['cfo']:5.0f} {str(op):14s} | {sum(e>3 for e in ex)}/{len(ex)} (max {max(ex):+5.1f}) | {np.mean(pre):5.1f} -> {np.mean(post):5.1f} (min {min(post):5.1f}) fallos {fal} falsas {fx} | {np.mean(d0):5.1f}; "+" ".join(f"{x:+5.1f}" for x in np.mean(D,0)))
print("\nhisteresis: ventanas tramas 20-39; dif en pilotos cpe-off, SINR datos; perdida contra 'apagada' si se queda en cpe con dif>-2")
M={}
for r in R:
    if r["o"]["geom"]!="vs1": M.setdefault((r["lado"],r["cfo"],r["sir"]),{})[r["modo"]]=([-L([v for f,v in I(q["res"]).items() if 20<=f<40]) for q in r["r"]],[-L([-v for f,v in I(q["dat"]).items() if 20<=f<40]) for q in r["r"]])
rg=np.random.default_rng(171); mxp=0
for k in sorted(M):
    a,b=M[k]["cpe_simbolo"],M[k]["off"]; d=np.array(a[0])-np.array(b[0]); n=len(d)
    st="cpe";cam=0;per=[]
    for i in range(1000):
        j=rg.integers(n); per.append((b[1][j]-a[1][j]) if st=="cpe" else 0.)
        if i==0: per=[]  # cambio inicial no cuenta
        if st=="cpe" and d[j]<=-2 or st=="off" and d[j]>=2:
            st="off" if st=="cpe" else "cpe"; cam+=i>0
    pm=max(np.mean(per[i:i+1]) for i in range(len(per))); mxp=max(mxp,np.mean(per))
    print(k,"cpe %.1f off %.1f dif pil %+.2f sd %.2f | cambios/1000 %d | perdida media %.2f max por ventana %.2f"%(np.mean(a[1]),np.mean(b[1]),d.mean(),d.std(),cam,np.mean(per),pm))

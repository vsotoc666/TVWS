import sys; sys.path.insert(0, "/tmp/claude-1000/s/890697729072/scratchpad/esquema")
import numpy as np, sim8 as S
S.EPS_CFO = 0.12
lado=sys.argv[1]; ad=sys.argv[2]=="1"; om=tuple(range(int(sys.argv[3]),61)) if len(sys.argv)>3 else ()
pt={}; ok=tot=0
for s_ in range(6):
    rng=np.random.default_rng([990099, s_, 1 if lado=="gw" else 2, 27, 2, 30])
    o=S.correr(-27, lado=lado, F=60, M=20, rng=rng, words=S.palabras(lado,60,rng), omitidas=om, adapt=ad, seguir_dc=bool(om))
    ok+=o["ctl_ok"]; tot+=o["ctl_tot"]
    for f,v in S.INFO["ctl_por_trama"].items(): pt.setdefault(f,[]).append(v)
print(lado, "adapt", ad, "om desde", sys.argv[3] if om else None, f"{ok}/{tot}", "SINR ctl 20..29:", round(float(np.mean([np.mean(pt[f]) for f in range(20,30)])),1), "modo", S.INFO["modo_sic"])

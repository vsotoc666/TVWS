"""Verificador 7: borde VS1 / TX deshabilitado con semillas propias. uso: borde7.py lado caso n [ce]"""
import sys; sys.path.insert(0, "/tmp/claude-1000/s/890697729072/scratchpad/esquema")
import numpy as np, sim_fd6 as S
lado, caso, n = sys.argv[1], sys.argv[2], int(sys.argv[3]); ce = int(sys.argv[4]) if len(sys.argv) > 4 else 0
S.EPS_CFO = 0.12; om = (30, 31, 32, 33)
kw = {"no": {}, "ceros": {"omitidas": om}, "deshab": {"omitidas": om, "deshab": True, "corte_err": ce},
      "deshab_sincorte": {"omitidas": om, "deshab": True, "sin_corte": True}}[caso]
ok = tot = 0; fx = []; pt = {}; pdd = {}
for s in range(n):
    rng = np.random.default_rng([9191, s, 1 if lado == "gw" else 2, len(caso), ce + 100])
    o = S.correr(-27, lado=lado, F=60, M=20, rng=rng, words=S.palabras(lado, 60, rng), **kw)
    ok += o["ctl_ok"]; tot += o["ctl_tot"]; fx += S.INFO["fallos_f"]
    for f, v in S.INFO["ctl_por_trama"].items(): pt.setdefault(f, []).append(v)
    for f, v in S.INFO["dat_por_trama"].items(): pdd.setdefault(f, []).append(v)
lej = list(range(20, 26)) + list(range(42, 60))
print(f"{lado} {caso} ce={ce}: control {ok}/{tot} fallos_f {fx}; ctl 28..36 {[round(float(np.mean(pt[f])),1) for f in range(28,37)]} lejanas {np.mean([np.mean(pt[f]) for f in lej]):.1f}; "
      f"dat 28..36 {[round(float(np.mean(pdd[f])),1) for f in range(28,37)]} lejanas {np.mean([np.mean(pdd[f]) for f in lej]):.1f}", flush=True)

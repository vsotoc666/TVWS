"""Verificador 8: hueco propio largo / fase HD con semillas propias y parametros extra.
uso: hueco8.py lado caso sir modo n [F] [eps_cfo] [pn_deg] [si_cfo_hz] [ini] [k_dc]
caso: largo (propio sin tramas desde ini hasta F) | hd (propio en una trama de cada dos desde 20)"""
import sys; sys.path.insert(0, "/tmp/claude-1000/s/890697729072/scratchpad/esquema")
import numpy as np, sim8 as S
a = sys.argv
lado, caso, sir, modo, n = a[1], a[2], float(a[3]), a[4], int(a[5])
F = int(a[6]) if len(a) > 6 else 60
S.EPS_CFO = float(a[7]) if len(a) > 7 else 0.12
pn = float(a[8]) if len(a) > 8 else 0.13
S.SI_CFO_HZ = float(a[9]) if len(a) > 9 else 3.0
ini = int(a[10]) if len(a) > 10 else 19
kdc = int(a[11]) if len(a) > 11 else 20
om = tuple(range(ini, F + 1)) if caso == "largo" else tuple(f for f in range(20, F + 1) if f % 2 == 1)
ok = tot = fal = 0; sc = []; pt = {}; fx = []
for s_ in range(n):
    rng = np.random.default_rng([880808, s_, 1 if lado == "gw" else 2, int(-sir), len(modo), F, int(1000*S.EPS_CFO), int(100*pn), int(S.SI_CFO_HZ), len(caso)])
    import os
    dcrx = float(os.environ['DCRX']) if os.environ.get('DCRX') else None
    o = S.correr(sir, dc_rx_db=dcrx, lado=lado, F=F, M=20, rng=rng, words=S.palabras(lado, F, rng), omitidas=om, adapt=False, pn_deg=pn,
                 seguir_dc=(modo == "dc"), sin_tono_hueco=(modo == "sin"), act_dc=1, k_dc=kdc)
    ok += o["ctl_ok"]; tot += o["ctl_tot"]; sc.append(o["sinr_ctl"]); fx += S.INFO["fallos_f"]; fal += S.INFO["falsas"]
    for f, v in S.INFO["ctl_por_trama"].items():
        pt.setdefault(f, []).append(v)
fs = sorted(pt); vals = [float(np.mean(pt[f])) for f in fs]
gap = [v for f, v in zip(fs, vals) if f >= ini + 1] if caso == "largo" else vals
import os
print(f"dcrx {os.environ.get('DCRX')} {lado} {caso} SIR {sir:+.0f} modo {modo} F {F} cfo {S.EPS_CFO} pn {pn} si_cfo {S.SI_CFO_HZ} kdc {kdc}: control {ok}/{tot} falsas {fal} "
      f"SINR_ctl {np.mean(sc):.1f} min_trama_hueco {min(gap):.1f} max {max(gap):.1f} primeras {[round(v,1) for v in vals[:6]]} ultimas {[round(v,1) for v in vals[-6:]]} fallos_f {sorted(set(fx))}", flush=True)

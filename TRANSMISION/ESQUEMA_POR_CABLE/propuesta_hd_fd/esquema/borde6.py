"""v6: el TX propio omite las tramas 30-33 (ceros) y se reanuda; deseado transmitiendo; SIR_in -27, CFO 0.12.
caso: no | ceros (TX habilitado) | deshab (TX deshabilitado, corte del tono con error ce) | deshab_sincorte.
uso: borde6.py lado caso n_sims [ce]"""
import sys, numpy as np, sim_fd6 as S
lado, caso, n = sys.argv[1], sys.argv[2], int(sys.argv[3])
ce = int(sys.argv[4]) if len(sys.argv) > 4 else 0
S.EPS_CFO = 0.12
om = (30, 31, 32, 33)
kw = {"no": {}, "ceros": {"omitidas": om}, "ceros_dc": {"omitidas": om, "seguir_dc": True}, "deshab": {"omitidas": om, "deshab": True, "corte_err": ce},
      "deshab_sincorte": {"omitidas": om, "deshab": True, "sin_corte": True}}[caso]
ok = tot = 0; sd = []; pt = {}; pd = {}; fx = []
for s in range(n):
    rng = np.random.default_rng(66600 + s + (100 if lado == "gw" else 0) + len(caso))
    o = S.correr(-27, lado=lado, F=60, M=20, rng=rng, words=S.palabras(lado, 60, rng), **kw)
    ok += o["ctl_ok"]; tot += o["ctl_tot"]; sd.append(o["sinr_dat"]); fx += S.INFO["fallos_f"]
    for f, v in S.INFO["ctl_por_trama"].items():
        pt.setdefault(f, []).append(v)
    for f, v in S.INFO["dat_por_trama"].items():
        pd.setdefault(f, []).append(v)
cerca = [round(float(np.mean(pt[f])), 1) for f in range(28, 37)]
lejos = np.mean([np.mean(pt[f]) for f in list(range(20, 26)) + list(range(42, 60))])
cd = [round(float(np.mean(pd[f])), 1) for f in range(28, 37)]
ld = np.mean([np.mean(pd[f]) for f in list(range(20, 26)) + list(range(42, 60))])
print(f"{lado} {caso} ce={ce}: control {ok}/{tot} fallos_f {fx} SINR_datos {np.mean(sd):.2f}; SINR_ctl por trama 28..36 {cerca} lejanas {lejos:.2f}; "
      f"SINR_datos por trama 28..36 {cd} lejanas {ld:.2f}", flush=True)

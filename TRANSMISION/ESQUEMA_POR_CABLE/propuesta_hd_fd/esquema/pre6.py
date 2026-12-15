"""v6: hallazgo E13 con CP 1/4: preambulo de hoy (sobre #252/#254) vs preambulo sin los bins de control.
Sin SIC, Delta 0, CFO 0, SIR_in -10, >= 308 palabras. uso: pre6.py lado hoy(1/0)"""
import sys, numpy as np, sim_fd6 as S, trama
lado, hoy = sys.argv[1], sys.argv[2] == "1"
trama.PRE_HOY = hoy
S.EPS_CFO = 0.0
rng = np.random.default_rng(808 + (1 if hoy else 0) + (10 if lado == "gw" else 0))
ok = tot = 0; sc = []; pt = []
while tot < 308:
    o = S.correr(-10, lado=lado, F=60, M=20, rng=rng, sic=False, adapt=False, words=S.palabras(lado, 60, rng))
    ok += o["ctl_ok"]; tot += o["ctl_tot"]; sc.append(o["sinr_ctl"])
print(f"{lado} preambulo {'de hoy (con #252/#254)' if hoy else 'v6 (sin bins de control)'} sin SIC Delta 0 CFO 0 SIR -10: control {ok}/{tot} SINR_ctl {np.mean(sc):.1f}", flush=True)

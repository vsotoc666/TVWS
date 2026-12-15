"""v6: variantes del tono (CFO 0.12, SIR_in -30, M=20). uso: tono6.py lado variante n_sims"""
import sys, numpy as np, sim_fd6 as S
lado, var, n = sys.argv[1], sys.argv[2], int(sys.argv[3])
S.EPS_CFO = 0.12
cfg = {"base": {"tono2": False}, "tono2": {}, "limpia": {"limpia": True},
       "dc_base": {"dc_rx_db": -20.0, "tono2": False}, "dc_tono2": {"dc_rx_db": -20.0}}[var]
rng = np.random.default_rng(31 + len(var) + (0 if lado == "gw" else 50))
ok = tot = 0; sc = []; sd = []
for _ in range(n):
    o = S.correr(-30, lado=lado, F=60, M=20, rng=rng, words=S.palabras(lado, 60, rng), **cfg)
    ok += o["ctl_ok"]; tot += o["ctl_tot"]; sc.append(o["sinr_ctl"]); sd.append(o["sinr_dat"])
print(f"{lado} {var:8s} SIR -30 CFO 0.12: control {ok}/{tot} SINR_ctl {np.mean(sc):.1f} datos {np.mean(sd):.1f}", flush=True)

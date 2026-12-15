"""Verificador 7: control con/sin SIC con semillas propias. uso: ctl7.py lado delta cfo sir sic nmin [geom] [salt]"""
import sys; sys.path.insert(0, "/tmp/claude-1000/s/890697729072/scratchpad/esquema")
import numpy as np, sim_fd6 as S
lado, de, eps, sir, sic, nmin = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), sys.argv[5] == "1", int(sys.argv[6])
S.GEOM = sys.argv[7] if len(sys.argv) > 7 else "gap_comun"
salt = int(sys.argv[8]) if len(sys.argv) > 8 else 0
S.EPS_CFO = eps
rng = np.random.default_rng([424242, salt, int(abs(sir)*10), de + 500, int(eps*100), 1 if lado == "gw" else 2, int(sic)])
ok = tot = fal = 0; sc = []; sd = []; fx = []
while tot < nmin:
    o = S.correr(sir, lado=lado, snr_db=39, delta=de, F=60, M=20, rng=rng, sic=sic, words=S.palabras(lado, 60, rng))
    ok += o["ctl_ok"]; tot += o["ctl_tot"]; fal += S.INFO["falsas"]; sc.append(o["sinr_ctl"]); sd.append(o["sinr_dat"]); fx += S.INFO["fallos_f"]
print(f"{lado} {'SIC' if sic else 'sinSIC'} {S.GEOM} Delta {de:+d} CFO {eps} SIR {sir:+.1f} salt {salt}: control {ok}/{tot} falsas {fal} "
      f"SINR_ctl {np.mean(sc):.1f} SINR_dat {np.mean(sd):.1f} rho {S.INFO['rho_db']:.1f} modo {S.INFO['modo_sic']} tramas_fallidas {sorted(set(fx))}", flush=True)

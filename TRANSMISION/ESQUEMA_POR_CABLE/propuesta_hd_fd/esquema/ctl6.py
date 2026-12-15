"""v6 (CP 1/4, trama FD de 13230 muestras con guarda comun): control in-band del deseado.
uso: ctl6.py lado delta cfo sir sic(1/0) min_palabras [geom]"""
import sys, numpy as np, sim_fd6 as S
lado, de, eps, sir, sic, nmin = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), sys.argv[5] == "1", int(sys.argv[6])
S.GEOM = sys.argv[7] if len(sys.argv) > 7 else "gap_comun"
S.EPS_CFO = eps
rng = np.random.default_rng(int(abs(sir) * 10 + de + 1000 * eps) + (7 if lado == "gw" else 13) + (0 if sic else 500))
ok = tot = fal = 0; sc = []; sd = []; rh = []; fx = []
while tot < nmin:
    F = 60
    o = S.correr(sir, lado=lado, snr_db=39, delta=de, F=F, M=20, rng=rng, sic=sic, words=S.palabras(lado, F, rng))
    ok += o["ctl_ok"]; tot += o["ctl_tot"]; fal += S.INFO["falsas"]; sc.append(o["sinr_ctl"]); sd.append(o["sinr_dat"])
    rh.append(S.INFO["rho_db"]); fx += S.INFO["fallos_f"]
print(f"{lado} {'SIC' if sic else 'sinSIC'} {S.GEOM} Delta {de:+d} CFO {eps} SIR_in {sir:+.1f}: control {ok}/{tot} fallos {tot-ok} "
      f"falsas {fal} SINR_ctl {np.mean(sc):.1f} SINR_datos {np.mean(sd):.1f} rho {np.mean(rh):.1f} modo {S.INFO['modo_sic']} tramas_fallidas {sorted(set(fx))}", flush=True)

"""v6: SINR de datos con y sin SIC (modelo de la seccion 9.4), M=20, CFO 0.12, Delta 0. uso: sirhi7.py lado snr"""
import sys, numpy as np, sim_fd6 as S
lado, snr = sys.argv[1], float(sys.argv[2])
S.EPS_CFO = 0.12
for sir in (40, 30, 20, 10, 0, -10, -20, -30, -40):
    v, vn, rh, md = [], [], [], []
    for r in range(3):
        v.append(S.correr(sir, lado=lado, snr_db=snr, rng=np.random.default_rng(100 + r), F=26, M=20)["sinr_dat"])
        rh.append(S.INFO["rho_db"]); md.append(S.INFO["modo_sic"])
        vn.append(S.correr(sir, lado=lado, snr_db=snr, rng=np.random.default_rng(100 + r), F=26, M=20, sic=False, adapt=False)["sinr_dat"])
    print(f"{lado} SNR {snr:.0f} SIR_in {sir:+4d}: SIC adapt {np.mean(v):5.1f} | sin SIC {np.mean(vn):5.1f} | rho {np.mean(rh):5.1f} dB modo {md[0]}", flush=True)

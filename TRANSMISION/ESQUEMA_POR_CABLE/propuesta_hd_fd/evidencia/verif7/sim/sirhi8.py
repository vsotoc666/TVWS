import sys; sys.path.insert(0, "/tmp/claude-1000/s/890697729072/scratchpad/esquema")
import numpy as np, sim_fd6 as S
lado, snr = sys.argv[1], float(sys.argv[2]); S.EPS_CFO = 0.12
for sir in [float(x) for x in sys.argv[3:]]:
    v, vn, rh, md = [], [], [], []
    for r in range(3):
        v.append(S.correr(sir, lado=lado, snr_db=snr, rng=np.random.default_rng([777, r, int(sir)+100]), F=26, M=20)["sinr_dat"]); rh.append(S.INFO["rho_db"]); md.append(S.INFO["modo_sic"])
        vn.append(S.correr(sir, lado=lado, snr_db=snr, rng=np.random.default_rng([777, r, int(sir)+100]), F=26, M=20, sic=False, adapt=False)["sinr_dat"])
    print(f"{lado} SNR {snr:.0f} SIR {sir:+5.1f}: SIC {np.mean(v):5.1f} sin {np.mean(vn):5.1f} rho {np.mean(rh):5.1f} (min {min(rh):.1f} max {max(rh):.1f}) modos {md}", flush=True)

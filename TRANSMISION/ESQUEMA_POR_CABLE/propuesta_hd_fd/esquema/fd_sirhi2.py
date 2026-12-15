import sys, numpy as np, sim_fd
from sim_fd import correr
snr = float(sys.argv[1]); var = sys.argv[2]
cfg = {"m6d": dict(M=6, F=10, solo_datos=True), "m6ds": dict(M=6, F=10, solo_datos=True, shrink=True),
       "m20ds": dict(M=20, F=24, solo_datos=True, shrink=True), "m2ds": dict(M=2, F=6, solo_datos=True, shrink=True)}[var]
for sir in (40, 30, 20, 10, 0, -20, -40):
    v = []
    for r in range(2):
        o = correr(sir, snr_db=snr, rng=np.random.default_rng(100 + r), **cfg)
        v.append(o["sinr_dat"])
    print(f"SNR {snr:.0f} {var:6s} SIR_in {sir:+4d}: SINR datos {np.mean(v):5.1f}  p_si_est {sim_fd.INFO.get('p_si_est', float('nan')):.2e}", flush=True)

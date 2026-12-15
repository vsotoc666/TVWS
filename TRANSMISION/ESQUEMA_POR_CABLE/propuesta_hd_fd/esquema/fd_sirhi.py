"""H2: SIC con SI debil. SINR datos del UL (SNR fija) vs SIR_in, variantes de estimador."""
import sys, numpy as np, sim_fd
from sim_fd import correr
snr = float(sys.argv[1]); var = sys.argv[2]
cfg = {"nosic": dict(sic=False, M=6, F=10), "m6": dict(M=6, F=10), "m6s": dict(M=6, F=10, shrink=True),
       "m2": dict(M=2, F=6), "m20s": dict(M=20, F=24, shrink=True), "m20": dict(M=20, F=24)}[var]
for sir in (40, 30, 20, 10, 0, -20, -40):
    v = []
    for r in range(2):
        o = correr(sir, snr_db=snr, rng=np.random.default_rng(100 + r), **cfg)
        v.append(o["sinr_dat"])
    print(f"SNR {snr:.0f} {var:6s} SIR_in {sir:+4d}: SINR datos {np.mean(v):5.1f}  p_si_est {sim_fd.INFO.get('p_si_est', float('nan')):.2e}", flush=True)

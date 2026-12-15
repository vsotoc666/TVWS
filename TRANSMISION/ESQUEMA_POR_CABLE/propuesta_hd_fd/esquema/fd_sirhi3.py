import sys, numpy as np, sim_fd
from sim_fd import correr
snr = float(sys.argv[1]); M = int(sys.argv[2])
for sir in (40, 30, 25, 20, 10, 0, -20, -40):
    v = []; vn = []
    for r in range(2):
        o = correr(sir, snr_db=snr, rng=np.random.default_rng(100 + r), M=M, F=M + 4, adapt=True, solo_datos=True)
        v.append(o["sinr_dat"])
        vn.append(correr(sir, snr_db=snr, rng=np.random.default_rng(100 + r), M=M, F=M + 4, sic=False)["sinr_dat"])
    print(f"SNR {snr:.0f} M {M:2d} SIR_in {sir:+4d}: SIC adapt {np.mean(v):5.1f} | sin SIC {np.mean(vn):5.1f} | rho {sim_fd.INFO['rho_db']:5.1f} dB modo {sim_fd.INFO['modo_sic']}", flush=True)

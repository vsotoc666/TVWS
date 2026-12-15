import sys, numpy as np, sim_fd
from sim_fd import correr
snr = float(sys.argv[1]); M = int(sys.argv[2]); ksim = float(sys.argv[3])
for sir in (10, 0, -10, -20, -30, -40):
    v = []
    for r in range(2):
        o = correr(sir, snr_db=snr, rng=np.random.default_rng(100 + r), M=M, F=M + 4, adapt=True, solo_datos=True, k_sim=ksim)
        v.append(o["sinr_dat"])
    print(f"SNR {snr:.0f} M {M:2d} k_sim {10*np.log10(ksim):.0f} dB SIR_in {sir:+4d}: SIC adapt {np.mean(v):5.1f} modo {sim_fd.INFO['modo_sic']}", flush=True)

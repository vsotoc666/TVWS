"""Profundidad de SIC (v3: estimacion solo sobre datos propios, SIC adaptativa, tono con CPE), M=20, CFO 0.12."""
import sys, numpy as np, sim_fd
from sim_fd import correr
sim_fd.EPS_CFO = 0.12
kw = dict(M=20, F=24, adapt=True, solo_datos=True)
for de in [int(x) for x in sys.argv[1:]]:
    a = correr(-40, snr_db=80, rng=np.random.default_rng(7), sic=False, delta=de, M=20, F=24)
    b = correr(-40, snr_db=80, rng=np.random.default_rng(7), delta=de, **kw)
    print(f"Delta {de:+4d}: profundidad SIC datos {b['sinr_dat'] - a['sinr_dat']:5.1f} dB, control {b['sinr_ctl'] - a['sinr_ctl']:5.1f} dB", flush=True)

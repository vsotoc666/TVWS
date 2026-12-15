"""v6: profundidad de SIC (SIR_in -40, sin ruido, CFO 0.12, M=20, todos los bins). uso: prof6.py lado delta..."""
import sys, numpy as np, sim_fd6 as S
S.EPS_CFO = 0.12
lado = sys.argv[1]
for de in [int(x) for x in sys.argv[2:]]:
    a = S.correr(-40, lado=lado, snr_db=80, rng=np.random.default_rng(7), sic=False, adapt=False, delta=de, F=26)
    b = S.correr(-40, lado=lado, snr_db=80, rng=np.random.default_rng(7), delta=de, F=26)
    print(f"{lado} Delta {de:+4d}: profundidad SIC datos {b['sinr_dat'] - a['sinr_dat']:5.1f} dB, control {b['sinr_ctl'] - a['sinr_ctl']:5.1f} dB ({S.INFO['modo_sic']})", flush=True)

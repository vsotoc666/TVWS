import sys; sys.path.insert(0, "/tmp/claude-1000/s/890697729072/scratchpad/esquema")
import numpy as np, sim_fd6 as S
S.EPS_CFO = 0.12; lado = sys.argv[1]
for sd in (11, 12):
  for de in [int(x) for x in sys.argv[2:]]:
    a = S.correr(-40, lado=lado, snr_db=80, rng=np.random.default_rng(sd), sic=False, adapt=False, delta=de, F=26)
    b = S.correr(-40, lado=lado, snr_db=80, rng=np.random.default_rng(sd), delta=de, F=26)
    print(f"{lado} seed {sd} Delta {de:+4d}: prof datos {b['sinr_dat']-a['sinr_dat']:5.1f} ctl {b['sinr_ctl']-a['sinr_ctl']:5.1f} ({S.INFO['modo_sic']})", flush=True)

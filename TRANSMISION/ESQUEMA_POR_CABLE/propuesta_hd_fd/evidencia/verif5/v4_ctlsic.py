import sys, numpy as np, time
sys.path.insert(0,'/tmp/claude-1000/s/890697729072/scratchpad/esquema'); sys.path.insert(0,'/home/victors/Desktop/VRI/TVWS')
lado, de, eps, sir, M, nmin = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6])
import sim_fd, sim_fd_cli
mod = sim_fd if lado == "gw" else sim_fd_cli
mod.EPS_CFO = eps
from SDR.inband_control import InbandPacketBuilder as B
rng = np.random.default_rng(777 + int(abs(sir)) + abs(de) + M)
ok = tot = 0; t0=time.time()
while tot < nmin:
    F = M + 20
    if lado == "gw": w = [B.build_format_c(2, 0, -60, rng.uniform(0, 40)) for _ in range(F + 1)]
    else: w = [B.build_format_b(int(rng.integers(4)), int(rng.integers(38)), int(rng.integers(3)), 0, 0) for _ in range(F + 1)]
    o = mod.correr(sir, snr_db=39, rng=rng, F=F, words_ul=w, sic=True, delta=de, adapt=True, solo_datos=True, M=M)
    ok += o["ctl_ok"]; tot += o["ctl_tot"]
print(f"{lado} SIC M={M} Delta {de:+d} CFO {eps} SIR {sir:+.0f}: {ok}/{tot} ({time.time()-t0:.0f}s) modo {mod.INFO.get('modo_sic')}", flush=True)

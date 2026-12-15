"""Item 2/7: variantes de estimacion del tono en el lado Cliente (control DL con SIC), M=20."""
import sys; sys.path.insert(0,"/tmp/claude-1000/s/890697729072/scratchpad/esquema"); sys.path.insert(0,"/home/victors/Desktop/VRI/TVWS")
import sys, numpy as np
lado, var, sir, eps = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
import sim_fd, sim_fd_cli
mod = sim_fd if lado == "gw" else sim_fd_cli
mod.EPS_CFO = eps
from SDR.inband_control import InbandPacketBuilder as B
cfg = {"base": {}, "tono2": {"tono2": True}, "limpia": {"limpia": True},
       "dc_base": {"dc_rx_db": -20.0}, "dc_tono2": {"dc_rx_db": -20.0, "tono2": True}}[var]
rng = np.random.default_rng(int(abs(sir)) + 4040 + len(var))
ok = tot = 0; sc = []; sd = []
for _ in range(int(sys.argv[5]) if len(sys.argv) > 5 else 3):
    F = 60
    if lado == "gw":
        w = [B.build_format_c(2, 0, -60, rng.uniform(0, 40)) for _ in range(F + 1)]
    else:
        w = [B.build_format_b(int(rng.integers(4)), int(rng.integers(38)), int(rng.integers(3)), 0, 0) for _ in range(F + 1)]
    o = mod.correr(sir, snr_db=39, rng=rng, F=F, M=20, words_ul=w, adapt=True, **cfg)
    ok += o["ctl_ok"]; tot += o["ctl_tot"]; sc.append(o["sinr_ctl"]); sd.append(o["sinr_dat"])
print(f"{lado} {var:8s} SIR {sir:+.0f} CFO {eps}: control {ok}/{tot} SINR_ctl {np.mean(sc):.1f} datos {np.mean(sd):.1f}", flush=True)

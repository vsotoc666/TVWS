"""H4: control con SIC adapt, >= 299 palabras por punto, esquinas de Delta y CFO. lado gw (UL en el Gateway) o cli (DL en el Cliente)."""
import sys, numpy as np
lado, de, eps, sir = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4])
import sim_fd, sim_fd_cli
mod = sim_fd if lado == "gw" else sim_fd_cli
mod.EPS_CFO = eps
from SDR.inband_control import InbandPacketBuilder as B
rng = np.random.default_rng(int(abs(sir) * 10 + de + 1000 * eps))
ok = tot = 0; sc = []
while tot < 308:
    F = 20
    if lado == "gw":
        w = [B.build_format_c(2, 0, -60, rng.uniform(0, 40)) for _ in range(F + 1)]
    else:
        w = [B.build_format_b(int(rng.integers(4)), int(rng.integers(38)), int(rng.integers(3)), 0, 0) for _ in range(F + 1)]
    o = mod.correr(sir, snr_db=39, rng=rng, F=F, words_ul=w, sic=True, delta=de, adapt=True, solo_datos=True, M=6)
    ok += o["ctl_ok"]; tot += o["ctl_tot"]; sc.append(o["sinr_ctl"])
print(f"{lado} con SIC adapt Delta {de:+d} CFO {eps} SIR_in {sir:+.0f}: control OK {ok}/{tot}  SINR_ctl {np.mean(sc):.1f} dB", flush=True)

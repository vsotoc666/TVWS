"""v5: control in-band con SIC (M=20, todos los bins propios, SIC adaptativa, tono de 2 componentes), >= 600 palabras."""
import sys, numpy as np
lado, de, eps, sir = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4])
import sim_fd, sim_fd_cli
mod = sim_fd if lado == "gw" else sim_fd_cli
mod.EPS_CFO = eps
from SDR.inband_control import InbandPacketBuilder as B
rng = np.random.default_rng(int(abs(sir) * 10 + de + 1000 * eps) + 99)
ok = tot = 0; sc = []
while tot < 600:
    F = 60
    if lado == "gw":
        w = [B.build_format_c(2, 0, -60, rng.uniform(0, 40)) for _ in range(F + 1)]
    else:
        w = [B.build_format_b(int(rng.integers(4)), int(rng.integers(38)), int(rng.integers(3)), 0, 0) for _ in range(F + 1)]
    o = mod.correr(sir, snr_db=39, rng=rng, F=F, M=20, words_ul=w, delta=de, adapt=True, tono2=True)
    ok += o["ctl_ok"]; tot += o["ctl_tot"]; sc.append(o["sinr_ctl"])
print(f"{lado} SIC M20 v5 Delta {de:+d} CFO {eps} SIR_in {sir:+.0f}: control {ok}/{tot} fallos {tot-ok} SINR_ctl {np.mean(sc):.1f}", flush=True)

"""v5: TX propio que se detiene (4 tramas en ceros, TX habilitado) y se reanuda; control y datos del deseado."""
import sys, numpy as np
lado, sir, omit = sys.argv[1], float(sys.argv[2]), sys.argv[3] == "si"
import sim_fd, sim_fd_cli
mod = sim_fd if lado == "gw" else sim_fd_cli
mod.EPS_CFO = 0.12
from SDR.inband_control import InbandPacketBuilder as B
rng = np.random.default_rng(int(abs(sir)) + (5 if omit else 0) + (100 if lado == "gw" else 0))
ok = tot = 0; sc = []; sd = []
for _ in range(8):
    F = 60
    if lado == "gw":
        w = [B.build_format_c(2, 0, -60, rng.uniform(0, 40)) for _ in range(F + 1)]
    else:
        w = [B.build_format_b(int(rng.integers(4)), int(rng.integers(38)), int(rng.integers(3)), 0, 0) for _ in range(F + 1)]
    o = mod.correr(sir, snr_db=39, rng=rng, F=F, M=20, words_ul=w, adapt=True, tono2=True,
                   omitidas=(30, 31, 32, 33) if omit else ())
    ok += o["ctl_ok"]; tot += o["ctl_tot"]; sc.append(o["sinr_ctl"]); sd.append(o["sinr_dat"])
print(f"{lado} SIR {sir:+.0f} CFO 0.12 omitidas={'30-33' if omit else 'no'}: control {ok}/{tot} SINR_ctl {np.mean(sc):.1f} SINR_datos {np.mean(sd):.1f}", flush=True)

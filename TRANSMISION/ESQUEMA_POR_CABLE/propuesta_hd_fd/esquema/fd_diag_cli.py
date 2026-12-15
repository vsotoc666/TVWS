import sys, numpy as np, sim_fd_cli as m
caso = sys.argv[1]
src_leak = m.tx_impar
if caso == "sinfuga":
    m.tx_impar = lambda x, rng, **kw: src_leak(x, rng, **{**kw, "leak_dbc": None})
m.EPS_CFO = 0.0 if caso == "cfo0" else 0.12
src = open("sim_fd_cli.py").read()
from SDR.inband_control import InbandPacketBuilder as B
rng = np.random.default_rng(9)
ok = tot = 0; sc = []
while tot < 84:
    F = 20
    w = [B.build_format_b(int(rng.integers(4)), int(rng.integers(38)), int(rng.integers(3)), 0, 0) for _ in range(F + 1)]
    o = m.correr(-30, snr_db=39, rng=rng, F=F, words_ul=w, sic=True, adapt=True, solo_datos=True, M=6)
    ok += o["ctl_ok"]; tot += o["ctl_tot"]; sc.append(o["sinr_ctl"])
print(caso, f"cli SIC SIR -30: {ok}/{tot} SINR_ctl {np.mean(sc):.1f} datos {o['sinr_dat']:.1f}")

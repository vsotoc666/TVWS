import sys, numpy as np, sim_fd
from sim_fd import correr
from SDR.inband_control import InbandPacketBuilder
de, eps = int(sys.argv[1]), float(sys.argv[2])
sim_fd.EPS_CFO = eps
rng = np.random.default_rng(11)
for s in (0, -5, -10):
    ok = tot = 0
    for _ in range(4):
        F = 20
        w = [InbandPacketBuilder.build_format_c(2, 0, -60, rng.uniform(0, 40)) for _ in range(F + 1)]
        o = correr(s, snr_db=39, rng=rng, F=F, words_ul=w, sic=False, delta=de)
        ok += o["ctl_ok"]; tot += o["ctl_tot"]
    print(f"sin SIC Delta {de:+d} eps {eps}: SIR_in {s:4d} control OK {ok}/{tot} SINR_ctl {o['sinr_ctl']:.1f}", flush=True)

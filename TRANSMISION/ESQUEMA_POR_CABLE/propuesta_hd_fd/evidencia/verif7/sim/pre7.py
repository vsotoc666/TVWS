import sys; sys.path.insert(0, "/tmp/claude-1000/s/890697729072/scratchpad/esquema")
import numpy as np, sim_fd6 as S, trama
lado, hoy = sys.argv[1], sys.argv[2] == "1"
trama.PRE_HOY = hoy; S.EPS_CFO = 0.0
rng = np.random.default_rng([5150, 1 if hoy else 0, 1 if lado == "gw" else 2])
ok = tot = 0; sc = []
while tot < 300:
    o = S.correr(-10, lado=lado, F=60, M=20, rng=rng, sic=False, adapt=False, words=S.palabras(lado, 60, rng))
    ok += o["ctl_ok"]; tot += o["ctl_tot"]; sc.append(o["sinr_ctl"])
print(f"{lado} pre_hoy={hoy}: control {ok}/{tot} SINR_ctl {np.mean(sc):.1f}", flush=True)

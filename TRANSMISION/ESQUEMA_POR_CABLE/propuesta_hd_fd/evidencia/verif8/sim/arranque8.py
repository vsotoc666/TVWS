"""Verificador 8: transitorio de arranque de la red del bin DC (hueco que empieza en una trama evaluada).
uso: arranque8.py lado sir modo n ini [F]"""
import sys; sys.path.insert(0, "/tmp/claude-1000/s/890697729072/scratchpad/esquema")
import numpy as np, sim8 as S
lado, sir, modo, n, ini = sys.argv[1], float(sys.argv[2]), sys.argv[3], int(sys.argv[4]), int(sys.argv[5])
F = int(sys.argv[6]) if len(sys.argv) > 6 else 60
S.EPS_CFO = 0.12
om = tuple(range(ini, F + 1)); ok = tot = 0; pt = {}; fx = []
for s_ in range(n):
    rng = np.random.default_rng([990099, s_, 1 if lado == "gw" else 2, int(-sir), len(modo), ini])
    o = S.correr(sir, lado=lado, F=F, M=20, rng=rng, words=S.palabras(lado, F, rng), omitidas=om, adapt=False,
                 seguir_dc=(modo == "dc"), sin_tono_hueco=(modo == "sin"), act_dc=1)
    ok += o["ctl_ok"]; tot += o["ctl_tot"]; fx += S.INFO["fallos_f"]
    for f, v in S.INFO["ctl_por_trama"].items():
        pt.setdefault(f, []).append(v)
fr = range(ini - 3, ini + 4)
print(f"{lado} SIR {sir:+.0f} modo {modo} hueco desde {ini}: control {ok}/{tot}; SINR_ctl por trama " +
      " ".join(f"{f}:{np.mean(pt[f]):.1f}(min {np.min(pt[f]):.1f})" for f in fr) + f"; fallos_f {sorted(fx)}", flush=True)

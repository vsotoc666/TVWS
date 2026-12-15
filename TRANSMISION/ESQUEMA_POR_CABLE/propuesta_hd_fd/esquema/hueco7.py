"""v7: hueco propio largo (bloqueante de la ronda 7) y fase HD de arranque.
caso: largo (propio en ceros desde la trama ini hasta el final) | hd (propio solo en tramas pares desde 20)
modo: sin (tono sin restar en el hueco) | hold (v6: ultima CPE) | dc (seguimiento por el bin DC, act_dc)
uso: hueco7.py lado caso sir modo n_sims [act_dc] [ini]"""
import sys, numpy as np, sim_fd6 as S
lado, caso, sir, modo, n = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4], int(sys.argv[5])
act = int(sys.argv[6]) if len(sys.argv) > 6 else 1
ini = int(sys.argv[7]) if len(sys.argv) > 7 else 19
S.EPS_CFO = 0.12
F = 60
om = tuple(range(ini, F + 1)) if caso == "largo" else tuple(f for f in range(20, F + 1) if f % 2 == 1)
ok = tot = 0; sc = []; pt = {}; fx = []
for s_ in range(n):
    rng = np.random.default_rng([7707, s_, 1 if lado == "gw" else 2, int(-sir), len(modo), act, len(caso)])
    kw = dict(omitidas=om, adapt=False)
    o = S.correr(sir, lado=lado, F=F, M=20, rng=rng, words=S.palabras(lado, F, rng), seguir_dc=(modo == "dc"), sin_tono_hueco=(modo == "sin"), act_dc=act, **kw)
    ok += o["ctl_ok"]; tot += o["ctl_tot"]; sc.append(o["sinr_ctl"]); fx += S.INFO["fallos_f"]
    for f, v in S.INFO["ctl_por_trama"].items():
        pt.setdefault(f, []).append(v)
m = lambda a, b: [round(float(np.mean(pt[f])), 1) for f in range(a, b)]
print(f"{lado} {caso} SIR {sir:+.0f} modo {modo} act {act}: control {ok}/{tot} SINR_ctl {np.mean(sc):.1f} fallos_f {sorted(set(fx))} "
      f"ctl 20..25 {m(20,26)} 40..45 {m(40,46)} 54..59 {m(54,60)}", flush=True)

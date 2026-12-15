"""Verificador 7: fase HD de arranque con el TX habilitado en ceros. Tramas propias 20..60 en ceros (solo fuga),
deseado transmitiendo; se evalua el control del deseado con y sin restar el tono. uso: hdfase.py lado sir sic n"""
import sys; sys.path.insert(0, "/tmp/claude-1000/s/890697729072/scratchpad/esquema")
import numpy as np, sim_fd6 as S
lado, sir, sic, n = sys.argv[1], float(sys.argv[2]), sys.argv[3] == "1", int(sys.argv[4])
S.EPS_CFO = 0.12; om = tuple(range(int(sys.argv[5]) if len(sys.argv) > 5 else 20, 61)); ok = tot = 0; sc = []; sd = []; fx = []; pt = {}
for s in range(n):
    rng = np.random.default_rng([3131, s, 1 if lado == "gw" else 2, int(sic), int(-sir)])
    o = S.correr(sir, lado=lado, F=60, M=20, rng=rng, sic=sic, adapt=False, words=S.palabras(lado, 60, rng), omitidas=om)
    ok += o["ctl_ok"]; tot += o["ctl_tot"]; sc.append(o["sinr_ctl"]); sd.append(o["sinr_dat"]); fx += S.INFO["fallos_f"]
    [pt.setdefault(f, []).append(v) for f, v in S.INFO["ctl_por_trama"].items()]
print(f"{lado} fase HD (propio en ceros, fuga -32 dBc) SIR_in {sir:+.0f} {'tono restado' if sic else 'sin restar'}: control {ok}/{tot} SINR_ctl {np.mean(sc):.1f} SINR_dat {np.mean(sd):.1f} fallos_f {sorted(set(fx))} ctl 20..24 {[round(float(np.mean(pt[f])),1) for f in range(20,25)]} ctl 40..44 {[round(float(np.mean(pt[f])),1) for f in range(40,45)]}", flush=True)

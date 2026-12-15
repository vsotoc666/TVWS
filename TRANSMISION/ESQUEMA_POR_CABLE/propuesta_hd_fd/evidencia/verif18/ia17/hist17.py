"""v16 (R16-14): histeresis de la eleccion de modo de SIC. Metodo de verif16/sic/histeresis16v.py (cada semilla = una ventana
de decision con los dos modos sobre las mismas muestras), con ventanas nuevas (semillas 17160) y el SINR medido en PILOTOS.
Reglas: H dB de histeresis, promedio de A ventanas. Punto fijo: 1000 VS1. Barrido lento: 1 dB por VS1, +40 -> -10 -> +40."""
import json, sys, numpy as np
L = lambda v: 10 * np.log10(np.mean(10 ** (np.array(v) / 10)))
W = {}; D = {}
import os
for l in open("logs/modo.jsonl").readlines() + (open("logs/modo2.jsonl").readlines() if os.path.exists("logs/modo2.jsonl") else []):
    if not l.startswith("{"): continue
    r = json.loads(l); fs = [f for f in r["res"] if 20 <= int(f) < 40]; k = (r["lado"], r["cfo"], r["sir"])
    cat = lambda Q, v: Q.setdefault(k, {}).__setitem__(r["modo"], np.concatenate([Q.get(k, {}).get(r["modo"], np.array([])), v]))
    cat(W, np.array([-L([r["res"][f][s] for f in fs]) for s in range(r["n"])]))   # SINR en pilotos (+cte)
    cat(D, np.array([-L([-r["dat"][f][s] for f in fs]) for s in range(r["n"])]))
rng = np.random.default_rng(17161)
def corre(seq, H, A, modo):
    """seq: lista de claves; devuelve cambios y SINR de datos del modo elegido (aplicado a la ventana siguiente)."""
    h, camb, out = [], [], []
    for i, k in enumerate(seq):
        j = rng.integers(len(W[k]["off"])); h.append(W[k]["cpe_simbolo"][j] - W[k]["off"][j]); d = np.mean(h[-A:])
        out.append(D[k][modo][j])
        if modo == "cpe_simbolo" and d <= -H: modo = "off"; camb.append(i)
        elif modo == "off" and d >= H: modo = "cpe_simbolo"; camb.append(i)
    return camb, out
R = [(1, 1), (2, 1), (1, 2), (2, 2)]
print("SINR de datos por modo y cambios en 1000 VS1 (reglas H/A: " + ", ".join(f"{h}/{a}" for h, a in R) + ")")
for k in sorted(W):
    if not 22 <= k[2] <= 34: continue
    a, b = D[k]["cpe_simbolo"], D[k]["off"]; c = [len(corre([k] * 1000, h, n, "cpe_simbolo")[0]) for h, n in R]
    print(f"{k[0]:3s} CFO {k[1]:5.0f} SIR {k[2]:+3.0f} | cpe {a.mean():5.1f} [{a.min():5.1f},{a.max():5.1f}] off {b.mean():5.1f} | dif pilotos {np.mean(W[k]['cpe_simbolo']-W[k]['off']):+5.2f} (sd {np.std(W[k]['cpe_simbolo']-W[k]['off']):.2f}) | cambios " + " ".join(f"{x:4d}" for x in c))
print("\nbarrido lento (200 repeticiones): cambios por cruce, media [max]; fraccion de cruces con > 1 cambio; perdida max contra el mejor modo (dB)")
for lado in ("gw", "cli"):
    for cfo in sorted({k[1] for k in W}):
        sirs = np.array(sorted(k[2] for k in W if k[0] == lado and k[1] == cfo))
        baja = [(lado, cfo, sirs[np.argmin(abs(sirs - s))]) for s in range(40, -11, -1)]; sube = baja[::-1]
        t = []
        for h, n in R:
            x = []; per = 0
            for _ in range(200):
                for seq, m0 in ((baja, "off"), (sube, "cpe_simbolo")):
                    c, o = corre(seq, h, n, m0); x.append(len(c))
                    per = max(per, max(max(D[k]["cpe_simbolo"].mean(), D[k]["off"].mean()) - v for k, v in zip(seq, o)))
            t.append(f"{h}/{n}: {np.mean(x):4.2f} [{max(x)}] >1: {np.mean(np.array(x) > 1):4.2f} perd {per:3.1f}")
        print(f"{lado:3s} CFO {cfo:5.0f} | " + " | ".join(t))

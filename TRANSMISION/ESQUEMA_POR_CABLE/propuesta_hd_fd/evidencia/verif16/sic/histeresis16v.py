"""verif16: eleccion de modo de R15-3 (mayor SINR medido, cambia solo si el otro gana por >= 1 dB) sobre las ventanas
simuladas (cada semilla = una ventana de decision, pares cpe_simbolo / off con las mismas muestras). Remuestrea las ventanas
para 1000 VS1 seguidas por punto y cuenta cambios de modo. Tambien un barrido lento de SIR_in (+1 dB por VS1)."""
import json, sys, numpy as np
rows = [json.loads(l) for l in open(sys.argv[1]) if l.startswith("{")]
pt = {}
for r in rows:
    k = (r["lado"], r["sir"], r["cfo"], r["op"].get("cpet", "0"))
    pt.setdefault(k, {})[r["modo"]] = r["dat_seeds"]
rng = np.random.default_rng(16992)
H = 1.0
print("lado  SIR   CFO cpet | CPE-simbolo (media, rango) | apagada | dif media (sd) | modo elegido | cambios/1000 VS1 | SINR resultante")
res = {}
for k in sorted(pt):
    d = pt[k]
    if "cpe_simbolo" not in d or "off" not in d: continue
    a, b = np.array(d["cpe_simbolo"]), np.array(d["off"]); dif = a - b
    modo = "cpe"; cambios = 0; out = []
    for i in range(1000):
        j = rng.integers(len(a)); va, vb = a[j], b[j]
        if modo == "cpe" and vb - va >= H: modo = "off"; cambios += 1
        elif modo == "off" and va - vb >= H: modo = "cpe"; cambios += 1
        out.append(va if modo == "cpe" else vb)
    res[k] = (a, b)
    print(f"{k[0]:3s} {k[1]:+5.0f} {k[2]:5.0f} {k[3]:>4s} | {a.mean():5.1f} [{a.min():5.1f},{a.max():5.1f}] | {b.mean():5.1f} | {dif.mean():+5.2f} ({dif.std():.2f}) | "
          f"{'cpe' if np.mean(out) and modo=='cpe' else modo:3s} | {cambios:4d} | {np.mean(out):5.1f} (min {np.min(out):5.1f})")
# barrido lento: SIR_in +40 -> -10 -> +40 en pasos de la grilla, 3 VS1 por punto
for lado in ("gw", "cli"):
    for cfo in sorted({k[2] for k in res}):
        sirs = sorted({k[1] for k in res if k[0] == lado and k[2] == cfo and k[3] == "1"})
        if not sirs: continue
        seq = sirs[::-1] + sirs
        modo = "cpe"; cambios = 0; hist = []
        for s in seq:
            a, b = res[(lado, s, cfo, "1")]
            for _ in range(3):
                j = rng.integers(len(a)); va, vb = a[j], b[j]
                if modo == "cpe" and vb - va >= H: modo = "off"; cambios += 1
                elif modo == "off" and va - vb >= H: modo = "cpe"; cambios += 1
                hist.append(modo)
        print(f"barrido lento {lado} CFO {cfo:5.0f}: {cambios} cambios en {len(seq)*3} VS1 (ida y vuelta)")

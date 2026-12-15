"""R12-3: regla de accion sobre el canal activo A con p_A por VS1 (muestras de pa13.py, iid).
Variante 2 de 3. Regla: p_A >= 0.95 -> D1 inmediato. 'No libre' = p_A >= 0.20. D1 si hay 3 VS1 seguidas no libres, o si 4 de las ultimas 10 VS1 son no libres.
Tras una VS1 no libre se pide una VS1 extra en el ciclo siguiente (hasta 2 extra seguidas); las VS1 normales van cada 35 ciclos (~150 ms).
Reporta: fraccion de corridas con D1 y percentiles del tiempo hasta D1 (ms) desde la 1.a VS1 con el primario."""
import sys, glob, numpy as np
CIC = 4.30664; PER = 35
def corre(p, rng, tmax=10000.0):
    t = 0.0; hist = []; seg = 0; extra = 0
    while t < tmax:
        x = p[rng.integers(len(p))]
        if x >= 0.95: return t
        nl = x >= 0.20
        hist.append(nl); hist = hist[-10:]
        seg = seg + 1 if nl else 0
        if sum(hist[-3:]) >= 2 and (seg >= 1) or sum(hist) >= 4: return t
        if nl and extra < 2: t += CIC; extra += 1
        else: t += PER * CIC; extra = 0
    return None
rng = np.random.default_rng(5)
for f in sorted(glob.glob("logs/pA_*.npy")):
    p = np.load(f); ts = [corre(p, rng) for _ in range(4000)]
    ok = [x for x in ts if x is not None]
    if ok: print(f"{f[8:-4]:32s} D1 {len(ok)/len(ts):.3f}  t50 {np.percentile(ok,50):7.1f} ms  t99 {np.percentile(ok,99):7.1f} ms  max {max(ok):7.1f} ms")
    else: print(f"{f[8:-4]:32s} D1 0 en 10 s")

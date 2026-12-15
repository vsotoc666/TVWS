"""verif13: regla R12-3 (implementacion propia, desde el texto de §9.2). p_A iid por VS1 desde pa/*.npy.
VS1 normal cada 35 ciclos; tras una VS1 no libre (fuera de una confirmacion en curso) se piden 2 VS1 extra en los 2 ciclos siguientes
(T_extra = 1 ciclo en HD; en FD la extra via extension: 1a a +4 ciclos, 2a a +1 ciclo mas, ver t13.py).
D1 si: p>=0.95 en cualquier VS1; o >=2 no libres entre la VS1 que abre la confirmacion y sus 2 extra; o >=4 no libres en las ultimas 10 VS1 (con extras)."""
import glob, numpy as np
CIC = 4.30664
def corre(p, g, extra_dt, tmax=10000.0):
    t = 0.0; hist = []
    while t < tmax:
        x = p[g.integers(len(p))]
        if x >= 0.95: return t
        nl = x >= 0.20; hist.append(nl); hist = hist[-10:]
        if sum(hist) >= 4: return t
        if nl:   # confirmacion: 2 extra
            ventana = [True]; tt = t
            for dt in extra_dt:
                tt += dt; y = p[g.integers(len(p))]
                if y >= 0.95: return tt
                nl2 = y >= 0.20; ventana.append(nl2); hist.append(nl2); hist = hist[-10:]
                if sum(ventana) >= 2 or sum(hist) >= 4: return tt
            t = tt + 35 * CIC
        else:
            t += 35 * CIC
    return None
g = np.random.default_rng(31337)
for modo, edt in (("HD (extra = 1 ciclo)", (CIC, CIC)), ("FD (extra por extension: +4 y +1 ciclos)", (4 * CIC, CIC))):
    print("==", modo)
    for f in sorted(glob.glob("pa/*.npy")):
        p = np.load(f); ts = [corre(p, g, edt) for _ in range(3000)]
        ok = np.array([x for x in ts if x is not None])
        nm = f[3:-4]
        if len(ok): print(f"  {nm:34s} D1 en 10 s {len(ok)/len(ts):.3f}  t50 {np.percentile(ok,50):7.1f}  t99 {np.percentile(ok,99):7.1f}  max {ok.max():7.1f} ms")
        else: print(f"  {nm:34s} sin D1 en 10 s (3000 corridas)")

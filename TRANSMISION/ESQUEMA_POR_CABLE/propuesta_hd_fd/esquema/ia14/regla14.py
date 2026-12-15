"""R13-1 + R12-3: tiempo hasta D1 con p_A de pa14b (mascara DC +-w), con la regla de R12-3 en FD (extras por la extension de R8-4:
+4 y +1 ciclos; funcion corre() copiada de verif13/ia/regla13v.py). uso: regla14.py <metodo> archivos..."""
import sys, json, numpy as np
CIC = 4.30664
def corre(p, g, extra_dt, tmax=10000.0):
    t = 0.0; hist = []
    while t < tmax:
        x = p[g.integers(len(p))]
        if x >= 0.95: return t
        nl = x >= 0.20; hist.append(nl); hist = hist[-10:]
        if sum(hist) >= 4: return t
        if nl:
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
met = sys.argv[1]; g = np.random.default_rng(1414)
for f in sys.argv[2:]:
    d = json.load(open(f))
    for k in sorted(d):
        pr, me, m = k.split("|")
        if me != met: continue
        p = np.array(d[k]); ts = [corre(p, g, (4 * CIC, CIC)) for _ in range(2000)]
        ok = np.array([x for x in ts if x is not None])
        s = f"D1 en 10 s {len(ok)/len(ts):.3f}" + (f"  t50 {np.percentile(ok,50):7.1f}  t99 {np.percentile(ok,99):7.1f} ms" if len(ok) else "")
        print(f"{f[10:-5]:14s} {pr:8s} {m[8:]:8s} {met}: no libre por VS1 {np.mean(p>=0.2):.2f}  {s}")

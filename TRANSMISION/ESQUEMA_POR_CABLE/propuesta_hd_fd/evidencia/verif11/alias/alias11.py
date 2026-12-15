"""verif11: R10-2 (mismas muestras por Delta y Delta_a) y R10-3 (posicion del alias respecto del canal objetivo X) con IA/nucleo (solo lectura)."""
import sys, numpy as np
sys.path.insert(0, "/home/victors/Desktop/VRI/TVWS/IA"); import nucleo as N
FS = 18.432e6
def wrap(d): return ((d + 9.216) % 18.432) - 9.216
# 1) mismas muestras
rng = np.random.default_rng(1111); n = np.arange(76800); r = rng.standard_normal(76800) + 1j * rng.standard_normal(76800)
for D in (12e6, 15e6, 18e6, 20e6, -21e6, 36e6, 9.3e6):
    Da = wrap(D / 1e6) * 1e6
    a = r * np.exp(-2j * np.pi * D * n / FS); b = r * np.exp(-2j * np.pi * Da * n / FS)
    print(f"R10-2 D={D/1e6:+.1f} Da={Da/1e6:+.3f} MHz: max|dif| = {np.max(np.abs(a-b)):.2e} (D-Da)/fs = {(D-Da)/FS:.6f}")
# 2) alias respecto de X
ft = N.frecuencias_tramos_mhz()
geoms = {"VS1 en X": 0.0, "VS2 X izq (LO=fX+3)": +3.0, "VS2 X der (LO=fX-3)": -3.0, "VS1 vecino +6": +6.0, "VS1 vecino -6": -6.0}
tot = 0; lista = []; detalle = []
for k in [s * m for m in range(1, 38) for s in (1, -1)]:
    res = {}
    for g, lo in geoms.items():
        xoff = -lo                      # centro de X relativo al LO
        if N.fraccion_visible(xoff) < N.FRACCION_DECISION: res[g] = "X no decidible"; continue
        D = 6.0 * k - lo                # f_A - f_LO
        if abs(D) <= 9.216: res[g] = "directo" if abs(k) > 0 else "-"; pos = D
        else: pos = wrap(D)
        i = int(np.argmin(np.abs(ft - pos))); excl = {i - 1, i, i + 1} & set(range(len(ft)))
        mx = set(np.nonzero(N.mascara_tramos(xoff))[0])
        toca = bool(excl & mx) and abs(D) > 9.216
        res[g] = ("toca" if toca else "no") + f" ({pos - xoff:+.3f})"
    vals = [v for v in res.values() if not v.startswith("X no")]
    todas = all(v.startswith("toca") for v in vals) and len(vals) > 0
    if todas: tot += 1; lista.append(k)
    if abs(k) <= 8 or todas: detalle.append(f"k={k:+d}: " + "; ".join(f"{g}: {v}" for g, v in res.items()))
print("\n".join(detalle))
print(f"distancias 1<=|k|<=37 con el alias en X en todas las geometrias decidibles: {tot}/74 -> {sorted(set(abs(x) for x in lista))}")
print("fraccion visible X en VS2 (offset +-3):", N.fraccion_visible(3.0), " en VS1 vecino (+-6):", N.fraccion_visible(6.0))

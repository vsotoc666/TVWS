"""verif12: cuenta de distancias k con el alias de la fuga sobre la ventana de decision de X (mascara_tramos de nucleo), por geometria."""
import sys, numpy as np
sys.path.insert(0, "/home/victors/Desktop/VRI/TVWS/IA")
import nucleo as Nu
ft = Nu.frecuencias_tramos_mhz()
geos = {"VS1 en X": 0.0, "VS2 X izq (X en -3)": -3.0, "VS2 X der (X en +3)": 3.0, "VS1 vecino der (X en -6)": -6.0, "VS1 vecino izq (X en +6)": 6.0}
res = {}
for g, offX in geos.items():
    mX = Nu.mascara_tramos(offX) > 0
    ks = []
    for k in [k for k in range(-37, 38) if k != 0]:
        offA = offX + 6 * k
        if abs(offA) <= 9.216:      # A directo en la captura (no alias): no aplica
            continue
        a = ((offA + 9.216) % 18.432) - 9.216
        t = int(np.argmin(np.abs(ft - a)))
        ex = np.zeros(len(ft), bool); ex[max(0, t - 1):t + 2] = True
        if (ex & mX).any(): ks.append(k)
    res[g] = ks
    print(f"{g}: {len(ks)} de 74 -> |k| {sorted(set(abs(k) for k in ks))}")
# k que dan alias con A directo visible no cuentan; tambien |k|=1 (A visible)
for k in (21, 22, 25, 3):
    print(k, "alias rel X:", round(((6 * k + 9.216) % 18.432) - 9.216, 3))
print({g: sorted(k for k in v if abs(k) in (21, 22)) for g, v in res.items()})

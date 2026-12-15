"""verif13: cuenta propia de distancias k excluidas por R12-1 (bin y tramo), 5 geometrias, |k|<=37; y destinos decidibles por canal activo."""
import sys, numpy as np
sys.path.insert(0, "/home/victors/Desktop/VRI/TVWS/IA")
import nucleo as Nu
fb = Nu.frecuencias_bins_mhz(); nb = fb.size
def excluido(offX, offA, modo="bin", r=3.2, w=2.8):
    pos = [offA + m * 18.432 for m in range(-15, 16) if abs(offA + m * 18.432) <= 9.216 + r]
    tap = np.zeros(nb, bool)
    for p in pos: tap |= np.abs(fb - p) <= r
    if modo == "bin": return bool(np.any(tap & (np.abs(fb - offX) <= w)))
    mt = np.asarray(Nu.mascara_tramos(offX)) > 0; tr = np.zeros(mt.size, bool); tr[np.nonzero(tap)[0] // (nb // mt.size)] = True
    return bool(np.any(tr & mt))
geos = {"VS1 en X": 0.0, "VS2 X en -3": -3.0, "VS2 X en +3": 3.0, "VS1 vecino, X en -6": -6.0, "VS1 vecino, X en +6": 6.0}
ex_all = {}
for gname, offX in geos.items():
    for modo in ("bin", "tramo"):
        ks = [k for k in range(-37, 38) if k not in (0,) and abs(offX + 6 * k) > 0 and excluido(offX, offX + 6 * k, modo)]
        ks2 = [k for k in ks if abs(k) >= 2]; adj = [k for k in ks if abs(k) == 1]
        print(f"{gname:22s} {modo:5s}: {len(ks2)}/74 excluidas (|k|>=2), adyacente excluido: {adj}; |k| = {sorted(set(abs(k) for k in ks2))}")
        ex_all[(gname, modo)] = set(ks2)
print("iguales en las 5 geometrias (bin):", len({frozenset(v) for (g, m), v in ex_all.items() if m == "bin"}) == 1)
print("iguales bin vs tramo:", all(ex_all[(g, 'bin')] == ex_all[(g, 'tramo')] for g in geos))
# Distancia minima del alias al borde de la condicion |d|<6.0 en MHz
d = []
for k in range(2, 38):
    a = min((6 * k - m * 18.432 for m in range(-15, 16)), key=abs); d.append(abs(abs(a) - 6.0))
print("margen minimo a la condicion |d|<6.0: %.3f MHz" % min(d))
# Destinos decidibles por canal activo (canales 14-51, sin 37)
ex = ex_all[("VS1 en X", "bin")]
can = [c for c in range(14, 52) if c != 37]
tot = []
for A in can:
    dec = [X for X in can if X != A and (X - A) not in ex]
    tot.append((A, len(dec), len(can) - 1))
mn = min(tot, key=lambda t: t[1]); mx = max(tot, key=lambda t: t[1])
print("destinos decidibles por A (de 36): min %d (A=%d), max %d (A=%d), media %.1f" % (mn[1], mn[0], mx[1], mx[0], np.mean([t[1] for t in tot])))
print("decidibles para A=30:", [X for X in can if X != 30 and (X - 30) not in ex])

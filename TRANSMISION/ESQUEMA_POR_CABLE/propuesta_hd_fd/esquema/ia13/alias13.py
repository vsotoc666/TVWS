"""R12-1: cuenta exacta sobre la rejilla de nucleo de los k (|k|<=37) en que algun tramo de decision de X contiene un bin tapado
(posiciones f_A + m*18.432 MHz, +-3.2 MHz), en 5 geometrias (como verif12/misc/alias12.py)."""
import sys, numpy as np
sys.path.insert(0, "/home/victors/Desktop/VRI/TVWS/IA")
import nucleo as Nu
fb = Nu.frecuencias_bins_mhz(); ft = Nu.frecuencias_tramos_mhz()
dt = ft[1] - ft[0]
geos = {"VS1 en X": 0.0, "VS2 X izq (X en -3)": -3.0, "VS2 X der (X en +3)": 3.0, "VS1 vecino der (X en -6)": -6.0, "VS1 vecino izq (X en +6)": 6.0}
for g, offX in geos.items():
    mt = np.asarray(Nu.mascara_tramos(offX)) > 0
    ks = []
    for k in [k for k in range(-37, 38) if k != 0]:
        offA = offX + 6.0 * k
        pos = [offA + m * 18.432 for m in range(-15, 16) if abs(offA + m * 18.432) <= 9.216 + 3.2]
        tap = np.zeros(len(fb), bool)
        for p in pos: tap |= np.abs(fb - p) <= 3.2
        tr = np.zeros(len(ft), bool); tr[np.nonzero(tap)[0] // (len(fb) // len(ft))] = True
        hit = bool(np.any(tr & mt))
        if hit and abs(k) > 1: ks.append(k)
        if hit and abs(k) == 1: print("  adyacente toca:", g, k)
    print(f"{g}: {len(ks)} de 74 sin decidir -> |k| {sorted(set(abs(k) for k in ks))}")

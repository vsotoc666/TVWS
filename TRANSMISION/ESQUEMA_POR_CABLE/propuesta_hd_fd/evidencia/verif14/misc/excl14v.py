"""verif14: exclusion por tramo (R13-4), implementacion propia sobre la rejilla de nucleo.
Para X y A = X + k (k = -37..37, k != 0): en cada geometria que contiene a X, posiciones f_A + m*18.432 (zona +-3.2 MHz)
dentro de la banda [-9.216, 9.216]; X excluido si alguno de sus tramos (mascara_tramos) tiene un bin dentro de la zona."""
import sys; sys.path.insert(0, "/home/victors/Desktop/VRI/TVWS/IA")
import numpy as np, nucleo as Nu
FB = Nu.frecuencias_bins_mhz(); FT = Nu.frecuencias_tramos_mhz(); BPT = Nu.BINS_POR_TRAMO
FS = 18.432
def tapados(offA):
    t = np.zeros(FB.size, bool)
    for m in range(-15, 16):
        p = offA + m * FS
        if p + 3.2 < -FS / 2 or p - 3.2 > FS / 2: continue
        t |= np.abs(FB - p) <= 3.2
    return t
def excluido(offX, offA, por="tramo"):
    t = tapados(offA)
    if por == "bin":
        w = (np.abs(FB - offX) <= 2.8)
        return bool(np.any(t & w))
    mt = Nu.mascara_tramos(offX) > 0
    tb = t.reshape(-1, BPT).any(1)
    return bool(np.any(mt & tb))
GEOS = {"VS1 en X": 0.0, "VS2 X a +3": 3.0, "VS2 X a -3": -3.0, "VS1 vecino X a +6": 6.0, "VS1 vecino X a -6": -6.0}
res = {}
for k in [kk for kk in range(-37, 38) if kk != 0]:
    res[k] = {}
    for gname, offX in GEOS.items():
        offA = offX + 6 * k
        res[k][gname] = (excluido(offX, offA, "tramo"), excluido(offX, offA, "bin"))
for g in GEOS:
    nt = sum(res[k][g][0] for k in res if abs(k) >= 2); nb = sum(res[k][g][1] for k in res if abs(k) >= 2)
    print(f"{g:20s}: |k|>=2 excluidos por tramo {nt}/72, por bin {nb}/72; k=+1 tramo/bin {res[1][g]}, k=-1 {res[-1][g]}")
kset = sorted({abs(k) for k in res if abs(k) >= 2 and res[k]['VS1 en X'][0]})
print("|k| excluidos (VS1 en X):", kset)
print("total |k|>=1 excluidos en VS1 en X (sobre 74):", sum(res[k]['VS1 en X'][0] for k in res))
dif = [(k, g) for k in res for g in GEOS if abs(k) >= 2 and res[k][g][0] != res[k]['VS1 en X'][0]]
print("diferencias entre geometrias para |k|>=2:", dif)
# Para A = 30: canales X decidibles (no excluidos en la VS1 centrada en X)
for A in (30, 14, 51, 22):
    dec = [X for X in Nu.CANALES_TVWS_PE if X != A and not res[A - X]["VS1 en X"][0]] if True else []
    dec = [X for X in Nu.CANALES_TVWS_PE if X != A and not (res[A - X]["VS1 en X"][0])]
    print(f"A={A}: decidibles {len(dec)}/37: {dec}")

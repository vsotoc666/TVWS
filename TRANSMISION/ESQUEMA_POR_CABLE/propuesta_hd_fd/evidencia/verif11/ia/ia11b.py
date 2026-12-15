"""verif11: efecto de una senal fuerte en el canal activo A (UL no detectado, o fuga propia en VS2) sobre la decision de un
canal vecino X con un primario debil. Pareado (misma realizacion con y sin la senal fuerte). Modelo ONNX del repo (solo lectura).
uso: ia11b.py modelo n geometria(vs1|vs2) senal(ul|fuga) nivel adj"""
import sys, numpy as np
sys.path.insert(0, "/home/victors/Desktop/VRI/TVWS/IA"); sys.path.insert(0, "/tmp/claude-1000/s/890697729072/scratchpad/verif11/det")
import nucleo as Nu, det11 as D
from inferencia import ChannelClassifier
modelo, n, geo, sen, nivel = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4], float(sys.argv[5])
adj = None if sys.argv[6] == "none" else float(sys.argv[6])
clf = ChannelClassifier(f"/home/victors/Desktop/VRI/TVWS/IA/{modelo}/spectral_sense.onnx")
FS = D.FS
if geo == "vs1": dur, offA, offX, offO = 4.17e-3, 0.0, -6e6, +6e6     # LO en A; X a -6; otro vecino a +6
else:            dur, offA, offX, offO = 1e-3, +3e6, -3e6, +9e6        # LO en el borde A|X; otro canal a +9 (parcial) / -9
N = int(dur * FS); cA = 30; fA = Nu.centro_canal_mhz(cA); fLO = fA - offA / 1e6
cX = cA - 1
rng = np.random.default_rng(1112)
piso = np.mean([Nu.calcular_psd(D.ruido(N, rng)) for _ in range(40)], axis=0)
def pX(r):
    res = clf.classify_captura(r, fLO, piso)["canales"]; v = res.get(cX); return (v["prob_ocupado"], v["decide"]) if v else (np.nan, False)
print(f"modelo {modelo} geo {geo} senal {sen} {nivel} dB en A, adyacente {adj} dB en el otro lado; X = canal {cX} (offset {offX/1e6:+.0f} MHz)")
for prim in (None, -8, -6, -4, -2, 0):
    b = []; c = []
    for _ in range(n):
        s = int(rng.integers(1 << 30)); r0 = np.random.default_rng(s)
        x = D.ruido(N, r0)
        x = x + D.fuga(N, r0, 30, 0.0 if geo == "vs1" else offA)        # fuga nominal de 30 dB
        if adj is not None: x = x + D.adyacente(N, r0, adj, offO)
        if prim is not None: x = x + D.mezclar(D.isdb(N, r0, D.pw(prim), 3, 1/8), offX)
        if sen == "ul": y = D.mezclar(D.ofdm_propio(N, r0, D.pw(nivel)), offA)
        else: y = D.fuga(N, r0, nivel, offA, 0.5)
        b.append(pX(x)[0]); c.append(pX(x + y)[0]); dec = pX(x)[1]
    b = np.array(b); c = np.array(c); u = 0.20
    print(f"  primario en X {prim}: decide {dec} | sin: libres {int(np.sum(b<u))}/{n} p_med {np.median(b):.3f} | con: libres {int(np.sum(c<u))}/{n} p_med {np.median(c):.3f} | ocupado->libre {int(np.sum((b>=u)&(c<u)))}", flush=True)

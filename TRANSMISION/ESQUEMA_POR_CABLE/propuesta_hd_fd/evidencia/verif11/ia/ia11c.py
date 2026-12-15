"""verif11: mitigacion propuesta: antes de la CNN, los bins del canal activo A se reemplazan por el piso (0 dB sobre piso)
para decidir los OTROS canales. Pareado sin/con UL en A, X adyacente con primario debil. VS2 (LO en el borde A|X) y VS1.
uso: ia11c.py modelo n geo"""
import sys, numpy as np
sys.path.insert(0, "/home/victors/Desktop/VRI/TVWS/IA"); sys.path.insert(0, "/tmp/claude-1000/s/890697729072/scratchpad/verif11/det")
import nucleo as Nu, det11 as D
from inferencia import ChannelClassifier
modelo, n, geo = sys.argv[1], int(sys.argv[2]), sys.argv[3]
clf = ChannelClassifier(f"/home/victors/Desktop/VRI/TVWS/IA/{modelo}/spectral_sense.onnx")
if geo == "vs1": dur, offA, offX = 4.17e-3, 0.0, -6e6
else: dur, offA, offX = 1e-3, 3e6, -3e6
N = int(dur * D.FS); cA = 30; fA = Nu.centro_canal_mhz(cA); fLO = fA - offA / 1e6; cX = 29
rng = np.random.default_rng(1113)
piso = np.mean([Nu.calcular_psd(D.ruido(N, rng)) for _ in range(40)], axis=0)
fb = Nu.frecuencias_bins_mhz(); mA = np.abs(fb - offA / 1e6) <= 3.0
def pX(r, enmascarar):
    rel = Nu.iq_a_psd_rel_db(r, piso)
    if enmascarar: rel = rel.copy(); rel[mA] = 0.0
    res = clf.classify_entrada(Nu.escalar_entrada(rel), fLO)["canales"]; return res[cX]["prob_ocupado"]
print(f"modelo {modelo} geo {geo}: UL 25 dB en A (offset {offA/1e6:+.0f}), X canal {cX} (offset {offX/1e6:+.0f}), {n} pares")
for prim in (None, -8, -6, -4, -2):
    out = {}
    for enm in (False, True):
        b = []; c = []
        r1 = np.random.default_rng([1113, 0 if prim is None else prim + 50])
        for _ in range(n):
            s = int(r1.integers(1 << 30)); r0 = np.random.default_rng(s)
            x = D.ruido(N, r0) + D.fuga(N, r0, 30, offA)
            if prim is not None: x = x + D.mezclar(D.isdb(N, r0, D.pw(prim), 3, 1/8), offX)
            y = D.mezclar(D.ofdm_propio(N, r0, D.pw(25)), offA)
            b.append(pX(x, enm)); c.append(pX(x + y, enm))
        b = np.array(b); c = np.array(c)
        out[enm] = (int(np.sum(b < .2)), int(np.sum(c < .2)), int(np.sum((b >= .2) & (c < .2))))
    print(f"  primario X {prim}: sin mascara libres sin/con UL {out[False][0]}/{out[False][1]} flips {out[False][2]} | "
          f"con A enmascarado libres sin/con UL {out[True][0]}/{out[True][1]} flips {out[True][2]}", flush=True)

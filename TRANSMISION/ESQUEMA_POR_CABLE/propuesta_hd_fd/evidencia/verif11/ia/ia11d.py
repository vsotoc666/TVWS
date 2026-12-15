"""verif11: cadena completa en la VS1. A (activo) con un primario de P_A dB (aparece en A) y un UL contaminante de 25 dB; X (vecino -6)
con un primario debil. Para cada captura: marca del detector (implementacion propia det11 y la del proponente det10p, ETA 0.30)
y decision de la CNN sobre X con y sin el UL (pareado). Cuenta 'UL no detectado por ninguno de los dos detectores Y X ocupado->libre por el UL'.
uso: ia11d.py modelo n PA primX"""
import sys, os, io, contextlib, numpy as np
sys.path.insert(0, "/home/victors/Desktop/VRI/TVWS/IA"); sys.path.insert(0, "/tmp/claude-1000/s/890697729072/scratchpad/verif11/det")
import nucleo as Nu, det11 as D
from inferencia import ChannelClassifier
sys.path.insert(0, "/tmp/claude-1000/s/890697729072/scratchpad/esquema")
os.environ["ETA"] = "0.30"
import det10p as P
modelo, n, PA, pX = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4])
clf = ChannelClassifier(f"/home/victors/Desktop/VRI/TVWS/IA/{modelo}/spectral_sense.onnx")
N = int(4.17e-3 * D.FS); cA = 30; fA = Nu.centro_canal_mhz(cA)
rng = np.random.default_rng([1114, int(PA * 10) + 500, int(pX * 10) + 500])
piso = np.mean([Nu.calcular_psd(D.ruido(N, rng)) for _ in range(40)], axis=0)
def probs(r):
    c = clf.classify_captura(r, fA, piso)["canales"]; return c[cA]["prob_ocupado"], c[29]["prob_ocupado"]
cnt = dict(miss_mio=0, miss_prop=0, flipX=0, flip_y_miss=0, libreX_sin=0, libreX_con=0, A_libre_con=0)
for _ in range(n):
    s = int(rng.integers(1 << 30)); r0 = np.random.default_rng(s)
    x = D.ruido(N, r0) + D.fuga(N, r0, 30, 0.0) + D.mezclar(D.isdb(N, r0, D.pw(pX), 3, 1/8), -6e6)
    if PA > -99: x = x + D.isdb(N, r0, D.pw(PA), 3, 1/8)
    u = D.ofdm_propio(N, r0, D.pw(25))
    y = x + u
    m1 = D.metrica(y, 0.0) > 0.30; m2 = P.metrica(y, 0.0) > 0.30
    a0, x0 = probs(x); a1, x1 = probs(y)
    cnt["miss_mio"] += not m1; cnt["miss_prop"] += not m2
    f = (x0 >= 0.2) and (x1 < 0.2); cnt["flipX"] += f; cnt["flip_y_miss"] += f and (not m1) and (not m2)
    cnt["libreX_sin"] += x0 < 0.2; cnt["libreX_con"] += x1 < 0.2; cnt["A_libre_con"] += a1 < 0.2
print(f"{modelo} VS1: primario en A {PA} dB + UL 25 dB; primario en X {pX} dB; {n} capturas: {cnt}", flush=True)

"""verif11: mitigacion (bins del activo A a 0 dB sobre el piso para decidir los otros canales) en el caso de ia11d:
VS1, primario en A de P_A dB +/- UL 25 dB, primario en X (-6 MHz) de pX dB. Cuenta X libre (p < 0.20) sin/con mascara."""
import sys, numpy as np
sys.path.insert(0, "/home/victors/Desktop/VRI/TVWS/IA"); sys.path.insert(0, "/tmp/claude-1000/s/890697729072/scratchpad/verif11/det")
import nucleo as Nu, det11 as D
from inferencia import ChannelClassifier
modelo, n, PA, pX = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4])
clf = ChannelClassifier(f"/home/victors/Desktop/VRI/TVWS/IA/{modelo}/spectral_sense.onnx")
N = int(4.17e-3 * D.FS); fA = Nu.centro_canal_mhz(30)
rng = np.random.default_rng([1115, int(PA * 10) + 500, int(pX * 10) + 500])
piso = np.mean([Nu.calcular_psd(D.ruido(N, rng)) for _ in range(40)], axis=0)
mA = np.abs(Nu.frecuencias_bins_mhz()) <= 3.0
def p29(r, m):
    rel = Nu.iq_a_psd_rel_db(r, piso)
    if m: rel = rel.copy(); rel[mA] = 0.0
    return clf.classify_entrada(Nu.escalar_entrada(rel), fA)["canales"][29]["prob_ocupado"]
c = {k: 0 for k in ("libre_raw_sinUL", "libre_raw_conUL", "libre_mask_sinUL", "libre_mask_conUL")}
for _ in range(n):
    r0 = np.random.default_rng(int(rng.integers(1 << 30)))
    x = D.ruido(N, r0) + D.fuga(N, r0, 30, 0.0) + D.isdb(N, r0, D.pw(PA), 3, 1/8) + D.mezclar(D.isdb(N, r0, D.pw(pX), 3, 1/8), -6e6)
    y = x + D.ofdm_propio(N, r0, D.pw(25))
    c["libre_raw_sinUL"] += p29(x, 0) < .2; c["libre_raw_conUL"] += p29(y, 0) < .2
    c["libre_mask_sinUL"] += p29(x, 1) < .2; c["libre_mask_conUL"] += p29(y, 1) < .2
print(f"{modelo} VS1 primario A {PA} dB, X {pX} dB, {n} capturas: {c}", flush=True)

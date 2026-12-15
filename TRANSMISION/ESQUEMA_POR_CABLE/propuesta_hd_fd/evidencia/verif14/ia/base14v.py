import sys, os
for v in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS"): os.environ.setdefault(v,"1")
sys.path.insert(0, "/home/victors/Desktop/VRI/TVWS/IA"); sys.path.insert(0, os.path.dirname(__file__))
import numpy as np, nucleo as Nu, g14v as G
import onnxruntime as ort
from inferencia import ChannelClassifier
FB = Nu.frecuencias_bins_mhz()
_g0 = np.random.default_rng(777001)
PISO = np.mean([Nu.calcular_psd(G.ruido(G.N_VS1, _g0)) for _ in range(64)], axis=0)  # "50 ohm"
PL = 10 ** (PISO / 10)
def L_DC(x):
    p = 10 ** (Nu.calcular_psd(x) / 10); z = np.abs(FB) <= 0.2
    return 10 * np.log10(max(np.sum(p[z] - PL[z]), 1e-12) / np.sum(PL))
MOD = ("modelos_v3", "modelos_v3b_ens")
_CL = None
def cls():
    global _CL
    if _CL is None:
        so = ort.SessionOptions(); so.intra_op_num_threads = 1
        _CL = {}
        for m in MOD:
            c = ChannelClassifier(f"/home/victors/Desktop/VRI/TVWS/IA/{m}/spectral_sense.onnx")
            c.session = ort.InferenceSession(f"/home/victors/Desktop/VRI/TVWS/IA/{m}/spectral_sense.onnx", so, providers=["CPUExecutionProvider"])
            _CL[m] = c
    return _CL
def pA(rel, cA):
    fLO = Nu.centro_canal_mhz(cA)
    return {m: c.classify_entrada(Nu.escalar_entrada(rel), fLO)["canales"][cA]["prob_ocupado"] for m, c in cls().items()}
def regla_d(x, lo=30.0, hi=45.0, w=0.5):
    """Regla (d) de R13-1. Devuelve (L, rel o None si no juzga)."""
    L = L_DC(x); rel = Nu.iq_a_psd_rel_db(x, PISO)
    if L > hi: return L, None
    if L > lo: rel = rel.copy(); rel[np.abs(FB) <= w] = 0.0
    return L, rel

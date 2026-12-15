"""verif13: distribucion de p_A (VS1, LO en el centro de A, sin mascara) con generadores propios. uso: pa13v.py ESC n
ESC tokens: isdb<dB> ntsc<dB> (primario en A), piso<dB> (ruido ambiente no calibrado), adyI<dB> (ISDB adyacente en -6 con hombros IM -38 dBc),
ul<dB> (UL no detectado en A), f<dB> fuga en DC (def. 30)."""
import os
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"): os.environ.setdefault(_v, "1")
import sys, zlib, numpy as np
sys.path.insert(0, "/home/victors/Desktop/VRI/TVWS/IA"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nucleo as Nu, gv13 as G
from inferencia import ChannelClassifier
import onnxruntime as ort
MOD = ("modelos_v3", "modelos_v3b_ens")
so = ort.SessionOptions(); so.intra_op_num_threads = 1; so.inter_op_num_threads = 1
CL = {m: ChannelClassifier(f"/home/victors/Desktop/VRI/TVWS/IA/{m}/spectral_sense.onnx") for m in MOD}
for m in MOD: CL[m].session = ort.InferenceSession(f"/home/victors/Desktop/VRI/TVWS/IA/{m}/spectral_sense.onnx", so, providers=["CPUExecutionProvider"])
esc, n = sys.argv[1], int(sys.argv[2]); toks = esc.split(",")
N = int(4.17e-3 * G.FS); cA = 30; fLO = Nu.centro_canal_mhz(cA)
g0 = np.random.default_rng(9137); piso = np.mean([Nu.calcular_psd(G.ruido(N, g0)) for _ in range(48)], axis=0)
def v(p):
    for t in toks:
        if t.startswith(p):
            try: return float(t[len(p):])
            except ValueError: pass
    return None
def hombros(N, g, snr, fc):
    W = np.fft.fft(G.ruido(N, g)); f = np.fft.fftfreq(N, 1 / G.FS) - fc
    W[(np.abs(f) < 2.79e6) | (np.abs(f) > 8.36e6)] = 0
    return G.norm(np.fft.ifft(W), G.p_snr(snr) * 2 * 10 ** (-3.8))
gg = np.random.default_rng([4242, zlib.crc32(esc.encode())]); out = {m: [] for m in MOD}
for _ in range(n):
    g = np.random.default_rng(int(gg.integers(1 << 62)))
    pe = v("piso"); x = G.ruido(N, g, 10 ** ((pe or 0) / 10))
    lf = v("f"); x += G.fuga(N, g, 30 if lf is None else lf, 0.0)
    s = v("isdb");  x += 0 if s is None else G.isdb_tb(N, g, G.p_snr(s))
    s = v("ntsc");  x += 0 if s is None else G.ntsc_m(N, g, G.p_snr(s))
    s = v("ul");    x += 0 if s is None else G.ofdm_propio(N, g, G.p_snr(s))
    s = v("adyI")
    if s is not None: x += G.mover(G.isdb_tb(N, g, G.p_snr(s)), -6e6) + hombros(N, g, s, -6e6 + 1e6 / 7)
    rel = Nu.iq_a_psd_rel_db(x, piso)
    for m in MOD: out[m].append(CL[m].classify_entrada(Nu.escalar_entrada(rel), fLO)["canales"][cA]["prob_ocupado"])
os.makedirs("pa", exist_ok=True)
for m in MOD:
    p = np.array(out[m]); np.save(f"pa/{esc}_{m}.npy", p)
    print(f"{esc:22s} {m:16s} libre {np.mean(p<0.2):.3f}  [0.2,0.65) {np.mean((p>=0.2)&(p<0.65)):.3f}  [0.65,0.95) {np.mean((p>=0.65)&(p<0.95)):.3f}  >=0.95 {np.mean(p>=0.95):.3f}  n {len(p)}", flush=True)

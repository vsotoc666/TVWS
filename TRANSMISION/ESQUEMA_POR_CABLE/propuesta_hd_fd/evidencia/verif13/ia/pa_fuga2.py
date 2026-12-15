"""verif13: p_A en la VS1 (LO en el centro de A, sin primario) en funcion del nivel de la fuga propia en DC.
Dos modelos de fuga: el propio (gv13.fuga, Wiener 0.5 deg + piso blanco de fase P dBc/Hz) y el de verif12 (g12.tono, el que usa ESQ/ia13)."""
import os
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"): os.environ.setdefault(_v, "1")
import sys, numpy as np
sys.path.insert(0, "/home/victors/Desktop/VRI/TVWS/IA"); sys.path.insert(0, "/tmp/claude-1000/s/890697729072/scratchpad/verif12/det"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nucleo as Nu, gv13 as G, g12
from inferencia import ChannelClassifier
import onnxruntime as ort
so = ort.SessionOptions(); so.intra_op_num_threads = 1
MOD = ("modelos_v3", "modelos_v3b_ens")
CL = {m: ChannelClassifier(f"/home/victors/Desktop/VRI/TVWS/IA/{m}/spectral_sense.onnx") for m in MOD}
for m in MOD: CL[m].session = ort.InferenceSession(f"/home/victors/Desktop/VRI/TVWS/IA/{m}/spectral_sense.onnx", so, providers=["CPUExecutionProvider"])
modelo, pn = sys.argv[1], sys.argv[2]; n = int(sys.argv[3])
N = int(4.17e-3 * G.FS); cA = 30; fLO = Nu.centro_canal_mhz(cA)
g0 = np.random.default_rng(9137); piso = np.mean([Nu.calcular_psd(G.ruido(N, g0)) for _ in range(48)], axis=0)
for nivel in (45, 50, 55, 60, 70):
    out = {m: [] for m in MOD}; g = np.random.default_rng([777, nivel, len(modelo), len(pn)])
    for _ in range(n):
        x = G.ruido(N, g)
        if modelo == "propio": x += G.fuga(N, g, nivel, 0.0, 0.5, None if pn == "0" else -float(pn))
        else: x += g12.tono(N, g, nivel, 0.0, 0.5)
        rel = Nu.iq_a_psd_rel_db(x, piso)
        for m in MOD: out[m].append(CL[m].classify_entrada(Nu.escalar_entrada(rel), fLO)["canales"][cA]["prob_ocupado"])
    [np.save(f"pa/fugaDC{nivel}_{modelo}_{m}.npy", np.array(out[m])) for m in MOD]
    s = "  ".join(f"{m[8:]}: libre {np.mean(np.array(out[m])<0.2):.2f} >=0.95 {np.mean(np.array(out[m])>=0.95):.2f} med {np.median(out[m]):.2f}" for m in MOD)
    print(f"fuga {modelo:6s} PN blanco {pn:>4s} dBc/Hz, nivel {nivel} dB: {s}", flush=True)

"""Distribucion de p_A (canal activo, VS1, sin mascara) con un primario debil en A, para la regla de M5 (R12-3).
uso: pa13.py <prim> <snr> <n>   prim en {none,isdb,ntsc}"""
import sys, numpy as np
sys.path.insert(0, "/home/victors/Desktop/VRI/TVWS/IA"); sys.path.insert(0, "/tmp/claude-1000/s/890697729072/scratchpad/verif12/det")
import nucleo as Nu, g12 as G
from inferencia import ChannelClassifier
pr, snr, n = sys.argv[1], float(sys.argv[2]), int(sys.argv[3])
CL = {m: ChannelClassifier(f"/home/victors/Desktop/VRI/TVWS/IA/{m}/spectral_sense.onnx") for m in ("modelos_v3", "modelos_v3b_ens")}
FS = G.FS; N = int(4.17e-3 * FS); cA = 30; fLO = Nu.centro_canal_mhz(cA)
rng0 = np.random.default_rng(3131)
piso = np.mean([Nu.calcular_psd(G.awgn(N, rng0)) for _ in range(40)], axis=0)
rr = np.random.default_rng([77, int(snr * 10) + 500, len(pr)])
out = {m: [] for m in CL}
for _ in range(n):
    r = np.random.default_rng(int(rr.integers(1 << 31)))
    x = G.awgn(N, r) + G.tono(N, r, 30, 0.0, 0.5)
    if pr == "isdb": x += G.isdb(N, r, G.pw(snr), 3, 1 / 8)
    if pr == "ntsc": x += G.ntsc(N, r, G.pw(snr))
    rel = Nu.iq_a_psd_rel_db(x, piso)
    for m in CL:
        out[m].append(CL[m].classify_entrada(Nu.escalar_entrada(rel), fLO)["canales"][cA]["prob_ocupado"])
for m in CL:
    p = np.array(out[m])
    print(f"{pr} {snr:+.0f} {m}: libre<0.20 {np.mean(p<0.2):.3f}  [0.20,0.65) {np.mean((p>=0.2)&(p<0.65)):.3f}  [0.65,0.95) {np.mean((p>=0.65)&(p<0.95)):.3f}  >=0.95 {np.mean(p>=0.95):.3f}  n {len(p)}")
    np.save(f"logs/pA_{pr}_{snr:+.0f}_{m}.npy", p)

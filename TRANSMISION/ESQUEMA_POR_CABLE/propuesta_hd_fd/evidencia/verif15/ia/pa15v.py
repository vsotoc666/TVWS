"""verif15: guarda L_DC > 20 dB de R14-4 con la VS1 con los dos TX silenciados (A sin mascara), dos ONNX, generadores g15.
fases: fuga | prim | mix | adj"""
import os, sys, json, itertools
for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"): os.environ.setdefault(v, "1")
sys.path.insert(0, "/home/victors/Desktop/VRI/TVWS/IA"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, nucleo as Nu, g15 as G
from multiprocessing import Pool
CA = 30; FB = Nu.frecuencias_bins_mhz(); MOD = ("modelos_v3", "modelos_v3b_ens")
_g = np.random.default_rng(424242)
PISO = np.mean([Nu.calcular_psd(G.ruido(G.N_VS1, _g)) for _ in range(64)], axis=0); PL = 10 ** (PISO / 10)
def L_DC(x):
    p = 10 ** (Nu.calcular_psd(x) / 10); z = np.abs(FB) <= 0.2
    return 10 * np.log10(max(np.sum(p[z] - PL[z]), 1e-12) / np.sum(PL))
_CL = None
def pA(x):
    global _CL
    if _CL is None:
        import onnxruntime as ort
        from inferencia import ChannelClassifier
        so = ort.SessionOptions(); so.intra_op_num_threads = 1; _CL = {}
        for m in MOD:
            c = ChannelClassifier(f"/home/victors/Desktop/VRI/TVWS/IA/{m}/spectral_sense.onnx")
            c.session = ort.InferenceSession(f"/home/victors/Desktop/VRI/TVWS/IA/{m}/spectral_sense.onnx", so, providers=["CPUExecutionProvider"])
            _CL[m] = c
    e = Nu.iq_a_entrada(x, PISO); f = Nu.centro_canal_mhz(CA)
    return [_CL[m].classify_entrada(e, f)["canales"][CA]["prob_ocupado"] for m in MOD]
def prim(N, g, p):
    if p is None: return 0
    t, s = p
    if t == "isdb": return G.isdb_ofdm(N, g, s)
    if t == "ntsc": return G.ntsc_vsb(N, g, s)
    if t == "adj":   # TV adyacente ISDB en A+1 (o A-1) a s dB, desplazada 6 MHz
        sg = 1 if g.random() < 0.5 else -1
        return G.isdb_ofdm(N, g, s) * np.exp(2j * np.pi * sg * 6e6 / G.FS * np.arange(N))
def caso(a):
    modelo, L, p, n, seed = a
    g = np.random.default_rng(seed); out = []
    for _ in range(n):
        x = G.ruido(G.N_VS1, g) + prim(G.N_VS1, g, p)
        if L is not None: x = x + G.fuga(G.N_VS1, g, L, modelo)
        Ld = L_DC(x); pv, pe = pA(x)
        out.append((Ld, pv, pe))
    return a[:3], out
def nl(v, i, guarda=True):   # "no libre" con la guarda de R14-4
    return np.mean([(r[i] >= 0.2) or (guarda and r[0] > 20) for r in v])
if __name__ == "__main__":
    fase = sys.argv[1]; jobs = []; s0 = {"fuga": 15000, "prim": 15100, "mix": 15200, "adj": 15300}[fase]
    if fase == "fuga":
        for i, (m, L) in enumerate(itertools.product(("w05", "w2", "pll", "plld", "plld2", "pll95"), (5, 10, 15, 20, 25, 30))):
            for b in range(4): jobs.append((m, L, None, 50, [s0, i, b]))
    elif fase == "prim":
        for i, (t, s) in enumerate(itertools.product(("isdb", "ntsc"), (-8, -6, -4, 0, 10, 20, 30, 37, 48, 55, 62, 65, 70))):
            for b in range(2): jobs.append(("plld2", None, (t, s), 30, [s0, i, b]))
    elif fase == "mix":
        for i, (m, t, s, L) in enumerate(itertools.product(("pll", "plld2"), ("isdb", "ntsc"), (-8, -6, -4), (None, 10, 20, 45))):
            for b in range(2): jobs.append((m, L, (t, s), 50, [s0, i, b]))
        for i, (t, s) in enumerate(itertools.product(("isdb", "ntsc"), (30, 45, 55, 65, 70))):
            for b in range(2): jobs.append(("plld2", 20, (t, s), 30, [s0 + 50, i, b]))
    elif fase == "adj":
        for i, s in enumerate((30, 40, 50, 60, 70)):
            for b in range(2): jobs.append(("plld2", None, ("adj", s), 30, [s0, i, b]))
    with Pool(18) as P: res = P.map(caso, jobs)
    agg = {}
    for k, v in res: agg.setdefault(str(k), []).extend(v)
    json.dump(agg, open(f"/tmp/claude-1000/s/890697729072/scratchpad/verif15/logs/pa15v_{fase}.json", "w"))
    for k, v in agg.items():
        a = np.array(v)
        print(f"{k:42s} n={len(v):4d} L_DC med {np.median(a[:,0]):6.1f} max {a[:,0].max():6.1f} | CNN no libre v3/ens {np.mean(a[:,1]>=.2):.3f}/{np.mean(a[:,2]>=.2):.3f} "
              f"| con guarda {nl(v,1):.3f}/{nl(v,2):.3f} | emerg {np.mean(a[:,1]>=.95):.3f}/{np.mean(a[:,2]>=.95):.3f} | guarda>20 {np.mean(a[:,0]>20):.3f}", flush=True)

"""Opcion S (R14-1): VS1 con el TX de ambos nodos deshabilitado. p_A sin mascara (como la CNN se entreno).
uso: pa15.py fuga <modelo> <n>    -> fuga residual (p. ej. TX remoto que no cumplio el calendario) a 5..30 dB en DC, sin primario
     pa15.py prim <n>             -> ISDB-Tb y NTSC en A de -8 a +70 dB, sin fuga (Pd de A y L_DC del primario)
Generadores y modelos de ruido de fase de verif14/ia/g14v.py (incluye los perfiles de PLL pll, plld, plld2)."""
import os
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"): os.environ.setdefault(_v, "1")
import sys, numpy as np
sys.path.insert(0, "/home/victors/Desktop/VRI/TVWS/IA"); sys.path.insert(0, "/tmp/claude-1000/s/890697729072/scratchpad/verif14/ia")
import nucleo as Nu, g14v as G
from inferencia import ChannelClassifier
import onnxruntime as ort
so = ort.SessionOptions(); so.intra_op_num_threads = 1
MOD = ("modelos_v3", "modelos_v3b_ens")
CL = {m: ChannelClassifier(f"/home/victors/Desktop/VRI/TVWS/IA/{m}/spectral_sense.onnx") for m in MOD}
for m in MOD: CL[m].session = ort.InferenceSession(f"/home/victors/Desktop/VRI/TVWS/IA/{m}/spectral_sense.onnx", so, providers=["CPUExecutionProvider"])
FS = G.FS; N = int(4.17e-3 * FS); cA = 30; fLO = Nu.centro_canal_mhz(cA); fb = Nu.frecuencias_bins_mhz()
g0 = np.random.default_rng(15); piso = np.mean([Nu.calcular_psd(G.ruido(N, g0)) for _ in range(48)], axis=0); pl = 10 ** (piso / 10)
def L_DC(x):
    p = 10 ** (Nu.calcular_psd(x) / 10); z = np.abs(fb) <= 0.2
    return 10 * np.log10(max(np.sum(p[z] - pl[z]), 1e-12) / np.sum(pl))
def lee(x):
    e = Nu.escalar_entrada(Nu.iq_a_psd_rel_db(x, piso))
    return {m: CL[m].classify_entrada(e, fLO)["canales"][cA]["prob_ocupado"] for m in MOD}
modo = sys.argv[1]
if modo == "fuga":
    mf, n = sys.argv[2], int(sys.argv[3])
    for L in (5, 10, 15, 20, 25, 30):
        g = np.random.default_rng([15, L, len(mf)]); p = {m: [] for m in MOD}; ls = []
        for _ in range(n):
            x = G.ruido(N, g) + G.fuga(N, g, L, mf, g.uniform(-2000, 2000)); ls.append(L_DC(x))
            for m, v in lee(x).items(): p[m].append(v)
        print(f"fuga {mf:6s} {L:2d} dB: L_DC {np.mean(ls):5.1f}; no libre v3/ens {np.mean(np.array(p[MOD[0]])>=0.2):.3f}/{np.mean(np.array(p[MOD[1]])>=0.2):.3f}  emergencia {np.mean(np.array(p[MOD[0]])>=0.95):.3f}/{np.mean(np.array(p[MOD[1]])>=0.95):.3f}", flush=True)
elif modo == "prim":
    n = int(sys.argv[2])
    for tipo in ("isdb", "ntsc"):
        for s in (-8, -6, -4, 0, 10, 30, 55, 62, 65, 70):
            g = np.random.default_rng([16, s + 100, len(tipo)]); p = {m: [] for m in MOD}; ls = []
            for _ in range(n):
                x = G.ruido(N, g) + (G.isdb(N, g, s) if tipo == "isdb" else G.ntsc(N, g, s)); ls.append(L_DC(x))
                for m, v in lee(x).items(): p[m].append(v)
            a, b = np.array(p[MOD[0]]), np.array(p[MOD[1]])
            print(f"{tipo} {s:+3d} dB: L_DC {np.mean(ls):6.1f} (max {np.max(ls):6.1f}); no libre v3/ens {np.mean(a>=0.2):.3f}/{np.mean(b>=0.2):.3f}  emergencia {np.mean(a>=0.95):.3f}/{np.mean(b>=0.95):.3f}", flush=True)
if modo == "mix":
    # primario debil + fuga residual: la fuga nunca debe bajar p_A
    mf, n = sys.argv[2], int(sys.argv[3])
    for tipo in ("isdb", "ntsc"):
        for s in (-8, -6, -4):
            for L in (None, 10, 20, 30, 45):
                g = np.random.default_rng([17, s + 100, len(tipo), L or 0]); p = {m: [] for m in MOD}
                for _ in range(n):
                    x = G.ruido(N, g) + (G.isdb(N, g, s) if tipo == "isdb" else G.ntsc(N, g, s))
                    if L is not None: x = x + G.fuga(N, g, L, mf, g.uniform(-2000, 2000))
                    for m, v in lee(x).items(): p[m].append(v)
                a, b = np.array(p[MOD[0]]), np.array(p[MOD[1]])
                print(f"mix {mf} {tipo} {s:+3d} dB fuga {str(L):>4s}: no libre v3/ens {np.mean(a>=0.2):.3f}/{np.mean(b>=0.2):.3f}  p_A media v3/ens {a.mean():.3f}/{b.mean():.3f}", flush=True)

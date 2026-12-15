"""R13-1: p_A en la VS1 (LO en el centro de A) con la fuga propia en DC, segun como se evalua A.
uso: pa14.py <modelo_fuga> <nivel_dB> <n> [remota_dB]
modelo_fuga: g12 (Wiener 0.5 deg + blanco -140, el de ESQ/ia13), w05 (gv13, 0.5 deg, -140), w2 (2 deg, -140), b130 (0.5 deg, -130 dBc/Hz).
Metodos (todos sobre la misma captura):
  crudo     : dB sobre el piso de 50 ohm (como la v12)
  dc{w}     : idem con los bins de |f| <= w MHz a 0 dB (w = 0.3, 0.6, 1.0, 1.5)
  sub       : dB sobre el piso calibrado con el TX habilitado en ceros (misma fuga, 48 capturas independientes), y a 0 dB
              los bins donde ese piso supera al de 50 ohm en > 10 dB (minimo |f| <= 0.2 MHz)
  sub+2     : idem pero la fuga real 2 dB mas fuerte que en la calibracion (deriva)
remota_dB: agrega la fuga del TX remoto (Cliente) a ese nivel, con offset de 0-2 kHz, NO calibrada."""
import os
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"): os.environ.setdefault(_v, "1")
import sys, json, numpy as np
sys.path.insert(0, "/home/victors/Desktop/VRI/TVWS/IA"); sys.path.insert(0, "/tmp/claude-1000/s/890697729072/scratchpad/verif12/det"); sys.path.insert(0, "/tmp/claude-1000/s/890697729072/scratchpad/verif13/ia")
import nucleo as Nu, g12, gv13 as G
from inferencia import ChannelClassifier
import onnxruntime as ort
so = ort.SessionOptions(); so.intra_op_num_threads = 1
MOD = ("modelos_v3", "modelos_v3b_ens")
CL = {m: ChannelClassifier(f"/home/victors/Desktop/VRI/TVWS/IA/{m}/spectral_sense.onnx") for m in MOD}
for m in MOD: CL[m].session = ort.InferenceSession(f"/home/victors/Desktop/VRI/TVWS/IA/{m}/spectral_sense.onnx", so, providers=["CPUExecutionProvider"])
mf, L, n = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]); Lr = float(sys.argv[4]) if len(sys.argv) > 4 else None
N = int(4.17e-3 * G.FS); cA = 30; fLO = Nu.centro_canal_mhz(cA); fb = Nu.frecuencias_bins_mhz()
def fuga(g, lv):
    if mf == "g12": return g12.tono(N, g, lv, 0.0, 0.5)
    if mf == "w05": return G.fuga(N, g, lv, 0.0, 0.5, -140.0)
    if mf == "w2": return G.fuga(N, g, lv, 0.0, 2.0, -140.0)
    if mf == "b130": return G.fuga(N, g, lv, 0.0, 0.5, -130.0)
g0 = np.random.default_rng(9137)
piso50 = np.mean([Nu.calcular_psd(G.ruido(N, g0)) for _ in range(48)], axis=0)
pisoTX = np.mean([Nu.calcular_psd(G.ruido(N, g0) + fuga(g0, L)) for _ in range(48)], axis=0)
exc = pisoTX - piso50
zona = (np.abs(fb) <= 0.2) | (exc > 10.0)
wz = np.abs(fb[zona]).max()
print(f"PA14 fuga {mf} {L:.0f} dB remota {Lr}: piso TX en ceros sobre 50 ohm: max {exc.max():.1f} dB, en 1-2.8 MHz {exc[(np.abs(fb)>1)&(np.abs(fb)<2.8)].mean():.2f} dB; zona tapada |f| <= {wz:.3f} MHz", flush=True)
def lee(rel):
    return {m: CL[m].classify_entrada(Nu.escalar_entrada(rel), fLO)["canales"][cA]["prob_ocupado"] for m in MOD}
prims = [None, ("isdb", -8), ("isdb", -4), ("isdb", 0), ("isdb", 10), ("ntsc", -8), ("ntsc", -4), ("ntsc", 0), ("ntsc", 10)]
MET = ["crudo", "dc0.3", "dc0.6", "dc1.0", "dc1.5", "sub", "sub+2"]
res = {}
for pr in prims:
    out = {(me, m): [] for me in MET for m in MOD}
    g = np.random.default_rng([4242, int(L), len(mf), 0 if pr is None else len(pr[0]) * 100 + pr[1] + 50, 0 if Lr is None else int(Lr) + 1])
    for _ in range(n):
        base = G.ruido(N, g)
        if pr is not None:
            base = base + (G.isdb_tb(N, g, G.p_snr(pr[1])) if pr[0] == "isdb" else G.ntsc_m(N, g, G.p_snr(pr[1])))
        if Lr is not None:
            base = base + G.fuga(N, g, Lr, g.uniform(-2000, 2000), 2.0, -130.0)
        f = fuga(g, L); x = base + f
        x2 = base + f * 10 ** (2 / 20)
        r50 = Nu.iq_a_psd_rel_db(x, piso50)
        for m, v in lee(r50).items(): out[("crudo", m)].append(v)
        for w in (0.3, 0.6, 1.0, 1.5):
            r = r50.copy(); r[np.abs(fb) <= w] = 0.0
            for m, v in lee(r).items(): out[(f"dc{w}", m)].append(v)
        for nom, xx in (("sub", x), ("sub+2", x2)):
            r = Nu.iq_a_psd_rel_db(xx, pisoTX); r[zona] = 0.0
            for m, v in lee(r).items(): out[(nom, m)].append(v)
    nomp = "nada" if pr is None else f"{pr[0]}{pr[1]:+d}"
    for (me, m), v in out.items():
        a = np.array(v); res[f"{nomp}|{me}|{m}"] = v
    lin = "  ".join(f"{me}: " + "/".join(f"{np.mean(np.array(out[(me, m)]) >= 0.2):.2f}" for m in MOD) for me in MET)
    print(f"  {nomp:8s} no libre (p>=0.20) v3/ens -> {lin}", flush=True)
nombre = f"logs/pa14_{mf}_{int(L)}" + ("" if Lr is None else f"_r{int(Lr)}")
json.dump(res, open(nombre + ".json", "w"))

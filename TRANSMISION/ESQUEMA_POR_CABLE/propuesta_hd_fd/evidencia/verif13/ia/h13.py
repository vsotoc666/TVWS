"""verif13: arnes propio de R12-1 (mascara de toda emision propia + exclusion) y (b), con los dos ONNX del repo (solo lectura).
uso: h13.py ESC n   ESC = geo:offA:offX:dur  + tokens separados por ','
  geo in {vs1, vs2, rt}; dur en ms; tokens: f<dB> (fuga en A, con alias), ul<dB> (UL remoto en A), irr<dB> (imagen IQ del RX),
  isdbA<dB>, ntscA<dB> (primario en A), mask=a (solo A directo, v11), y X recibe los primarios de PRIMS.
Semilla base 9137 (propia)."""
import os
for _v in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS"): os.environ.setdefault(_v, "1")
import sys, zlib, json, numpy as np
sys.path.insert(0, "/home/victors/Desktop/VRI/TVWS/IA"); sys.path.insert(0, os.path.dirname(__file__))
import nucleo as Nu, gv13 as G
from inferencia import ChannelClassifier
import onnxruntime as ort
esc, n = sys.argv[1], int(sys.argv[2])
MOD = ("modelos_v3", "modelos_v3b_ens")
CL = {m: ChannelClassifier(f"/home/victors/Desktop/VRI/TVWS/IA/{m}/spectral_sense.onnx") for m in MOD}
_so = ort.SessionOptions(); _so.intra_op_num_threads = 1; _so.inter_op_num_threads = 1
for m in MOD: CL[m].session = ort.InferenceSession(f"/home/victors/Desktop/VRI/TVWS/IA/{m}/spectral_sense.onnx", _so, providers=["CPUExecutionProvider"])
geo, offA, offX, dur = esc.split(",")[0].split(":"); offA = float(offA); offX = float(offX); dur = float(dur) * 1e-3
toks = esc.split(",")[1:]
N = int(round(dur * G.FS)); fb = Nu.frecuencias_bins_mhz()
cA = 30; fLO = Nu.centro_canal_mhz(cA) - offA; cX = Nu.canal_en_frecuencia(fLO + offX)
enA = ((offA + 9.216) % 18.432) - 9.216          # posicion (plegada) de A en la captura
POS = [offA + m * 18.432 for m in range(-6, 7) if abs(offA + m * 18.432) <= 9.216 + 3.2]
tap = np.zeros(fb.size, bool)
for p_ in POS: tap |= np.abs(fb - p_) <= 3.2
EXCL_BIN = bool(np.any(tap & (np.abs(fb - offX) <= 2.8)))
mt = np.asarray(Nu.mascara_tramos(offX)) > 0; tr = np.zeros(mt.size, bool); tr[np.nonzero(tap)[0] // (fb.size // mt.size)] = True
EXCL_TR = bool(np.any(tr & mt))
tapA = np.abs(fb - offA) <= 3.2 if abs(offA) <= 9.216 + 3.2 else np.zeros(fb.size, bool)   # regla v11: solo A directo
g0 = np.random.default_rng(9137)
piso = np.mean([Nu.calcular_psd(G.ruido(N, g0)) for _ in range(48)], axis=0)
def val(t, pre):
    for x in toks:
        if x.startswith(pre) and x[len(pre):].lstrip("-").replace(".", "").isdigit(): return float(x[len(pre):])
    return None
def escena(g):
    x = G.ruido(N, g)
    lf = val(toks, "f"); pwb = val(toks, "pw"); pwb = -140.0 if pwb is None else (None if pwb == 0 else -pwb)
    x += G.fuga(N, g, 30 if lf is None else lf, enA * 1e6, 0.5, pwb)
    u = val(toks, "ul");  x += 0 if u is None else G.mover(G.ofdm_propio(N, g, G.p_snr(u)), enA * 1e6)
    s = val(toks, "isdbA"); x += 0 if s is None else G.mover(G.isdb_tb(N, g, G.p_snr(s)), enA * 1e6)
    s = val(toks, "ntscA"); x += 0 if s is None else G.mover(G.ntsc_m(N, g, G.p_snr(s)), enA * 1e6)
    return x
PRIMS = [None, ("isdb", -8), ("isdb", -6), ("ntsc", -8), ("ntsc", -6)]
def leer(m, rel):
    r = CL[m].classify_entrada(Nu.escalar_entrada(rel), fLO)["canales"]
    return r
print(f"H13 {esc}: A{cA} en {offA:+.2f} (en captura {enA:+.2f}) X{cX} en {offX:+.2f} N {N} POS {[round(p,2) for p in POS]} "
      f"EXCL bin {EXCL_BIN} tramo {EXCL_TR}", flush=True)
res = {}
for pr in PRIMS:
    c = {m: dict(crudo=0, v11=0, r12_sin_excl=0, r12=0, marc=0, Anl=0) for m in MOD}
    gg = np.random.default_rng([9137, zlib.crc32(esc.encode()), zlib.crc32(str(pr).encode())])
    for _ in range(n):
        g = np.random.default_rng(int(gg.integers(1 << 62)))
        x = escena(g)
        if pr is not None:
            s = G.isdb_tb(N, g, G.p_snr(pr[1])) if pr[0] == "isdb" else G.ntsc_m(N, g, G.p_snr(pr[1]))
            x = x + G.mover(s, offX * 1e6)
        irr = val(toks, "irr")
        if irr is not None: x = G.imagen_rx(x, irr, g)
        marca = G.detector_M(x, enA * 1e6) > G.ETA
        rel = Nu.iq_a_psd_rel_db(x, piso)
        r1 = rel.copy(); r1[tapA] = 0.0
        r2 = rel.copy(); r2[tap] = 0.0
        for m in MOD:
            cr = leer(m, rel); v11 = leer(m, r1); gn = leer(m, r2)
            pA = cr[cA]["prob_ocupado"] if (geo == "vs1" and cA in cr) else 0.0
            bl = marca or pA >= 0.20
            lib = lambda d: (cX in d) and d[cX]["prob_ocupado"] < 0.20
            k = c[m]; k["crudo"] += lib(cr); k["v11"] += lib(v11) and not bl; k["r12_sin_excl"] += lib(gn) and not bl
            k["r12"] += lib(gn) and not bl and not (EXCL_BIN or EXCL_TR); k["marc"] += marca; k["Anl"] += pA >= 0.20
    for m in MOD: print(f"  X {pr}: {m}: {c[m]}", flush=True)
    res[str(pr)] = c
json.dump(dict(esc=esc, n=n, excl_bin=EXCL_BIN, excl_tr=EXCL_TR, res=res), open(os.path.join(os.path.dirname(__file__), "logs", esc.replace(":", "_").replace(",", "__") + ".json"), "w"))

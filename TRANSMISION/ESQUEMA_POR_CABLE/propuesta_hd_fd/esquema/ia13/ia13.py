"""ia13 (copia de verif12/ia/ia_v12.py): regla R12-1 = mascara de toda posicion de emision propia (f_A + m*18.432 MHz, A directo, A parcial y alias), +-3.2 MHz, mas exclusion de X si su ventana +-2.8 se solapa. verif12: reglas (a) y (b) de R11-1 con los dos ONNX del repo (solo lectura), generadores y detector propios (verif12/det/g12.py).
uso: ia_v12.py escenario n     semilla base 3131
Para cada primario en X (None / ISDB -8 / -6 / NTSC -8 si aplica) cuenta X libre (prob < 0.20) con:
 crudo, a (mascara f_A +-3.2 MHz a 0 dB), b (A ocupado en VS1 con p>=0.20, o marcada), a+b, y b65 (A ocupado con p>=0.65)."""
import sys, zlib, numpy as np
sys.path.insert(0, "/home/victors/Desktop/VRI/TVWS/IA"); sys.path.insert(0, "/tmp/claude-1000/s/890697729072/scratchpad/verif12/det")
import nucleo as Nu, g12 as G
from inferencia import ChannelClassifier
esc, n = sys.argv[1], int(sys.argv[2])
CL = {m: ChannelClassifier(f"/home/victors/Desktop/VRI/TVWS/IA/{m}/spectral_sense.onnx") for m in ("modelos_v3", "modelos_v3b_ens")}
FS = G.FS; fb = Nu.frecuencias_bins_mhz()
# --- geometria por escenario: offA (MHz, posicion de A en la captura o None si A no es visible), offX, vs1 (LO en centro), dur
cA = 30
geo = dict(offA=0.0, offX=-6.0, vs1=True)
if esc.startswith("vs2") : geo = dict(offA=3.0, offX=-3.0, vs1=False)
if esc.startswith("vs1x+"): geo = dict(offA=0.0, offX=6.0, vs1=True)
if esc.startswith("vs2borde"): geo = dict(offA=9.0, offX=3.0, vs1=False)
if esc.startswith("rt_k"):   # captura re-sintonizada en geometria VS1 centrada en X; A a k canales (no visible); alias de A en la captura
    k = int(esc.split("_")[1][1:]); geo = dict(offA=6.0 * k, offX=0.0, vs1=False, retune=True)
if esc.startswith("vs2a21"): geo = dict(offA=21.0, offX=-3.0, vs1=False)  # VS2 con A a +21 MHz: alias en +2.57 (canal Z a +3), X a -3
dur = 4.17e-3 if (geo["vs1"] or geo.get("retune")) else 1e-3
N = int(dur * FS); offA = geo["offA"]; offX = geo["offX"]
aliasA = ((offA + 9.216) % 18.432) - 9.216     # donde cae A (directo o por alias) en la captura
visibleA = abs(offA) <= 9.216 + 2.8
fLO = Nu.centro_canal_mhz(cA) - offA; cX = Nu.canal_en_frecuencia(fLO + offX)
POS = [offA + m * 18.432 for m in range(-15, 16) if abs(offA + m * 18.432) <= 9.216 + 3.2]
EXCL = any(abs(p - offX) < 6.0 - 1e-9 for p in POS)
rng0 = np.random.default_rng(3131)
piso = np.mean([Nu.calcular_psd(G.awgn(N, rng0)) for _ in range(40)], axis=0)
def lect(m, x, mask_c=None):
    rel = Nu.iq_a_psd_rel_db(x, piso)
    if mask_c is not None:
        rel = rel.copy()
        for c_ in (mask_c if isinstance(mask_c, list) else [mask_c]): rel[np.abs(fb - c_) <= 3.2] = 0.0
    return CL[m].classify_entrada(Nu.escalar_entrada(rel), fLO)["canales"]
def enA(x):   # pone una senal generada en banda base en la posicion de A en la captura (con alias si |offA|>9.216)
    return G.shift(x, aliasA * 1e6)
def escena(r):
    x = G.awgn(N, r)
    nivel_fuga = 30
    if "fuga60" in esc: nivel_fuga = 60
    if "fuga70" in esc: nivel_fuga = 70
    for tok in esc.split("_"):
        if tok.startswith("fugaL"): nivel_fuga = float(tok[5:])
    x += G.tono(N, r, nivel_fuga, aliasA * 1e6, 0.5)
    if "ul" in esc.split("_"): x += enA(G.propio(N, r, G.pw(25)))
    for tok in esc.split("_"):
        if tok.startswith("ulL"): x += enA(G.propio(N, r, G.pw(float(tok[3:]))))
        if tok.startswith("isdbA"):
            s_ = float(tok[5:]); x += enA(G.isdb(N, r, G.pw(s_), 3, 1 / 8))
            if s_ >= 40: x += G.hombros(N, r, s_, aliasA * 1e6)
        if tok.startswith("ntscA"): x += enA(G.ntsc(N, r, G.pw(float(tok[5:]))))
        if tok.startswith("Y60"):   # vecino Y del otro lado de X (lejos de A) con ISDB de 60 dB
            offY = offX - 6.0 if offX <= offA else offX + 6.0
            x += G.shift(G.isdb(N, r, G.pw(60), 3, 1 / 8), offY * 1e6) + G.hombros(N, r, 60, offY * 1e6)
        if tok.startswith("dl"):    # DL propio de 50 dB que entra L muestras al final
            L = int(tok[2:]); d = G.propio(L + 10, r, G.pw(50)); x[N - L:] += enA(d[:L]) if False else G.shift(d[:L], aliasA * 1e6)
    if "img25" in esc: x = G.iq_imagen(x, 25, r)
    return x
prims = [None, ("isdb", -8), ("isdb", -6), ("ntsc", -8), ("ntsc", -4)]
print(f"IA13 POS {[round(p,3) for p in POS]} EXCL_X {EXCL}"); print(f"V12-IA {esc}: A canal {cA} en {offA:+.2f} MHz (en captura {aliasA:+.2f}, visible {visibleA}), X canal {cX} en {offX:+.1f}, dur {dur*1e3:.2f} ms, n {n}", flush=True)
for pr in prims:
    c = {m: dict(crudo=0, v11=0, gen=0, gen_b=0, gen_excl_b=0, Aocc=0, marc=0) for m in CL}
    rr = np.random.default_rng([3131, zlib.crc32(esc.encode()), 0 if pr is None else (hash(pr[0]) % 97) + pr[1] + 100])
    for _ in range(n):
        r = np.random.default_rng(int(rr.integers(1 << 31)))
        x = escena(r)
        if pr is not None:
            s = G.isdb(N, r, G.pw(pr[1]), 3, 1 / 8) if pr[0] == "isdb" else G.ntsc(N, r, G.pw(pr[1]))
            x = x + G.shift(s, offX * 1e6)
        marca = G.detector(x, offA * 1e6) > G.ETA
        for m in CL:
            cr = lect(m, x)
            v11 = lect(m, x, offA) if abs(offA) <= 9.216 + 2.8 else cr
            gn = lect(m, x, POS)
            pA = cr[cA]["prob_ocupado"] if (geo["vs1"] and cA in cr) else 0.0
            bl = marca or pA >= 0.20
            lib = lambda res: (cX in res) and res[cX]["prob_ocupado"] < 0.20
            cc = c[m]; cc["crudo"] += lib(cr); cc["v11"] += lib(v11); cc["gen"] += lib(gn)
            cc["gen_b"] += lib(gn) and not bl; cc["gen_excl_b"] += lib(gn) and not bl and not EXCL
            cc["Aocc"] += pA >= 0.20; cc["marc"] += marca
    for m in CL:
        print(f"  X {pr}: {m}: libres {c[m]}", flush=True)

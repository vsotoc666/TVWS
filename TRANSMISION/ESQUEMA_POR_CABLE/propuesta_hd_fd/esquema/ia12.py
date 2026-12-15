"""v11 (B1): reglas (a) mascara de A + resguardo y (b) captura con A ocupado o marcada no libera, con los ONNX del repo
(solo lectura). Generadores y detector de verif11/det/det11.py. Umbral de libre = el del repo para la geometria (0.20).
uso: ia12.py modelo n escenario   escenarios: vs1_ul, vs1_evac10, vs1_evac20, vs1_evac30, vs2_fuga60, vs2_fuga70, vs2_ul
Para cada primario en X (None, -8, -6, -4 dB) cuenta X libre: crudo, (a) con resguardo 3.0 / 3.2 MHz, (b) sola, (a)+(b)."""
import sys, numpy as np
sys.path.insert(0, "/home/victors/Desktop/VRI/TVWS/IA"); sys.path.insert(0, "/tmp/claude-1000/s/890697729072/scratchpad/verif11/det")
import nucleo as Nu, det11 as D
from inferencia import ChannelClassifier
modelo, n, esc = sys.argv[1], int(sys.argv[2]), sys.argv[3]
clf = ChannelClassifier(f"/home/victors/Desktop/VRI/TVWS/IA/{modelo}/spectral_sense.onnx")
vs1 = esc.startswith("vs1")
dur, offA, offX = (4.17e-3, 0.0, -6e6) if vs1 else (1e-3, 3e6, -3e6)
N = int(dur * D.FS); cA, cX = 30, 29; fLO = Nu.centro_canal_mhz(cA) - offA / 1e6
rng = np.random.default_rng(1211)
piso = np.mean([Nu.calcular_psd(D.ruido(N, rng)) for _ in range(40)], axis=0)
fb = Nu.frecuencias_bins_mhz()
GS = (3.0, 3.2)
def lectura(r, g):
    rel = Nu.iq_a_psd_rel_db(r, piso)
    if g: rel = rel.copy(); rel[np.abs(fb - offA / 1e6) <= g] = 0.0
    return clf.classify_entrada(Nu.escalar_entrada(rel), fLO)["canales"]
def escena(r0):
    x = D.ruido(N, r0)
    if esc == "vs1_ul": x = x + D.fuga(N, r0, 30, 0.0) + D.ofdm_propio(N, r0, D.pw(25))
    elif esc.startswith("vs1_evac"):
        x = x + D.fuga(N, r0, 30, 0.0) + D.isdb(N, r0, D.pw(float(esc[8:])), 3, 1/8) + D.ofdm_propio(N, r0, D.pw(25))
    elif esc.startswith("vs2_fuga"): x = x + D.fuga(N, r0, float(esc[8:]), offA)
    elif esc.endswith("_base"): pass
    elif esc == "vs2_ul": x = x + D.fuga(N, r0, 60, offA) + D.mezclar(D.ofdm_propio(N, r0, D.pw(25)), offA)
    return x
print(f"V11 {modelo} {esc} ({'VS1' if vs1 else 'VS2'}, A canal {cA} en {offA/1e6:+.0f} MHz, X canal {cX} en {offX/1e6:+.0f} MHz), {n} capturas, umbral 0.20")
for prim in (None, -8, -6, -4):
    c = {"crudo": 0, "a3.0": 0, "a3.2": 0, "b": 0, "a3.0+b": 0, "a3.2+b": 0, "A_ocupado": 0, "marcada": 0}
    r1 = np.random.default_rng([1211, 0 if prim is None else prim + 50])
    for _ in range(n):
        r0 = np.random.default_rng(int(r1.integers(1 << 30)))
        x = escena(r0)
        if prim is not None: x = x + D.mezclar(D.isdb(N, r0, D.pw(prim), 3, 1/8), offX)
        marca = D.metrica(x, offA) > D.ETA
        crudo = lectura(x, 0)
        Aocc = vs1 and crudo[cA]["prob_ocupado"] >= 0.20      # (b): A se lee solo en VS1 (R8-6)
        bloq = marca or Aocc
        c["A_ocupado"] += Aocc; c["marcada"] += marca
        lib = lambda res: res[cX]["prob_ocupado"] < 0.20
        c["crudo"] += lib(crudo); c["b"] += lib(crudo) and not bloq
        for g in GS:
            lg = lib(lectura(x, g)); c[f"a{g}"] += lg; c[f"a{g}+b"] += lg and not bloq
    print(f"  primario X {prim}: X libre {c}", flush=True)

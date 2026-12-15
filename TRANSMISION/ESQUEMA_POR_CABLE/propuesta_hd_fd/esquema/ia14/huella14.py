"""Huella espectral de la fuga en DC de la VS1 (PSD de nucleo, dB sobre el piso), para fijar el ancho de la mascara DC de R13-1.
Modelos: g12.tono (Wiener 0.5 deg + blanco -140 dBc/Hz, offset +-300 Hz) y gv13.fuga (Wiener 0.5/2 deg, blanco -140/-130 dBc/Hz)."""
import sys, numpy as np
sys.path.insert(0, "/home/victors/Desktop/VRI/TVWS/IA"); sys.path.insert(0, "/tmp/claude-1000/s/890697729072/scratchpad/verif12/det"); sys.path.insert(0, "/tmp/claude-1000/s/890697729072/scratchpad/verif13/ia")
import nucleo as Nu, g12, gv13 as G
N = int(4.17e-3 * G.FS); fb = Nu.frecuencias_bins_mhz()
g = np.random.default_rng(1); piso = np.mean([Nu.calcular_psd(G.ruido(N, g)) for _ in range(48)], axis=0)
casos = [("g12 0.5deg -140", lambda n, g, L: g12.tono(n, g, L, 0.0, 0.5)),
         ("gv13 0.5deg -140", lambda n, g, L: G.fuga(n, g, L, 0.0, 0.5, -140.0)),
         ("gv13 2deg -140", lambda n, g, L: G.fuga(n, g, L, 0.0, 2.0, -140.0)),
         ("gv13 0.5deg -130", lambda n, g, L: G.fuga(n, g, L, 0.0, 0.5, -130.0))]
for nombre, fn in casos:
    for L in (45, 60, 70, 80):
        rel = np.max([Nu.iq_a_psd_rel_db(G.ruido(N, g) + fn(N, g, L), piso) for _ in range(20)], axis=0)  # peor de 20
        def exc(d): return rel[np.abs(np.abs(fb) - d) < 0.025].max()
        # ancho donde el exceso (peor de 20) baja de 1 dB, buscando desde afuera
        lado = np.abs(fb); idx = np.where(rel > 1.0)[0]
        w = lado[idx].max() if len(idx) else 0
        # exceso fuera de la zona: mayor |f| con exceso >1 dB dentro de +-2.8
        dentro = idx[lado[idx] <= 2.8]; w = lado[dentro].max() if len(dentro) else 0
        print(f"{nombre:18s} {L} dB: exceso (peor de 20) a 0.2/0.3/0.5/0.75/1.0 MHz = {exc(0.2):5.1f}/{exc(0.3):5.1f}/{exc(0.5):5.1f}/{exc(0.75):5.1f}/{exc(1.0):5.1f} dB; >1 dB hasta {w:.3f} MHz; promedio en 1-2.8 MHz {10*np.log10(np.mean(10**(rel[(lado>1)&(lado<2.8)]/10))):.2f} dB", flush=True)

"""R13-1: estimador en linea del nivel de la fuga en DC desde la propia VS1 (sin hardware extra):
L_DC = 10log10( sum_{|f|<=0.2 MHz} (PSD - piso) / sum_todos piso ), en dB sobre el ruido por muestra. Se compara con el nivel simulado."""
import sys, numpy as np
sys.path.insert(0, "/home/victors/Desktop/VRI/TVWS/IA"); sys.path.insert(0, "/tmp/claude-1000/s/890697729072/scratchpad/verif12/det"); sys.path.insert(0, "/tmp/claude-1000/s/890697729072/scratchpad/verif13/ia")
import nucleo as Nu, g12, gv13 as G
N = int(4.17e-3 * G.FS); fb = Nu.frecuencias_bins_mhz(); g = np.random.default_rng(3)
piso = np.mean([Nu.calcular_psd(G.ruido(N, g)) for _ in range(48)], axis=0); pl = 10 ** (piso / 10)
def L_DC(x):
    p = 10 ** (Nu.calcular_psd(x) / 10); z = np.abs(fb) <= 0.2
    return 10 * np.log10(max(np.sum(p[z] - pl[z]), 1e-12) / np.sum(pl))
for nom, fn in (("g12", lambda L: g12.tono(N, g, L, 0.0, 0.5)), ("w2", lambda L: G.fuga(N, g, L, 0.0, 2.0, -140.0))):
    for L in (30, 40, 45, 50, 60, 70):
        e = [L_DC(G.ruido(N, g) + fn(L)) for _ in range(30)]
        print(f"{nom} nivel {L} dB: L_DC medio {np.mean(e):6.2f} dB, min {np.min(e):6.2f}, max {np.max(e):6.2f}")
e = [L_DC(G.ruido(N, g) + G.isdb_tb(N, g, G.p_snr(10))) for _ in range(20)]
print(f"sin fuga, ISDB +10 dB en A: L_DC max {np.max(e):.2f} dB")
e = [L_DC(G.ruido(N, g) + G.ntsc_m(N, g, G.p_snr(30))) for _ in range(20)]
print(f"sin fuga, NTSC +30 dB en A: L_DC max {np.max(e):.2f} dB")

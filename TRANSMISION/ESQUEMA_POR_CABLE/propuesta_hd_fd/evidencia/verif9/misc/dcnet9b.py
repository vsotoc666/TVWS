"""Verificador 9: variante del modelo independiente dcnet9 con w estimado sobre TODOS los pares desde el inicio del hueco
(el CFO de la SI es una propiedad estable del hardware) y el tono promediado en los ultimos 20 simbolos rotados con ese w.
Mide el residuo a partir del simbolo 60 del hueco (~6 ms)."""
import numpy as np
exec(open("dcnet9.py").read().split("print(\"V9 residuo")[0])
def corrida_larga(tnr_db, hz, pn_deg=0.13, n=400, desde=60):
    A = 10 ** (tnr_db / 20); w = 2 * np.pi * hz / FS
    t = tiempos(n + K + 1) + 320 + 64
    pn = np.cumsum(rng.standard_normal(len(t))) * np.deg2rad(pn_deg) / np.sqrt(20)
    ph0 = rng.uniform(0, 2 * np.pi)
    z = A * np.exp(1j * (w * t + pn + ph0)) + (rng.standard_normal(len(t)) + 1j * rng.standard_normal(len(t))) / np.sqrt(2)
    d = np.diff(t); pares = np.nonzero(d == 640)[0]
    err = []
    for m in range(desde, len(t) - 1):
        p = pares[pares < m]
        wh = np.angle(np.sum(z[p + 1] * np.conj(z[p]))) / 640
        h_t, h_z = t[m - K + 1:m + 1], z[m - K + 1:m + 1]; tc = h_t[-1]
        zc = np.mean(h_z * np.exp(1j * wh * (tc - h_t)))
        tt = tc + np.arange(-384, 256, 16); rec = zc * np.exp(1j * wh * (tt - tc))
        err.append(np.mean(np.abs(rec - A * np.exp(1j * (w * tt + pn[m] + ph0))) ** 2))
    return 10 * np.log10(np.mean(err))
print("V9 residuo (dB re ruido del bin DC), w sobre todo el hueco; columnas CFO de la SI")
for tnr in (-10, 0, 10, 20, 30):
    print(f"TNR {tnr:+3d} dB pend_larga: " + "  ".join(f"{hz}Hz {corrida_larga(tnr, hz):+6.1f}" for hz in (0, 3, 30, 100, 300, 1000)), flush=True)

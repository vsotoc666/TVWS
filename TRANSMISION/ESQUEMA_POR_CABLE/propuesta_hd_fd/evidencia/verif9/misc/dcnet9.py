"""Verificador 9 (R8-7), modelo independiente del estimador del bin DC: tono A*exp(j(w t + fase PN)) medido en el bin DC
cada 640 muestras (con la guarda de 430 en la mitad de cada trama UL FD) con ruido+ICI complejo de varianza 1; error
cuadratico medio de la reconstruccion del tono dentro del simbolo siguiente, media simple (v7) vs pendiente (v8), k=20.
Reporta el residuo relativo al ruido del bin (dB). Tono/ruido del bin (TNR) y CFO de la SI barridos."""
import numpy as np
rng = np.random.default_rng(99)
FS = 6.144e6; K = 20
def tiempos(n):
    t = []; x = 0
    for i in range(n):
        t.append(x); x += 640 + (430 if i % 20 == 9 else 0)
    return np.array(t, float)
def corrida(tnr_db, hz, est, pn_deg=0.13, n=400):
    A = 10 ** (tnr_db / 20); w = 2 * np.pi * hz / FS
    t = tiempos(n + K + 1) + 320 + 64
    pn = np.cumsum(rng.standard_normal(len(t))) * np.deg2rad(pn_deg) / np.sqrt(20)
    ph0 = rng.uniform(0, 2 * np.pi)
    z = A * np.exp(1j * (w * t + pn + ph0)) + (rng.standard_normal(len(t)) + 1j * rng.standard_normal(len(t))) / np.sqrt(2)
    err = []
    for m in range(K, len(t) - 1):
        h_t, h_z = t[m - K + 1:m + 1], z[m - K + 1:m + 1]
        tc = h_t[-1]
        if est == "pend":
            d = np.diff(h_t); pares = np.nonzero(d == 640)[0]
            num = np.sum(h_z[pares + 1] * np.conj(h_z[pares])); wh = np.angle(num) / 640
            zc = np.mean(h_z * np.exp(1j * wh * (tc - h_t)))
            tt = tc + np.arange(-384, 256, 16)
            rec = zc * np.exp(1j * wh * (tt - tc))
        else:
            tt = tc + np.arange(-384, 256, 16); rec = np.full(len(tt), np.mean(h_z))
        ver = A * np.exp(1j * (w * tt + pn[m] + ph0))
        err.append(np.mean(np.abs(rec - ver) ** 2))
    return 10 * np.log10(np.mean(err))
print("V9 residuo del tono (dB re ruido+ICI del bin DC), k=20; columnas: CFO de la SI")
hzs = (0, 3, 30, 100, 300, 1000)
for tnr in (-10, 0, 10, 20, 30):
    for est in ("media", "pend"):
        print(f"TNR {tnr:+3d} dB {est:5s}: " + "  ".join(f"{hz}Hz {corrida(tnr, hz, est):+6.1f}" for hz in hzs), flush=True)

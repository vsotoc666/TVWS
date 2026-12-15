"""v9: detector de contaminacion por UL en capturas de sensado (VS1 y VS2), a 18.432 MSPS, con desplazamiento digital
Delta = f_canal_activo - f_LO_RX. Dos ramas en paralelo (OR):
 (a) preambulo: desplazar -Delta, filtrar y diezmar x3 a 6.144 MSPS, trama_slot.sincronizar(r, "UL");
 (b) energia: PSD (Welch, 1024 puntos, 18 kHz) de bloques de 0.25 ms, potencia en |f - Delta| <= 2.6 MHz sin
     |f - Delta| < 100 kHz (fuga DC del TX propio), relativa al piso calibrado con el TX en ceros; contaminada si
     algun bloque supera UMBRAL dB. Error de calibracion del piso: uniforme +-CAL dB por captura.
Escenarios: ruido + tono de fuga del TX propio (30 dB sobre el piso, CFO 100 Hz) en Delta; + UL (slot completo,
QPSK, CFO 0.12) a SNR dada en la banda del canal, con inicio aleatorio (puede cubrir solo parte de la ventana).
uso: det9.py n delta_mhz dur_ms"""
import sys, numpy as np
from scipy.signal import resample_poly, welch
sys.path.insert(0, "/home/victors/Desktop/VRI/TVWS/TRANSMISION/pruebas/fase3_loopback_completo/prueba16_trama_slot")
import trama_slot as TS
from trama import frame_aleatorio, a_tiempo
FS = 18.432e6; UMBRAL = 1.5; CAL = 0.5
n, dmhz, dur = int(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3])
D = dmhz * 1e6; N = int(dur * 1e-3 * FS); rng = np.random.default_rng([919, int(dmhz * 10) + 100, int(dur * 10)])
def ul_18(rng):
    vs, _ = frame_aleatorio("UL", "QPSK", rng)
    pre = TS.ifft_mas_cp(TS.simbolo_preambulo("UL")); pre = pre / np.sqrt(np.mean(np.abs(pre) ** 2))
    cuerpo = a_tiempo(vs[1:]); cuerpo = cuerpo / np.sqrt(np.mean(np.abs(cuerpo) ** 2))
    x = np.concatenate([pre, cuerpo])           # preambulo del detector del repo (normalizado) + slot UL de la ESQ
    x = x * np.exp(2j * np.pi * 0.12 * np.arange(len(x)) / 512)
    return resample_poly(x, 3, 1)
def ventana_ul(snr_db, rng):
    x = ul_18(rng); bw = np.abs(np.fft.fftshift(np.fft.fft(x[:65536] if len(x) > 65536 else x)))
    p_in = np.mean(np.abs(x) ** 2)             # toda la potencia del UL cae en la banda ocupada (5.53 MHz)
    occ = 5.532e6 / FS
    g = np.sqrt(10 ** (snr_db / 10) * occ / p_in)  # SNR en la banda del canal = P_ul / (piso * 5.53 MHz)
    ini = int(rng.integers(-len(x) + N // 4, N - N // 4))
    out = np.zeros(N, complex)
    a, b = max(ini, 0), min(ini + len(x), N)
    out[a:b] = g * x[a - ini:b - ini]
    return out * np.exp(2j * np.pi * D * np.arange(N) / FS)      # el UL esta centrado en Delta
def detectar(r, cal_db):
    t = np.arange(len(r)); z = r * np.exp(-2j * np.pi * D * t / FS)
    pre = TS.sincronizar(resample_poly(z, 1, 3), "UL") is not None
    B = int(0.25e-3 * FS); ene = False
    for i in range(0, len(z) - B + 1, B):
        f, p = welch(z[i:i + B], fs=FS, nperseg=1024, return_onesided=False, detrend=False)
        m = (np.abs(f) <= 2.6e6) & (np.abs(f) >= 100e3)
        rel = 10 * np.log10(np.mean(p[m]) / (1.0 / FS)) - cal_db
        ene |= rel > UMBRAL
    return pre, ene
def base(rng):
    r = (rng.standard_normal(N) + 1j * rng.standard_normal(N)) / np.sqrt(2)
    t = np.arange(N)
    return r + 10 ** (30 / 20) * np.exp(1j * (2 * np.pi * (D + 100) * t / FS + rng.uniform(0, 6.28)))
res = {}
fa = [0, 0, 0]
for _ in range(n):
    p, e = detectar(base(rng), rng.uniform(-CAL, CAL)); fa[0] += p; fa[1] += e; fa[2] += p or e
print(f"V9 det Delta {dmhz:+.1f} MHz ventana {dur} ms: falsas alarmas (ruido + fuga 30 dB) preambulo {fa[0]}/{n} energia {fa[1]}/{n} OR {fa[2]}/{n}", flush=True)
for snr in (-10, -5, -3, 0, 5, 10):
    d = [0, 0, 0]; m = n // 4
    for _ in range(m):
        p, e = detectar(base(rng) + ventana_ul(snr, rng), rng.uniform(-CAL, CAL)); d[0] += p; d[1] += e; d[2] += p or e
    print(f"V9 det Delta {dmhz:+.1f} MHz ventana {dur} ms: UL a SNR {snr:+d} dB: preambulo {d[0]}/{m} energia {d[1]}/{m} OR {d[2]}/{m}", flush=True)

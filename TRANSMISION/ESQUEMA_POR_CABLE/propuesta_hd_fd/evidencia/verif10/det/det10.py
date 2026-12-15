"""verif10: detector de contaminacion R9-5 (rama de energia), implementacion propia segun §9.2 de ESPEC_v9:
desplazar por -Delta, bloques de 0.25 ms, Welch 1024 (18 kHz), potencia en |f| <= 2.6 MHz sin |f| < 100 kHz,
contra el piso calibrado (con error de calibracion uniforme +-0.5 dB), contaminada si algun bloque > piso + 1.5 dB.
Senales (todas a 18.432 MSPS, ruido termico de potencia 1 en toda la banda):
 - fuga del TX propio en Delta (tono, nivel L dB sobre la potencia total de ruido, CFO 100 Hz, ruido de fase)
 - UL contaminante: OFDM de la numerologia propia (FFT 512, CP 128 a 6.144 MSPS, 454 subportadoras QPSK) x3
 - primario ISDB-Tb (ruido plano de 5.572 MHz centrado en +1/7 MHz del centro del canal) en el canal activo
 - NTSC-M en el canal activo (portadora de video a -1.75 MHz + banda lateral de 4.2 MHz a -20 dB + audio +2.75 MHz)
 - TV adyacente (canal a +-6 MHz) con hombros de IM a -38 dBc
 - ruido ambiente no calibrado (sube el piso x dB en toda la banda) y deriva del piso
SNR de primario/UL = potencia en su banda / potencia de ruido en 5.532 MHz."""
import sys, numpy as np
from scipy.signal import welch, resample_poly
FS = 18.432e6; UMB = 1.5; CAL = 0.5
def ruido(N, rng, p=1.0): return (rng.standard_normal(N) + 1j * rng.standard_normal(N)) * np.sqrt(p / 2)
def banda(N, rng, f0, bw, p):
    W = np.fft.fft(ruido(N, rng)); f = np.fft.fftfreq(N, 1 / FS)
    W[np.abs(f - f0) > bw / 2] = 0; x = np.fft.ifft(W)
    return x * np.sqrt(p / np.mean(np.abs(x) ** 2))
def snr_a_p(snr_db): return 10 ** (snr_db / 10) * 5.532e6 / FS   # potencia total de la senal
def ofdm_ul(N, rng, snr_db, delta):
    nsim = int(np.ceil(N / 3 / 640)) + 2; sc = np.r_[26:252, 254:256, 257:259, 260:487]
    x = []
    for _ in range(nsim):
        v = np.zeros(512, complex); v[sc] = (rng.choice([-1, 1], len(sc)) + 1j * rng.choice([-1, 1], len(sc))) / np.sqrt(2)
        t = np.fft.ifft(np.fft.ifftshift(v)); x.append(np.r_[t[-128:], t])
    x = resample_poly(np.concatenate(x), 3, 1)
    L = int(rng.integers(N // 4, N + 1))                     # cubre al menos 1/4 de la ventana
    ini = int(rng.integers(0, N - L + 1)) if rng.random() < 0.5 else 0
    out = np.zeros(N, complex); out[ini:ini + L] = x[:L]
    out *= np.exp(2j * np.pi * 0.12 * 12e3 * np.arange(N) / FS)
    out *= np.sqrt(snr_a_p(snr_db) / np.mean(np.abs(x[:L]) ** 2))
    return out * np.exp(2j * np.pi * delta * np.arange(N) / FS)
def isdb(N, rng, snr_db, fc): return banda(N, rng, fc + 1e6 / 7, 5.572e6, snr_a_p(snr_db))
def ntsc(N, rng, snr_db, fc):
    t = np.arange(N) / FS; pv = snr_a_p(snr_db)
    v = np.exp(1j * (2 * np.pi * (fc - 1.75e6) * t + rng.uniform(0, 6.3)))
    lat = banda(N, rng, fc - 1.75e6 + 2.1e6, 4.2e6, 1.0) * np.sqrt(0.1)
    a = np.exp(1j * (2 * np.pi * (fc + 2.75e6) * t)) * np.sqrt(0.1)
    x = v + lat + a; return x * np.sqrt(pv / np.mean(np.abs(x) ** 2))
def adyacente(N, rng, snr_db, fc, hombro_dbc=-38):
    x = banda(N, rng, fc + 1e6 / 7, 5.572e6, snr_a_p(snr_db))
    h = banda(N, rng, fc + 1e6 / 7, 3 * 5.572e6, snr_a_p(snr_db) * 3 * 10 ** (hombro_dbc / 10))
    return x + h
def fuga(N, rng, nivel_db, delta, pn_deg=0.5):
    ph = np.cumsum(rng.standard_normal(N)); ph = (ph - ph.mean()) / (ph.std() + 1e-12) * np.deg2rad(pn_deg)
    return 10 ** (nivel_db / 20) * np.exp(1j * (2 * np.pi * (delta + 100) * np.arange(N) / FS + ph + rng.uniform(0, 6.3)))
def detectar(r, delta, cal_db, piso=1.0):
    z = r * np.exp(-2j * np.pi * delta * np.arange(len(r)) / FS); B = int(0.25e-3 * FS); mx = -99
    for i in range(0, len(z) - B + 1, B):
        f, p = welch(z[i:i + B], fs=FS, nperseg=1024, return_onesided=False, detrend=False)
        m = (np.abs(f) <= 2.6e6) & (np.abs(f) >= 100e3)
        mx = max(mx, 10 * np.log10(np.mean(p[m]) / (piso / FS)) - cal_db)
    return mx > UMB, mx
if __name__ == "__main__":
    n, dmhz, dur = int(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3]); esc = sys.argv[4]; par = [float(x) for x in sys.argv[5:]]
    D = dmhz * 1e6; N = int(dur * 1e-3 * FS); rng = np.random.default_rng([2026, 1214, int(dmhz * 10) + 500, int(dur * 100), len(esc), *[int(p * 10) + 1000 for p in par]])
    hits = 0; mxs = []
    for _ in range(n):
        r = ruido(N, rng) + fuga(N, rng, 30, D)
        if esc == "ul": r += ofdm_ul(N, rng, par[0], D)
        elif esc == "fuga": r = ruido(N, rng) + fuga(N, rng, par[0], D, par[1] if len(par) > 1 else 0.5)
        elif esc == "isdb": r += isdb(N, rng, par[0], D)
        elif esc == "ntsc": r += ntsc(N, rng, par[0], D)
        elif esc == "ady": r += adyacente(N, rng, par[0], D + par[1] * 1e6)
        elif esc == "ambiente": r = ruido(N, rng, 10 ** (par[0] / 10)) + fuga(N, rng, 30, D)
        elif esc == "imagen": r += banda(N, rng, -D + 1e6 / 7, 5.572e6, snr_a_p(par[0]) * 10 ** (-54 / 10))  # TV en el espejo, imagen RX -54 dB
        h, mx = detectar(r, D, rng.uniform(-CAL, CAL)); hits += h; mxs.append(mx)
    print(f"V10 det Delta {dmhz:+.1f} MHz {dur} ms esc {esc} {par}: contaminada {hits}/{n}  (exceso max por bloque: mediana {np.median(mxs):.2f} dB, max {np.max(mxs):.2f} dB)", flush=True)

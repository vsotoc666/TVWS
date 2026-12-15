"""verif14: generadores propios (independientes de g12/gv13/ia14). Captura compleja a 18.432 MSPS, ruido de potencia 1 por muestra.
SNR de un primario = potencia / ruido en 5.532 MHz (misma convencion que la ESPEC, para comparar cifras)."""
import numpy as np
FS = 18.432e6
BWREF = 5.532e6
N_VS1 = int(round(4.17e-3 * FS))
def p_snr(s): return 10 ** (s / 10) * BWREF / FS
def ruido(N, g): return (g.standard_normal(N) + 1j * g.standard_normal(N)) / np.sqrt(2)
def _norm(x, p): return x * np.sqrt(p / np.mean(np.abs(x) ** 2))
def _f(N): return np.fft.fftfreq(N, 1 / FS)

def isdb(N, g, snr_db, eco=True):
    """ISDB-Tb como ruido gaussiano conformado en frecuencia: meseta de 5.572 MHz centrada en +1/7 MHz, flancos de 20 kHz,
    con eco de multitrayecto (retardo 0.1-4 us, -15 a -4 dB)."""
    f = _f(N); fc = 1e6 / 7; h = 5.572e6 / 2
    H = np.clip((h - np.abs(f - fc)) / 20e3 + 0.5, 0, 1)
    X = (g.standard_normal(N) + 1j * g.standard_normal(N)) * H
    if eco:
        tau = g.uniform(0.1e-6, 4e-6); a = 10 ** (g.uniform(-15, -4) / 20) * np.exp(2j * np.pi * g.random())
        X = X * (1 + a * np.exp(-2j * np.pi * f * tau))
    return _norm(np.fft.ifft(X), p_snr(snr_db))

def ntsc(N, g, snr_db):
    """NTSC-M simplificado propio: portadora de video en -1.75 MHz (AM negativa, sincronismo 15.734 kHz),
    banda de video vestigial gaussiana, subportadora de color +3.58 MHz, audio FM en +2.75 MHz a -13 dB."""
    t = np.arange(N) / FS + g.uniform(0, 1e-3)
    lin = (t % 63.556e-6) < 4.7e-6
    amp = np.where(lin, 1.0, 0.35 + 0.25 * g.random())
    f = _f(N)
    V = (g.standard_normal(N) + 1j * g.standard_normal(N)) * (((f > -0.75e6) & (f < 4.2e6)) * np.exp(-np.abs(f) / 1.5e6))
    v = np.fft.ifft(V); v = 0.25 * v / np.sqrt(np.mean(np.abs(v) ** 2))
    col = 0.1 * np.exp(2j * np.pi * 3.579545e6 * t)
    vid = (amp + v + col) * np.exp(2j * np.pi * -1.75e6 * t)
    aud = np.sqrt(0.05) * np.exp(1j * (2 * np.pi * 2.75e6 * t + 3 * np.sin(2 * np.pi * 1e3 * t)))
    return _norm(vid + aud, p_snr(snr_db))

def fase_pll(N, g, meseta=-100.0, fc=150e3, piso=-145.0):
    """Ruido de fase con perfil de PLL: L(f) = meseta (dBc/Hz) hasta fc, -20 dB/dec despues, con piso; L(f) = S_phi(f)/2."""
    f = np.abs(_f(N)); f[0] = 1.0
    L = 10 ** (meseta / 10) / (1 + (f / fc) ** 2) + 10 ** (piso / 10)
    S = 2 * L  # PSD de fase bilateral rad^2/Hz
    X = (g.standard_normal(N) + 1j * g.standard_normal(N)) / np.sqrt(2) * np.sqrt(S * FS * N)
    ph = np.fft.ifft(X).real * np.sqrt(2)
    return ph

def fase_wiener(N, g, deg_rms, blanco=-140.0):
    w = np.cumsum(g.standard_normal(N)); w = w - np.linspace(w[0], w[-1], N) * 0  # sin quitar tendencia
    w = (w - w.mean()) / w.std() * np.deg2rad(deg_rms)
    if blanco is not None: w = w + g.standard_normal(N) * np.sqrt(10 ** (blanco / 10) * FS)
    return w

MODELOS = {
    "w05": lambda N, g: fase_wiener(N, g, 0.5, -140.0),
    "w2": lambda N, g: fase_wiener(N, g, 2.0, -140.0),
    "w05b130": lambda N, g: fase_wiener(N, g, 0.5, -130.0),
    "pll": lambda N, g: fase_pll(N, g, -100.0, 150e3, -145.0),   # propio: perfil de PLL, 0.23 deg rms (pesimista vs 0.13 deg del AD9361)
    "pll95": lambda N, g: fase_pll(N, g, -95.0, 150e3, -140.0),  # propio: 5 dB peor
    "plld": lambda N, g: fase_pll(N, g, -112.0, 150e3, -150.0),  # propio: ~0.14 deg rms, cerca del AD9361 (0.13 deg por LO, 800 MHz)
    "plld2": lambda N, g: fase_pll(N, g, -109.0, 150e3, -150.0), # propio: ~0.19 deg rms = dos LO (TX y RX) no correlados
}
def fuga(N, g, nivel_db, modelo, f_hz=0.0):
    ph = MODELOS[modelo](N, g)
    n = np.arange(N)
    return 10 ** (nivel_db / 20) * np.exp(1j * (2 * np.pi * (f_hz + g.uniform(-100, 100)) / FS * n + ph + g.uniform(0, 2 * np.pi)))

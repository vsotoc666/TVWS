"""verif15: generadores propios (no derivan de g12/g14v/pa15). Captura compleja a 18.432 MSPS, ruido de potencia 1 por muestra.
SNR de un primario = potencia / ruido en 5.532 MHz (convencion de la ESPEC). Fuga: potencia del tono / ruido total (= L_DC)."""
import numpy as np
FS = 18.432e6; BWREF = 5.532e6
N_VS1 = int(round(4.1667e-3 * FS))          # 76 800 muestras
def p_snr(s): return 10 ** (s / 10) * BWREF / FS
def ruido(N, g): return (g.standard_normal(N) + 1j * g.standard_normal(N)) / np.sqrt(2)
def _norm(x, p): return x * np.sqrt(p / np.mean(np.abs(x) ** 2))

def isdb_ofdm(N, g, snr_db):
    """ISDB-Tb modo 3 como OFDM real: 5617 portadoras a 992.06 Hz (BW 5.572 MHz) centradas en +1/7 MHz,
    64QAM, pilotos SP cada 12 portadoras con +2.5 dB, GI 1/8, 2 rayos (Rayleigh) con retardo 0.2-6 us."""
    nf = 18580; df = FS / nf; ncp = nf // 8
    k0 = int(round((1e6 / 7) / df)); kk = k0 + np.arange(-2808, 2809)
    out = []; s_off = g.integers(0, 12)
    while sum(len(o) for o in out) < N + nf + ncp:
        X = np.zeros(nf, complex)
        q = (g.integers(0, 8, kk.size) * 2 - 7 + 1j * (g.integers(0, 8, kk.size) * 2 - 7)) / np.sqrt(42)
        sp = ((np.arange(kk.size) + 3 * s_off) % 12 == 0); q[sp] = (4 / 3) * np.sign(g.standard_normal(sp.sum()))
        X[kk % nf] = q; s_off = (s_off + 1) % 4
        x = np.fft.ifft(X); out.append(np.concatenate([x[-ncp:], x]))
    x = np.concatenate(out); st = g.integers(0, nf); x = x[st:st + N]
    tau = int(g.uniform(0.2e-6, 6e-6) * FS)
    a = (g.standard_normal() + 1j * g.standard_normal()) / np.sqrt(2) * 10 ** (g.uniform(-12, -3) / 20)
    y = x.copy(); y[tau:] += a * x[:-tau] if tau > 0 else 0
    return _norm(y, p_snr(snr_db))

def ntsc_vsb(N, g, snr_db):
    """NTSC-M propio: AM negativa sobre la portadora de video (-1.75 MHz), sincronismo horizontal 15.734 kHz (4.7 us),
    luminancia aleatoria por linea con detalle, burst/croma a 3.579545 MHz, VSB (-0.75..+4.2 MHz), FM de audio +4.5 MHz (-10 dB)."""
    t = np.arange(N) / FS + g.uniform(0, 2e-3); H = 1 / 15734.26
    ph = (t % H) / H; linea = np.floor(t / H).astype(int)
    lum = np.random.default_rng(int(g.integers(1 << 30))).uniform(0.2, 0.9, linea.max() - linea.min() + 2)[linea - linea.min()]
    det = np.fft.ifft(np.fft.fft(g.standard_normal(N)) * (np.abs(np.fft.fftfreq(N, 1 / FS)) < 3e6)).real
    det = 0.08 * det / det.std()
    m = np.clip(lum + det, 0, 1)
    sync = ph < (4.7e-6 / H)
    nivel = np.where(sync, 1.0, 0.75 - 0.625 * m)       # 1 = punta de sincronismo, 0.125 = blanco
    croma = 0.15 * np.exp(2j * np.pi * 3.579545e6 * t + 1j * g.uniform(0, 6.3)) * (~sync)
    bb = nivel + croma
    f = np.fft.fftfreq(N, 1 / FS); B = np.fft.fft(bb) * ((f > -0.75e6) & (f < 4.2e6))
    vid = np.fft.ifft(B) * np.exp(2j * np.pi * -1.75e6 * t)
    aud = np.sqrt(0.1 * np.mean(np.abs(vid) ** 2)) * np.exp(1j * (2 * np.pi * 2.75e6 * t + (25e3 / 1e3) * np.sin(2 * np.pi * 1e3 * t)))
    return _norm(vid + aud, p_snr(snr_db))

def fase_perfil(N, g, meseta, fc, piso):
    """Ruido de fase con L(f) = meseta/(1+(f/fc)^2) + piso (dBc/Hz), SSB. Varianza = 2*int_0^inf L(f) df.
    Sintesis: espectro bilateral de fase S2(f) = L(f), real."""
    f = np.abs(np.fft.fftfreq(N, 1 / FS))
    L = 10 ** (meseta / 10) / (1 + (f / fc) ** 2) + 10 ** (piso / 10)
    X = (g.standard_normal(N) + 1j * g.standard_normal(N)) * np.sqrt(L * FS * N / 2)
    X[0] = 0
    return np.fft.ifft(X).real * np.sqrt(2)

def fase_wiener(N, g, deg, blanco=-140.0):
    w = np.cumsum(g.standard_normal(N)); w = (w - w.mean()) / w.std() * np.deg2rad(deg)
    return w + g.standard_normal(N) * np.sqrt(10 ** (blanco / 10) * FS)

MODELOS = {
    "w05": lambda N, g: fase_wiener(N, g, 0.5), "w2": lambda N, g: fase_wiener(N, g, 2.0),
    "pll": lambda N, g: fase_perfil(N, g, -100, 150e3, -145), "plld": lambda N, g: fase_perfil(N, g, -112, 150e3, -150),
    "plld2": lambda N, g: fase_perfil(N, g, -109, 150e3, -150), "pll95": lambda N, g: fase_perfil(N, g, -95, 150e3, -140),
}
def fuga(N, g, L_db, modelo, f_hz=None):
    if f_hz is None: f_hz = g.uniform(-3000, 3000)
    n = np.arange(N)
    return 10 ** (L_db / 20) * np.exp(1j * (2 * np.pi * f_hz / FS * n + MODELOS[modelo](N, g) + g.uniform(0, 2 * np.pi)))

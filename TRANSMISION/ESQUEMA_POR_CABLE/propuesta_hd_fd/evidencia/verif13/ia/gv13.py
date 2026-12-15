"""verif13: generadores y detector propios (implementacion independiente de g12/ia13), escritos desde el texto de ESPEC_v12.
Captura compleja a 18.432 MSPS, ruido termico de potencia 1 por muestra. SNR = potencia de la senal / ruido en 5.532 MHz."""
import numpy as np
from scipy.signal import firwin, lfilter, resample_poly
FS = 18.432e6
BW = 5.532e6
def p_snr(snr_db): return 10 ** (snr_db / 10) * BW / FS
def ruido(N, g, p=1.0): return np.sqrt(p / 2) * (g.standard_normal(N) + 1j * g.standard_normal(N))
def norm(x, p): return x * np.sqrt(p / max(np.mean(np.abs(x) ** 2), 1e-30))
def mover(x, f_hz, fase=0.0): return x * np.exp(1j * (2 * np.pi * f_hz / FS * np.arange(len(x)) + fase))

# ---- OFDM propio: FFT 512 a 6.144 MSPS, CP 128, subportadoras -230..230 sin DC, 16QAM; x3 con resample_poly
def ofdm_propio(N, g, p, cfo_hz=None):
    nsym = N // 1920 + 4
    X = np.zeros((nsym, 512), complex)
    k = np.r_[-230:0, 1:231]
    a = np.array([-3., -1., 1., 3.])
    X[:, k % 512] = g.choice(a, (nsym, k.size)) + 1j * g.choice(a, (nsym, k.size))
    t = np.fft.ifft(X, axis=1)
    s = np.hstack([t[:, -128:], t]).ravel()
    u = resample_poly(s, 3, 1)
    off = int(g.integers(0, 1920)); u = u[off:off + N]
    cf = g.uniform(-1500, 1500) if cfo_hz is None else cfo_hz
    return mover(norm(u, p), cf, g.uniform(0, 2 * np.pi))

# ---- ISDB-Tb modo 3 (FFT 8192, 5617 portadoras, fs 512/63 MHz), GI 1/8, 64QAM, eco, centro +1/7 MHz
def isdb_tb(N, g, p, gi=1/8, eco=True):
    nfft, nc = 8192, 5617; cp = int(nfft * gi); fs0 = 512e6 / 63
    nsym = int(np.ceil(N / 2.268 / (nfft + cp))) + 2
    q = np.arange(-7, 8, 2) / np.sqrt(42)
    out = []
    for _ in range(nsym):
        v = np.zeros(nfft, complex); i0 = nfft // 2 - nc // 2
        v[i0:i0 + nc] = g.choice(q, nc) + 1j * g.choice(q, nc)
        s = np.fft.ifft(np.fft.ifftshift(v)); out.append(np.r_[s[-cp:], s])
    x = np.concatenate(out)
    if eco:
        d = int(g.integers(2, 70)); a = 10 ** (g.uniform(-14, -5) / 20) * np.exp(2j * np.pi * g.random())
        x = x + a * np.r_[np.zeros(d), x[:-d]]
    x = resample_poly(x[int(g.integers(0, nfft)):], 567, 250)[:N]
    if len(x) < N: x = np.resize(x, N)
    return mover(norm(x, p), 1e6 / 7, g.uniform(0, 2 * np.pi))

# ---- NTSC-M simplificado (propio): portadora de video en -1.75 MHz con AM negativa de video aleatorio con sincronismo,
#      banda lateral vestigial, subportadora de color en +3.58 del video, audio FM en +2.75 MHz del centro a -10 dB
def ntsc_m(N, g, p):
    t = (np.arange(N) + g.integers(0, 10**6)) / FS
    H = 63.5555e-6; ph = np.mod(t, H)
    vid = lfilter(firwin(63, 2.5e6, fs=FS), 1, g.standard_normal(N)) * 0.6 + 0.5
    nivel = np.where(ph < 4.7e-6, 1.0, np.clip(0.75 - 0.6 * np.clip(vid, 0, 1), 0.125, 0.75))
    col = 0.08 * np.cos(2 * np.pi * 3.579545e6 * t + 0.3 * np.sin(2 * np.pi * 60 * t))
    bb = nivel + np.where(ph < 4.7e-6, 0, col)
    B = np.fft.fft(bb); f = np.fft.fftfreq(N, 1 / FS)
    w = np.clip((f + 1.25e6) / 0.5e6, 0, 1) * np.clip((4.45e6 - f) / 0.3e6, 0, 1)
    video = np.fft.ifft(B * w) * np.exp(2j * np.pi * -1.75e6 * t)
    fm = 2 * np.pi * 25e3 * np.cumsum(np.cos(2 * np.pi * g.uniform(200, 4000) * t)) / FS
    audio = np.sqrt(0.1 * np.mean(np.abs(video) ** 2)) * np.exp(1j * (2 * np.pi * 2.75e6 * t + fm))
    return norm(video + audio, p)

# ---- fuga (tono) con ruido de fase de Wiener (rms en grados)
def fuga(N, g, nivel_db, f_hz, pn_deg=0.5, pn_blanco_dbchz=-140.0):
    """Tono a nivel_db sobre el ruido por muestra; ruido de fase de Wiener (pn_deg rms) + piso blanco de fase (dBc/Hz; None = sin)."""
    w = np.cumsum(g.standard_normal(N)); w = (w - w.mean()) / (w.std() + 1e-12) * np.deg2rad(pn_deg)
    if pn_blanco_dbchz is not None: w = w + g.standard_normal(N) * np.sqrt(10 ** (pn_blanco_dbchz / 10) * FS)
    return 10 ** (nivel_db / 20) * np.exp(1j * (2 * np.pi * (f_hz + g.uniform(-200, 200)) / FS * np.arange(N) + w + g.uniform(0, 6.3)))

def imagen_rx(x, irr_db, g):
    """Imagen IQ del receptor: x + eps*conj(x), espejo alrededor del LO de RX."""
    return x + 10 ** (-irr_db / 20) * np.exp(1j * g.uniform(0, 6.3)) * np.conj(x)

# ---- detector por CP de la ESPEC v12 §9.2 (pasos 1-7), implementado de nuevo
_H = firwin(301, 2.9e6, fs=FS)
def detector_M(cap, delta_hz, ndc=16):
    z = mover(cap, -delta_hz)
    y = lfilter(_H, 1, np.r_[z, np.zeros(150)])[150:][::3]
    k = np.ones(ndc) / ndc
    y = y - np.convolve(y, k, mode="same")
    a, b = y[:-512], y[512:]
    pr = a * np.conj(b); e = 0.5 * (np.abs(a) ** 2 + np.abs(b) ** 2)
    K = len(pr) // 640
    P = pr[:K * 640].reshape(K, 640).sum(0); E = e[:K * 640].reshape(K, 640).sum(0)
    Pc = np.r_[P, P[:127]]; Ec = np.r_[E, E[:127]]
    cP = np.cumsum(np.r_[0, Pc]); cE = np.cumsum(np.r_[0, Ec])
    S = cP[128:128 + 640] - cP[:640]; Es = cE[128:128 + 640] - cE[:640]
    return float(np.max(np.abs(S - S.mean())) / Es.mean())
ETA = 0.30

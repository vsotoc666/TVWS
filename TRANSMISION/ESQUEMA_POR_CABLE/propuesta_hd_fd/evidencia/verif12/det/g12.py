"""verif12: generadores y detector propios (implementacion independiente de det11/det12), a partir del texto de ESPEC_v11 §9.2.
Captura a 18.432 MSPS, ruido termico complejo de potencia 1. SNR = potencia de la senal / ruido en 5.532 MHz.
Semilla base 2024 (propia)."""
import os, numpy as np
from scipy.signal import firwin, lfilter, resample_poly
FS = 18.432e6
ETA = 0.30
NDC = int(os.environ.get("NDC", "16"))
ESIM = os.environ.get("ESIM", "1") == "1"
H = firwin(301, 2.9e6, fs=FS)
def pw(snr_db, bw=5.532e6): return 10 ** (snr_db / 10) * bw / FS
def awgn(N, rng, p=1.0): return np.sqrt(p / 2) * (rng.normal(size=N) + 1j * rng.normal(size=N))
def setp(x, p): return x * np.sqrt(p / (np.mean(np.abs(x) ** 2) + 1e-30))
def shift(x, f, ph=0.0): return x * np.exp(1j * (2 * np.pi * f * np.arange(len(x)) / FS + ph))

# ---------------- detector (pasos 1-7) ----------------
def detector(cap, delta_hz):
    z = shift(cap, -delta_hz)
    zf = lfilter(H, 1.0, np.r_[z, np.zeros(150)])[150:]          # compensa el retardo de grupo (150)
    y = zf[::3]
    if NDC > 1:
        c = np.cumsum(np.r_[np.zeros(1), y]); h = NDC // 2
        idx = np.arange(len(y)); lo = np.clip(idx - h, 0, len(y)); hi = np.clip(idx - h + NDC, 0, len(y))
        y = y - (c[hi] - c[lo]) / np.maximum(hi - lo, 1)
    a, b = y[:-512], y[512:]
    p = a * np.conj(b)
    e = (np.abs(a) ** 2 + np.abs(b) ** 2) / 2 if ESIM else np.abs(a) ** 2
    K = len(p) // 640
    P = p[:K * 640].reshape(K, 640).sum(0); E = e[:K * 640].reshape(K, 640).sum(0)
    S = np.array([P[(m + np.arange(128)) % 640].sum() for m in range(640)])
    Es = np.array([E[(m + np.arange(128)) % 640].sum() for m in range(640)])
    return float(np.max(np.abs(S - S.mean())) / Es.mean())

# ---------------- senales ----------------
_IF = firwin(181, 2.95e6, fs=FS) * 3
def propio(N, rng, p, frac=1.0, cfo=None, mod=16):
    """OFDM propio: 512 @ 6.144 MSPS, CP 128, +-230 subportadoras sin DC, 16QAM/QPSK; interpolado x3 con FIR propio."""
    ns = N // (3 * 640) + 3
    k = np.r_[-230:0, 1:231]
    X = np.zeros((ns, 512), complex)
    lv = np.array([-3, -1, 1, 3]) / np.sqrt(10) if mod == 16 else np.array([-1, 1]) / np.sqrt(2)
    X[:, k % 512] = rng.choice(lv, (ns, len(k))) + 1j * rng.choice(lv, (ns, len(k)))
    t = np.fft.ifft(X, axis=1); s = np.concatenate([t[:, -128:], t], axis=1).ravel()
    u = np.zeros(3 * len(s), complex); u[::3] = s
    u = lfilter(_IF, 1.0, u)[90:]
    u = u[int(rng.integers(0, 3 * 640)):][:N]
    L = int(round(frac * N)); out = np.zeros(N, complex)
    if L > 0:
        i0 = int(rng.integers(0, N - L + 1)); out[i0:i0 + L] = setp(u[:L], p)
    cf = rng.uniform(-2000, 2000) if cfo is None else cfo
    return shift(out, cf, rng.uniform(0, 2 * np.pi))

def isdb(N, rng, p, modo=3, gi=1/8, multi=True):
    nfft = 2048 * 2 ** (modo - 1); nc = 13 * 108 * 2 ** (modo - 1) + 1; cp = int(nfft * gi)
    fs0 = 512e6 / 63
    ns = int(np.ceil(N * fs0 / FS / (nfft + cp))) + 2
    kk = np.arange(nc)
    wk = rng.choice([-1.0, 1.0], nc)
    cont = rng.choice(nc, max(1, nc // 40), replace=False)
    tm = rng.choice(nc, max(1, nc // 60), replace=False)
    l0 = int(rng.integers(0, 4)); prev = np.ones(len(tm))
    q = np.array([-7, -5, -3, -1, 1, 3, 5, 7]) / np.sqrt(42)
    out = []
    for l in range(ns):
        d = rng.choice(q, nc) + 1j * rng.choice(q, nc)
        sp = (kk % 12) == 3 * ((l + l0) % 4)
        d[sp] = 4 / 3 * wk[sp]; d[cont] = 4 / 3 * wk[cont]
        prev = prev * (1 if rng.random() < 0.9 else -1); d[tm] = prev
        v = np.zeros(nfft, complex); st = nfft // 2 - nc // 2
        v[st:st + nc] = d
        sym = np.fft.ifft(np.fft.ifftshift(v))
        out.append(np.r_[sym[-cp:], sym])
    x = np.concatenate(out)
    if multi:
        dly = int(rng.integers(1, int(fs0 * 10e-6))); g = 10 ** (rng.uniform(-15, -6) / 20) * np.exp(2j * np.pi * rng.random())
        x = x + g * np.r_[np.zeros(dly), x[:-dly]]
    x = x[int(rng.integers(0, nfft + cp)):]
    x = resample_poly(x, 567, 250)
    if len(x) < N: x = np.r_[x, x][:N]
    return shift(setp(x[:N], p), 1e6 / 7, rng.uniform(0, 6.28))

def ntsc(N, rng, p, audio_mhz=2.75):
    """NTSC-M propio. Video en -1.75 MHz del centro, AM negativa, VSB (-0.75..+4.2 MHz alrededor del video),
    croma QAM en +3.58 del video, audio FM en video+4.5 = +2.75 MHz del centro, -10 dB."""
    t = (np.arange(N) + rng.uniform(0, 1e5)) / FS
    Hl = 1 / 15734.264; ph = t % Hl; line = np.floor(t / Hl)
    field_line = line % 262.5
    sync = ph < 4.7e-6
    burst = (ph > 5.3e-6) & (ph < 7.8e-6)
    active = (ph >= 10.9e-6) & (field_line >= 21)
    vsync = field_line < 9
    img = 40 + 30 * np.sin(2 * np.pi * (ph / Hl) * rng.uniform(1, 4) + field_line / 30 + rng.uniform(0, 6)) \
          + 10 * np.cos(2 * np.pi * (ph / Hl) * 17 + line / 7)
    ire = np.where(sync | (vsync & (ph < Hl / 2 - 4.7e-6)), -40.0, np.where(active, img, 0.0))
    fsc = 3.579545e6
    chroma = np.where(active, 20 * np.cos(2 * np.pi * fsc * t + 0.5 * np.sin(line / 5)), 0) + np.where(burst, 20 * np.sin(2 * np.pi * fsc * t), 0)
    amp = 0.75 - (ire + chroma) / 100 * 0.625
    A = np.fft.fft(amp); f = np.fft.fftfreq(N, 1 / FS)
    vsb = np.clip((f + 1.25e6) / 0.5e6, 0, 1) * np.clip((4.45e6 - f) / 0.5e6, 0, 1)
    vsb[np.abs(f) < 1] = 1
    bb = np.fft.ifft(A * vsb)
    video = bb * np.exp(2j * np.pi * -1.75e6 * t)
    fm = 2 * np.pi * 25e3 * np.cumsum(np.sin(2 * np.pi * rng.uniform(300, 3000) * t)) / FS
    aud = np.sqrt(np.mean(np.abs(video) ** 2) * 0.1) * np.exp(1j * (2 * np.pi * audio_mhz * 1e6 * t + fm))
    return setp(video + aud, p)

def lte(N, rng, p, bw=5):
    nfft = {5: 512, 10: 1024}[bw]; fs0 = 15e3 * nfft; nsc = {5: 300, 10: 600}[bw]
    k = np.r_[-nsc // 2:0, 1:nsc // 2 + 1]
    cps = [int(160 * nfft / 2048)] + [int(144 * nfft / 2048)] * 6
    ns = int(N * fs0 / FS / (nfft + cps[1])) + 16; out = []
    for i in range(ns):
        v = np.zeros(nfft, complex); v[k % nfft] = (rng.choice([-1, 1], len(k)) + 1j * rng.choice([-1, 1], len(k))) / np.sqrt(2)
        s = np.fft.ifft(v); cp = cps[i % 7]; out.append(np.r_[s[-cp:], s])
    x = np.concatenate(out)[int(rng.integers(0, 3000)):]
    up, dn = (12, 5) if bw == 5 else (6, 5)      # 7.68->18.432 = 12/5 ; 15.36->18.432 = 6/5
    x = resample_poly(x, up, dn)[:N]
    return setp(x, p)

def tono(N, rng, nivel_db, f, pn_deg=0.5, foff=None):
    """Fuga: tono a nivel_db sobre el ruido por muestra; ruido de fase Wiener (rms pn_deg) + blanco -140 dBc/Hz."""
    w = np.cumsum(rng.normal(size=N)); w = (w - w.mean()) / (w.std() + 1e-12) * np.deg2rad(pn_deg)
    w = w + rng.normal(size=N) * np.sqrt(10 ** (-140 / 10) * FS)
    fo = rng.uniform(-300, 300) if foff is None else foff
    return 10 ** (nivel_db / 20) * np.exp(1j * (2 * np.pi * (f + fo) * np.arange(N) / FS + w + rng.uniform(0, 6.28)))

def iq_imagen(x, irr_db, rng):
    g = 10 ** (-irr_db / 20) * np.exp(1j * rng.uniform(0, 6.28))
    return x + g * np.conj(x)

def hombros(N, rng, snr, fc):
    """TV con hombros de IM a -38 dB (3 anchos)."""
    W = np.fft.fft(awgn(N, rng)); f = np.fft.fftfreq(N, 1 / FS)
    W[np.abs(f - fc - 1e6 / 7) > 3 * 5.572e6 / 2] = 0
    return setp(np.fft.ifft(W), pw(snr) * 3 * 10 ** (-3.8))

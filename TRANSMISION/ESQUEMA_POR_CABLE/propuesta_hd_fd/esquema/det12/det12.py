"""v11 (ESQ, copia de verif11/det/det11.py): detector con NDC por entorno (16 por defecto) y E simetrica.
verif11: detector por CP de R10-1, implementacion propia a partir del texto de §9.2 (no importa det10p ni det10).
Generadores propios a 18.432 MSPS, ruido termico de potencia 1. SNR = potencia en la banda de la senal / ruido en 5.532 MHz.
uso: det11.py n delta_mhz dur_ms esc [par...]   semilla base 1111"""
import sys, os, numpy as np
from scipy.signal import firwin, oaconvolve, resample_poly
FS = 18.432e6
LPF = firwin(301, 2.9e6, fs=FS)
ETA = float(os.environ.get("ETA", "0.30"))
NDC = int(os.environ.get("NDC", "16"))
def pw(snr_db, bw=5.532e6): return 10 ** (snr_db / 10) * bw / FS
def ruido(N, rng, p=1.0): return (rng.standard_normal(N) + 1j * rng.standard_normal(N)) * np.sqrt(p / 2)
def norm(x, p): return x * np.sqrt(p / np.mean(np.abs(x) ** 2))
def mezclar(x, f): return x * np.exp(2j * np.pi * f * np.arange(len(x)) / FS)
# --- detector (pasos 1-7 de §9.2) ---
def metrica(r, delta):
    z = mezclar(r, -delta)
    y = oaconvolve(z, LPF, mode="same")[::3]
    y = y - oaconvolve(y, np.ones(NDC) / NDC, mode="same")
    p = y[:-512] * np.conj(y[512:])
    e = (np.abs(y[:-512]) ** 2 + np.abs(y[512:]) ** 2) / 2      # v11: E simetrica
    K = len(p) // 640
    P = p[:K * 640].reshape(K, 640).sum(0); E = e[:K * 640].reshape(K, 640).sum(0)
    Pc = np.r_[P, P[:127]]; Ec = np.r_[E, E[:127]]
    S = np.convolve(Pc, np.ones(128), "valid")[:640]; Es = np.convolve(Ec, np.ones(128), "valid")[:640]
    return float(np.max(np.abs(S - S.mean())) / Es.mean())
# --- senales ---
SC_UL = np.r_[26:252, 254:256, 257:259, 260:487]   # pool + control propio (UL usa 252/253/259; da igual para el CP)
def ofdm_propio(N, rng, p, cp=128, nfft=512, frac=1.0, cfo_hz=1440.0, preambulo=False):
    ns = int(np.ceil(N / 3 / (nfft + cp))) + 2; x = []
    for i in range(ns):
        v = np.zeros(nfft, complex)
        if preambulo and i == 0:
            idx = SC_UL[SC_UL % 2 == 0]; v[idx] = rng.choice([-1, 1], len(idx)) * np.sqrt(2)
        else:
            v[SC_UL] = (rng.choice([-1, 1], len(SC_UL)) + 1j * rng.choice([-1, 1], len(SC_UL))) / np.sqrt(2)
        t = np.fft.ifft(np.fft.ifftshift(v)); x.append(np.r_[t[-cp:], t])
    x = resample_poly(np.concatenate(x), 3, 1)[:N]
    out = np.zeros(N, complex); L = int(frac * N); ini = int(rng.integers(0, N - L + 1))
    out[ini:ini + L] = x[:L]
    return mezclar(norm(out, p * N / max(L, 1)) if L else out, cfo_hz)
def isdb(N, rng, p, modo=3, gi=1/8, pilotos=True):
    nfft = {1: 2048, 2: 4096, 3: 8192}[modo]; nc = 13 * 108 * 2 ** (modo - 1) + 1; cp = int(nfft * gi)
    fs0 = 512e6 / 63; ns = int(np.ceil(N / (FS / fs0) / (nfft + cp))) + 2
    k = np.arange(nc); w = rng.choice([-1, 1], nc)           # PRBS de pilotos fija por portadora
    l0 = int(rng.integers(0, 4)); x = []
    for l in range(ns):
        d = (rng.choice([-1, 1, -3, 3], nc) + 1j * rng.choice([-1, 1, -3, 3], nc)) / np.sqrt(10)
        if pilotos:
            sp = (k % 12) == 3 * ((l + l0) % 4); d[sp] = 4 / 3 * w[sp]
            cpil = (k % 97) == 0; d[cpil] = 4 / 3 * w[cpil]        # continuas/TMCC aproximadas en posiciones fijas
        v = np.zeros(nfft, complex); v[nfft // 2 - nc // 2: nfft // 2 - nc // 2 + nc] = d
        t = np.fft.ifft(np.fft.ifftshift(v)); x.append(np.r_[t[-cp:], t])
    x = np.concatenate(x); off = int(rng.integers(0, nfft + cp)); x = x[off:]
    x = resample_poly(x, 567, 250)[:N]
    return mezclar(norm(x, p), 1e6 / 7)
def ntsc(N, rng, p):
    """NTSC-M real: AM-VSB negativa con sincronismo horizontal (63.556 us), blanking, croma 3.58 MHz y audio FM +4.5 MHz.
    Portadora de video en -1.75 MHz del centro del canal (canal 6 MHz: video a 1.25 MHz del borde)."""
    fsb = FS; t = np.arange(N) / fsb; H = 1 / 15734.264
    ph = (t + rng.uniform(0, H)) % H
    # nivel IRE -> amplitud de portadora (negativa): sync -40 IRE = 100 %, blanking 0 IRE = 75 %, blanco 100 IRE = 12.5 %
    ire = np.where(ph < 4.7e-6, -40.0, np.where(ph < 10.9e-6, 0.0, 0.0))
    act = ph >= 10.9e-6
    linea = np.floor((t + rng.uniform(0, H)) / H)
    contenido = 50 + 40 * np.sin(2 * np.pi * (linea / 262.5 * 3 + ph / H * rng.uniform(1, 6)))  # rampa de luminancia que cambia por linea
    ire = np.where(act, contenido, ire)
    amp = 0.75 - (ire / 100.0) * 0.625
    amp = amp + np.where(act, 0.1 * np.cos(2 * np.pi * 3.579545e6 * t + rng.uniform(0, 6.3)), 0)  # croma
    # VSB: filtrar la banda lateral inferior a ~0.75 MHz
    W = np.fft.fft(amp - amp.mean()); f = np.fft.fftfreq(N, 1 / fsb)
    W[(f < -0.75e6) | (f > 4.2e6)] = 0
    bb = amp.mean() + np.fft.ifft(W)
    v = bb * np.exp(2j * np.pi * (-1.75e6) * t)
    aud = np.exp(1j * (2 * np.pi * (-1.75e6 + 4.5e6) * t + 25e3 / 1e3 * np.sin(2 * np.pi * 1e3 * t))) * 10 ** (-10 / 20) * np.abs(bb).mean()
    return norm(v + aud, p)
def banda(N, rng, f0, bw, p):
    W = np.fft.fft(ruido(N, rng)); f = np.fft.fftfreq(N, 1 / FS); W[np.abs(f - f0) > bw / 2] = 0
    return norm(np.fft.ifft(W), p)
def adyacente(N, rng, snr, fc, tipo="isdb"):
    x = isdb(N, rng, pw(snr), 3, 1/8) if tipo == "isdb" else banda(N, rng, 1e6 / 7, 5.572e6, pw(snr))
    x = mezclar(x, fc)
    h = banda(N, rng, fc + 1e6 / 7, 3 * 5.572e6, pw(snr) * 3 * 10 ** (-38 / 10))
    return x + h
def fuga(N, rng, nivel_db, f, pn_deg=0.5):
    ph = np.cumsum(rng.standard_normal(N)); ph = (ph - ph.mean()) / (ph.std() + 1e-12) * np.deg2rad(pn_deg)
    return 10 ** (nivel_db / 20) * np.exp(1j * (2 * np.pi * (f + 100) * np.arange(N) / FS + ph + rng.uniform(0, 6.3)))
def lte(N, rng, p, bw_mhz=5):
    """LTE FDD DL: 15 kHz, CP normal (160/144 a 30.72 MSPS, slot de 0.5 ms), FFT segun ancho."""
    nfft = {5: 512, 10: 1024}[bw_mhz]; fs0 = nfft * 15e3; nrb = {5: 25, 10: 50}[bw_mhz]; nsc = 12 * nrb
    cps = [int(160 * nfft / 2048)] + [int(144 * nfft / 2048)] * 6; x = []
    nsym = int(np.ceil(N / (FS / fs0) / (nfft + cps[1]))) + 14
    for i in range(nsym):
        v = np.zeros(nfft, complex); k = np.r_[nfft // 2 - nsc // 2: nfft // 2, nfft // 2 + 1: nfft // 2 + nsc // 2 + 1]
        v[k] = (rng.choice([-1, 1], len(k)) + 1j * rng.choice([-1, 1], len(k))) / np.sqrt(2)
        t = np.fft.ifft(np.fft.ifftshift(v)); cp = cps[i % 7]; x.append(np.r_[t[-cp:], t])
    x = np.concatenate(x); x = x[int(rng.integers(0, 2000)):]
    from fractions import Fraction
    fr = Fraction(int(FS), int(fs0)).limit_denominator(1000)
    x = resample_poly(x, fr.numerator, fr.denominator)[:N]
    return norm(x, p)
if __name__ == "__main__":
    n, dmhz, dur, esc = int(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]; par = [float(x) for x in sys.argv[5:]]
    D = dmhz * 1e6; N = int(round(dur * 1e-3 * FS))
    Da = ((D + 9.216e6) % 18.432e6) - 9.216e6          # donde cae el canal activo dentro de la captura
    rng = np.random.default_rng([1111, int(dmhz * 100) + 5000, int(dur * 100), sum(map(ord, esc)), *[int(q * 10) + 1000 for q in par]])
    hits = 0; ms = []
    for _ in range(n):
        r = ruido(N, rng) + fuga(N, rng, 30, Da)
        if esc == "ruido": pass
        elif esc == "ul": r += mezclar(ofdm_propio(N, rng, pw(par[0]), frac=par[1] if len(par) > 1 else 1.0), Da)
        elif esc == "isdb": r += mezclar(isdb(N, rng, pw(par[0]), int(par[1]), 1 / par[2]), Da)
        elif esc == "isdbcap":   # ISDB en todos los canales de la captura (LO en borde: +-3, +-9; LO en centro: 0, +-6)
            for c in ([-9e6, -3e6, 3e6, 9e6] if par[1] else [-6e6, 0, 6e6]): r += mezclar(isdb(N, rng, pw(par[0]), 3, 1 / 8), c)
        elif esc == "ntsc": r += mezclar(ntsc(N, rng, pw(par[0])), Da)
        elif esc == "ady": r += adyacente(N, rng, par[0], Da + par[1] * 1e6)
        elif esc == "ambiente": r = ruido(N, rng, 10 ** (par[0] / 10)) + fuga(N, rng, 30, Da)
        elif esc == "fuga": r = ruido(N, rng) + fuga(N, rng, par[0], Da, par[1])
        elif esc == "imagen": r += banda(N, rng, -Da + 1e6 / 7, 5.572e6, pw(par[0]) * 10 ** (-54 / 10))
        elif esc == "lte": r += mezclar(lte(N, rng, pw(par[0]), int(par[1])), Da)
        elif esc == "par":   # otro par TVWS con la misma numerologia en el canal (co-canal)
            r += mezclar(ofdm_propio(N, rng, pw(par[0])), Da)
        elif esc == "dlpre":  # DL propio del Gateway (SI) que se mete par[1] muestras (a 18.432) al final de la captura
            L = int(par[1]); x = ofdm_propio(L + 6000, rng, pw(par[0]), preambulo=True, frac=1.0)
            r[N - L:] += x[:L] if L > 0 else 0
        elif esc == "ul+fuga": r = ruido(N, rng) + fuga(N, rng, par[1], Da) + mezclar(ofdm_propio(N, rng, pw(par[0])), Da)
        elif esc == "ul+ady": r += mezclar(ofdm_propio(N, rng, pw(par[0])), Da) + adyacente(N, rng, par[1], Da + par[2] * 1e6)
        elif esc == "ul+isdb": r += mezclar(ofdm_propio(N, rng, pw(par[0])), Da) + mezclar(isdb(N, rng, pw(par[1]), 3, 1 / 8), Da)
        elif esc == "ul+ntsc": r += mezclar(ofdm_propio(N, rng, pw(par[0])), Da) + mezclar(ntsc(N, rng, pw(par[1])), Da)
        else: raise SystemExit("esc?")
        m = metrica(r, D); ms.append(m); hits += m > ETA
    ms = np.array(ms)
    print(f"V11-ESQ NDC {NDC} det D {dmhz:+.2f} MHz {dur} ms {esc} {par}: marcadas {hits}/{n} ETA {ETA} M med {np.median(ms):.3f} p99 {np.quantile(ms,.99):.3f} max {ms.max():.3f} min {ms.min():.3f}", flush=True)

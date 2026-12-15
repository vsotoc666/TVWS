"""v10 (R10-1): detector de contaminacion propio de la numerologia: autocorrelacion del CP (retardo 512 a 6.144 MSPS)
plegada con el periodo de simbolo (640), con la componente estacionaria restada. Escenarios: los generadores del
verificador (verif10/det/det10.py, solo lectura) mas ISDB-Tb como OFDM real (modo 3, FFT 8192, guarda 1/8, 8.127 MSPS).
Detector:
  z = captura * e^{-j2 pi Delta t}; y = FIR paso bajo 301 coef. a 2.9 MHz y diezmado x3 (6.144 MSPS); y -= media movil de 128 (fuga DC);
  p[n] = y[n] y*[n+512]; P[m] = sum_k p[m+640k]; E[m] = sum_k (|y[m+640k]|^2+|y[m+640k+512]|^2)/2;
  S, Es = suma circular de 128 de P y de E; M = max_m |S[m] - media_m S| / media_m Es; contaminada si M > ETA.
uso: det10p.py n delta_mhz dur_ms esc [par...]   (esc: ruido | ul | isdb | isdbofdm | ntsc | ady | ambiente | fuga | imagen | ul+isdb | ul+ady)"""
import sys, numpy as np
from scipy.signal import resample_poly
sys.path.insert(0, "/tmp/claude-1000/s/890697729072/scratchpad/verif10/det")
import det10 as V
from scipy.signal import firwin
FS = V.FS; LPF = firwin(301, 2.9e6, fs=18.432e6); NDC = int(__import__("os").environ.get("NDC", "128")); ETA = float(__import__("os").environ.get("ETA", "0.25"))
def isdb_ofdm(N, rng, snr_db, fc):
    nfft, cp, nc = 8192, 1024, 5617
    nsim = int(np.ceil(N / 2.268 / (nfft + cp))) + 1; x = []
    for _ in range(nsim):
        v = np.zeros(nfft, complex); k = np.arange(nfft // 2 - nc // 2, nfft // 2 + nc // 2 + 1)
        v[k] = (rng.choice([-1, 1], len(k)) + 1j * rng.choice([-1, 1], len(k))) / np.sqrt(2)
        t = np.fft.ifft(np.fft.ifftshift(v)); x.append(np.r_[t[-cp:], t])
    x = resample_poly(np.concatenate(x), 567, 250)[:N]
    x = x * np.exp(2j * np.pi * (fc + 1e6 / 7) * np.arange(N) / FS)
    return x * np.sqrt(V.snr_a_p(snr_db) / np.mean(np.abs(x) ** 2))
def metrica(r, delta):
    z = r * np.exp(-2j * np.pi * delta * np.arange(len(r)) / FS)
    y = np.convolve(z, LPF, mode="same")[::3]                  # paso bajo de canal (|f| < 2.9 MHz) y diezmado x3
    y = y - np.convolve(y, np.ones(NDC) / NDC, mode="same")      # quita la fuga DC (+-6144/NDC kHz)
    p = y[:-512] * np.conj(y[512:]); e = (np.abs(y[:-512]) ** 2 + np.abs(y[512:]) ** 2) / 2
    ns = len(p) // 640
    P = p[:ns * 640].reshape(ns, 640).sum(0); E = e[:ns * 640].reshape(ns, 640).sum(0)
    k = np.ones(128)
    S = np.convolve(np.r_[P, P[:127]], k, "valid")[:640]; Es = np.convolve(np.r_[E, E[:127]], k, "valid")[:640]
    return np.max(np.abs(S - S.mean())) / Es.mean()
if __name__ == "__main__":
    n, dmhz, dur, esc = int(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]; par = [float(x) for x in sys.argv[5:]]
    D = dmhz * 1e6; N = int(dur * 1e-3 * FS)
    rng = np.random.default_rng([2026, 1215, int(dmhz * 10) + 500, int(dur * 100), len(esc), *[int(p * 10) + 1000 for p in par]])
    hits = 0; ms = []
    for _ in range(n):
        r = V.ruido(N, rng) + V.fuga(N, rng, 30, D)
        if esc == "ul": r += V.ofdm_ul(N, rng, par[0], D)
        elif esc == "ul+isdb": r += V.ofdm_ul(N, rng, par[0], D) + isdb_ofdm(N, rng, par[1], D)
        elif esc == "ul+ady": r += V.ofdm_ul(N, rng, par[0], D) + V.adyacente(N, rng, par[1], D + par[2] * 1e6)
        elif esc == "fuga": r = V.ruido(N, rng) + V.fuga(N, rng, par[0], D, par[1] if len(par) > 1 else 0.5)
        elif esc == "isdb": r += V.isdb(N, rng, par[0], D)
        elif esc == "isdbofdm": r += isdb_ofdm(N, rng, par[0], D)
        elif esc == "ntsc": r += V.ntsc(N, rng, par[0], D)
        elif esc == "ady": r += V.adyacente(N, rng, par[0], D + par[1] * 1e6)
        elif esc == "ambiente": r = V.ruido(N, rng, 10 ** (par[0] / 10)) + V.fuga(N, rng, 30, D)
        elif esc == "imagen": r += V.banda(N, rng, -D + 1e6 / 7, 5.572e6, V.snr_a_p(par[0]) * 10 ** (-54 / 10))
        m = metrica(r, D); ms.append(m); hits += m > ETA
    ms = np.array(ms)
    print(f"V10P det Delta {dmhz:+.1f} MHz {dur} ms esc {esc} {par}: marcada {hits}/{n} (ETA {ETA}; M mediana {np.median(ms):.3f} p99 {np.quantile(ms,0.99):.3f} max {ms.max():.3f} min {ms.min():.3f})", flush=True)

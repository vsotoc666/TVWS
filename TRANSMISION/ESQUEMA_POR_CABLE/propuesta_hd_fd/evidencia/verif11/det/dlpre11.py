"""verif11: SI del DL propio (preambulo + simbolos, 50 dB) que se mete L muestras (a 18.432 MSPS) al inicio o al final de la captura.
Dos definiciones de E (paso 5 de §9.2 es ambigua): 'n' = |y[n]|^2 (n en [0, len-512)), 'sim' = (|y[n]|^2 + |y[n+512]|^2)/2 (det10p)."""
import sys, numpy as np, det11 as D
from scipy.signal import oaconvolve
def metrica(r, delta, edef):
    z = D.mezclar(r, -delta); y = oaconvolve(z, D.LPF, mode="same")[::3]; y = y - oaconvolve(y, np.ones(128) / 128, mode="same")
    p = y[:-512] * np.conj(y[512:]); e = np.abs(y[:-512]) ** 2 if edef == "n" else (np.abs(y[:-512]) ** 2 + np.abs(y[512:]) ** 2) / 2
    K = len(p) // 640; P = p[:K*640].reshape(K, 640).sum(0); E = e[:K*640].reshape(K, 640).sum(0)
    S = np.convolve(np.r_[P, P[:127]], np.ones(128), "valid")[:640]; Es = np.convolve(np.r_[E, E[:127]], np.ones(128), "valid")[:640]
    return np.max(np.abs(S - S.mean())) / Es.mean()
dur, dm = float(sys.argv[1]), float(sys.argv[2]); N = int(round(dur * 1e-3 * D.FS)); Dd = dm * 1e6
rng = np.random.default_rng([1111, 77, int(dur * 100), int(dm)])
for lado in ("fin", "ini"):
    for L in (300, 600, 1000, 1536, 2000, 4000):
        for edef in ("n", "sim"):
            ms = []
            for _ in range(100):
                r = D.ruido(N, rng) + D.fuga(N, rng, 30, Dd)
                x = D.ofdm_propio(L + 6000, rng, D.pw(50), preambulo=True)
                if lado == "fin": r[N - L:] += x[:L]
                else: r[:L] += x[len(x) - 6000 - L: len(x) - 6000][:L] if False else x[6000:6000 + L] * 0 + x[-L:]
                ms.append(metrica(r, Dd, edef))
            ms = np.array(ms)
            print(f"dlpre {dur} ms D {dm:+.0f} SI 50 dB al {lado} L={L} ({L/18.432:.0f} us) E={edef}: marcadas {int(np.sum(ms>0.30))}/100 M med {np.median(ms):.3f} max {ms.max():.3f}", flush=True)

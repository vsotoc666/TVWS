"""v11: detector por CP con la media DC de NDC muestras y E simetrica (|y[n]|^2+|y[n+512]|^2)/2. uso: det11b.py (barrido)"""
import sys, numpy as np
sys.path.insert(0, "/tmp/claude-1000/s/890697729072/scratchpad/verif11/det"); import det11 as D
from scipy.signal import oaconvolve
def metrica(r, delta, ndc=128):
    z = D.mezclar(r, -delta); y = oaconvolve(z, D.LPF, mode="same")[::3]
    y = y - oaconvolve(y, np.ones(ndc) / ndc, mode="same")
    p = y[:-512] * np.conj(y[512:]); e = (np.abs(y[:-512]) ** 2 + np.abs(y[512:]) ** 2) / 2
    K = len(p) // 640
    P = p[:K * 640].reshape(K, 640).sum(0); E = e[:K * 640].reshape(K, 640).sum(0)
    S = np.convolve(np.r_[P, P[:127]], np.ones(128), "valid")[:640]; Es = np.convolve(np.r_[E, E[:127]], np.ones(128), "valid")[:640]
    return float(np.max(np.abs(S - S.mean())) / Es.mean())
if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 100
    for dur, off in ((4.17e-3, 0.0), (1e-3, 3e6)):
        N = int(dur * D.FS)
        for ndc in (128, 32, 16):
            r = np.random.default_rng(77); res = {}
            for nom, f in (("ruido", lambda: D.ruido(N, r)),
                           ("fuga60pn2", lambda: D.ruido(N, r) + D.fuga(N, r, 60, off, 2.0)),
                           ("fuga70pn0.5", lambda: D.ruido(N, r) + D.fuga(N, r, 70, off)),
                           ("isdb30", lambda: D.ruido(N, r) + D.mezclar(D.isdb(N, r, D.pw(30)), off)),
                           ("ul25+fuga60", lambda: D.ruido(N, r) + D.fuga(N, r, 60, off) + D.mezclar(D.ofdm_propio(N, r, D.pw(25)), off)),
                           ("ul25+fuga70", lambda: D.ruido(N, r) + D.fuga(N, r, 70, off) + D.mezclar(D.ofdm_propio(N, r, D.pw(25)), off)),
                           ("ul25", lambda: D.ruido(N, r) + D.mezclar(D.ofdm_propio(N, r, D.pw(25)), off))):
                m = np.array([metrica(f(), off, ndc) for _ in range(n)])
                res[nom] = f"{(m > 0.30).sum()}/{n} [{m.min():.3f}-{m.max():.3f}]"
            print(f"dur {dur*1e3:.2f} ms Delta {off/1e6:+.0f} NDC {ndc}: {res}", flush=True)

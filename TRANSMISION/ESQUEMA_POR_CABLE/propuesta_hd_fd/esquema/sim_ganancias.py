"""(1) Perforado 3/4 de hoy (1,1,1,0,1,0) vs 802.11 (1,1,1,0,0,1).
(2) Ganancia de entrelazador + LLR ponderado en canal selectivo (eco40 de
sim_canal, y canal Prueba 16) y en AWGN. Umbral = SNR a PER 10 %."""
import json
import numpy as np
from sim_mcs import simular, umbral
from phy import FFT, DC
from sim_canal import CANALES

def H_de(canal):
    h = np.zeros(64, complex)
    for t, a in CANALES[canal]:
        h[t] = a
    h /= np.linalg.norm(h)
    Hf = np.fft.fftshift(np.fft.fft(h, FFT))
    from phy import POOL
    return Hf[np.array(POOL)]

def barrido(mcs, s0, paso, n=500, **kw):
    snrs, pers = [], []
    s = s0
    for _ in range(14):
        per, e, m = simular(mcs, s, n, rng=np.random.default_rng(int(100 * s) + mcs), max_err=150, **kw)
        snrs.append(s); pers.append(per)
        if per < 0.02:
            break
        s += paso
    return umbral(snrs, pers, 0.1), list(zip(snrs, pers))

res = {}
# (1) perforado
for mcs, s0 in ((2, 5.0), (4, 11.5)):
    for t in ("3/4", "3/4_hoy"):
        u, c = barrido(mcs, s0, 0.5, tasa_override=t)
        res[f"perf_MCS{mcs}_{t}"] = u
        print(f"perforado MCS{mcs} {t}: PER10% {u:.2f} dB", flush=True)
# (2) entrelazador/LLR
for canal in ("eco40", "p16", None):
    H = H_de(canal) if canal else None
    for mcs, s0 in ((1, 2.5), (4, 11.0), (7, 18.0)):
        for etiqueta, kw in (("completo", {}), ("sin_entrelazador", {"interleave": False}),
                             ("LLR_sin_ponderar", {"ponderar": False}), ("decision_dura", {"llr_hard": True})):
            if canal is None and etiqueta in ("LLR_sin_ponderar",):
                continue
            u, c = barrido(mcs, s0, 1.0 if canal else 0.5, H=H, **kw)
            res[f"{canal}_MCS{mcs}_{etiqueta}"] = u
            print(f"{canal} MCS{mcs} {etiqueta:18s}: PER10% {u if u is None else round(u,2)} dB", flush=True)
        json.dump(res, open("ganancias.json", "w"), indent=1)

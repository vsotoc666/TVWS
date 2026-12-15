"""PER vs SNR por MCS con la cadena real: perforado 802.11, entrelazador por
simbolo (2 permutaciones, podado), Gray normalizado, LLR max-log ponderado,
Viterbi blando de GNU Radio. Canal: AWGN por subportadora (CSI ideal) o un
canal selectivo fijo por subportadora (H dado), siempre con la rejilla nueva
(397/398 subportadoras de datos por simbolo, n = 2..21 del slot).

SNR = Es/N0 por subportadora de datos (lo que mide el estimador por pilotos).
"""
import argparse
import json
import sys
import time
import numpy as np
from phy import (MCS, Constelacion, perforar, despuncturar, entrelazar, desentrelazar,
                 datos, offset, SIMB_DATOS, MODS)
from decoders import DECODERS

SC_POR_SIMB = [len(datos(offset(n))) for n in SIMB_DATOS]


def simular(mcs, snr_db, n_frames, L=1500, rng=None, dec="cc", escala=10.0, H=None,
            interleave=True, ponderar=True, tasa_override=None, lote=60, llr_hard=False,
            sigma_mal=1.0, max_err=None, devolver_llr=False):
    rng = rng or np.random.default_rng(0)
    mod, tasa = MCS[mcs]
    if tasa_override:
        tasa = tasa_override
    cons = Constelacion(mod)
    nb = cons.nb
    madre_fn, dec_fn = DECODERS[dec]
    sigma2 = 10 ** (-snr_db / 10)
    errores, hechos = 0, 0
    while hechos < n_frames:
        m = min(lote, n_frames - hechos)
        frames = [rng.integers(0, 256, L, dtype=np.uint8).tobytes() for _ in range(m)]
        madres = [madre_fn(f) for f in frames]
        cods = [perforar(c, tasa) for c in madres]
        stream = np.concatenate(cods)
        # repartir en simbolos OFDM
        llr_stream = np.empty(len(stream))
        p, si = 0, 0
        while p < len(stream):
            nsd = SC_POR_SIMB[si % len(SC_POR_SIMB)]
            ncb = nsd * nb
            blk = stream[p:p + ncb]
            if len(blk) < ncb:
                blk = np.concatenate([blk, rng.integers(0, 2, ncb - len(blk)).astype(np.uint8)])
            x = cons.mapear(entrelazar(blk, nsd, nb) if interleave else blk)
            if H is None:
                h = np.ones(nsd)
            else:
                h = H[(np.arange(nsd) + 37 * si) % len(H)]
            nz = np.sqrt(sigma2 / 2) * (rng.standard_normal(nsd) + 1j * rng.standard_normal(nsd))
            y = h * x + nz
            z = y / h
            w = np.abs(h) ** 2 / (sigma2 * sigma_mal) if ponderar else np.full(nsd, 1 / sigma2)
            ll = cons.llr(z, w)
            if llr_hard:
                ll = np.sign(ll) * 4.0
            ll = desentrelazar(ll, nsd, nb) if interleave else ll
            n_ok = min(ncb, len(stream) - p)
            llr_stream[p:p + n_ok] = ll[:n_ok]
            p += ncb
            si += 1
        # por frame
        llrs, q = [], 0
        for c, mm in zip(cods, madres):
            llrs.append(despuncturar(llr_stream[q:q + len(c)], len(mm), tasa))
            q += len(c)
        if devolver_llr:
            return frames, llrs
        outs = dec_fn(llrs, L, escala)
        errores += sum(o != f for o, f in zip(outs, frames))
        hechos += m
        if max_err and errores >= max_err:
            break
    return errores / hechos, errores, hechos


def umbral(snrs, pers, objetivo):
    """SNR donde la PER cruza el objetivo (interpolacion lineal en log10 PER)."""
    snrs, pers = np.array(snrs), np.array(pers)
    for i in range(len(snrs) - 1):
        a, b = pers[i], pers[i + 1]
        if a >= objetivo > b:
            la, lb = np.log10(max(a, 1e-5)), np.log10(max(b, 1e-5))
            t = (np.log10(objetivo) - la) / (lb - la)
            return float(snrs[i] + t * (snrs[i + 1] - snrs[i]))
    return None


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--mcs", type=int, nargs="+", default=list(range(10)))
    ap.add_argument("--frames", type=int, default=1500)
    ap.add_argument("--dec", default="cc")
    ap.add_argument("--paso", type=float, default=0.5)
    ap.add_argument("--salida", default="per_awgn.json")
    a = ap.parse_args()
    inicio = {0: -1.0, 1: 2.0, 2: 5.0, 3: 7.5, 4: 11.0, 5: 14.5, 6: 16.0, 7: 17.5, 8: 21.5, 9: 23.0}
    res = {}
    for mcs in a.mcs:
        snrs, pers = [], []
        s = inicio[mcs]
        while True:
            t = time.time()
            per, e, n = simular(mcs, s, a.frames, rng=np.random.default_rng(1000 + mcs), dec=a.dec,
                                max_err=400)
            snrs.append(s)
            pers.append(per)
            print(f"MCS{mcs} {MCS[mcs]} SNR {s:5.2f} dB PER {per:.4f} ({e}/{n}) {time.time()-t:.1f}s", flush=True)
            if per < 3e-3 or s > 35:
                break
            s += a.paso
        u10, u1 = umbral(snrs, pers, 0.1), umbral(snrs, pers, 0.01)
        res[mcs] = {"snr": snrs, "per": pers, "u10": u10, "u1": u1}
        print(f"==> MCS{mcs}: PER10% {u10} dB, PER1% {u1} dB", flush=True)
        json.dump(res, open(a.salida, "w"), indent=1)

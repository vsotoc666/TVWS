"""(1) Robustez de cabecera PHY v1 (9 B, cola de 4 B, 399 subportadoras) vs v2
(10 B, cola de 6 bits CC_TERMINATED, 397 subportadoras), BPSK 1/2 + repeticion
ciclica + suma de LLR de las copias. AWGN y canal eco40.
(2) HARQ con combinacion de Chase (suma de LLR en el codigo madre): PER
residual tras 1, 2 y 3 transmisiones, MCS 1/4/7/9.
"""
import numpy as np
from gnuradio import gr, fec, blocks
from phy import encode_fast, bytes_a_bits, Constelacion, perforar, despuncturar, entrelazar, desentrelazar, MCS, POOL, FFT
from decoders import decode_cc_lote, bits_madre_cc, decode_cc_bits
from sim_mcs import SC_POR_SIMB
from sim_canal import CANALES


def H_de(canal):
    h = np.zeros(64, complex)
    for t, a in CANALES[canal]:
        h[t] = a
    h /= np.linalg.norm(h)
    return np.fft.fftshift(np.fft.fft(h, FFT))[np.array(POOL)]


def cab_trial(version, snr_db, n, rng, H=None):
    if version == "v1":
        nbytes, tail_bits, nsc = 9, 32, 399
    else:
        nbytes, tail_bits, nsc = 10, 6, 397
    info = rng.integers(0, 2, (n, nbytes * 8)).astype(np.uint8)
    sigma2 = 10 ** (-snr_db / 10)
    llrs = []
    for b in info:
        c = encode_fast(np.concatenate([b, np.zeros(tail_bits, np.uint8)]))
        L = len(c)
        rep = c[np.arange(nsc) % L]
        x = 2.0 * rep - 1
        h = np.ones(nsc) if H is None else H[rng.integers(0, len(H)) + np.arange(nsc) % len(H) if False else (np.arange(nsc) + rng.integers(0, len(H))) % len(H)]
        y = h * x + np.sqrt(sigma2 / 2) * (rng.standard_normal(nsc) + 1j * rng.standard_normal(nsc))
        ll = 4 * np.real(y * np.conj(h)) / sigma2
        acc = np.zeros(L)
        np.add.at(acc, np.arange(nsc) % L, ll)
        if version == "v1":
            # v1 decodifica 72 bits + 32 ceros como frame de 98 bits + 6 de cola
            pass
        llrs.append(acc)
    nb_dec = nbytes * 8 + (tail_bits - 6)
    out = decode_cc_bits(llrs, nb_dec, escala=10.0)
    ok = [np.array_equal(o[:nbytes * 8], b) for o, b in zip(out, info)]
    return 1 - np.mean(ok)


def harq_trial(mcs, snr_db, n, rng, L=1500, max_tx=3):
    mod, tasa = MCS[mcs]
    cons = Constelacion(mod)
    nb = cons.nb
    sigma2 = 10 ** (-snr_db / 10)
    frames = [rng.integers(0, 256, L, dtype=np.uint8).tobytes() for _ in range(n)]
    madres = [bits_madre_cc(f) for f in frames]
    acc = [np.zeros(len(m)) for m in madres]
    pend = list(range(n))
    fallos = []
    for t in range(max_tx):
        for i in pend:
            c = perforar(madres[i], tasa)
            ll_all = np.empty(len(c))
            p, si = 0, rng.integers(0, 20)
            while p < len(c):
                nsd = SC_POR_SIMB[si % len(SC_POR_SIMB)]
                ncb = nsd * nb
                blk = c[p:p + ncb]
                if len(blk) < ncb:
                    blk = np.concatenate([blk, np.zeros(ncb - len(blk), np.uint8)])
                x = cons.mapear(entrelazar(blk, nsd, nb))
                y = x + np.sqrt(sigma2 / 2) * (rng.standard_normal(nsd) + 1j * rng.standard_normal(nsd))
                ll = desentrelazar(cons.llr(y, np.full(nsd, 1 / sigma2)), nsd, nb)
                k = min(ncb, len(c) - p)
                ll_all[p:p + k] = ll[:k]
                p += ncb
                si += 1
            acc[i] = acc[i] + despuncturar(ll_all, len(madres[i]), tasa)
        if not pend:
            fallos.append(0.0)
            continue
        outs = decode_cc_lote([acc[i] for i in pend], L, escala=10.0 * (t + 1))
        pend = [i for i, o in zip(pend, outs) if o != frames[i]]
        fallos.append(len(pend) / n)
    return fallos


if __name__ == "__main__":
    rng = np.random.default_rng(9)
    print("Cabecera PHY: tasa de error de cabecera (HER) vs SNR por subportadora")
    for canal in (None, "eco40"):
        H = None if canal is None else H_de(canal)
        for v in ("v1", "v2"):
            fila = []
            for s in (-5, -4, -3, -2, -1, 0, 1, 2):
                fila.append(f"{s}:{cab_trial(v, s, 3000, rng, H):.4f}")
            print(f"  {canal or 'AWGN'} {v}: " + " ".join(fila), flush=True)
    print("\nHARQ Chase: fraccion de frames sin decodificar tras 1/2/3 transmisiones")
    for mcs, snrs in ((1, (2.5, 3.0, 3.5)), (4, (11.0, 11.5, 12.0)), (7, (18.0, 18.5, 19.0)), (9, (23.5, 24.0, 24.5))):
        for s in snrs:
            f = harq_trial(mcs, s, 400, rng)
            print(f"  MCS{mcs} SNR {s:5.1f} dB: tras 1: {f[0]:.3f}  tras 2: {f[1]:.4f}  tras 3: {f[2]:.4f}", flush=True)

"""v8 (M1): PAPR del slot vacio. Relleno: (a) bits en 0 por el FEC K=7 (sin aleatorizador: todo 0),
(b) PRBS-15 (x^15 + x^14 + 1, estado inicial 0x7FFF) mapeado directo a la constelacion, (c) datos aleatorios.
PAPR = max |x|^2 / media |x|^2 sobre los 20 simbolos del slot (sobremuestreo x4 por relleno de ceros)."""
import numpy as np
from phy import Constelacion, datos, offset, N_SIM_SLOT, FFT, CP, encode_fast
from trama import armar_frame

def prbs15(n, estado=0x7FFF):
    out = np.empty(n, np.uint8)
    for i in range(n):
        b = ((estado >> 14) ^ (estado >> 13)) & 1
        out[i] = b
        estado = ((estado << 1) | b) & 0x7FFF
    return out

def potencias(vs):
    p = []
    for v in vs:
        X = np.zeros(4 * FFT, complex); h = FFT // 2
        V = np.fft.ifftshift(v); X[:h] = V[:h]; X[-h:] = V[h:]
        p.append(np.abs(np.fft.ifft(X)) ** 2)
    return np.concatenate(p)

def papr(vs):
    p = []
    for v in vs:
        X = np.zeros(4 * FFT, complex); h = FFT // 2
        V = np.fft.ifftshift(v); X[:h] = V[:h]; X[-h:] = V[h:]
        p.append(np.abs(np.fft.ifft(X)) ** 2)
    p = np.concatenate(p)
    return 10 * np.log10(p.max() / p.mean())

rng = np.random.default_rng(5)
NS = 40
for mod in ("BPSK", "QPSK", "64QAM"):
    c = Constelacion(mod)
    nsd = {n: len(datos(offset(n))) * c.nb for n in range(2, N_SIM_SLOT)}
    tot = sum(nsd.values())
    fuentes = {"ceros_fec": np.resize(encode_fast(np.zeros(tot, np.int64)), tot * NS),
               "prbs15": prbs15(tot * NS), "aleatorio": rng.integers(0, 2, tot * NS)}
    linea = []
    for nombre, bits in fuentes.items():
        ps = []
        for s_ in range(NS):
            b = bits[s_ * tot:(s_ + 1) * tot]; sd = {}; i = 0
            cab = Constelacion("BPSK").mapear(rng.integers(0, 2, len(datos(offset(1)))))
            for n in range(2, N_SIM_SLOT):
                sd[n] = c.mapear(b[i:i + nsd[n]]); i += nsd[n]
            ps.append(potencias(armar_frame("DL", sd, None, cab)[2:]))
        p = np.concatenate(ps)
        linea.append(f"{nombre}: p99.9 {10*np.log10(np.quantile(p, 0.999)/p.mean()):.1f} dB, max {10*np.log10(p.max()/p.mean()):.1f} dB")
    print(mod, " | ".join(linea), flush=True)

"""Verificador 9 (M1): PAPR del slot vacio con PRBS-15 propio (Fibonacci x^15+x^14+1, semilla 0x7FFF), periodo,
y PAPR por simbolo incluida la cabecera REAL de un slot vacio (N_frames=0, largos 0) y el preambulo.
uso: papr9.py"""
import sys; sys.path.insert(0, "/tmp/claude-1000/s/890697729072/scratchpad/esquema")
import numpy as np
from phy import Constelacion, datos, offset, N_SIM_SLOT, FFT, encode_fast
from trama import armar_frame
from SDR.inband_control import InbandPacketBuilder as B
def prbs15(n, s=0x7FFF):
    out = np.empty(n, np.uint8)
    for i in range(n):
        b = ((s >> 14) ^ (s >> 13)) & 1; out[i] = b; s = ((s << 1) | b) & 0x7FFF
    return out
p = prbs15(2 * 32767 + 10)
per = next(k for k in range(1, 40000) if np.array_equal(p[k:k + 200], p[:200]))
print(f"PRBS15 periodo {per} (esperado 32767), unos {p[:32767].sum()} (esperado 16384)")
def pot(v):
    X = np.zeros(4 * FFT, complex); h = FFT // 2; V = np.fft.ifftshift(v); X[:h] = V[:h]; X[-h:] = V[h:]
    return np.abs(np.fft.ifft(X)) ** 2
def crc16_bits(bits):
    c = 0xFFFF
    for b in bits:
        fb = ((c >> 15) & 1) ^ int(b); c = (c << 1) & 0xFFFF
        if fb: c ^= 0x1021
    return c
def cab_vacia(mcs, ackref, fase, bm_ack=0):
    f = [(mcs, 4), (0, 3)] + [(0, 11)] * 4 + [(bm_ack, 4), (ackref, 3), (0, 4), (fase, 7), (1, 2)]
    bits = [int(b) for v, n in f for b in format(v, f"0{n}b")]; assert len(bits) == 71
    c = crc16_bits(bits); bits += [int(b) for b in format(c, "016b")]
    cod = encode_fast(np.array(bits + [0] * 6, np.uint8)); L = len(cod); assert L == 186
    nsc = len(datos(offset(1))); return 2.0 * cod[np.arange(nsc) % L] - 1
rng = np.random.default_rng(909)
s = 0
for mod in ("BPSK", "QPSK", "64QAM", "256QAM"):
    c = Constelacion(mod); nsd = {n: len(datos(offset(n))) * c.nb for n in range(2, N_SIM_SLOT)}; tot = sum(nsd.values())
    bits = prbs15(tot * 40)
    allp, p1, pd, p0, pr = [], [], [], [], []
    for k in range(40):
        b = bits[k * tot:(k + 1) * tot]; sd = {}; i = 0
        for n in range(2, N_SIM_SLOT):
            sd[n] = c.mapear(b[i:i + nsd[n]]); i += nsd[n]
        word = B.build_format_b(int(rng.integers(4)), int(rng.integers(38)), int(rng.integers(3)), 0, 0)
        cab = cab_vacia(mcs=int(rng.integers(10)), ackref=int(rng.choice([0, 1, 7])), fase=int(rng.integers(1, 71)))
        vs = armar_frame("DL", sd, word, cab)
        ps = [pot(v) for v in vs]
        allp.append(np.concatenate(ps)); p0.append(ps[0]); p1.append(ps[1]); pd.append(np.concatenate(ps[2:]))
        cabr = Constelacion("BPSK").mapear(rng.integers(0, 2, len(datos(offset(1)))))
        pr.append(pot(armar_frame("DL", sd, word, cabr)[1]))
    A = np.concatenate(allp); m = A.mean()
    q = lambda x, mm=None: 10 * np.log10(np.quantile(np.concatenate(x) if isinstance(x, list) else x, 0.999) / (mm or m))
    mx = lambda x: 10 * np.log10(np.concatenate(x).max() / m)
    print(f"{mod}: slot completo (n=0..19, cabecera real de slot vacio) p99.9 {q(A):.1f} dB max {10*np.log10(A.max()/m):.1f} | "
          f"solo datos PRBS (n=2..19) p99.9 {q(pd, np.concatenate(pd).mean()):.1f} | n=1 cabecera real: p99.9 {q(p1):.1f} max {mx(p1):.1f} dB (re media del slot) | "
          f"n=1 cabecera aleatoria: p99.9 {q(pr):.1f} max {mx(pr):.1f} | n=0 preambulo p99.9 {q(p0):.1f} max {mx(p0):.1f}", flush=True)

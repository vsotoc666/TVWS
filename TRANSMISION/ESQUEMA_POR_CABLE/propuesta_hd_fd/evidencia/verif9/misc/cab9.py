"""Verificador 9: HER de la cabecera de 80 y 87 bits, modelo propio (codificador, Viterbi soft numpy, CRC-16 bit a bit,
mapeo en las subportadoras de datos reales del simbolo n=1, eco40 con fases aleatorias por cabecera).
uso: cab9.py n semilla"""
import sys, numpy as np
sys.path.insert(0, "/tmp/claude-1000/s/890697729072/scratchpad/esquema")
from phy import datos, offset, FFT, DC
G = (0o155, 0o117); K = 7; NS = 64   # 133/171 con el bit nuevo en el MSB (convencion de phy.encode_fast)
def enc(b):
    s = 0; out = []
    for x in b:
        s = ((s << 1) | int(x)) & 0x7F
        for g in G: out.append(bin(s & g).count("1") & 1)
    return np.array(out, np.uint8)
# trellis: estado = ultimos 6 bits; entrada x -> reg = (estado<<1)|x
ns_ = np.arange(NS)
reg0 = (ns_ << 1) & 0x7F; reg1 = reg0 | 1
def outbits(reg): return np.array([[bin(r & g).count("1") & 1 for g in G] for r in reg])
O0, O1 = outbits(reg0), outbits(reg1)
nxt0, nxt1 = reg0 & 0x3F, reg1 & 0x3F
def viterbi(L, nbits):
    """L: (n, 2*(nbits+6)) LLR (>0 -> bit 1). max-log, cola de 6 ceros."""
    n = L.shape[0]; T = L.shape[1] // 2
    pm = np.full((n, NS), -1e18); pm[:, 0] = 0
    dec = np.zeros((T, n, NS), np.int8); prev = np.zeros((T, n, NS), np.int16)
    for t in range(T):
        l = L[:, 2*t:2*t+2]
        b0 = (l[:, None, :] * (2*O0[None] - 1)).sum(-1) / 2   # (n,64)
        b1 = (l[:, None, :] * (2*O1[None] - 1)).sum(-1) / 2
        new = np.full((n, NS), -1e18); pv = np.zeros((n, NS), np.int16); dv = np.zeros((n, NS), np.int8)
        for x, nx, bm in ((0, nxt0, b0), (1, nxt1, b1)):
            if t >= nbits and x == 1: continue
            cand = pm + bm
            for s in range(NS):
                tgt = nx[s]
                better = cand[:, s] > new[:, tgt]
                new[better, tgt] = cand[better, s]; pv[better, tgt] = s; dv[better, tgt] = x
        pm = new; prev[t] = pv; dec[t] = dv
    st = np.zeros(n, np.int64); bits = np.zeros((n, T), np.uint8); ar = np.arange(n)
    for t in range(T - 1, -1, -1):
        bits[:, t] = dec[t, ar, st]; st = prev[t, ar, st]
    return bits[:, :nbits]
def crc16_bits(bits):
    c = 0xFFFF
    for b in bits:
        fb = ((c >> 15) & 1) ^ int(b); c = (c << 1) & 0xFFFF
        if fb: c ^= 0x1021
    return c
n = int(sys.argv[1]); rng = np.random.default_rng(int(sys.argv[2]))
di = np.array(datos(offset(1))); assert len(di) == 397, len(di)
k = (di - DC).astype(float)
for canal in ("AWGN", "eco40"):
    for nb in (80, 87):
        ninf = nb - 16; L = 2 * (nb + 6)
        res = []
        for snr in (-5, -4, -3, -2, -1):
            s2 = 10 ** (-snr / 10); err = und = 0
            batch = []
            for i in range(n):
                info = rng.integers(0, 2, ninf).astype(np.uint8)
                crc = crc16_bits(info); cb = np.array([(crc >> (15 - j)) & 1 for j in range(16)], np.uint8)
                b = np.concatenate([info, cb]); c = enc(np.concatenate([b, np.zeros(6, np.uint8)]))
                x = 2.0 * c[np.arange(397) % L] - 1
                if canal == "AWGN": h = np.ones(397)
                else:
                    ph = rng.uniform(0, 2*np.pi, 3)
                    h = 1.0*np.exp(1j*ph[0]) + 0.5*np.exp(1j*(2.0+ph[1]))*np.exp(-2j*np.pi*k*17/FFT) + 0.3*np.exp(1j*(-0.7+ph[2]))*np.exp(-2j*np.pi*k*39/FFT)
                    h /= np.sqrt(1 + 0.25 + 0.09)
                y = h * x + np.sqrt(s2/2) * (rng.standard_normal(397) + 1j*rng.standard_normal(397))
                llr = np.zeros(L); np.add.at(llr, np.arange(397) % L, 4*np.real(y*np.conj(h))/s2)
                batch.append((b, llr))
            dec = viterbi(np.array([l for _, l in batch]), nb)
            for (b, _), d in zip(batch, dec):
                if not np.array_equal(b, d):
                    err += 1
                    if crc16_bits(d[:ninf]) == int("".join(map(str, d[ninf:])), 2): und += 1
            res.append(f"{snr}:{err/n:.4f}(und {und})")
        print(f"V9 {canal} {nb} bits, L={L}, 397=2x{L}+{397-2*L}: " + " ".join(res), flush=True)

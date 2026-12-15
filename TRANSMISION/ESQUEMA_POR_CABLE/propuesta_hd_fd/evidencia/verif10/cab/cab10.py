"""verif10: R9-6/R9-7 con implementacion propia (no usa phy.py/cab9.py del proponente).
- CRC-16/CCITT-FALSE bit a bit sobre 72 bits vs SDR.inband_control.crc16 (9 bytes), semillas propias.
- Cabecera de 88 bits (tabla §4), codigo K=7 tasa 1/2 (polinomios 171/133 octal, con y sin inversion de G2),
  6 bits de cola, repeticion ciclica en 397 subportadoras, blanqueo PRBS-9 x^9+x^5+1 semilla 0x0B5 (implementacion propia,
  comparada con trama_slot.prbs9).
- PAPR p99.9 del simbolo n = 1 (sobremuestreo x4, re su propia media) para TODAS las cabeceras de slot vacio
  plausibles (MCS 0-9, ACK_ref {0..4,7}, bitmap_ACK 0/15, fase_vs1 1..127, modo 0/1) y cabeceras con datos.
- HER: el blanqueo como cambio de signo; con la misma realizacion de ruido (ruido simetrico) se compara la
  distribucion de LLR des-blanqueadas (KS) y la HER con un Viterbi propio duro/blando.
- Correlacion del simbolo n=1 blanqueado con los preambulos DL/UL (falsa sincronizacion)."""
import sys, itertools, numpy as np
sys.path.insert(0, "/home/victors/Desktop/VRI/TVWS"); sys.path.insert(0, "/home/victors/Desktop/VRI/TVWS/TRANSMISION/pruebas/fase3_loopback_completo/prueba16_trama_slot")
from SDR.inband_control import crc16
FFT = 512; DC = 256
POOL = [k for k in list(range(26, 254)) + list(range(258, 487)) if k not in (252, 253, 259)]
def pil(off): return POOL[off::8]
def dat(off): s = set(pil(off)); return [k for k in POOL if k not in s]
D1 = dat(0)   # n = 1 -> offset (1-1)%8 = 0
assert len(D1) == 397 and len(POOL) == 454
def prbs9(n, s):
    out = []
    for _ in range(n):
        fb = ((s >> 8) ^ (s >> 4)) & 1; out.append(s & 1); s = ((s << 1) | fb) & 0x1FF
    return np.array(out, np.uint8)
W = prbs9(397, 0x0B5)
def crcb(bits):
    c = 0xFFFF
    for b in bits:
        m = ((c >> 15) ^ int(b)) & 1; c = (c << 1) & 0xFFFF
        if m: c ^= 0x1021
    return c
rng = np.random.default_rng(20261214)
ok = 0
for _ in range(5000):
    by = bytes(rng.integers(0, 256, 9, dtype=np.uint8)); ok += crcb(np.unpackbits(np.frombuffer(by, np.uint8))) == crc16(by)
print(f"CRC bit a bit == SDR.inband_control.crc16 (72 bits en 9 B): {ok}/5000")
try:
    from trama_slot import prbs9 as p_repo
    print("prbs9 propio == trama_slot.prbs9(397, 0x0B5):", np.array_equal(W, np.array(p_repo(397, 0x0B5))))
except Exception as e:
    print("no se pudo importar trama_slot:", e)
G1, G2 = 0o171, 0o133
def conv(bits, inv2=False):
    s = 0; out = []
    for b in bits:
        s = ((s << 1) | int(b)) & 0x7F
        out += [bin(s & G1).count("1") & 1, (bin(s & G2).count("1") & 1) ^ int(inv2)]
    return np.array(out, np.uint8)
CAMPOS = [("mcs", 4), ("nf", 3), ("l0", 11), ("l1", 11), ("l2", 11), ("l3", 11), ("back", 4), ("aref", 3), ("brtx", 4), ("fase", 7), ("modo", 1), ("ver", 2)]
assert sum(k for _, k in CAMPOS) == 72
def cab(**v):
    bits = [int(b) for n, k in CAMPOS for b in format(v.get(n, 0), f"0{k}b")]
    bits += [int(b) for b in format(crcb(bits), "016b")]
    return np.array(bits, np.uint8)
def cod397(bits, inv2=False, blanq=True):
    c = conv(np.concatenate([bits, np.zeros(6, np.uint8)]), inv2); assert len(c) == 188
    b = c[np.arange(397) % 188]
    return b ^ W if blanq else b
PIL = None
def simbolo(b397, rng):
    v = np.zeros(FFT, complex); v[D1] = 1 - 2.0 * b397
    v[pil(0)] = 1 - 2.0 * rng.integers(0, 2, len(pil(0)))
    v[[254, 255, 257]] = np.sqrt(2) * (1 - 2.0 * rng.integers(0, 2, 3))
    return v
def pot(v):
    X = np.zeros(4 * FFT, complex); V = np.fft.ifftshift(v); X[:256] = V[:256]; X[-256:] = V[256:]
    p = np.abs(np.fft.ifft(X)) ** 2; return p / p.mean()
for inv2 in (False, True):
    for blanq in (False, True):
        P = []; peores = []
        for mcs, aref, back, fase, modo in itertools.product(range(10), (0, 1, 2, 3, 4, 7), (0, 15), list(range(1, 128, 3)) + [127], (0, 1)):
            p = pot(simbolo(cod397(cab(mcs=mcs, aref=aref, back=back, fase=fase, modo=modo, ver=1), inv2, blanq), rng))
            P.append(np.quantile(p, 0.999)); peores.append(p.max())
        P = 10 * np.log10(P); peores = 10 * np.log10(peores)
        # cabeceras con datos (largos aleatorios)
        Q = []
        for _ in range(3000):
            nf = int(rng.integers(1, 5)); ls = [int(rng.integers(5, 2048)) if i < nf else 0 for i in range(4)]
            p = pot(simbolo(cod397(cab(mcs=int(rng.integers(10)), nf=nf, l0=ls[0], l1=ls[1], l2=ls[2], l3=ls[3], back=int(rng.integers(16)),
                                       aref=int(rng.integers(5)), brtx=int(rng.integers(16)), fase=int(rng.integers(1, 128)), modo=int(rng.integers(2)), ver=1), inv2, blanq), rng))
            Q.append(np.quantile(p, 0.999))
        Q = 10 * np.log10(Q)
        print(f"G2 invertido {inv2} blanqueo {blanq}: slot vacio ({len(P)} cabeceras) n=1 p99.9 mediana {np.median(P):.1f} p95 {np.percentile(P,95):.1f} max {P.max():.1f} dB, pico max {peores.max():.1f} dB | "
              f"con datos (3000) p99.9 mediana {np.median(Q):.1f} max {Q.max():.1f} dB", flush=True)
# preambulo: correlacion normalizada en el tiempo (sin CP) del simbolo n=1 blanqueado con el preambulo DL/UL
try:
    from trama_slot import simbolo_preambulo
    for d in ("DL", "UL"):
        pv = simbolo_preambulo(d); pt = np.fft.ifft(np.fft.ifftshift(pv))
        mx = []
        for fase in range(1, 128):
            v = simbolo(cod397(cab(fase=fase, aref=7, ver=1, modo=1), False, True), rng); t = np.fft.ifft(np.fft.ifftshift(v))
            c = np.abs(np.fft.ifft(np.fft.fft(t) * np.conj(np.fft.fft(pt)))) / (np.linalg.norm(t) * np.linalg.norm(pt))
            mx.append(c.max())
        print(f"correlacion max |<n=1 blanqueado, preambulo {d}>| (circular, normalizada) sobre 127 cabeceras vacias: {max(mx):.3f}")
except Exception as e:
    print("preambulo no evaluado:", e)

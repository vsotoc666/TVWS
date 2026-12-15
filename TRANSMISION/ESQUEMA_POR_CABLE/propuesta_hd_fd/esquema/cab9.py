"""v9: cabecera PHY v2 de 88 bits (87 de la v8 + bit `modo` FD/HD) con blanqueo de los 397 bits BPSK de n=1
por PRBS-9 (x^9+x^5+1, semilla 0x0B5, la de trama_slot.prbs9; se reinicia en cada cabecera). Mide:
 (1) HER 87 vs 88 bits, AWGN y eco40, con y sin blanqueo (el blanqueo es un cambio de signo conocido por
     subportadora: el RX lo deshace en las LLR antes del MRC; la HER debe ser identica con la misma semilla de ruido);
 (2) CRC-16/CCITT-FALSE bit a bit sobre los 72 bits (poly 0x1021, init 0xFFFF, MSB primero, sin reflexion,
     sin xorout) == SDR.inband_control.crc16 sobre los mismos bits empaquetados cuando son multiplo de 8;
 (3) PAPR p99.9 del simbolo n=1 y del slot vacio completo con la cabecera real (N_frames 0) con y sin blanqueo.
uso: cab9.py n_her"""
import sys, numpy as np
sys.path.insert(0, "/home/victors/Desktop/VRI/TVWS")
from phy import encode_fast, Constelacion, datos, offset, N_SIM_SLOT, FFT
from decoders import decode_cc_bits
from sim_cab_harq import H_de
from trama import armar_frame
from trama_slot import prbs9
from SDR.inband_control import crc16 as crc16_repo, InbandPacketBuilder as B
SEM = 0x0B5
NSC = 397
W = np.array(prbs9(NSC, SEM), np.uint8)

def crc16_bits(bits):
    c = 0xFFFF
    for b in bits:
        fb = ((c >> 15) & 1) ^ int(b); c = (c << 1) & 0xFFFF
        if fb: c ^= 0x1021
    return c

# (2) convencion del CRC: contra el repo en 9 bytes (72 bits) aleatorios
rng = np.random.default_rng(9)
ok = all(crc16_bits(np.unpackbits(np.frombuffer(bytes(x), np.uint8))) == crc16_repo(bytes(x))
         for x in rng.integers(0, 256, (2000, 9), dtype=np.uint8))
print(f"CRC-16 bit a bit (0x1021, init 0xFFFF, MSB primero, sin reflexion ni xorout) == SDR.inband_control.crc16 en 2000 x 72 bits: {ok}")

def bpsk_cab(info_bits, blanq):
    c = encode_fast(np.concatenate([info_bits, np.zeros(6, np.uint8)])); L = len(c)
    b = c[np.arange(NSC) % L]
    if blanq: b = b ^ W
    return 2.0 * b - 1, L

def her(nbits, snr_db, n, seed, H=None, blanq=False):
    r = np.random.default_rng(seed)
    info = r.integers(0, 2, (n, nbits)).astype(np.uint8); s2 = 10 ** (-snr_db / 10); llrs = []
    for b in info:
        x, L = bpsk_cab(b, blanq)
        h = np.ones(NSC) if H is None else H[(np.arange(NSC) + r.integers(0, len(H))) % len(H)]
        y = h * x + np.sqrt(s2 / 2) * (r.standard_normal(NSC) + 1j * r.standard_normal(NSC))
        llr = 4 * np.real(y * np.conj(h)) / s2
        if blanq: llr = llr * (1 - 2.0 * W)          # des-blanqueo = cambio de signo
        acc = np.zeros(L); np.add.at(acc, np.arange(NSC) % L, llr); llrs.append(acc)
    out = decode_cc_bits(llrs, nbits, escala=10.0)
    return 1 - np.mean([np.array_equal(o[:nbits], b) for o, b in zip(out, info)])

n = int(sys.argv[1]) if len(sys.argv) > 1 else 20000
for canal in (None, "eco40"):
    H = None if canal is None else H_de(canal)
    for nb in (87, 88):
        for bl in (False, True):
            print(f"{canal or 'AWGN'} {nb} bits ({2*(nb+6)} cod, 397 = 2 x {2*(nb+6)} + {397-4*(nb+6)}) blanqueo {bl}: " +
                  " ".join(f"{s}:{her(nb, s, n, 1000 + 10 * s + nb, H, bl):.4f}" for s in (-5, -4, -3, -2, -1)), flush=True)

# (3) PAPR
def pot(v):
    X = np.zeros(4 * FFT, complex); h = FFT // 2; V = np.fft.ifftshift(v); X[:h] = V[:h]; X[-h:] = V[h:]
    return np.abs(np.fft.ifft(X)) ** 2
def prbs15(n, s=0x7FFF):
    out = np.empty(n, np.uint8)
    for i in range(n):
        b = ((s >> 14) ^ (s >> 13)) & 1; out[i] = b; s = ((s << 1) | b) & 0x7FFF
    return out
def cab_vacia(mcs, ackref, fase, modo, blanq):
    f = [(mcs, 4), (0, 3)] + [(0, 11)] * 4 + [(0, 4), (ackref, 3), (0, 4), (fase, 7), (modo, 1), (1, 2)]
    bits = [int(b) for v, k in f for b in format(v, f"0{k}b")]; assert len(bits) == 72
    c = crc16_bits(bits); bits += [int(b) for b in format(c, "016b")]
    x, L = bpsk_cab(np.array(bits, np.uint8), blanq); assert L == 188 and len(datos(offset(1))) == NSC
    return x
rng = np.random.default_rng(919)
for mod in ("BPSK", "64QAM"):
    c = Constelacion(mod); nsd = {k: len(datos(offset(k))) * c.nb for k in range(2, N_SIM_SLOT)}; tot = sum(nsd.values())
    bits = prbs15(tot * 40)
    for bl in (False, True):
        allp, p1 = [], []
        for k in range(40):
            b = bits[k * tot:(k + 1) * tot]; sd = {}; i = 0
            for m in range(2, N_SIM_SLOT):
                sd[m] = c.mapear(b[i:i + nsd[m]]); i += nsd[m]
            word = B.build_format_b(int(rng.integers(4)), int(rng.integers(38)), int(rng.integers(3)), 0, 0)
            cab = cab_vacia(int(rng.integers(10)), int(rng.choice([0, 1, 7])), int(rng.integers(1, 71)), int(rng.integers(2)), bl)
            ps = [pot(v) for v in armar_frame("DL", sd, word, cab)]
            allp.append(np.concatenate(ps)); p1.append(ps[1])
        A = np.concatenate(allp); m = A.mean(); P1 = np.concatenate(p1)
        print(f"PAPR {mod} slot vacio, cabecera real de 88 bits, blanqueo {bl}: slot p99.9 {10*np.log10(np.quantile(A,0.999)/m):.1f} dB "
              f"max {10*np.log10(A.max()/m):.1f} | n=1 p99.9 {10*np.log10(np.quantile(P1,0.999)/m):.1f} max {10*np.log10(P1.max()/m):.1f} (re media del slot)", flush=True)

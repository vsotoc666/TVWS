"""v8: HER de la cabecera PHY v2 (80 bits) contra v2 + fase_vs1 (87 bits), 397 subportadoras, BPSK 1/2,
repeticion ciclica y MRC de las copias. AWGN y eco40. uso: cab8.py n"""
import sys, numpy as np
from phy import encode_fast
from decoders import decode_cc_bits
from sim_cab_harq import H_de

def trial(nbits, snr_db, n, rng, H=None, nsc=397):
    info = rng.integers(0, 2, (n, nbits)).astype(np.uint8)
    s2 = 10 ** (-snr_db / 10); llrs = []
    for b in info:
        c = encode_fast(np.concatenate([b, np.zeros(6, np.uint8)])); L = len(c)
        x = 2.0 * c[np.arange(nsc) % L] - 1
        h = np.ones(nsc) if H is None else H[(np.arange(nsc) + rng.integers(0, len(H))) % len(H)]
        y = h * x + np.sqrt(s2 / 2) * (rng.standard_normal(nsc) + 1j * rng.standard_normal(nsc))
        acc = np.zeros(L); np.add.at(acc, np.arange(nsc) % L, 4 * np.real(y * np.conj(h)) / s2); llrs.append(acc)
    out = decode_cc_bits(llrs, nbits, escala=10.0)
    return 1 - np.mean([np.array_equal(o[:nbits], b) for o, b in zip(out, info)])

n = int(sys.argv[1]); rng = np.random.default_rng(88)
for canal in (None, "eco40"):
    H = None if canal is None else H_de(canal)
    for nb in (80, 87):
        print(f"{canal or 'AWGN'} {nb} bits ({2*(nb+6)} codificados, 397 = 2 x {2*(nb+6)} + {397-4*(nb+6)}): " +
              " ".join(f"{s}:{trial(nb, s, n, rng, H):.4f}" for s in (-5, -4, -3, -2, -1)), flush=True)

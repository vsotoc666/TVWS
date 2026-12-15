import zlib, numpy as np, g12 as G
from scipy.signal import welch
D = 3e6; N = 18432; Da = D
rng = np.random.default_rng([2024, zlib.crc32(b"diag")])
for i in range(7):
    n0 = G.awgn(N, rng); t0 = G.tono(N, rng, 40, Da)
    st = rng.bit_generator.state
    s = G.shift(G.isdb(N, rng, G.pw(40), 3, 1 / 8), Da - 6e6); h = G.hombros(N, rng, 40, Da - 6e6)
s0 = G.shift(s, -D)
f, P = welch(s0, fs=G.FS, nperseg=1024, return_onesided=False); o = np.argsort(f)
f, P = f[o], 10 * np.log10(P[o] + 1e-30)
for fq in (-9, -8, -6, -4, -3.3, -3, -2.5, -1, 0, 1, 2.5, 3, 6, 9):
    print(f"{fq:+.1f} MHz: {P[np.argmin(abs(f - fq * 1e6))]:.1f} dB")
print("M solo ISDB:", G.detector(s, D), " M ISDB+ruido:", G.detector(s + n0, D))
# ISDB sin multitrayecto con el mismo estado
rng.bit_generator.state = st
s2 = G.shift(G.isdb(N, rng, G.pw(40), 3, 1 / 8, multi=False), Da - 6e6)
print("M sin multitrayecto:", G.detector(s2 + n0, D))

import sys, zlib, numpy as np, g12 as G
D = 3e6; N = 18432; Da = D
rng = np.random.default_rng([2024, zlib.crc32(b"diag")])
hall = 0
for i in range(6000):
    n0 = G.awgn(N, rng); t0 = G.tono(N, rng, 40, Da)
    s = G.shift(G.isdb(N, rng, G.pw(40), 3, 1 / 8), Da - 6e6); h = G.hombros(N, rng, 40, Da - 6e6)
    m = G.detector(n0 + t0 + s + h, D)
    if m > 0.25:
        hall += 1
        print(f"i {i} M {m:.3f} | sin hombros {G.detector(n0+t0+s, D):.3f} | sin ISDB {G.detector(n0+t0+h, D):.3f} | solo ruido {G.detector(n0, D):.3f} | ruido+hombros {G.detector(n0+h, D):.3f}", flush=True)
    if hall >= 4: break
print("fin", i)

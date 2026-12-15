"""uso: djob.py n delta_mhz dur_ms esc [par...]   (semilla base 2024)"""
import sys, zlib, numpy as np
import g12 as G
n, dm, dur, esc = int(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
par = [float(v) for v in sys.argv[5:]]
D = dm * 1e6; N = int(round(dur * 1e-3 * G.FS)); Da = ((D + 9.216e6) % 18.432e6) - 9.216e6
rng = np.random.default_rng([2024, zlib.crc32(" ".join(sys.argv[1:]).encode())])
ms = []
for _ in range(n):
    r = G.awgn(N, rng) + G.tono(N, rng, 40, Da)
    if esc == "ruido": pass
    elif esc == "isdb": r += G.shift(G.isdb(N, rng, G.pw(par[0]), int(par[1]), 1 / par[2]), Da)
    elif esc == "isdbcap":
        offs = [-9e6, -3e6, 3e6, 9e6] if dur < 2 else [-6e6, 0.0, 6e6]
        for c in offs: r += G.shift(G.isdb(N, rng, G.pw(par[0]), 3, 1 / 8), c)
    elif esc == "ntsc": r += G.shift(G.ntsc(N, rng, G.pw(par[0])), Da)
    elif esc == "ntscdc": r += G.shift(G.ntsc(N, rng, G.pw(par[0])), Da) + G.tono(N, rng, par[1], Da, par[2])
    elif esc == "ntscvid0":   # portadora de video exactamente en el DC de y (peor caso para NDC)
        r += G.shift(G.ntsc(N, rng, G.pw(par[0])), Da + 1.75e6)
    elif esc == "lte": r += G.shift(G.lte(N, rng, G.pw(par[0]), int(par[1])), Da)
    elif esc == "ady": r += G.shift(G.isdb(N, rng, G.pw(par[0]), 3, 1 / 8), Da + par[1] * 1e6) + G.hombros(N, rng, par[0], Da + par[1] * 1e6)
    elif esc == "piso": r = G.awgn(N, rng, 10 ** (par[0] / 10)) + G.tono(N, rng, 40, Da)
    elif esc == "fuga": r = G.awgn(N, rng) + G.tono(N, rng, par[0], Da, par[1])
    elif esc == "fugaoff": r = G.awgn(N, rng) + G.tono(N, rng, par[0], Da, par[1], foff=par[2] * 1e3)
    elif esc == "imagen": r = G.iq_imagen(r + G.shift(G.isdb(N, rng, G.pw(par[0]), 3, 1 / 8), Da), par[1], rng)
    elif esc == "ul": r += G.shift(G.propio(N, rng, G.pw(par[0])), Da)
    elif esc == "ulfuga": r = G.awgn(N, rng) + G.tono(N, rng, par[1], Da, 0.5) + G.shift(G.propio(N, rng, G.pw(par[0])), Da)
    elif esc == "ulady": r += G.shift(G.propio(N, rng, G.pw(par[0])), Da) + G.shift(G.isdb(N, rng, G.pw(par[1]), 3, 1 / 8), Da + par[2] * 1e6)
    elif esc == "dlborde":
        L = int(par[1])
        if L > 0:
            x = G.propio(L + 10, rng, G.pw(par[0])); r[N - L:] += G.shift(x[:L], Da)
    elif esc == "uldl":
        L = int(par[1]); r += G.shift(G.propio(N, rng, G.pw(par[0])), Da)
        x = G.propio(L + 10, rng, G.pw(50)); r[N - L:] += G.shift(x[:L], Da)
    else: raise SystemExit("esc?")
    ms.append(G.detector(r, D))
ms = np.array(ms); h = int((ms > G.ETA).sum())
print(f"V12 det NDC {G.NDC} esim {int(G.ESIM)} D {dm:+.1f} {dur} ms {esc} {par}: marcadas {h}/{n} M med {np.median(ms):.3f} max {ms.max():.3f} min {ms.min():.3f}", flush=True)

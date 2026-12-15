"""verif14: p_A en la VS1 (LO en el centro de A = 30) con la fuga en DC y la regla (d) de R13-1, con los dos ONNX.
Salida JSON por caso: lista de (L_DC, p_v3, p_ens) o None si la VS1 no juzga a A."""
from base14v import *
import json, itertools
from multiprocessing import Pool
CA = 30
def caso(args):
    modelo, Lp, Lr, prim, n, semilla, w = args
    g = np.random.default_rng(semilla); N = G.N_VS1; out = []
    for _ in range(n):
        x = G.ruido(N, g)
        if prim is not None:
            t, s = prim; x = x + (G.isdb(N, g, s) if t == "isdb" else G.ntsc(N, g, s))
        if Lp is not None: x = x + G.fuga(N, g, Lp, modelo)
        if Lr is not None: x = x + G.fuga(N, g, Lr, "plld2", g.uniform(-2000, 2000))
        L, rel = regla_d(x, w=w)
        if rel is None: out.append((L, None, None)); continue
        p = pA(rel, CA); out.append((L, p["modelos_v3"], p["modelos_v3b_ens"]))
    return (modelo, Lp, Lr, prim, w), out
if __name__ == "__main__":
    import sys
    fase = sys.argv[1]
    jobs = []
    if fase == "nada":
        for i, (m, L) in enumerate(itertools.product(("w05","w2","w05b130","plld","plld2","pll"), (25, 29.9, 30.5, 33, 36, 40, 43, 44.9, 46, 50, 60, 70))):
            jobs.append((m, L, None, None, 150, 900000 + i, 0.5))
        for i, (Lp, Lr) in enumerate(((44.9, 30), (40, 40), (30.5, 44), (29.9, 29.9), (None, 30), (None, 40), (None, 44.9), (None, 50))):
            jobs.append(("plld2", Lp, Lr, None, 150, 910000 + i, 0.5))
    elif fase == "prim":
        prims = [("isdb", -8), ("isdb", -6), ("isdb", -4), ("ntsc", -8), ("ntsc", -4), ("ntsc", 0)]
        for i, (m, L, pr) in enumerate(itertools.product(("w2", "plld2"), (None, 29.9, 30.5, 36, 40, 44.9), prims)):
            if L is None and m == "plld2": continue
            jobs.append((m, L, None, pr, 100, 920000 + i, 0.5))
    elif fase == "fuerte":
        for i, s in enumerate((50, 55, 58, 60, 62, 65, 70)):
            jobs.append(("plld2", None, None, ("isdb", s), 60, 930000 + i, 0.5))
            jobs.append(("plld2", 40, None, ("isdb", s), 60, 931000 + i, 0.5))
    with Pool(18) as P:
        res = P.map(caso, jobs)
    json.dump([[list(k[:3]) + [k[3], k[4]], v] for k, v in res], open(f"../logs/pa14v_{fase}.json", "w"))
    for k, v in res:
        juz = [r for r in v if r[1] is not None]
        nj = len(v) - len(juz)
        a = np.array([[r[1], r[2]] for r in juz]) if juz else np.zeros((0, 2))
        nl = (a >= 0.2).mean(0) if len(a) else [np.nan, np.nan]; em = (a >= 0.95).mean(0) if len(a) else [np.nan, np.nan]
        print(f"{str(k):58s} n={len(v)} no_juzga={nj:3d}  no libre v3/ens {nl[0]:.3f}/{nl[1]:.3f}  emerg {em[0]:.3f}/{em[1]:.3f}  Lmed {np.median([r[0] for r in v]):.2f}", flush=True)

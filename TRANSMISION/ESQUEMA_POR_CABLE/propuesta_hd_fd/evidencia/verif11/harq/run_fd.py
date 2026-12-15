import sys, itertools, vida11 as V
from multiprocessing import Pool
def trabajo(a):
    nvs2, d, G, j, prims, exmax = a
    vs2 = [(0, d)]
    for _ in range(nvs2 - 1): vs2.append((vs2[-1][0] + vs2[-1][1] + G, d))
    if any(set(range(2 * ci, 2 * (ci + dd))) & set(range(j, j + 4)) for ci, dd in vs2): return a, {}
    best = {}
    for dl in itertools.product((-1, 0, 1), repeat=nvs2):
        sDL, sUL = V.sil_fd(j, vs2, dl)
        lo_s = min(j, 0) - 36; hi_s = max(j + 4, 2 * (vs2[-1][0] + d)) + 4
        for dirF in ("DL", "UL"):
            for s1 in range(lo_s, hi_s):
                if s1 in (sDL if dirF == "DL" else sUL): continue
                for prim in prims:
                    exl = [()] + [((dd, e),) for dd in ("DL", "UL") for e in range(s1 - 6, s1 + 42)] if exmax >= 1 else [()]
                    for ex in exl:
                        if ex and ex[0][0] == dirF and ex[0][1] == s1: continue
                        v = V.simular("fd", s1, dirF, sDL, sUL, set(ex), primera=prim)
                        if v is None: continue
                        k = (dirF, prim)
                        if v > best.get(k, (0,))[0]: best[k] = (v, j, dl, s1, ex)
    return a, best
if __name__ == "__main__":
    nvs2, d, G = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]); prims = tuple(sys.argv[4].split(",")); exmax = int(sys.argv[5])
    jobs = [(nvs2, d, G, j, prims, exmax) for j in range(-80 - 2 * nvs2 * G, 2 * nvs2 * (G + d) + 40, 2)]
    tot = {}
    with Pool(16) as p:
        for a, b in p.imap_unordered(trabajo, jobs):
            for k, v in b.items():
                if v[0] > tot.get(k, (0,))[0]: tot[k] = v
    for k, v in sorted(tot.items()):
        print(f"V11 vida FD nvs2={nvs2} d={d} G={G} datos {k[0]} 1a={k[1]} extras<={exmax}: peor {v[0]} tramas (j={v[1]} deltas={v[2]} s1={v[3]} extra={v[4]})", flush=True)

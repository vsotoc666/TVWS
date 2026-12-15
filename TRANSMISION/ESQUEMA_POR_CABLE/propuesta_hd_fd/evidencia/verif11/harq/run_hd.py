import sys, vida11 as V
from multiprocessing import Pool
def trabajo(a):
    d, j = a
    if set(range(0, d)) & {j}: return a, {}
    sDL = {j} | set(range(0, d)); sUL = {j} | set(range(0, d))
    best = {}
    for dirF in ("DL", "UL"):
        for s1 in range(min(j, 0) - 20, max(j, d) + 4):
            if s1 in sDL: continue
            for ex in [()] + [((dd, e),) for dd in ("DL", "UL") for e in range(s1 - 4, s1 + 30)]:
                v = V.simular("hd", s1, dirF, sDL, sUL, set(ex))
                if v is None: continue
                if v > best.get(dirF, (0,))[0]: best[dirF] = (v, j, s1, ex)
    return a, best
if __name__ == "__main__":
    for d in (1, 2, 4, 8, 16):
        tot = {}
        with Pool(8) as p:
            for a, b in p.imap_unordered(trabajo, [(d, j) for j in range(-40, 40 + d)]):
                for k, v in b.items():
                    if v[0] > tot.get(k, (0,))[0]: tot[k] = v
        for k, v in sorted(tot.items()):
            print(f"V11 vida HD D0 d={d} datos {k}: peor {v[0]} ciclos (VS1 en {v[1]}, s1={v[2]}, extra={v[3]}); VIDA 19 -> {'combina' if v[0] <= 19 else 'sale como nueva'}", flush=True)

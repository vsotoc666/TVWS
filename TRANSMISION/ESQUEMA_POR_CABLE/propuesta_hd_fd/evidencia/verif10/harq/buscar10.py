"""verif10: busqueda de peores casos de vida HARQ con VS2 multiples. uso: buscar10.py <familia> [doble]"""
import sys, itertools, functools, multiprocessing as mp, vida10 as V
_Esc = V.Esc
@functools.lru_cache(maxsize=100000)
def _esc_c(modo, vs1, vs2, perd, dmax): return _Esc(modo, list(vs1), list(vs2), set(perd), dmax, 220)
def _esc(modo, vs1, vs2, perd, dmax, H=400): return _esc_c(modo, tuple(vs1), tuple(vs2), frozenset(perd), dmax)
V.Esc = _esc
J = 100
fam = sys.argv[1]; DOBLE = "doble" in sys.argv; H = 220
def confs():
    C = []
    if fam == "una":                      # una VS2, d 1..3, todas las posiciones no solapadas (como ESQ)
        for d in (1, 2, 3):
            for c2 in range(J - 24, J + 30, 2):
                if set(range(c2, c2 + 2 * d)) & set(range(J, J + 4)): continue
                for de in (-1, 0, 1): C.append(("fd", [J], [(c2, d, de)], d))
    elif fam == "dos":                    # dos VS2 de d=2 (una VS2 partida), separadas g ciclos
        for g in (0, 1, 2, 3, 5):
            for c2 in range(J - 34, J + 24, 2):
                v = [(c2, 2), (c2 + 4 + 2 * g, 2)]
                occ = set().union(*[set(range(a, a + 2 * d)) for a, d in v])
                if occ & set(range(J, J + 4)): continue
                for de in ((0, 0), (-1, -1), (1, 1), (-1, 1), (1, -1)):
                    C.append(("fd", [J], [(a, d, x) for (a, d), x in zip(v, de)], f"g{g}"))
    elif fam == "sandwich":               # VS1 entre dos VS2 (d 1 o 2), cada una a s ciclos de la VS1
        for d in (1, 2):
            for s1 in (0, 1, 2, 4):
                for s2 in (0, 1, 2, 4):
                    a = J - 2 * s1 - 2 * d; b = J + 4 + 2 * s2
                    for de in ((0, 0), (-1, -1), (1, 1), (-1, 1), (1, -1)):
                        C.append(("fd", [J], [(a, d, de[0]), (b, d, de[1])], f"d{d} s{s1},{s2}"))
    elif fam == "tres":                   # nivel 3 partido: 5 D0 de d=2 seguidas con separacion g
        for g in (0, 1, 2, 4, 8):
            for c2 in range(J + 4, J + 12, 2):
                v = [(c2 + i * (4 + 2 * g), 2, 0) for i in range(5)]
                if max(a for a, _, _ in v) + 4 >= J + 70: continue
                C.append(("fd", [J, J + 70], v, f"g{g}"))
                C.append(("fd", [J, J + 70], [(a, d, -1) for a, d, _ in v], f"g{g} de-1"))
    elif fam == "hd_dos":
        for g in (0, 1, 2):
            for c in range(J - 14, J + 12):
                v = [(c, 2, 0), (c + 2 + g, 2, 0)]
                occ = set().union(*[set(range(a, a + d)) for a, d, _ in v])
                if J in occ: continue
                C.append(("hd", [J], v, f"g{g}"))
    elif fam == "hd_una":
        for d in (1, 2, 3, 4):
            for c in range(J - 12, J + 12):
                if J in set(range(c, c + d)): continue
                C.append(("hd", [J], [(c, d, 0)], d))
    return C
def peor(cf):
    modo, vs1, vs2, et = cf
    dmax = 4 if modo == "fd" else 2
    _esc_c.cache_clear(); e0 = V.Esc(modo, vs1, vs2, set(), dmax, H)
    venc0 = e0.venc["DL"] + e0.venc["UL"]
    pos = [a for a, *_ in vs2] + vs1
    lo, hi = min(pos), max(pos) + (8 if modo == "fd" else 4)
    if fam == "tres": hi = min(hi, J + 70)
    ks = range(lo - (26 if modo == "fd" else 13), hi + 2)
    ext = [(Y, x) for Y in ("DL", "UL") for x in range(lo - 12, hi + 22)]
    qs = [()] + [(u,) for u in ext]
    if DOBLE: qs += [p for p in itertools.combinations(ext, 2) if abs(p[0][1] - p[1][1]) <= 6]
    res = {}
    for X in ("DL", "UL"):
        b = (0,)
        for k in ks:
            for q in qs:
                for per in ("2a", "1a"):
                    r = V.vida(modo, vs1, vs2, dmax, X, k, q, per)
                    if r and r[0] > b[0]: b = r + (k, q, per)
        res[X] = b
    return cf, res, venc0, e0.refmax
if __name__ == "__main__":
    C = confs()
    with mp.Pool(10) as p:
        out = p.map(peor, C, chunksize=1)
    g = {}
    for cf, res, venc0, rm in out:
        et = cf[3]
        for X, b in res.items():
            if b[0] > g.get((et, X), ((0,),))[0][0]: g[(et, X)] = (b, cf, venc0)
        gv = g.get((et, "venc"), (0,))
        if venc0 > gv[0]: g[(et, "venc")] = (venc0, cf)
        g[(et, "ref")] = max(g.get((et, "ref"), 0), rm)
    print(f"familia {fam} doble={DOBLE} configuraciones {len(C)}")
    for key in sorted(g, key=str):
        print(key, g[key])

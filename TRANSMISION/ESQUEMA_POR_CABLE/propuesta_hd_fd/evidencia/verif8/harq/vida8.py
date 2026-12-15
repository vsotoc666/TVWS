"""Verificador 8: modelo propio (independiente de vida_v7.py) de la vida HARQ con FIFO de ACK, VS1, regla del UL
(v6: UL k+1 solo tras DL k detectado; R7-2: UL siempre salvo calendario VS1) y perdidas de preambulos DL/UL.
Unidad: tramas FD / ciclos HD. Mapeo de la ESPEC v7 §6.2 (FD: DL k->UL k+2, RTX = portador+3; UL j->DL j+3,
RTX = portador+2. HD: DL k->UL k+1, RTX +2; UL k->DL k+2, RTX +1)."""
import itertools, sys

MAP = {"fd": {"DL": (2, 3), "UL": (3, 2)}, "hd": {"DL": (1, 2), "UL": (2, 1)}}
DMAX = {"fd": 5, "hd": 2}
J, T = 100, 200

def escenario(modo, regla, lost_dl, lost_ul):
    vs1_dl = set(range(J, J + 4)) if modo == "fd" else {J}
    dl_ex = set(range(T)) - vs1_dl
    dl_det = dl_ex - lost_dl
    if modo == "fd":
        if regla == "r7":
            ul_ex = set(range(T)) - set(range(J + 1, J + 5))
        else:
            ul_ex = {t for t in range(T) if (t - 1) in dl_det}
    else:
        ul_ex = {t for t in range(T) if t in dl_det}
    ul_det = ul_ex - lost_ul
    ex = {"DL": dl_ex, "UL": ul_ex}; det = {"DL": dl_det, "UL": ul_det}
    otra = {"DL": "UL", "UL": "DL"}
    acks, maxref = {}, {}
    for d in ("DL", "UL"):
        dd, _ = MAP[modo][d]; o = otra[d]
        cola, llega, mref = [], {}, 0
        for c in range(T):
            if (c - dd) in det[d]:
                cola.append(c - dd)            # nominal del ACK = c
            cola = [s for s in cola if c - (s + dd) <= DMAX[modo]]
            if c in ex[o] and cola:
                s = cola.pop(0)
                mref = max(mref, c - (s + dd))
                if c in det[o]:
                    llega[s] = c
        acks[d] = llega; maxref[d] = mref
    return ex, det, acks, maxref

def proxima(modo, d, t, acks, ex):
    dd, rtx = MAP[modo][d]
    c = acks[d].get(t)
    r = (c if c is not None else t + dd + DMAX[modo]) + rtx
    while r not in ex[d]:
        r += 1
    return r

def peor(modo, regla, n_extra, perder_2a):
    pos = range(-10, 21)
    cand = [("DL", q) for q in pos] + [("UL", q) for q in pos]
    combos = [()] + [c for n in range(1, n_extra + 1) for c in itertools.combinations(cand, n)]
    res = {}; refmax = 0
    for d in ("DL", "UL"):
        best = (0,)
        for combo in combos:
            ldl = {J + q for (x, q) in combo if x == "DL"}; lul = {J + q for (x, q) in combo if x == "UL"}
            ex, det, acks, mr = escenario(modo, regla, ldl, lul)
            refmax = max(refmax, *mr.values())
            for k in range(J - 16, J + 16):
                if k not in det[d]:
                    continue        # la 1.a debe existir y detectarse (si no, no hay combinacion posible)
                t2 = proxima(modo, d, k, acks, ex)
                L2dl, L2ul = set(ldl), set(lul)
                if perder_2a:
                    (L2dl if d == "DL" else L2ul).add(t2)
                    ex2, det2, acks2, mr2 = escenario(modo, regla, L2dl, L2ul)
                    refmax = max(refmax, *mr2.values())
                    if t2 not in ex2[d] or k not in det2[d]:
                        continue
                else:
                    ex2, det2, acks2 = ex, det, acks
                    if t2 not in det[d]:
                        continue
                t3 = proxima(modo, d, t2, acks2, ex2)
                if t3 not in det2[d]:
                    continue
                best = max(best, (t3 - k + 1, combo, k, t2, t3))
        res[d] = best
    return res, refmax

ms = {"fd": 13230 / 6144, "hd": 26460 / 6144}
for modo, reglas in (("fd", ("v6", "r7")), ("hd", ("campo",))):
    for regla in reglas:
        for n_extra, p2 in ((1, False), (1, True), (2, False), (2, True)):
            r, ref = peor(modo, regla, n_extra, p2)
            u = "tramas" if modo == "fd" else "ciclos"
            print(f"{modo} regla {regla} extra<= {n_extra} 2a_perdida {p2}: ACK_ref max {ref} | " + " | ".join(
                f"datos {d}: {b[0]} {u} ({b[0]*ms[modo]:.1f} ms) perdidas {b[1]} 1a {b[2]} 2a {b[3]} 3a {b[4]}" for d, b in r.items()), flush=True)

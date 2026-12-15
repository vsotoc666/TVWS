"""Modelo independiente (verificador 7) de la vida HARQ, DL y UL, FD y HD.
Geometria en muestras derivada desde cero; mapeo ACK/RTX por busqueda del primer slot con hueco >= T.
Perdidas: conjuntos arbitrarios de preambulos DL y UL perdidos (un preambulo perdido = slot no detectado:
sin datos, sin cabecera, sin ACK; un DL perdido ademas inhibe el UL que depende de el).
FIFO de ACK: solo slots detectados entran; portador existente lleva el mas viejo; vence en nominal+D_max."""
import itertools, sys
P = 13230; L = 640; C = 2 * P; HDR = 2 * L; T = 20060

def slots(modo):
    if modo == "fd":
        dl = lambda k: (k*P, k*P + HDR, k*P + 20*L)
        ul = lambda k: (k*P + 10*L, k*P + 10*L + HDR, (k+1)*P + 10*L)   # guarda comun entre n=9 y n=10
    else:
        dl = lambda k: (k*C, k*C + HDR, k*C + 20*L)
        ul = lambda k: (k*C + P, k*C + P + HDR, k*C + P + 20*L)
    return {"DL": dl, "UL": ul}

def primero(f, tmin):
    k = -50
    while f(k)[0] < tmin: k += 1
    return k

def mapeo(modo):
    s = slots(modo); m = {}
    for d, o in (("DL", "UL"), ("UL", "DL")):
        port = primero(s[o], s[d](0)[2] + T)             # portador nominal del ACK del slot d 0
        rtx = primero(s[d], s[o](port)[1] + T)           # RTX tras el fin de cabecera del portador
        m[d] = (port, rtx - port)
    return m

def correr(modo, j, perd, dmax, m, Tn=200):
    nvs = 4 if modo == "fd" else 1
    vs1 = set(range(j, j + nvs))
    ex = {"DL": {t for t in range(Tn) if t not in vs1}}
    det_dl = ex["DL"] - perd["DL"]
    dep = (lambda t: t - 1) if modo == "fd" else (lambda t: t)
    ex["UL"] = {t for t in range(Tn) if dep(t) in det_dl and not (modo == "hd" and t in vs1)}
    det = {"DL": det_dl, "UL": ex["UL"] - perd["UL"]}
    llega = {}
    for d, o in (("DL", "UL"), ("UL", "DL")):
        dn = m[d][0]; cola = []; ll = {}
        for c in range(Tn):
            if c - dn in det[d]: cola.append(c - dn)
            cola = [i for i in cola if c - (i + dn) <= dmax]
            if c in ex[o] and cola:
                i = cola.pop(0)
                if c in det[o]: ll[i] = c
        llega[d] = ll
    return ex, llega

def sig(t, d, ex, llega, m, dmax):
    dn, rtx = m[d]
    c = llega[d].get(t)
    r = (c if c is not None else t + dn + dmax) + rtx
    while r not in ex[d]: r += 1
    return r

def caso(modo, dmax, d, k, extra, perder2=True, j=100):
    m = mapeo(modo)
    perd = {"DL": set(), "UL": set()}
    for (dd, q) in extra: perd[dd].add(j + q)
    ex, ll = correr(modo, j, perd, dmax, m)
    if k not in ex[d] or k in perd[d]: return None
    t2 = sig(k, d, ex, ll, m, dmax)
    if perder2:
        perd[d] = perd[d] | {t2}
        ex, ll = correr(modo, j, perd, dmax, m)
        if t2 not in ex[d]: return None
    t3 = sig(t2, d, ex, ll, m, dmax)
    if not perder2 and (perd[d] & {t2, t3}): return None
    return t3 - k + 1, (k, t2, t3)

def peor(modo, dmax, d, nextra, tipos, perder2=True, rng=range(-12, 23)):
    pos = [(dd, q) for dd in tipos for q in rng]
    best = (0, None, None)
    for n in range(nextra + 1):
        for ext in itertools.combinations(pos, n):
            for k in range(80, 118):
                r = caso(modo, dmax, d, k, ext, perder2)
                if r and r[0] > best[0]: best = (r[0], ext, r[1])
    return best

if __name__ == "__main__":
    for modo, dmax in (("fd", 5), ("hd", 2)):
        print(modo, "mapeo {dir: (d nominal, RTX desde portador)}", mapeo(modo))
    for modo, dmax, u in (("fd", 5, "tramas"), ("hd", 2, "ciclos")):
        for d in ("DL", "UL"):
            for lab, nx, tipos, p2 in (("VS1+1 DL extra, sin perder 2a", 1, ("DL",), False),
                                       ("VS1+2a perdida+1 DL extra", 1, ("DL",), True),
                                       ("VS1+2a perdida+1 extra DL o UL", 1, ("DL", "UL"), True),
                                       ("VS1+2a perdida+2 DL extra", 2, ("DL",), True),
                                       ("VS1+2a perdida+2 extra DL o UL", 2, ("DL", "UL"), True)):
                b = peor(modo, dmax, d, nx, tipos, p2)
                print(f"{modo} {d} [{lab}]: {b[0]} {u}  perdidas={b[1]} (1a,2a,3a)={b[2]}", flush=True)

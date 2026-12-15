"""verif10: modelo propio (independiente de ESQ/vida_v9.py) de la vida HARQ con VS1 de calendario y VS2.
Unidad: trama FD (13230 muestras) o ciclo HD. Mapeo derivado de la geometria en muestras con T_ack = T_rtx = 20060.
Reglas (ESPEC_v9 §6.3, §6.4, §9.2):
 - Gateway: DL t existe salvo VS1 (j..j+3) y VS2 propias (2c..2(c+d)-1).
 - Cliente FD: UL t calla en j+1..j+4 (calendario), en 2c'-3..2(c'+d)+1 con c'=c+delta (VS2), y si no tiene
   cabecera DL valida en las ultimas N_conf=4 tramas DL esperadas (sin VS1/VS2 vistas por el) solo sale si detecto DL t-1.
 - HD: UL c sale solo si se detecto DL c; VS1 omite DL j; VS2 omite DL c..c+d-1.
 - FIFO de ACK: solo slots detectados; el portador existente mas viejo lleva el ACK mas viejo; vence si
   portador - nominal > D_max (el TX declara NACK en nominal + D_max).
 - 1.a y 2.a se decodifican mal; la 3.a combina. Escenario: se pierde la cabecera de la 2.a (o de la 1.a) + perdidas extra.
"""
import itertools, sys, os
P = 13230; L = 640; HDR = 2 * L; T = 20060

def geo(modo):
    if modo == "fd":
        dl = lambda k: (k * P, k * P + HDR, k * P + 20 * L)
        ul = lambda k: (k * P + 10 * L, k * P + 10 * L + HDR, (k + 1) * P + 10 * L)
    else:
        dl = lambda k: (2 * k * P, 2 * k * P + HDR, 2 * k * P + 20 * L)
        ul = lambda k: (2 * k * P + P, 2 * k * P + P + HDR, 2 * k * P + P + 20 * L)
    return dl, ul

def primero(f, tmin):
    k = -5
    while f(k)[0] < tmin: k += 1
    return k

def mapeo(modo):
    dl, ul = geo(modo)
    a_dl = primero(ul, dl(0)[2] + T); r_dl = primero(dl, ul(a_dl)[1] + T) - a_dl
    a_ul = primero(dl, ul(0)[2] + T); r_ul = primero(ul, dl(a_ul)[1] + T) - a_ul
    return {"DL": (a_dl, r_dl), "UL": (a_ul, r_ul)}

class Esc:
    def __init__(s, modo, vs1, vs2, perd, dmax, H=400):
        s.modo, s.vs1, s.vs2, s.perd, s.dmax, s.H = modo, vs1, vs2, perd, dmax, H
        s.calc()
    def calc(s):
        m, H = s.modo, s.H
        if m == "fd":
            dlo = set()
            for j in s.vs1: dlo |= set(range(j, j + 4))
            for c2, d, dl_ in s.vs2: dlo |= set(range(c2, c2 + 2 * d))
            s.dl = {t for t in range(H) if t not in dlo}
            ulo, vistos = set(), set()
            for j in s.vs1: ulo |= set(range(j + 1, j + 5)); vistos |= set(range(j, j + 4))
            for c2, d, dl_ in s.vs2:
                cc = c2 + 2 * dl_
                ulo |= set(range(cc - 3, cc + 2 * d + 2)); vistos |= set(range(cc, cc + 2 * d))
            dldet = {t for t in s.dl if ("DL", t) not in s.perd}
            s.ul = set(); esper = []
            for t in range(H):
                if t - 1 >= 0 and (t - 1) not in vistos: esper.append(t - 1)
                if t in ulo: continue
                if any(x in dldet for x in esper[-4:]) or (t - 1) in dldet:
                    s.ul.add(t)
        else:
            dlo = set(s.vs1)
            for c, d, _ in s.vs2: dlo |= set(range(c, c + d))
            s.dl = {t for t in range(H) if t not in dlo}
            s.ul = {t for t in s.dl if ("DL", t) not in s.perd}
        s.det = {"DL": {t for t in s.dl if ("DL", t) not in s.perd}, "UL": {t for t in s.ul if ("UL", t) not in s.perd}}
        s.ex = {"DL": s.dl, "UL": s.ul}
        mp = mapeo(m); s.mp = mp
        s.ack = {}; s.venc = {"DL": 0, "UL": 0}; s.refmax = 0
        for X, Y in (("DL", "UL"), ("UL", "DL")):
            dn = mp[X][0]; cola = []; llega = {}
            for c in range(H):
                if (c - dn) in s.det[X]: cola.append(c - dn)
                while cola and c - (cola[0] + dn) > s.dmax:
                    cola.pop(0); s.venc[X] += 1
                if c in s.ex[Y] and cola:
                    i = cola.pop(0); s.refmax = max(s.refmax, c - (i + dn))
                    if c in s.det[Y]: llega[i] = c
            s.ack[X] = llega
    def sig(s, X, t):
        dn, r = s.mp[X]
        c = s.ack[X].get(t)
        x = (c if c is not None else t + dn + s.dmax) + r
        while x not in s.ex[X]: x += 1
        return x

def vida(modo, vs1, vs2, dmax, X, k, extra, perder="2a"):
    perd = set(extra)
    e = Esc(modo, vs1, vs2, perd, dmax)
    if k not in e.ex[X] or (X, k) in perd: return None
    if perder == "1a":
        perd = perd | {(X, k)}; e = Esc(modo, vs1, vs2, perd, dmax)
        if k not in e.ex[X]: return None
    t2 = e.sig(X, k)
    if perder == "2a":
        perd = perd | {(X, t2)}; e = Esc(modo, vs1, vs2, perd, dmax)
        if t2 not in e.ex[X]: return None
    t3 = e.sig(X, t2)
    if (X, t3) in perd: return None
    return t3 - k + 1, t2, t3, e.refmax

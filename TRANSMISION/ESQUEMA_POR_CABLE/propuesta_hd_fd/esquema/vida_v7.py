"""v7: agrega la perdida de un preambulo UL (codigo 1000+q). v6: vida del buffer HARQ (decision 4 de la ronda 6) con la trama CP 1/4.
El mapeo ACK/RTX se deriva de la geometria en muestras (trama FD de 13230 = 20 x 640 + 430, UL desde el
simbolo absoluto 10; HD: ciclo 26460, DL en [0, 12800), UL en [13230, 26030)) y de T_ack = T_rtx = 20060
muestras (3.265 ms). Modelo de eventos con la FIFO de ACK (solo los slots detectados generan ACK), VS1, un
preambulo perdido adicional en cualquier posicion cercana a la VS1, y la 2.a transmision perdida (su
preambulo no se detecta: no hay ACK y el TX espera nominal + D_max). Peor tramo de la 1.a a la 3.a
transmision (inclusive) en las dos direcciones."""
P, L, HDR = 13230, 640, 2 * 640
T_ACK = T_RTX = 20060

def geom(modo):
    if modo == "fd":
        dl = lambda k: (k * P, k * P + HDR, k * P + 20 * L)
        ul = lambda k: (k * P + 10 * L, k * P + 10 * L + HDR, (k + 1) * P + 10 * L)
    else:
        C = 2 * P
        dl = lambda k: (k * C, k * C + HDR, k * C + 20 * L)
        ul = lambda k: (k * C + P, k * C + P + HDR, k * C + P + 20 * L)
    return dl, ul

def primer(fun, t_min, desde):
    k = desde
    while fun(k)[0] < t_min:
        k += 1
    return k

def mapeo(modo):
    dl, ul = geom(modo)
    d_dl = primer(ul, dl(0)[2] + T_ACK, -2)            # portador nominal del ACK de DL 0
    rtx_dl = primer(dl, ul(d_dl)[1] + T_RTX, 0) - d_dl  # RTX: indice DL respecto del portador UL
    d_ul = primer(dl, ul(0)[2] + T_ACK, 0)
    rtx_ul = primer(ul, dl(d_ul)[1] + T_RTX, 0) - d_ul
    return d_dl, rtx_dl, d_ul, rtx_ul

def simular(modo, j, perd_dl, perd_ul, dmax, d_dl, rtx_dl, d_ul, rtx_ul, T=170):
    vs1 = set(range(j, j + 4)) if modo == "fd" else {j}
    dl_ex = {t for t in range(T) if t not in vs1}
    dl_det = dl_ex - perd_dl
    if modo == "fd" and REGLA7:
        ul_ex = {t for t in range(T) if t - 1 not in vs1}     # v7: UL siempre salvo UL j+1..j+4 (calendario VS1)
    else:
        ul_ex = {t for t in range(T) if (t - 1 if modo == "fd" else t) in dl_det}
    ul_det = ul_ex - perd_ul
    def fifo(datos_det, nominal_d, port_ex, port_det):
        pend, llega = [], {}
        for c in range(T):
            i0 = c - nominal_d
            if i0 in datos_det:
                pend.append(i0)
            while pend and c - (pend[0] + nominal_d) > dmax:      # vence: el TX lo da por NACK
                pend.pop(0)
            if c in port_ex and pend:
                i = pend.pop(0)
                if c in port_det:
                    llega[i] = c
        return llega
    ack_dl = fifo(dl_det, d_dl, ul_ex, ul_det)     # ACK de datos DL que llegan al Gateway (en UL c)
    ack_ul = fifo(ul_det, d_ul, dl_ex, dl_det)
    return dl_ex, ul_ex, ack_dl, ack_ul

def siguiente(t, ack, d, rtx, dmax, existe):
    c = ack.get(t)
    r = (c if c is not None else t + d + dmax) + rtx
    while r not in existe:
        r += 1
    return r

import sys, itertools
DOBLE = "--doble" in sys.argv
REGLA7 = "--regla7" in sys.argv

def peor(modo, dmax, perder_2a=True, extra=range(-10, 21)):
    d_dl, rtx_dl, d_ul, rtx_ul = mapeo(modo)
    j = 100; res = {}
    for dirx in ("DL", "UL"):
        best = (0, -99, 0, 0, 0)
        qs = [None] + list(extra) + [("UL", x) for x in extra]
        if DOBLE:
            qs = [None] + list(extra) + list(itertools.combinations(extra, 2))
        for q in qs:
            for k in range(84, 116):
                pd, pu = set(), set()
                if isinstance(q, tuple) and q[0] == "UL":
                    pu.add(j + q[1])      # v7: preambulo UL perdido en el Gateway
                elif isinstance(q, tuple):
                    pd |= {j + q[0], j + q[1]}
                elif q is not None:
                    pd.add(j + q)    # preambulo DL perdido (afecta a las dos direcciones)
                dl_ex, ul_ex, a_dl, a_ul = simular(modo, j, pd, pu, dmax, d_dl, rtx_dl, d_ul, rtx_ul)
                ex = dl_ex if dirx == "DL" else ul_ex
                if k not in ex or (dirx == "DL" and k in pd):
                    continue
                ack, d, rtx = (a_dl, d_dl, rtx_dl) if dirx == "DL" else (a_ul, d_ul, rtx_ul)
                t2 = siguiente(k, ack, d, rtx, dmax, ex)
                if perder_2a:
                    if dirx == "DL": pd2, pu2 = pd | {t2}, pu
                    else: pd2, pu2 = pd, pu | {t2}
                    dl_ex, ul_ex, a_dl, a_ul = simular(modo, j, pd2, pu2, dmax, d_dl, rtx_dl, d_ul, rtx_ul)
                    ex = dl_ex if dirx == "DL" else ul_ex
                    ack = a_dl if dirx == "DL" else a_ul
                    if t2 not in ex:
                        continue
                t3 = siguiente(t2, ack, d, rtx, dmax, ex)
                if not perder_2a and ((dirx == "DL" and (pd & {k, t2, t3})) or (dirx == "UL" and (pu & {k, t2, t3}))):
                    continue           # sin perdidas sobre las propias transmisiones
                best = max(best, (t3 - k + 1, -99 if q is None else (q if isinstance(q, int) else (1000 + q[1] if q[0] == "UL" else 100 * q[0] + q[1])), k, t2, t3))
        res[dirx] = best
    return (d_dl, rtx_dl, d_ul, rtx_ul), res

U = {"fd": ("tramas", P / 6144), "hd": ("ciclos", 2 * P / 6144)}
for modo, dmax in (("fd", 5), ("hd", 2)):
    for p2 in ((True,) if DOBLE else (False, True)):
        m, r = peor(modo, dmax, p2)
        u, ms = U[modo]
        print(f"{modo.upper()} D_max {dmax} mapeo (d_DL, RTX_DL, d_UL, RTX_UL) = {m}; "
              f"{'2.a transmision perdida (+ un preambulo DL extra en cualquier posicion)' if p2 else 'VS1 + un preambulo DL perdido que no cae sobre las transmisiones'}:")
        for dirx, b in r.items():
            print(f"   datos {dirx}: peor 1.a->3.a inclusive = {b[0]} {u} ({b[0]*ms:.1f} ms); " +
                  (f"preambulo(s) DL extra perdido(s), codigo {b[1]} (j+q, o 100*q1+q2 con dos) " if b[1] != -99 else "sin perdida extra "),
                  f"(1.a {b[2]}, 2.a {b[3]}, 3.a {b[4]}; VS1 en 100)")

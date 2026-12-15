"""v10: VS2 multiples (lista de (2c_i, d, delta)); uso: vida_v10.py --regla7 con env FAM=dos|una, G (ciclos libres entre VS2), D.
v9: VS2 de FD (D0 con c_i, d; el Gateway omite DL 2c_i..2(c_i+d)-1; el Cliente, que ubica c_i con +-1 ciclo
(delta), calla UL 2c'-3..2(c'+d)+1 y no cuenta esas tramas DL para N_conf) y la regla de respaldo R8-3 (N_conf = 4).
Uso: vida_v9.py --regla7 [--doble] con env DMAX_FD, VS2_D (lista "1,2"), VS2_DELTA ("-1,0,1"), SEP_MIN (tramas entre VS1 y VS2).
v8: perdidas mixtas DL/UL (simples y pares), D_max por entorno (DMAX_FD), y ACK_ref maximo. v7: agrega la perdida de un preambulo UL (codigo 1000+q). v6: vida del buffer HARQ (decision 4 de la ronda 6) con la trama CP 1/4.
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
    vs1 = set(range(j, j + NV)) if modo == "fd" else set(range(j, j + NVH))
    vs2_dl, vs2_ul, vs2_dl_cli = set(), set(), set()
    for (c2, dd, dl_) in (VS2[0] or []):
        if modo == "fd":
            vs2_dl |= set(range(c2, c2 + 2 * dd)); cc = c2 + 2 * dl_
            vs2_ul |= set(range(cc - 3, cc + 2 * dd + 2)); vs2_dl_cli |= set(range(cc, cc + 2 * dd))
        else:
            ch = j + (c2 - 100) // 2; vs2_dl |= set(range(ch, ch + dd)) - vs1
    dl_ex = {t for t in range(T) if t not in vs1 and t not in vs2_dl}
    dl_det = dl_ex - perd_dl
    if modo == "fd" and REGLA7:
        # v9: UL salvo calendario VS1 (UL j+1..j+4) y VS2 vista por el Cliente; con respaldo R8-3: sin cabecera DL
        # en las ultimas N_conf = 4 tramas DL esperadas, el UL k solo sale si detecto el DL k-1
        ul_ex, esper = set(), []
        for t in range(T):
            if t - 1 >= 0 and (t - 1) not in vs1 and (t - 1) not in vs2_dl_cli:
                esper.append(t - 1)
            if (t - 1) in vs1 or t in vs2_ul:
                continue
            if any(x in dl_det for x in esper[-4:]) or (t - 1) in dl_det:
                ul_ex.add(t)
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
                pend.pop(0); VENC[0] += 1
            if c in port_ex and pend:
                i = pend.pop(0)
                ref = c - (i + nominal_d)      # oportunidades de portador (existan o no), definicion de §6.3
                REF[0] = max(REF[0], ref)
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
import os
REF = [0]
VENC = [0]
VS2 = [None]
NVH = int(os.environ.get("NVH", "1"))
NV = int(os.environ.get("NV", "4"))
DMAX_FD = int(os.environ.get("DMAX_FD", "5"))

def peor(modo, dmax, perder_2a=True, extra=None):
    extra = extra or range(XMIN, 21)
    d_dl, rtx_dl, d_ul, rtx_ul = mapeo(modo)
    j = 100; res = {}
    for dirx in ("DL", "UL"):
        best = (0, "", 0, 0, 0)
        un = [("DL", x) for x in extra] + [("UL", x) for x in extra]
        qs = [None] + [(u,) for u in un]
        if DOBLE:
            qs += list(itertools.combinations(un, 2))
        for q in qs:
            for k in range(KMIN, 116):
                pd, pu = set(), set()
                for dd_, x_ in (q or ()):
                    (pu if dd_ == "UL" else pd).add(j + x_)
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
                best = max(best, (t3 - k + 1, str(q), k, t2, t3))
        res[dirx] = best
    return (d_dl, rtx_dl, d_ul, rtx_ul), res

U = {"fd": ("tramas", P / 6144), "hd": ("ciclos", 2 * P / 6144)}
J = 100
MODO = os.environ.get("MODO", "fd")
FAM = os.environ.get("FAM", "dos"); G = int(os.environ.get("G", "0")); D = int(os.environ.get("D", "2"))
KMIN = int(os.environ.get("KMIN", "70")); XMIN = int(os.environ.get("XMIN", "-30"))
vs1 = set(range(J, J + NV))
def ocup(v): return set().union(*[set(range(a, a + 2 * d)) for a, d, _ in v])
confs = []
if FAM == "una":
    for c2 in range(J - 30, J + 30, 2):
        for de in (-1, 0, 1):
            v = [(c2, D, de)]
            if not ocup(v) & vs1: confs.append(v)
else:   # dos VS2 de d = D separadas G ciclos libres (inicio2 = fin1 + 2G tramas); la VS1 puede caer entre ellas
    for c2 in range(J - 40 - 4 * D - 2 * G, J + 24, 2):
        for de in ((-1, -1), (0, 0), (1, 1), (-1, 1), (1, -1)):
            v = [(c2, D, de[0]), (c2 + 2 * D + 2 * G, D, de[1])]
            if ocup(v) & vs1 or v[1][0] > J + 40: continue
            confs.append(v)
def uno(v):
    VS2[0] = v; REF[0] = 0; VENC[0] = 0
    dm = DMAX_FD if MODO == "fd" else int(os.environ.get("DMAX_HD", "2"))
    m = mapeo(MODO); simular(MODO, J, set(), set(), dm, *m); vs = VENC[0]
    _, r = peor(MODO, dm, True)
    return v, r, REF[0], vs
if __name__ == "__main__":
    import multiprocessing as mp
    glob = {"DL": (0,), "UL": (0,)}; refm = 0; venc_sin = 0
    with mp.Pool(int(os.environ.get("NP", "8"))) as pool:
        for v, r, rf, vs in pool.imap_unordered(uno, confs):
            refm = max(refm, rf); venc_sin = max(venc_sin, vs)
            for dirx, b in r.items():
                if b[0] > glob[dirx][0]:
                    glob[dirx] = b + (v,)
    print(f"V10 {MODO.upper()} FAM {FAM} d {D} G {G} ciclos ({len(confs)} configuraciones; perdidas extra en j{XMIN:+d}..j+20, 1.a desde {KMIN}): ACK_ref max {refm}; ACK vencidos sin perdidas max {venc_sin}")
    for dirx, b in glob.items():
        print(f"   datos {dirx}: peor 1.a->3.a = {b[0]} {'tramas' if MODO == 'fd' else 'ciclos'}; perdidas {b[1]} (1.a {b[2]}, 2.a {b[3]}, 3.a {b[4]}; VS1 en {J}; VS2 {b[5]})", flush=True)

"""verif15: modelo HARQ propio (no deriva de vida_v*.py). FIFO de ACK (solo slots detectados), ACK_ref = diferencia de indice
absoluto entre el portador actual y el nominal, vencimiento a D_max, RTX tras T_rtx desde la cabecera del portador (o del slot
nominal+D_max si vence). HD: "UL c solo tras DL c". FD: UL en todas las tramas salvo calendario (R7-2, contador confirmado).
Caso: 1.a transmision detectada con NACK, 2.a perdida (preambulo no detectado), 3.a; + 1 preambulo extra perdido (DL o UL) en
cualquier posicion de j-30..j+24; VS1 en j y, opcional, una VS2 en todas las posiciones que no se solapan con la VS1.
Mide: peor 1.a->3.a inclusive y ACK vencidos sin perdidas."""
import sys, itertools
P = 13230; C = 2 * P; HDR = 1280; SL = 12800; T = 20060
def slots(modo, K):
    S = []
    for k in range(K):
        if modo == "fd":
            S.append(("DL", k, k * P, k * P + HDR, k * P + SL)); S.append(("UL", k, k * P + 6400, k * P + 6400 + HDR, (k + 1) * P + 6400))
        else:
            S.append(("DL", k, k * C, k * C + HDR, k * C + SL)); S.append(("UL", k, k * C + P, k * C + P + HDR, k * C + P + SL))
    return sorted(S, key=lambda s: s[2])
def correr(modo, K, om, perd, dmax):
    """om: set de (dir,k) omitidos; perd: set de (dir,k) transmitidos no detectados. Devuelve dict de entrega de ACK por slot."""
    S = slots(modo, K); idx = {(s[0], s[1]): s for s in S}
    tx = set()
    for s in S:
        key = (s[0], s[1])
        if key in om: continue
        if modo == "hd" and s[0] == "UL" and (("DL", s[1]) in om or ("DL", s[1]) in perd): continue
        tx.add(key)
    det = {k for k in tx if k not in perd}
    opp = {"DL": "UL", "UL": "DL"}
    def nominal(key):
        d, k = key; e = idx[key][4] + T; o = opp[d]
        kk = 0
        while (o, kk) in idx and idx[(o, kk)][2] < e: kk += 1
        return kk
    fifo = {"DL": [], "UL": []}       # fifo[d]: entradas de ACK de slots de datos en direccion d (las lleva la direccion opuesta)
    entrega, vencidos = {}, []
    for s in S:
        key = (s[0], s[1])
        # el receptor de esta direccion encola el ACK de este slot (si lo detecto) al terminar el slot: se procesa por orden de inicio
        # primero, si este slot es portador (direccion opuesta a los datos), lleva el ACK mas viejo
        dd = opp[s[0]]           # direccion de los datos cuyo ACK lleva este slot
        if key in tx:
            q = fifo[dd]
            q.sort()
            while q and s[1] - q[0][0] > dmax and q[0][0] <= s[1]:
                vencidos.append(q.pop(0))
            if q and q[0][0] <= s[1] and idx[(dd, q[0][1])][4] <= s[2]:
                e = q.pop(0)
                if key in det: entrega[(dd, e[1])] = (s[3], s[1] - e[0])
        if key in det:
            fifo[s[0]].append((nominal(key), s[1]))
    return S, idx, tx, det, entrega, vencidos
def primer_tx(S, tx, d, t):
    for s in S:
        if s[0] == d and s[2] >= t and (d, s[1]) in tx: return s
    return None
def vida(modo, K, om, extra, dmax, d, k1):
    """1.a en (d,k1) detectada con NACK; 2.a perdida; 3.a. Devuelve span (inclusive) o None si no aplica."""
    perd = set(extra)
    S, idx, tx, det, ent, _ = correr(modo, K, om, perd, dmax)
    if (d, k1) not in det: return None
    o = "UL" if d == "DL" else "DL"
    def rtx_de(key, ent, idx):
        if key in ent: t = ent[key][0]
        else:
            # vence: nominal + dmax (indice absoluto, exista o no)
            e = idx[key][4] + T; kk = 0
            while (o, kk) in idx and idx[(o, kk)][2] < e: kk += 1
            if (o, kk + dmax) not in idx: return None
            t = idx[(o, kk + dmax)][3]
        return primer_tx(S, tx, d, t + T)
    s2 = rtx_de((d, k1), ent, idx)
    if s2 is None: return None
    perd2 = perd | {(d, s2[1])}
    S, idx, tx, det, ent, _ = correr(modo, K, om, perd2, dmax)
    if (d, s2[1]) not in tx: return None
    s3 = rtx_de((d, s2[1]), ent, idx)
    if s3 is None: return None
    return s3[1] - k1 + 1, (k1, s2[1], s3[1])
def omitidos(modo, j, N, vs2):
    om = set()
    if modo == "fd":
        om |= {("DL", k) for k in range(j, j + N)} | {("UL", k) for k in range(j + 1, j + N + 1)}
        for (c, d, de) in vs2:
            om |= {("DL", k) for k in range(2 * c, 2 * (c + d))}
            cp = c + de; om |= {("UL", k) for k in range(2 * cp - 3, 2 * (cp + d) + 2)}
    else:
        om |= {("DL", k) for k in range(j, j + N)} | {("UL", k) for k in range(j, j + N)}
        for (c, d, de) in vs2:
            om |= {("DL", k) for k in range(c, c + d)} | {("UL", k) for k in range(c, c + d)}
    return om
def uno(a):
    modo, K, j, N, dmax, cfg, rng_k, rng_x = a
    om = omitidos(modo, j, N, list(cfg))
    S, idx, tx, det, ent, ven = correr(modo, K, om, set(), dmax)
    vv = [v for v in ven if 20 < v[1] < K - 20]
    refmax = max([0] + [e[1] for e in ent.values()])
    peor = {"DL": (0, None), "UL": (0, None)}
    for d in ("DL", "UL"):
        for k1 in rng_k:
            if (d, k1) in om: continue
            for xd, xk in [(None, None)] + [(x, y) for x in ("DL", "UL") for y in rng_x]:
                ex = set() if xd is None else {(xd, xk)}
                if (d, k1) in ex: continue
                r = vida(modo, K, om, ex, dmax, d, k1)
                if r and r[0] > peor[d][0]: peor[d] = (r[0], (cfg, (xd, xk), r[1]))
    return peor, (len(vv), cfg), refmax
if __name__ == "__main__":
    modo, N, dmax = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); dvs2 = int(sys.argv[4]) if len(sys.argv) > 4 else 0
    K = 140 if modo == "fd" else 80; j = 100 if modo == "fd" else 50
    cfgs = [()]
    if dvs2:
        if modo == "fd":
            for c in range((j - 24) // 2, (j + 30) // 2):
                for de in (-1, 0, 1):
                    om2 = omitidos(modo, j, N, [(c, dvs2, de)]); omv = omitidos(modo, j, N, [])
                    vsdl = {k for k in range(2 * c, 2 * (c + dvs2))}
                    if vsdl & set(range(j, j + N)): continue
                    cfgs.append(((c, dvs2, de),))
        else:
            for c in range(j - 12, j + 15):
                if set(range(c, c + dvs2)) & set(range(j, j + N)): continue
                cfgs.append(((c, dvs2, 0),))
    rng_k = range(j - 14, j + 6) if modo == "fd" else range(j - 8, j + 3)
    rng_x = range(j - 30, j + 25) if modo == "fd" else range(j - 15, j + 13)
    from multiprocessing import Pool
    with Pool(int(sys.argv[5]) if len(sys.argv) > 5 else 6) as Pp:
        res = Pp.map(uno, [(modo, K, j, N, dmax, cfg, rng_k, rng_x) for cfg in cfgs])
    peor = {"DL": (0, None), "UL": (0, None)}; venc_max = (0, None); refmax = 0
    for (pr, vm, rm) in res:
        for d in ("DL", "UL"):
            if pr[d][0] > peor[d][0]: peor[d] = pr[d]
        if vm[0] > venc_max[0]: venc_max = vm
        refmax = max(refmax, rm)
    u = "tramas" if modo == "fd" else "ciclos"
    print(f"H15V {modo} N={N} D_max={dmax} VS2 d={dvs2} ({len(cfgs)} configuraciones): peor 1.a->3.a datos DL {peor['DL'][0]} {u} {peor['DL'][1]} | datos UL {peor['UL'][0]} {u} {peor['UL'][1]} | "
          f"ACK vencidos sin perdidas max {venc_max[0]} {venc_max[1]} | ACK_ref max entregado {refmax}", flush=True)

"""Verificador 9: modelo propio de vida HARQ / ACK_ref en FD (unidad: trama FD), independiente de vida_v8.py.
Reglas de la ESPEC v8: mapeo §6.2 (DL k -> ACK en UL k+2, RTX DL = portador + 3; UL j -> ACK en DL j+3, RTX UL = portador + 2),
FIFO de ACK solo con slots detectados (§6.3) con D_max parametrico (la entrada con c - nominal > D_max se descarta),
VS1 (DL J..J+3, UL J+1..J+4), regla del UL R7-2 con respaldo R8-3 (N_conf = 4 tramas DL esperadas), y opcionalmente
VS2 FD (R8-5): DL 2ci..2(ci+d)-1 omitidos, UL 2ci'-3..2(ci'+d)+1 callados con ci' = ci + delta (ambiguedad +-1 ciclo).
uso: vida9.py dmax n_extra perder_2a vs2(0/1) [regla r8|v6]"""
import itertools, sys
DMAX = int(sys.argv[1]); NX = int(sys.argv[2]); P2 = sys.argv[3] == "1"; CON_VS2 = sys.argv[4] == "1"
REGLA = sys.argv[5] if len(sys.argv) > 5 else "r8"
J, T = 100, 220
D_ACK = {"DL": 2, "UL": 3}; D_RTX = {"DL": 3, "UL": 2}
OTRA = {"DL": "UL", "UL": "DL"}

def simular(vs2, lost_dl, lost_ul):
    vs1_dl = set(range(J, J + 4)); vs1_ul = set(range(J + 1, J + 5))
    vs2_dl, vs2_ul_cli, vs2_dl_cli = set(), set(), set()
    if vs2:
        ci2, d, dl = vs2                    # ci2 = 2*ci (trama par), dl = delta en ciclos que ve el Cliente
        vs2_dl = set(range(ci2, ci2 + 2 * d))
        c2 = ci2 + 2 * dl
        vs2_ul_cli = set(range(c2 - 3, c2 + 2 * d + 2)); vs2_dl_cli = set(range(c2, c2 + 2 * d))
    dl_ex = set(range(T)) - vs1_dl - vs2_dl
    dl_det = dl_ex - lost_dl
    ul_ex = set(); falls = 0
    esperadas = []                          # tramas DL que el Cliente espera (fuera de VS1/VS2 segun su vista)
    for k in range(T):
        # decision del UL k (empieza en la mitad de la trama k): conoce DL hasta k-1
        if k - 1 >= 0 and (k - 1) not in vs1_dl and (k - 1) not in vs2_dl_cli:
            esperadas.append(k - 1)
        ult = esperadas[-4:]
        confirmado = (REGLA == "r8") and any(t in dl_det for t in ult)
        if k in vs1_ul or k in vs2_ul_cli:
            continue
        if confirmado or (k - 1) in dl_det:
            ul_ex.add(k)
        else:
            falls += 1
    ul_det = ul_ex - lost_ul
    ex = {"DL": dl_ex, "UL": ul_ex}; det = {"DL": dl_det, "UL": ul_det}
    acks, refmax, vencidos = {}, 0, 0
    for d in ("DL", "UL"):
        dd = D_ACK[d]; o = OTRA[d]; cola = []; llega = {}
        for c in range(T):
            if (c - dd) in det[d]:
                cola.append(c - dd)          # guarda el slot de datos (nominal = slot + dd)
            if c in ex[o]:
                antes = len(cola)
                cola = [s for s in cola if c - (s + dd) <= DMAX]
                vencidos += antes - len(cola)
                if cola:
                    s = cola.pop(0); refmax = max(refmax, c - (s + dd))
                    if c in det[o]:
                        llega[s] = c
        acks[d] = llega
    return ex, det, acks, refmax, vencidos

def rtx(d, t, acks, ex):
    c = acks[d].get(t)
    r = (c if c is not None else t + D_ACK[d] + DMAX) + D_RTX[d]
    while r not in ex[d]:
        r += 1
    return r

pos = range(-10, 21)
cand = [("DL", J + q) for q in pos] + [("UL", J + q) for q in pos]
combos = [()] + [c for n in range(1, NX + 1) for c in itertools.combinations(cand, n)]
vs2s = [None]
if CON_VS2:
    vs2s = [(c2, d, dl) for c2 in range(J - 24, J + 30, 2) for d in (1, 2) for dl in (-1, 0, 1)
            if not (set(range(c2, c2 + 2 * d)) & set(range(J, J + 4)))]
peor = {"DL": (0,), "UL": (0,)}; refmax = 0; venc_max = 0
for v2 in vs2s:
    for combo in combos:
        ldl = {t for x, t in combo if x == "DL"}; lul = {t for x, t in combo if x == "UL"}
        ex, det, acks, rm, vc = simular(v2, ldl, lul)
        refmax = max(refmax, rm); venc_max = max(venc_max, vc)
        for d in ("DL", "UL"):
            for k in range(J - 30, J + 24):
                if k not in det[d]:
                    continue
                t2 = rtx(d, k, acks, ex)
                if P2:
                    L2 = (ldl | {t2}, lul) if d == "DL" else (ldl, lul | {t2})
                    ex2, det2, acks2, rm2, vc2 = simular(v2, *L2)
                    refmax = max(refmax, rm2)
                    if t2 not in ex2[d] or k not in det2[d]:
                        continue
                else:
                    ex2, det2, acks2 = ex, det, acks
                    if t2 not in det[d]:
                        continue
                t3 = rtx(d, t2, acks2, ex2)
                if t3 not in det2[d]:
                    continue
                if t3 - k + 1 > peor[d][0]:
                    peor[d] = (t3 - k + 1, combo, v2, k, t2, t3)
print(f"V9 regla {REGLA} D_max {DMAX} extra<={NX} 2a_perdida {P2} vs2 {CON_VS2}: ACK_ref pedido max {refmax} (entradas vencidas max por escenario {venc_max}) | "
      + " | ".join(f"datos {d}: {b[0]} tramas ({b[0]*13230/6144:.1f} ms) perdidas {b[1]} vs2 {b[2]} 1a {b[3]} 2a {b[4]} 3a {b[5]}" for d, b in peor.items()), flush=True)

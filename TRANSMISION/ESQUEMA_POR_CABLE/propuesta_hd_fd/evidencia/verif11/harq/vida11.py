"""verif11: modelo propio de vida HARQ (1.a -> 3.a transmision, inclusive) con FIFO de ACK, VS1 y varias VS2.
Escrito desde §6.2-§6.4 y §9.2 de ESPEC_v10 (no importa vida_v10 ni vida10).
FD (unidad = trama): DL f -> ACK nominal UL f+2; UL f -> ACK nominal DL f+3; RTX: carrier UL c -> DL >= c+3; carrier DL c -> UL >= c+2.
  NACK por vencimiento en nominal + D_max (4) -> RTX >= nominal + D_max + gap.
  VS1 en j (par): DL j..j+3 y UL j+1..j+4 omitidos. VS2 (c_i, d): DL 2c_i..2(c_i+d)-1; Cliente (c'=c_i+delta) calla UL 2c'-3..2(c'+d)+1.
HD (unidad = ciclo): DL c -> ACK UL c+1; UL c -> ACK DL c+2; carrier UL u -> RTX DL >= u+2; carrier DL u -> RTX UL >= u+1. D_max 2.
  VS1 HD: DL k y UL k omitidos. VS2 HD (c_i, d): DL c_i..c_i+d-1 omitidos. Regla HD: UL c solo si el Cliente detecto DL c.
Perdidas: 1.a con NACK explicito o no detectada; 2.a no detectada (o NACK); extras = preambulos perdidos (dir, trama).
Todas las tramas transmitidas llevan datos (FIFO llena)."""
import sys, itertools, numpy as np
from multiprocessing import Pool
def simular(modo, s1, dirF, silDL, silUL, perd, primera="nack", segunda="perdida", dmax=None):
    FD = modo == "fd"
    if dmax is None: dmax = 4 if FD else 2
    lo, hi = s1 - 30, s1 + 80
    txDL = {f for f in range(lo, hi) if f not in silDL}
    if FD: txUL = {f for f in range(lo, hi) if f not in silUL}
    else: txUL = {f for f in range(lo, hi) if f not in silUL and f in txDL and ("DL", f) not in perd}
    tx = {"DL": txDL, "UL": txUL}
    nomgap = ({"DL": 2, "UL": 3} if FD else {"DL": 1, "UL": 2})
    rgap = ({"DL": 3, "UL": 2} if FD else {"DL": 2, "UL": 1})   # gap carrier(Y) -> RTX en dir X
    X = dirF; Y = "UL" if X == "DL" else "DL"
    # transmisiones de F
    txs = [s1]; f = s1
    if f not in tx[X]: return None
    ntx = 1
    while ntx < 3:
        # resultado de la transmision en f
        det = (X, f) not in perd
        if ntx == 1 and primera == "perdida": det = False
        if ntx == 2 and segunda == "perdida": det = False
        # FIFO del receptor de X: entradas de todos los slots X detectados (incluida f si det)
        fifo = []; entregado = None
        nom_f = f + nomgap[X]
        for c in range(lo, hi):
            # agregar slots de datos detectados cuyo inicio ya ocurrio (su nominal > c no importa: se agregan al llegar)
            if c in tx[X] and (X, c) not in perd and not (c == f and not det):
                if not (c in txs[:-1] and False): fifo.append((c + nomgap[X], c))
            if c in tx[Y]:
                fifo = [e for e in fifo if c - e[0] <= dmax]
                cand = [e for e in fifo if e[0] <= c]
                if cand:
                    e = cand[0]; fifo.remove(e)
                    if e[1] == f and (Y, c) not in perd: entregado = c
            if entregado is not None: break
            if c >= nom_f + dmax: break
        if entregado is not None: base = entregado + rgap[X]
        else: base = nom_f + dmax + rgap[X]
        g = base
        while g not in tx[X]:
            g += 1
            if g >= hi: return None
        f = g; txs.append(f); ntx += 1
    return txs[2] - txs[0] + 1
def sil_fd(j, vs2, deltas):
    sDL = set(range(j, j + 4)); sUL = set(range(j + 1, j + 5))
    for (ci, d), dl in zip(vs2, deltas):
        sDL |= set(range(2 * ci, 2 * (ci + d))); cp = ci + dl; sUL |= set(range(2 * cp - 3, 2 * (cp + d) + 2))
    return sDL, sUL
def caso_fd(args):
    fam, d, G, nvs2, extras_max, primeras = args
    best = {}
    deltas_all = list(itertools.product((-1, 0, 1), repeat=nvs2))
    for j in range(-70, 72, 2):          # VS1 relativa a la 1.a VS2 en c_i = 0
        vs2 = [(0, d)]
        for _ in range(nvs2 - 1): vs2.append((vs2[-1][0] + vs2[-1][1] + G, d))
        # no solapar VS1 (DL j..j+3) con DL de las VS2
        if any(set(range(2 * ci, 2 * (ci + dd))) & set(range(j, j + 4)) for ci, dd in vs2): continue
        for dl in deltas_all:
            sDL, sUL = sil_fd(j, vs2, dl)
            for dirF in ("DL", "UL"):
                for s1 in range(min(j, 0) - 40, max(j, 2 * vs2[-1][0]) + 2 * d + 8):
                    if s1 in (sDL if dirF == "DL" else sUL): continue
                    for prim in primeras:
                        ex_list = [()]
                        if extras_max >= 1:
                            ex_list += [((dd, e),) for dd in ("DL", "UL") for e in range(s1 - 10, s1 + 45)]
                        for ex in ex_list:
                            v = simular("fd", s1, dirF, sDL, sUL, set(ex), primera=prim)
                            if v is None: continue
                            k = (dirF, prim)
                            if v > best.get(k, (0,))[0]: best[k] = (v, j, dl, s1, ex)
    return args, best
if __name__ == "__main__":
    modo = sys.argv[1]
    if modo == "fd":
        prim = tuple(sys.argv[6].split(",")) if len(sys.argv) > 6 else ("nack",)
        args = (sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), 1, prim)
        a, best = caso_fd(args)
        for k, v in sorted(best.items()):
            print(f"V11 vida FD nvs2={a[3]} d={a[1]} G={a[2]} datos {k[0]} 1a={k[1]}: peor {v[0]} tramas (j={v[1]} deltas={v[2]} s1={v[3]} extra={v[4]})", flush=True)

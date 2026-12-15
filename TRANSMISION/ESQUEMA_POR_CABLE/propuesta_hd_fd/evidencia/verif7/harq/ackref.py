"""Retraso maximo de la FIFO (ACK_ref) con VS1 + 0/1 preambulo DL perdido, sin vencimiento (D_max grande)."""
from vida_verif import mapeo, correr
for modo in ("fd", "hd"):
    m = mapeo(modo); j = 100
    for lab, rng in (("solo VS1", [None]), ("VS1 + 1 DL perdido en j-12..j+22", list(range(-12, 23)))):
        peor = {"DL": 0, "UL": 0}
        for q in rng:
            perd = {"DL": set() if q is None else {j + q}, "UL": set()}
            ex, _ = correr(modo, j, perd, 99, m)
            det = {"DL": ex["DL"] - perd["DL"], "UL": ex["UL"] - perd["UL"]}
            for d, o in (("DL", "UL"), ("UL", "DL")):
                dn = m[d][0]; cola = []
                for c in range(200):
                    if c - dn in det[d]: cola.append(c - dn)
                    if c in ex[o] and cola:
                        i = cola.pop(0)
                        # ACK_ref en oportunidades de portador entre el nominal (i+dn) y c
                        ref = sum(1 for t in range(i + dn, c) if t in ex[o]) if modo else 0
                        ref_abs = c - (i + dn)
                        peor[d] = max(peor[d], ref_abs)
        print(modo, lab, "retraso max (en tramas/ciclos absolutos) datos DL->portador UL, datos UL->portador DL:", peor)

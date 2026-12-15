"""v15 (R15-1): Monte Carlo del Targeted Rendezvous en 3 fases, paso de 0.1 ms. Encuentro = el Cliente escucha el canal c
mientras el Gateway emite balizas en c durante >= ACQ ms seguidos (2 DL con cabecera), y c es audible por el Cliente.
Escenarios: ok | no_oye_X (el Cliente no oye el 1.er destino del Gateway) | top4_viejo (el Top 4 del Cliente es una version
anterior: comparte solo 1 o ningun canal) | arranque_ocupado | solo_uno_libre. Reporta TTR (desde el ultimo DL) max y p99."""
import numpy as np, sys
DT = 0.1; ACQ = 9.0; T_TO = 51.7; DWELL1 = 20.0; K = 3; T_G1 = 300.0; T_G2 = 600.0; DC = 600.0; CONF = 10.0; RAF = 20.0
def corre(esc, rng):
    C0 = 14; top_g = [20, 23, 26, 29]; viejas = [[20, 23, 26, 29], [31, 33, 35, 38]]
    top_c = list(top_g)
    if "top4_viejo" in esc: top_c = [31, 33, 35, 38] if rng.random() < 0.5 else [38, 35, 33, 20]
    libre = {c: True for c in [C0] + top_g + viejas[1]}
    for c in top_g[:rng.integers(0, 4)]: libre[c] = False      # el 1.er libre del Top 4 en cualquier posicion
    if "arranque_ocupado" in esc: libre[C0] = False
    if esc == "solo_uno_libre":
        for c in libre: libre[c] = False
        libre[top_c[-1]] = True
    sordo = set()
    if "no_oye_X" in esc: sordo = {next(c for c in top_g if libre[c])}
    if esc == "top4_viejo": libre[20] = libre[20]
    t_cli0 = rng.uniform(0, 4.3)            # el Cliente vio su ultimo DL hasta 1 ciclo antes del ultimo DL del Gateway
    # --- Gateway: lista de (t_ini, t_fin, canal) de balizas
    bal = []; t = 0.0; t_ex = 60.0       # exclusion respecto de A hasta 60 ms: simplificado como 1.a confirmacion tras 60 ms en el peor caso
    t = max(t, 0.0)
    # fase 1
    dest = None
    for c in top_g:
        t += CONF
        if libre[c]: dest = c; break
    if dest is not None:
        t = max(t, t_ex) if rng.random() < 0.5 else t   # mitad de los casos con X excluido al principio
        bal.append((t, t + T_G1, dest)); t += T_G1
    # fase 2
    t += CONF
    if libre[C0]: bal.append((t, t + T_G2, C0)); t += T_G2
    # fase 3: L_G = C0 + Top 4 de los ultimos 10 s
    LG = [C0] + [c for v in viejas for c in v]
    LG = list(dict.fromkeys(LG))[:9]
    while t < 20000:
        for c in LG:
            t += CONF
            if libre[c]: bal.append((t, t + RAF, c)); t += RAF
    # --- Cliente: agenda de escucha
    esc_l = []; tc = t_cli0 + T_TO
    for _ in range(K):
        for c in top_c: esc_l.append((tc, tc + DWELL1, c)); tc += DWELL1
    LC = [C0] + top_c
    while tc < 20000:
        for c in LC: esc_l.append((tc, tc + DC, c)); tc += DC
    # --- encuentro
    best = None
    for (a, b, c) in bal:
        if c in sordo: continue
        for (x, y, d) in esc_l:
            if d != c: continue
            lo, hi = max(a, x), min(b, y)
            if hi - lo >= ACQ:
                tm = lo + ACQ + 4.3
                best = tm if best is None else min(best, tm)
    fact = any(libre.get(c, False) and c not in sordo for c in set(LC) & set(LG))
    return best, fact
n = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
for esc in ("ok", "no_oye_X", "top4_viejo", "arranque_ocupado", "no_oye_X+arranque_ocupado", "top4_viejo+arranque_ocupado", "solo_uno_libre"):
    rng = np.random.default_rng(16)
    rr = [corre(esc, rng) for _ in range(n)]
    nf = sum(x is None and f for x, f in rr); ni = sum(not f for x, f in rr); v = np.array([x for x, f in rr if x is not None])
    print(f"{esc:28s}: sin canal comun audible y libre {ni}/{n} (nadie emite en vano); sin encuentro con canal factible {nf}; TTR max {v.max():.0f} ms, p99 {np.quantile(v,0.99):.0f} ms, mediana {np.median(v):.0f} ms")

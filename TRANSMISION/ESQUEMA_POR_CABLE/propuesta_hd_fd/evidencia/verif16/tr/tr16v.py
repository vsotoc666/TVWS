"""verif16: modelo de eventos propio del Targeted Rendezvous de R15-1 (no reusa tr16.py).
Tiempos en ms, t = 0 en el ultimo DL del Gateway en A. Relojes independientes: el Cliente corre con deriva d
(todas sus duraciones x (1+d)) y desfase inicial aleatorio. Encuentro = el Cliente decodifica un DL completo
dentro de su escucha (despues de su retune), habilita el TX (T_on_C) y su UL completo cae dentro de la rafaga
del Gateway en el mismo canal. Si decodifica pero el UL no entra, se queda en el canal hasta su timeout (51.7 ms
desde el ultimo DL decodificado) y reinicia en la fase 1 (supuesto: la especificacion no lo dice)."""
import numpy as np, sys, json
CIC = 4.306640625; DLS = 2.0833; ULOFF = CIC / 2; T_TO = 51.68; CAPT = 4.17; LP = 4.40
def rafagas_gw(par, rng):
    """Lista de (t_ini, t_fin, canal, fase) de balizas del Gateway, y lista de confirmaciones (t, canal, libre)."""
    TR, TONOFF = par["TR_G"], par["TONOFF_G"]
    conf_t = lambda: TR + CAPT + LP + TONOFF
    lib = par["libre"]; pfa = par["pfa"]
    bal = []; t = par["t0_G"]
    def confirma(c, t):
        ok = lib[c] and rng.random() >= pfa
        return ok
    # fase 1
    dest = None
    for c in par["top_g"]:
        t += conf_t()
        if confirma(c, t):
            if c in par["excl"] and t < 60.0:       # excluido por el alias de A hasta t_DL + 60: re-captura despues
                t = 60.0 + conf_t()
                if not confirma(c, t): continue
            dest = c; break
    if dest is not None:
        bal.append((t, t + par["T_G1"], dest, 1)); t += par["T_G1"]
    # fase 2
    t += conf_t()
    if confirma(par["C0"], t):
        bal.append((t, t + par["T_G2"], par["C0"], 2)); t += par["T_G2"]
    # fase 3
    vueltas = []
    while t < par["T_MAX"]:
        t_v = t
        for c in par["LG"]:
            t += conf_t()
            if confirma(c, t):
                bal.append((t, t + par["RAF"], c, 3)); t += par["RAF"]
        vueltas.append(t - t_v)
    return bal, vueltas
def cliente(par, rng, bal):
    d = par["deriva"]; TRc = par["TR_C"]
    sordo = par["sordo"]; t = par["t0_C"] + T_TO * (1 + d)
    n_reinicios = 0
    while t < par["T_MAX"]:
        # agenda desde el inicio de la fase 1
        ag = []; tc = t
        for _ in range(par["K"]):
            for c in par["top_c"]:
                ag.append((tc, tc + par["D1"] * (1 + d), c)); tc += par["D1"] * (1 + d)
        LC = [par["C0"]] + par["top_c"]
        while tc < par["T_MAX"]:
            for c in LC:
                ag.append((tc, tc + par["DC"] * (1 + d), c)); tc += par["DC"] * (1 + d)
        reinicio = None
        for (x, y, c) in ag:
            x2 = x + TRc
            # rafagas del Gateway en c que se solapan
            mejor = None
            for (a, b, cg, fase) in bal:
                if cg != c or b <= x2 or a >= y or c in sordo: continue
                m0 = int(np.ceil((max(a, x2) - a) / CIC - 1e-9))
                for m in range(m0, 10 ** 6):
                    tdl = a + m * CIC
                    if tdl + DLS > min(b, y): break
                    if rng.random() >= par["p_dec"]: continue
                    # decodifico: T_on del Cliente, UL en el 1.er ciclo que entre
                    ton = rng.uniform(0, par["TON_C"])
                    k = m
                    while a + k * CIC + ULOFF < tdl + DLS + ton: k += 1
                    tul = a + k * CIC + ULOFF
                    if tul + DLS <= b and rng.random() < par["p_ul"]:
                        mejor = ("ok", tul + DLS, c, fase); break
                    mejor = ("parcial", tdl + DLS, c, fase); break
                if mejor: break
            if mejor and mejor[0] == "ok":
                return mejor[1], mejor[2], mejor[3], n_reinicios
            if mejor and mejor[0] == "parcial":
                n_reinicios += 1; reinicio = mejor[1] + T_TO * (1 + d); break
        if reinicio is None: return None, None, None, n_reinicios
        t = reinicio
    return None, None, None, n_reinicios
def caso(esc, rng, TR_G=1.0, TR_C=1.0, TONOFF_G=0.0, deriva=1e-4, pfa=0.0, p_dec=1.0, p_ul=1.0, D3=600.0, T_MAX=30000.0, lg_regla="spec"):
    C0 = 14
    hist = [[20, 23, 26, 29], [31, 33, 35, 38], [40, 42, 44, 46], [16, 18, 22, 25]]   # versiones de Top 4 (la 0 es la vigente)
    top_g = list(hist[0]); top_c = list(top_g)
    libre = {c: True for v in hist for c in v}; libre[C0] = True
    for c in top_g[:rng.integers(0, 4)]: libre[c] = False
    excl = set(rng.choice(top_g, size=rng.integers(0, 3), replace=False).tolist())
    sordo = set()
    LG = [C0] + list(dict.fromkeys([c for v in hist[:2] for c in v]))          # Top 4 de los ultimos 10 s: 2 versiones
    if "no_oye_X" in esc:
        f = [c for c in top_g if libre[c]]
        if f: sordo = {f[0]}
    if "top4_mezcla" in esc:            # Formato B de a un rank: el Cliente tiene ranks de versiones distintas (todas < 10 s)
        top_c = [hist[rng.integers(0, 2)][r] for r in range(4)]
    if "top4_viejo" in esc:            # el Cliente quedo con la version 1 (< 10 s)
        top_c = list(hist[1])
    if "top4_vencido" in esc:          # ranks del Cliente de hace > 10 s (version 2): no estan en L_G
        top_c = list(hist[2])
    if "cap9" in esc:                  # > 8 canales distintos en 10 s: L_G recortada a 9
        allc = [C0] + list(dict.fromkeys([c for v in hist for c in v]))
        LG = allc[:9] if lg_regla == "spec" else allc
        top_c = [hist[3][r] if r == 3 else hist[0][r] for r in range(4)]   # el rank 4 del Cliente viene de la version 3 (< 10 s)
        for c in hist[0] + hist[1] + hist[2]: libre[c] = False
        libre[C0] = False
    if "arranque_ocupado" in esc: libre[C0] = False
    if "solo_uno_libre" in esc:
        for c in libre: libre[c] = False
        libre[top_c[-1]] = True
    if "nada_libre" in esc:
        for c in libre: libre[c] = False
    par = dict(TR_G=TR_G, TONOFF_G=TONOFF_G, libre=libre, pfa=pfa, t0_G=rng.uniform(0, 5), top_g=top_g, excl=excl, T_G1=300.0, T_G2=600.0,
               C0=C0, LG=LG, RAF=20.0, T_MAX=T_MAX, deriva=rng.uniform(-deriva, deriva), TR_C=TR_C, sordo=sordo,
               t0_C=-rng.uniform(0, CIC), K=3, D1=20.0, DC=D3, top_c=top_c, p_dec=p_dec, p_ul=p_ul, TON_C=4.313)
    bal, vueltas = rafagas_gw(par, rng)
    ttr, c, fase, nre = cliente(par, rng, bal)
    LC = [C0] + top_c
    fact = any(libre.get(x, False) and x not in sordo for x in set(LC) & set(LG))
    emis_sin_conf = 0   # por construccion cada rafaga sigue a una confirmacion en la misma visita
    return dict(ttr=ttr, fact=fact, fase=fase, nre=nre, cg_max=max(vueltas) if vueltas else 0, n_bal=len(bal))
if __name__ == "__main__":
    n = int(sys.argv[1]); conf = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}
    escs = conf.pop("escs", ["ok", "no_oye_X", "top4_viejo", "top4_mezcla", "top4_vencido", "arranque_ocupado", "no_oye_X+arranque_ocupado",
                             "top4_viejo+arranque_ocupado", "top4_vencido+arranque_ocupado", "solo_uno_libre", "cap9", "nada_libre"])
    for esc in escs:
        rng = np.random.default_rng([16991, hash_ := sum(map(ord, esc)), int(conf.get("TR_G", 1) * 10), int(conf.get("pfa", 0) * 100), int(conf.get("TONOFF_G", 0) * 10)])
        rr = [caso(esc, rng, **conf) for _ in range(n)]
        v = np.array([r["ttr"] for r in rr if r["ttr"] is not None])
        sinenc = sum(1 for r in rr if r["ttr"] is None and r["fact"]); nofact = sum(1 for r in rr if not r["fact"])
        enc_sin_fact = sum(1 for r in rr if r["ttr"] is not None and not r["fact"])
        print(f"{json.dumps(conf)} {esc:30s} sin_comun_libre {nofact:4d}/{n} | SIN ENCUENTRO con canal factible {sinenc:4d} | "
              f"TTR max {v.max() if len(v) else float('nan'):7.0f} p99 {np.quantile(v, .99) if len(v) else float('nan'):7.0f} med {np.median(v) if len(v) else float('nan'):6.0f} ms | "
              f"reinicios max {max(r['nre'] for r in rr)} | C_G max {max(r['cg_max'] for r in rr):.1f} ms | fases {dict(zip(*np.unique([r['fase'] for r in rr if r['fase']], return_counts=True)))}", flush=True)

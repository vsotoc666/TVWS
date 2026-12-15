"""v16 (R16-5..R16-11): modelo de eventos del Targeted Rendezvous de cierre. Escrito de nuevo (no reusa tr16.py).
Tiempos en ms, t = 0 en el ultimo DL del Gateway en A.
Gateway, por canal visitado: t_c = T_off+T_on + T_retune + 4.17 (captura) + L_p; despues la rafaga, si salio libre.
Balizas = trama HD: DL m en a + m*C, con VS1 de 2 ciclos cada 35 (ciclos 33-34 de cada 35, sin DL).
Cliente: timeout con VS1/VS2/D0 sin contar (51.7 a 94.7 ms); K = 3 pasadas de 20 ms; recorrido comun con D_C;
tras N vueltas, lista fija 14-51. Encuentro parcial (R16-9): decodifica un DL -> T_on -> UL del 1.er DL decodificado
con el TX listo; si el DL del ciclo siguiente no llega (fuera de una VS1), silencia y sigue en el mismo punto del recorrido.
uso: tr17.py n '<json>' """
import numpy as np, sys, json
C = 4.306640625; DLS = 12800 / 6144; UL0 = C / 2; CAPT = 4.17; LP = 4.40; RAF = 20.0
C0 = 14; FIJA = list(range(14, 52))
def t_canal(TR, TOO): return TOO + TR + CAPT + LP + RAF
def dwell(n, TR, TOO): return max(600.0, (n + 2) * t_canal(TR, TOO) + RAF + TR)
class Gw:
    def __init__(s, p, rng):
        s.p, s.rng, s.por_c, s.t, s.g, s.cg = p, rng, {}, 0.0, None, []
        s.g = s.gen()
    def conf(s, c):                                    # confirma c: avanza el reloj y devuelve si salio libre
        s.t += s.p["TOO"] + s.p["TR"] + CAPT + LP
        return s.p["libre"].get(c, False) and s.rng.random() >= s.p["pfa"]
    def raf(s, c, d, fase):
        for m in range(33, int(d / C), 35):             # R16-11: VS1 de las balizas; canal no libre -> deja de emitir, sin extras
            if s.rng.random() < s.p["pfa"]: d = m * C; s.p["n_d1"] += 1; break
        s.por_c.setdefault(c, []).append((s.t, s.t + d, fase)); s.t += d
    def gen(s):
        p = s.p; s.t = s.rng.uniform(0, 5)
        for c in p["top_g"]:
            if not s.conf(c): continue
            if c in p["excl"] and s.t < p["T_EX"]:     # alias de A: se re-captura despues de T_EX
                s.t = p["T_EX"]
                if not s.conf(c): continue
            s.raf(c, 300.0, 1); yield; break
        if s.conf(C0): s.raf(C0, 600.0, 2)
        yield
        fase = 3
        while True:
            if p["N"] and s.t >= p["T_F"]: fase = 4
            t0 = s.t
            for c in (p["LG"] if fase == 3 else FIJA):
                if s.conf(c): s.raf(c, RAF, fase)
                yield
            if fase == 3: s.cg.append(s.t - t0)
    def hasta(s, t):
        while s.t <= t: next(s.g)
def escucha(p, gw, rng, x, y, c):
    """El Cliente sintoniza c en [x, y]. Devuelve (ok, t)."""
    gw.hasta(y + 5); x2 = x + p["TR"]; fin = y
    if c in p["sordo"]: return None, y
    for (a, b, fase) in list(gw.por_c.get(c, [])):
        if b <= x2 or a >= fin: continue
        on = False; listo = 0.0; m = max(0, int(np.ceil((x2 - a) / C - 1e-9)))
        while True:
            td = a + m * C
            if td + DLS > b or (td + DLS > fin and not on): break
            if m % 35 >= 33: m += 1; continue           # VS1 de las balizas: anunciada en fase_vs1, no cuenta
            if rng.random() < p["p_dec"]:
                if not on: on = True; listo = td + DLS + p["TON"]
                if listo <= td + UL0 and td + UL0 + DLS <= b:
                    p["n_ul"] += 1
                    if rng.random() < p["p_ul"]: return fase, td + UL0 + DLS
            elif on: on = False; p["n_par"] += 1        # encuentro parcial: silencia y sigue aca
            fin = max(fin, td + DLS) if on else fin
            m += 1
        if on: p["n_par"] += 1
    return None, fin
def cliente(p, gw, rng):
    t = p["t0"] + p["TO"]
    for _ in range(3):
        for c in p["top_c"]:
            f, t = escucha(p, gw, rng, t, t + 20.0, c)
            if f: return f, t
    v = 0
    while t < p["TMAX"]:
        lista, D = ([C0] + p["top_c"], p["DC"]) if (not p["N"] or v < p["N"]) else (FIJA, p["DF"])
        for c in lista:
            x = t
            while x < t + D:                            # ventanas de escucha del mismo canal, hasta agotar D
                f, x = escucha(p, gw, rng, t, t + D, c)
                if f: return f, x
                break
            t = max(x, t + D)
            if t >= p["TMAX"]: break
        v += 1
    return None, None
def caso(esc, rng, k):
    TR, TOO = k.get("TR", 3.6), k.get("TOO", 4.313); nver = k.get("nver", 2)
    otros = [c for c in FIJA if c != C0]; rng.shuffle(otros)
    ver = [[int(x) for x in otros[4 * i:4 * i + 4]] for i in range(9)]       # versiones de Top 4, la 0 es la vigente
    ver = [v for v in ver if len(v) == 4]
    top_g = ver[0]; LG = [C0] + [c for v in ver[:nver] for c in v]; top_c = list(top_g)
    if "todos" in esc: LG = list(FIJA)
    if "viejo" in esc: top_c = list(ver[nver - 1])
    if "mezcla" in esc: top_c = [ver[rng.integers(0, nver)][r] for r in range(4)]
    if "vencido" in esc: top_c = list(ver[nver])
    libre = {c: True for c in FIJA}
    for c in top_g[:rng.integers(0, 4)]: libre[c] = False
    sordo = set()
    if "no_oye" in esc: sordo = {next(c for c in top_g if libre[c])}
    if "arranque_oc" in esc: libre[C0] = False
    if "uno_libre" in esc: libre = {top_c[-1]: True}                          # el ultimo del Cliente
    if "solo_51" in esc:
        libre = {51: True}
        if 51 in LG or 51 in top_c: return None
    if "nada" in esc: libre = {}
    nC = len(LG) - k.get("faltan", 0)
    TO = [51.68, 60.3, 68.9, 94.7][rng.integers(0, 4)]
    p = dict(TR=TR, TOO=TOO, pfa=k.get("pfa", 0.0), p_dec=k.get("p_dec", 1.0), p_ul=k.get("p_ul", 1.0), TON=k.get("TON", 4.313),
             top_g=top_g, top_c=top_c, LG=LG, libre=libre, sordo=sordo, T_EX=k.get("T_EX", 75.0) if TO < 90 else 99.1,
             excl=set(rng.choice(top_g, size=rng.integers(0, 3), replace=False).tolist()), N=k.get("N", 2), t0=-rng.uniform(0, C), TO=TO,
             DC=k.get("DC") or dwell(nC, TR, TOO), DF=dwell(38, TR, TOO), TMAX=k.get("TMAX", 400e3), n_ul=0, n_par=0, n_d1=0)
    p["T_F"] = 51.68 + 240 + p["N"] * 5 * dwell(len(LG), TR, TOO)
    gw = Gw(p, rng); f, t = cliente(p, gw, rng)
    aud = [c for c in libre if libre[c] and c not in sordo]
    return dict(ttr=t, fase=f, com3=any(c in LG and c in [C0] + top_c for c in aud), com=bool(aud), cg=max(gw.cg) if gw.cg else 0, nL=len(LG), par=p["n_par"], DC=p["DC"], DF=p["DF"])
if __name__ == "__main__":
    n = int(sys.argv[1]); k = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}
    escs = k.pop("escs", ["ok", "no_oye", "viejo", "mezcla", "arranque_oc", "no_oye+arranque_oc", "viejo+arranque_oc", "uno_libre", "vencido", "vencido+arranque_oc"])
    print("##", json.dumps(k))
    for esc in escs:
        rng = np.random.default_rng([17100, sum(map(ord, esc)) * len(esc), sum(map(ord, json.dumps(k)))])
        r = [z for z in (caso(esc, rng, k) for _ in range(n)) if z]
        v = np.array([z["ttr"] for z in r if z["ttr"]]); sin = sum(z["ttr"] is None and z["com"] for z in r)
        f4 = sum(z["fase"] == 4 for z in r); nc = sum(not z["com3"] for z in r)
        v3 = [z["ttr"] for z in r if z["ttr"] and z["fase"] < 4]
        q = lambda a: f"{np.quantile(v, a):7.0f}" if len(v) else "      -"
        print(f"{esc:24s} |L_G| {r[0]['nL']:2d} D_C {r[0]['DC']:5.0f} C_G max {max(z['cg'] for z in r):6.0f} | sin canal comun en fase 3 {nc:4d}/{len(r)} | SIN ENCUENTRO con canal audible {sin} | "
              f"TTR max {q(1)} p99 {q(.99)} med {q(.5)} | fases 1-3 max {max(v3) if v3 else 0:6.0f} | por lista fija {f4} | parciales max {max(z['par'] for z in r)}", flush=True)

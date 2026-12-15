"""verif10: modelo de eventos propio de R9-3 (bit `modo`, 2 cabeceras concordantes, silencio conservador) y R9-8.
Unidad: trama FD (13230 muestras a 6.144 MSPS). El Gateway emite DL en FD en todas las tramas salvo VS1 (j..j+3) y,
en HD, solo en tramas pares, salvo la VS1 HD. Cada DL lleva (modo, j_abs) con j_abs = trama de la proxima VS1 (o None = 127).
Cliente (reglas de §9.2 R9-3, R8-1, R8-3):
  estado FD: UL t en todas las tramas salvo calendario (j+1..j+4 de la fase confirmada y de la candidata),
             respaldo R8-3 si no hubo cabecera (fase != 127) en las ultimas 4 DL esperadas;
  1 cabecera modo=0 -> SILENCIO (ni UL FD ni HD); 2 concordantes modo=0 -> HD;
  HD: UL HD del ciclo (en la trama t+1 de un DL par t) solo si decodifico DL t; 2 concordantes modo=1 -> FD (respaldo).
  Reaccion: una cabecera decodificada en el DL t afecta al UL desde t+1 (presupuesto 2.98 ms, MT-14).
Concordancia: las 2 ultimas cabeceras validas con el mismo modo y la misma j_abs. Parametro C127: como se trata
(modo, 127): "igual" (127 == 127 concuerda) o "nunca" (sin j no hay concordancia; lectura literal de §9.2 R9-3 paso 2)."""
import sys, numpy as np
P = 13230; MS = P / 6144.0
def gateway_fd_hd(j, k_hd, vs1_hd, H, fase_hd="vs1"):
    """DL por trama: FD hasta k_hd-1 (VS1 en j..j+3 y extension hasta k_hd-1 sin DL), HD desde k_hd (pares), VS1 HD en vs1_hd.
    fase_hd: "vs1" (cuenta a vs1_hd y luego a vs1_hd+70) o "127"."""
    dl = {}
    for t in range(H):
        if t < j: dl[t] = (1, j)
        elif t < k_hd: continue
        elif t % 2 == 0 and t != vs1_hd:
            if fase_hd == "127": dl[t] = (0, None)
            else: dl[t] = (0, vs1_hd if t < vs1_hd else vs1_hd + 70)
    return dl
class Cliente:
    def __init__(s, c127="igual", rebelde=False):
        s.estado = "FD"; s.hist = []; s.fase = None; s.cand = None; s.c127 = c127; s.rebelde = rebelde
        s.ult_ok = []; s.ul = {}
    def conc(s):
        if len(s.hist) < 2: return False
        (m1, j1), (m2, j2) = s.hist[-2:]
        if m1 != m2: return False
        if j1 is None or j2 is None: return s.c127 == "igual" and j1 is None and j2 is None
        return j1 == j2
    def recibe(s, t, cab):
        s.hist.append(cab); m, jj = cab
        if s.estado in ("FD", "SIL_FD") and m == 0:
            s.estado = "HD" if s.conc() else "SIL"
        elif s.estado == "SIL":
            if s.conc(): s.estado = "HD" if m == 0 else "FD"
        elif s.estado == "HD" and m == 1 and s.conc(): s.estado = "FD"
        if m == 1 and jj is not None:
            if s.fase is None or s.conc(): s.fase = jj if s.conc() else s.fase
            if s.fase is not None and jj != s.fase and not s.conc(): s.cand = jj
            if s.conc(): s.cand = None
    def transmite(s, t, dl_det_prev, calendario):
        if s.estado == "SIL": return False
        if s.estado == "HD": return (t % 2 == 1) and dl_det_prev
        if s.rebelde: return True             # ignora el calendario (cumple el modo)
        for f in (s.fase, s.cand):
            if f is not None and f + 1 <= t <= f + 4: return False
        return True
def correr(perdidas, c127="igual", rebelde=True, j=100, ext=8, vs1_hd_off=4, fase_hd="vs1", H=150):
    k_hd = j + 4 + ext; vs1_hd = k_hd + vs1_hd_off
    dl = gateway_fd_hd(j, k_hd, vs1_hd, H, fase_hd)
    c = Cliente(c127, rebelde); ul = {}; det_prev = False
    for t in range(H):
        ul[t] = c.transmite(t, det_prev, None) and ("HD" if c.estado == "HD" else "FD")
        det_prev = t in dl and t not in perdidas
        if det_prev: c.recibe(t, dl[t])
    ult = max([t for t in ul if ul[t] and t < vs1_hd + 2] or [-1])
    # ventana de la VS1 HD: desde el fin del ultimo UL del Cliente hasta el DL siguiente al omitido
    fin_ul = lambda t: (t * P + 12800) if ul.get(t) == "HD" else ((t + 1) * P + 6400)
    ini_v = max(fin_ul(ult), (vs1_hd - 1) * P + 12800 if (vs1_hd - 2) in dl else 0)
    lim = (vs1_hd + 2) * P
    ok = lim - ini_v >= 25620
    return {"estado_final": c.estado, "ult_UL_antes_VS1HD": ult, "ventana_muestras": lim - ini_v, "captura_valida": ok,
            "fin_captura_ms_desde_j": (ini_v + 25620 - j * P) / 6144, "ul_hd": [t for t in ul if ul[t] and t >= k_hd][:6]}
if __name__ == "__main__":
    print("== R9-8: FD -> HD tras extension sin exito (Cliente que ignora el calendario y cumple el modo), VS1 en j=100")
    for c127 in ("igual", "nunca"):
        for fase_hd in ("vs1", "127"):
            for off in (4, 6):
                for perd in ((), (112,), (112, 114), (114,), (112, 114, 116)):
                    r = correr(set(perd), c127, True, vs1_hd_off=off, fase_hd=fase_hd)
                    print(f" c127={c127:5s} fase_HD={fase_hd:3s} VS1_HD=j+{12+off} perdidas={perd}: {r}")
    print("== cabecera espuria modo=0 en FD (Cliente que cumple), cuantas tramas UL calla")
    for perd_desp in (0, 1, 2, 3):
        c = Cliente(); calla = 0; H = 60
        for t in range(H):
            tx = c.transmite(t, True, None)
            if 20 < t < 50: calla += (not tx)
            if t in range(21, 21 + perd_desp): continue
            cab = (0, 77) if t == 20 else (1, 100)
            if t == 0 or t >= 1: c.recibe(t, cab)
        print(f"  espuria en t=20, {perd_desp} DL perdidos despues: UL callados en 21..49 = {calla}, estado final {c.estado}")
    print("== tasa de espurias q por cabecera (Bernoulli), HER p_loss; fraccion de UL FD callados (sin VS1), 200000 tramas")
    rng = np.random.default_rng(1214)
    for q in (1e-8, 1e-4, 1e-3, 1e-2):
        for pl in (0.0, 0.01, 0.1):
            c = Cliente(); H = 200000; calla = 0
            for t in range(H):
                calla += not c.transmite(t, True, None)
                if rng.random() < pl: continue
                cab = (0, int(rng.integers(0, 10**6))) if rng.random() < q else (1, 10**9)
                c.recibe(t, cab)
            print(f"  q={q:g} p_perdida={pl}: UL callados {calla/H*100:.4f} %")

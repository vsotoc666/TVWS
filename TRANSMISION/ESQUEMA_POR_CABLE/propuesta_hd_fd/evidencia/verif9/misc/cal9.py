"""Verificador 9 (B1, R8-1..R8-5): modelo de eventos por trama FD del calendario de VS1 con fase_vs1, respaldo N_conf=4,
extension (Gateway reanuda el DL r cuando no hubo UL en r-3..r-1, maximo DL omitidos j..j+11) y silencio UL de VS2.
Parte A: Cliente con la fase corrida e (cabecera falsa con CRC valido) en su ultima cabecera valida L antes de la VS1;
         no decodifica cabeceras entre L+1 y la reanudacion. Se mide cuantas tramas extra necesita el Gateway.
Parte B: corrida larga aleatoria con perdidas de cabecera DL (independientes y en rafagas), VS2 aleatorias con D0
         confirmada con +-1 ciclo y cabeceras falsas ocasionales: se cuentan UL del Cliente dentro de cada silencio.
uso: cal9.py semilla n_vs1"""
import sys, numpy as np
PER = 70; NCONF = 4
def cliente_ul(k, st):
    pass
# ---------------- Parte A ----------------
J = 140
peor = (0, None); fallos = []
for e in [x for x in range(-20, 21) if x != 0]:
    for L in range(J - 14, J):
        for perdidas_previas in (0, 1, 2, 3):           # cabeceras perdidas justo antes de L (ademas del hueco despues)
            jc = J + e                                   # VS1 que cree el Cliente (y sus periodicas)
            cal_c = lambda k: any((k - (jc + 70 * m)) in (1, 2, 3, 4) for m in (-1, 0, 1))
            vs1_c = lambda t: any((t - (jc + 70 * m)) in (0, 1, 2, 3) for m in (-1, 0, 1))
            dl_tx = lambda t: not (J <= t < J + 4)
            r_res = None; ul = {}
            dl_ok = {t for t in range(J - 40, L + 1) if dl_tx(t) and not (L - perdidas_previas <= t < L)}
            for r in range(J + 4, J + 40):
                pass
            # simulacion trama a trama con reanudacion del Gateway
            esperadas = []; resumed = None
            for k in range(J - 39, J + 40):
                t = k - 1
                if resumed is None and t >= J and k - 1 >= J + 3:
                    pass
                # el Gateway decide DL t (t >= J+4) segun los UL observados hasta t-1
                if resumed is None and t >= J + 4 and all(not ul.get(x, False) for x in (t - 3, t - 2, t - 1)):
                    resumed = t
                gw_dl = dl_tx(t) and (t < J or (resumed is not None and t >= resumed))
                if resumed is not None and t >= resumed:
                    dl_ok.add(t)                         # al reanudar, el Cliente decodifica de nuevo (fase correcta)
                    jc_new = J + 70
                if not vs1_c(t) or (resumed is not None and t >= resumed):
                    esperadas.append(t)
                conf = any(x in dl_ok for x in esperadas[-NCONF:])
                if resumed is not None and k - 1 >= resumed:
                    tx = not any((k - (J + 70 * m)) in (1, 2, 3, 4) for m in (0, 1))
                else:
                    tx = (not cal_c(k)) and (conf or (k - 1) in dl_ok)
                ul[k] = tx
            if resumed is None:
                fallos.append((e, L, perdidas_previas)); continue
            extra = resumed - (J + 4)
            # chequeo: ningun UL en la ventana de captura [r-3, r-1]
            assert not any(ul[x] for x in (resumed - 3, resumed - 2, resumed - 1))
            if extra > peor[0]:
                peor = (extra, (e, L, perdidas_previas, [x - J for x in range(J, resumed) if ul[x]]))
print(f"V9 parte A: casos sin captura dentro de j..j+11 (vuelta a HD): {len(fallos)} {fallos[:10]}")
print(f"V9 parte A: peor extension necesaria {peor[0]} tramas (max permitido 8); caso (e, L-j..., perdidas previas, UL del Cliente en j+x) {peor[1]}")
# ---------------- Parte B ----------------
seed = int(sys.argv[1]); NV = int(sys.argv[2]); rng = np.random.default_rng(seed)
T = PER * NV + 200
j0 = 20
vs1 = {j0 + PER * m for m in range(NV + 6)}
gw_vs1_dl = {t for j in vs1 for t in range(j, j + 4)}
# VS2: una cada ~1-2 s (230-460 tramas), d en {1,2}, c_i par, sin solape con VS1 (DL); Cliente con delta en {-1,0,1}
vs2 = []; t = 100
while t < T - 50:
    c2 = t - (t % 2); d = int(rng.integers(1, 3))
    if not (set(range(c2, c2 + 2 * d)) & gw_vs1_dl):
        vs2.append((c2, d, int(rng.integers(-1, 2))))
    t += int(rng.integers(230, 460))
gw_vs2_dl = {x for c2, d, _ in vs2 for x in range(c2, c2 + 2 * d)}
cli_vs2_ul = {x for c2, d, dl in vs2 for x in range(c2 + 2 * dl - 3, c2 + 2 * dl + 2 * d + 2)}
cli_vs2_dl = {x for c2, d, dl in vs2 for x in range(c2 + 2 * dl, c2 + 2 * dl + 2 * d)}
dl_tx = set(range(T)) - gw_vs1_dl - gw_vs2_dl
# perdidas de cabecera: independientes (HER 5 %) + rafagas de 1-6 tramas cada ~200 tramas
perd = {x for x in range(T) if rng.random() < 0.05}
for _ in range(T // 200):
    a = int(rng.integers(0, T)); perd |= set(range(a, a + int(rng.integers(1, 7))))
falsas = {int(x) for x in rng.integers(0, T, max(1, T // 3000))} if not __import__("os").environ.get("SINFALSAS") else set()   # cabeceras con CRC valido y fase aleatoria
dl_ok = dl_tx - perd
fase = None; esperadas = []; ul = {}; n_resp = 0; n_fase_inc = 0
def en_vs1_cli(x, f):          # f = j estimado por el Cliente
    return f is not None and ((x - f) % PER) in (0, 1, 2, 3)
for k in range(1, T):
    t = k - 1
    if t in dl_ok:
        jn = t + (min(x for x in vs1 if x > t) - t)            # fase_vs1 del Gateway
        if t in falsas:
            jn = t + int(rng.integers(1, 127)); 
        if fase is not None and (jn - fase) % PER != 0:
            n_fase_inc += 1
        fase = jn
    if not en_vs1_cli(t, fase) and t not in cli_vs2_dl:
        esperadas.append(t)
    conf = fase is not None and any(x in dl_ok for x in esperadas[-NCONF:])
    silencio = (fase is not None and ((k - fase) % PER) in (1, 2, 3, 4)) or k in cli_vs2_ul
    tx = (not silencio) and (conf or t in dl_ok)
    n_resp += (not conf) and (not silencio)
    ul[k] = tx
def ul_en(a, b):   # UL que se solapan con el intervalo [a, b) (en muestras)
    return [k for k in range(max(1, a // 13230 - 2), b // 13230 + 2) if ul.get(k) and k * 13230 + 6400 < b and (k + 1) * 13230 + 6400 > a]
cont1 = [j for j in sorted(vs1) if j + 5 < T and ul_en((j + 1) * 13230 + 6400, (j + 4) * 13230)]
cont2 = [(c2, d, dl) for c2, d, dl in vs2 if ul_en(c2 * 13230, (c2 + 2 * d) * 13230)]
print(f"V9 parte B semilla {seed}: {len(vs1)} VS1, {len(vs2)} VS2, {len(perd)} cabeceras perdidas, {len(falsas)} falsas; "
      f"VS1 contaminadas {len(cont1)} (tramas {cont1[:5]}), VS2 contaminadas {len(cont2)}; fase_incoherente {n_fase_inc}; UL decididos en respaldo {n_resp}")

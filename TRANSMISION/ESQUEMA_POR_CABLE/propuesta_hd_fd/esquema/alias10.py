"""v10 (B2): para cada distancia k (en canales, f_A = f_X + 6k) entre el canal objetivo X y el activo A, y cada
geometria de captura que contiene a X con fraccion visible >= 0.9, dice si la FUGA del TX propio (tono en f_A, +-1 tramo
de 192 kHz) cae dentro de X, directa o por alias (Fs = 18.432 MHz, supuesto conservador: sin filtro anti-alias).
Geometrias (off = f_X - f_LO, X centrado en off): VS1 en X (0); VS2 con X a la izq./der. (-3/+3); VS1 de un vecino de X
(X a +-6 MHz, visible al 96 %). Ademas: si la banda ocupada de A (UL) aliasa dentro de la captura, en wrap(Delta).
uso: alias10.py"""
import numpy as np
FS, BW, TR = 18.432, 2.766, 0.288
def wrap(f): return ((f + FS / 2) % FS) - FS / 2
def fuga_en_X(delta, cx):
    if abs(delta) <= BW + abs(cx) + 3.5 and abs(delta - cx) < 6 - 1e-9 + 0.01: return "A visible"
    return abs(wrap(delta) - cx) < BW + TR
geo = {"VS1 en X": 0.0, "VS2 X izq": -3.0, "VS2 X der": 3.0, "VS1 vecino X-1": 6.0, "VS1 vecino X+1": -6.0}
sin_salida, tabla = [], {}
for k in [x for x in range(-37, 38) if x != 0]:
    fila = {}
    for nom, off in geo.items():
        delta = 6 * k + off
        if abs(delta - off) < 6.01 and abs(delta) < 9.216 + BW:     # A adyacente y visible: R8-6 ya lo excluye
            fila[nom] = "adyacente" if abs(k) == 1 else "?"
        else:
            fila[nom] = "alias" if abs(wrap(delta) - off) < BW + TR else "ok"
        if abs(k) == 1 and abs(delta) <= 9.216 + BW: fila[nom] = "ok (A visible, R8-6)" if abs(delta - off) >= 6 - 1e-6 else fila[nom]
    tabla[k] = fila
    if not any(v.startswith("ok") for v in fila.values()): sin_salida.append(k)
print("k   Delta(VS1)  " + " | ".join(geo))
for k in range(1, 9):
    print(f"{k:+3d}  {6*k:+4d}      " + " | ".join(tabla[k][g] for g in geo))
print("distancias |k| <= 37 sin geometria limpia:", sin_salida)
for g in geo:
    print(f"{g}: alias de la fuga sobre X en {sum(tabla[k][g] == 'alias' for k in tabla)} de {len(tabla)} distancias")
print("k con VS1 en X bloqueada:", [k for k in range(1, 38) if tabla[k]['VS1 en X'] == 'alias'])
print("para esas, geometria alternativa limpia:", {k: [g for g in geo if tabla[k][g].startswith('ok')][:2] for k in range(1, 38) if tabla[k]['VS1 en X'] == 'alias'})

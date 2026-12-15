"""Item 12: retraso maximo de la FIFO de ACK (ACK_ref) en FD y HD con VS1 + una omision adyacente.
FD: tramas k; DL k se transmite salvo VS1 (4 tramas desde j par); el Cliente transmite UL k+1 solo si
recibio el preambulo del DL k. Una perdida de preambulo DL extra en la trama p. ACK UL->DL nominal en
DL i+3; DL->UL nominal en UL k+2. Cada portador transmitido lleva el ACK pendiente mas viejo cuyo nominal ya paso."""
import itertools

def fifo(datos, portadores, d, detectados=None):
    """datos: indices transmitidos (direccion de datos); portadores: set de indices del portador transmitidos."""
    pend = []          # nominal de cada ACK pendiente
    refs = []
    nom = {i: i + d for i in datos}
    fin = max(datos) + d + 20
    for c in range(min(datos), fin):
        for i in datos:
            if nom[i] == c and (detectados is None or i in detectados):
                pend.append(c)
        if c in portadores and pend and pend[0] <= c:
            refs.append(c - pend.pop(0))
    return max(refs) if refs else 0

def fd(j, p):
    T = range(j - 12, j + 60)
    dl = {k for k in T if not (j <= k < j + 4)}
    rec = {k for k in dl if k != p}                       # preambulo DL recibido
    ul = {k for k in T if (k - 1) in rec}
    return fifo(sorted(ul), dl, 3), fifo(sorted(dl), ul, 2, detectados=REGLA and rec or None)

def hd(j, p):
    T = range(j - 12, j + 60)
    dl = {k for k in T if k != j}
    rec = {k for k in dl if k != p}
    ul = {k for k in T if k in rec}                       # HD: UL k tras DL k
    return fifo(sorted(ul), dl, 2), fifo(sorted(dl), ul, 1, detectados=REGLA and rec or None)

import sys
REGLA = len(sys.argv) > 1 and sys.argv[1] == "solo_detectados"
print("regla:", "solo slots detectados generan ACK" if REGLA else "todo slot transmitido genera ACK (v3)")
for nombre, f, rango in (("FD", fd, range(-6, 10)), ("HD", hd, range(-4, 6))):
    j = 0
    base = f(j, None)
    peor = max((f(j, j + q) for q in rango), key=lambda t: max(t))
    casos = {q: f(j, j + q) for q in rango}
    print(f"{nombre}: solo VS1 -> ACK_ref max (UL->DL, DL->UL) = {base}; con 1 preambulo DL perdido adyacente: peor = {peor}")
    print("   por posicion del preambulo perdido (relativa a la VS1):", {q: max(v) for q, v in casos.items()})

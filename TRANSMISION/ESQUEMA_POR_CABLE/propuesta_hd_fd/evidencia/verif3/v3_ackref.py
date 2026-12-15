"""Portadores de ACK alrededor de una VS1, con las reglas de la ESPEC §6.2-6.3.
HD: DL k -> UL k+1 (d=1); UL k -> DL k+2 (d=2); VS1 omite DL K0 y UL K0. D_max=1.
FD: DL k -> UL k+2; UL j -> DL j+3; VS1 omite DL J0..J0+3 y UL J0+1..J0+4 ('UL k+1 tras DL k'). D_max=4."""
def analiza(nombre, dl_on, ul_on, d_dl, d_ul, dmax, rango):
    for dir_datos, on_d, on_p, d in (("DL->ACK en UL", dl_on, ul_on, d_dl), ("UL->ACK en DL", ul_on, dl_on, d_ul)):
        # slots de datos con su portador nominal
        pend = [(k, k + d) for k in rango if on_d(k)]
        uso = {}
        for k, nom in pend:
            if on_p(nom) and nom not in uso:   # portador nominal libre (prioridad al nominal)
                uso[nom] = (k, 0)
        conflictos = []
        for k, nom in pend:
            if uso.get(nom, (None,))[0] == k:
                continue
            # buscar siguiente portador existente y libre, no nominal de otro slot con datos
            nominales_ocupados = {n for kk, n in pend if on_p(n)}
            ok = False
            for off in range(1, dmax + 1):
                p = nom + off
                if on_p(p) and p not in uso and p not in nominales_ocupados:
                    uso[p] = (k, off); ok = True; break
            if not ok:
                conflictos.append((k, nom))
        print(f"{nombre} {dir_datos}: diferidos {[(p,v) for p,v in sorted(uso.items()) if v[1]>0]} ; sin portador valido (NACK espurio) {conflictos}")
K0 = 10
analiza("HD", lambda k: k != K0, lambda k: k != K0, 1, 2, 1, range(0, 20))
J0 = 10
analiza("FD", lambda k: not (J0 <= k <= J0 + 3), lambda k: not (J0 + 1 <= k <= J0 + 4), 2, 3, 4, range(0, 30))

"""verif15: modelo de tiempos propio (muestras a 6.144 MSPS). Trama FD P = 13230: DL k = [kP, kP+12800);
UL k (FD) = [kP+6400, (k+1)P+6400). HD: ciclo c = tramas 2c (DL, [2cP, 2cP+12800)) y 2c+1 (UL, [(2c+1)P, (2c+1)P+12800)).
Evacuacion = 70P + kP + 20 ciclos + 10 ms (convencion del verificador), k = DL (par) del 1.er Formato A.
Captura de VS1: 4.1667 ms exactos (76 800 muestras a 18.432 MSPS) y, aparte, 4.17 ms (cifra de la ESPEC). Margen 0.1 ms por lado."""
import sys, itertools
FS = 6144.0  # muestras por ms
P = 13230; C = 2 * P
ms = lambda s: s / FS
def evac(k): return ms(70 * P) + ms(k * P) + ms(20 * C) + 10.0
def dl_par_desde(t, k0):
    k = k0 + (k0 % 2)
    while k * P < t - 1e-9: k += 2
    return k
out = []
def pr(*a):
    s = " ".join(str(x) for x in a); print(s); out.append(s)
for CAP in (4.1667, 4.17):
    M = 0.1; pr(f"===== captura {CAP} ms")
    # Presupuestos
    fd_sil = lambda N: (N + 0) * P - (P + 6400 - P) - 0  # placeholder
    for N in (4, 6):
        a = P + 6400; b = N * P          # silencio comun: fin UL j [(j+1)P+6400] -> inicio DL j+N [(j+N)P]
        pr(f"FD N={N}: silencio {ms(b-a):.4f} ms, T_off+T_on <= {ms(b-a)-CAP-2*M:.4f} ms, costo {N}/70={100*N/70:.2f}%")
    for n in (1, 2):
        a = -430; b = 2 * n * P            # fin UL c-1 [2cP-430] -> DL c+n [2(c+n)P]
        pr(f"HD {n} ciclo(s): silencio {ms(b-a):.4f} ms, T_off+T_on <= {ms(b-a)-CAP-2*M:.4f} ms, costo {n}/35={100*n/35:.2f}%")
    for LP in (4.40, 4.41):
        pr(f"--- L_p = {LP} ms")
        def nominal(fin_sil_frame):     # captura lo mas tarde posible (T_on = 0)
            fin = fin_sil_frame * P - M * FS
            return dl_par_desde(fin + LP * FS, fin_sil_frame), ms(fin_sil_frame * P) - ms(fin) 
        k, _ = nominal(4); pr(f"FD N=4 nominal: DL j+{k} -> {evac(k):.1f} ms; holgura L_p = {ms((k)*P) - ms(4*P - M*FS):.4f}")
        k, _ = nominal(6); pr(f"FD N=6 nominal: DL j+{k} -> {evac(k):.1f}")
        k, _ = nominal(4); pr(f"HD 2 ciclos nominal: DL j+{k} -> {evac(k):.1f}")
        # FD confirmacion: Gateway omite DL desde k0 (= DL del nominal); el Cliente (contador confirmado) transmite UL hasta k0+3
        for N, Tb in ((4, 1.048), (6, 5.355)):
            k0, _ = nominal(N)
            last_ul = k0 + 3; ini = (last_ul + 1) * P + 6400 + Tb * FS + M * FS
            for e in (1, 2):
                fin = ini + e * CAP * FS; k = dl_par_desde(fin + LP * FS, k0)
                pr(f"FD N={N} confirmacion (T_off {Tb}), D1 con extra {e}: DL omitidos j+{k0}..j+{k-1} = {k-k0}; DL j+{k} -> {evac(k):.1f} ms")
        # HD confirmacion: omite DL desde j+6; ultimo UL = trama j+5; T_off del Gateway empieza al fin de ese UL (regla R14-1)
        k0 = 6; Tb = 2 * 2 * P / FS + 430 / FS - CAP - 2 * M   # presupuesto HD
        for Toff in (0.0, Tb):
            ini = (k0) * P - 430 + Toff * FS + M * FS
            for e in (1, 2):
                fin = ini + e * CAP * FS; k = dl_par_desde(fin + LP * FS, k0)
                pr(f"HD confirmacion T_off={Toff:.3f}: extra {e}: DL j+{k} -> {evac(k):.1f} ms (margen {ms(k*P - fin) - LP:.4f} ms)")
        # Camino contaminado N=4: extension DL j+4..j+11, HD modo=0 j+12,14,16, VS1 HD j+18 (DL j+18, j+20), reanuda j+22
        k, _ = nominal(22); pr(f"FD contaminada -> VS1 HD j+18: DL j+{k} -> {evac(k):.1f} ms")
        k, _ = nominal(24); pr(f"N=6 contaminada -> VS1 HD j+20: DL j+{k} -> {evac(k):.1f} ms")
        # N=6 extension sin exito -> D1: ultima captura de la extension termina antes de DL j+14
        k, _ = nominal(14); pr(f"N=6 extension (DL j+6..j+13) sin exito -> D1: DL j+{k} -> {evac(k):.1f} ms")
        # CASO NUEVO: VS1 FD contaminada, extension que da silencio tarde (ultima trama permitida) y A no libre -> confirmacion
        for N, Tb in ((4, 1.048),):
            for e_fin in (8, 10, 12):   # trama en que reanuda el DL tras la extension (max j+12 con 8 tramas)
                kd, _ = nominal(e_fin)                 # DL en que el Gateway ya sabe que A no es libre
                last_ul = kd + 3; ini = (last_ul + 1) * P + 6400 + Tb * FS + M * FS
                for e in (1, 2):
                    fin = ini + e * CAP * FS; k = dl_par_desde(fin + LP * FS, kd)
                    pr(f"  contaminada + extension con silencio hasta DL j+{e_fin} + A no libre -> confirmacion extra {e}: DL j+{k} -> {evac(k):.1f} ms {'<-- >300' if evac(k) > 300 else ''}")
        pr(f"R11-4 en curso: {evac(nominal(4)[0]) + ms(8*C):.1f} ms")
# Regla de conmutacion: ningun TX cambia de estado mientras su nodo recibe una trama deseada
pr("===== regla de conmutacion (intervalos que cada nodo recibe)")
def recibe(nodo, modo, omit_dl, omit_ul, kmax=12):
    iv = []
    for k in range(-3, kmax):
        if nodo == "cli" and k not in omit_dl:
            if modo == "fd" or k % 2 == 0: iv.append((k * P, k * P + 12800))
        if nodo == "gw" and k not in omit_ul:
            if modo == "fd": iv.append((k * P + 6400, (k + 1) * P + 6400))
            elif k % 2 == 1: iv.append((k * P, k * P + 12800))
    return iv
for modo, omit_dl, omit_ul, fin_ul_prev, ini_dl_post in (("fd", range(0, 4), range(1, 5), P + 6400, 4 * P), ("hd", (0, 2), (1, 3), -430, 4 * P)):
    for nodo in ("gw", "cli"):
        iv = recibe(nodo, modo, omit_dl, omit_ul)
        sol = [x for x in iv if x[1] > fin_ul_prev and x[0] < ini_dl_post]
        pr(f"{modo} {nodo}: tramas deseadas que se solapan con [fin del ultimo UL, inicio del 1.er DL] = {sol} -> {'OK' if not sol else 'VIOLA'}")
# HD extras (R14-5): el Gateway hace T_off; si empieza tras su ultimo DL (j+4) en vez de tras el UL j+5
iv = recibe("gw", "hd", (0, 2, 6, 8), (1, 3))
pr(f"HD extras: UL deseado j+5 = {[x for x in iv if x[0]==5*P]}; T_off del Gateway desde el fin del DL j+4 ({4*P+12800}) solaparia ese UL -> debe empezar en {6*P-430}")
open("/tmp/claude-1000/s/890697729072/scratchpad/verif15/logs/t15v.txt", "w").write("\n".join(out) + "\n")

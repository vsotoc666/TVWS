"""verif16: modelo de tiempos propio (muestras a 6.144 MSPS) para R15-4/5/6 y la exclusion de R15-1.
FD: DL k = [kP, kP+12800), UL k = [kP+6400, (k+1)P+6400). HD: DL en tramas pares, UL en impares [kP, kP+12800).
Evacuacion = 70P + kP + 20 ciclos + 10 ms (convencion de verif14/15), k = DL (par) del 1.er Formato A.
Captura 4.17 ms, margen 0.1 ms por lado, captura lo mas tarde posible (peor caso para k)."""
FS = 6144.0; P = 13230; C = 2 * P; CAP = 4.17; M = 0.1
ms = lambda s: s / FS
evac = lambda k: ms(70 * P) + ms(k * P) + ms(20 * C) + 10.0
def dl_par(t, k0):
    k = k0 + (k0 % 2)
    while k * P < t - 1e-9: k += 2
    return k
out = []
def pr(s=""): print(s); out.append(s)
for LP in (4.40, 4.41):
    pr(f"=== L_p = {LP} ms")
    # R15-4: extension de R8-4 (silencio hasta el DL j+e) con VS1 valida y A no libre -> D1 sin extras
    for N, emax in ((4, 12), (6, 14)):
        for e in range(N + 4, emax + 1, 2):
            fin = e * P - M * FS; k = dl_par(fin + LP * FS, e)
            pr(f"R15-4 N={N}: silencio de la extension hasta DL j+{e} -> Formato A en DL j+{k} -> {evac(k):.1f} ms {'<-- >300' if evac(k) > 300 else ''}")
    # Confirmacion (extras por la extension) con T_off del Gateway tras el ultimo UL: DL omitidos
    for N, Tb in ((4, 1.048), (6, 5.355)):
        fin0 = N * P - M * FS; k0 = dl_par(fin0 + LP * FS, N)
        for e in (1, 2):
            ini = (k0 + 3 + 1) * P + 6400 + Tb * FS + M * FS; fin = ini + e * CAP * FS; k = dl_par(fin + LP * FS, k0)
            pr(f"confirmacion FD N={N}, D1 con la extra {e}: DL omitidos j+{k0}..j+{k-1} = {k-k0} -> {evac(k):.1f} ms")
# R15-5: extras HD. En HD la trama j+5 es UL (impar). El Gateway transmite el DL j+4 y RECIBE el UL j+5.
pr("=== R15-5 (HD): paridad de tramas")
for f in (4, 5, 6):
    pr(f"  trama j+{f}: {'DL (Gateway transmite)' if f % 2 == 0 else 'UL (Gateway recibe)'}")
pr("  -> 'el Gateway transmite los DL j+4 y j+5' es inconsistente: j+5 es un UL en HD")
# T_on: 'termina antes de la primera trama que ese nodo recibe' vs presupuesto (silencio hasta el 1.er DL)
pr("=== T_on del Gateway: regla R15-5 vs presupuesto")
for modo, N, om_ul in (("FD", 4, range(1, 5)), ("FD", 6, range(1, 7))):
    dl_post = N * P; ul_rx = min(k for k in range(N, 30) if k not in om_ul) * P + 6400
    pr(f"  {modo} N={N}: 1.er DL propio tras el silencio en {ms(dl_post):.3f} ms; 1.er UL recibido en {ms(ul_rx):.3f} ms -> "
       f"la redaccion de R15-5 deja {ms(ul_rx - dl_post):.3f} ms de T_on solapando el DL propio j+{N}")
hd_dl = 4 * P; hd_ul = 5 * P
pr(f"  HD 2 ciclos: 1.er DL propio j+4 en {ms(hd_dl):.3f} ms; 1.er UL recibido j+5 en {ms(hd_ul):.3f} ms -> {ms(hd_ul - hd_dl):.3f} ms")
# Exclusion respecto de A hasta t_DL + 60 ms: cuando deja A el Cliente (timeout sin contar VS1/VS2)
pr("=== Exclusion de R15-1 (t_DL + 60 ms) contra el timeout del Cliente")
fr = ms(P); cy = ms(C)
casos = [("FD, sin VS1 en la ventana", 24 * fr, 1.048), ("FD N=4, VS1 del calendario dentro del timeout", 28 * fr, 1.048),
         ("FD N=6, VS1 dentro", 30 * fr, 5.355), ("FD N=4, VS1 + VS2 (D0 d=2) dentro", 32 * fr, 1.048),
         ("HD, VS1 HD (2 ciclos) no contada", 14 * cy, 4.313), ("HD, VS1 HD + D0 R11-4 de 8 ciclos no contados", 22 * cy, 4.313)]
for nom, t, toff in casos:
    pr(f"  {nom}: timeout a t_DL + {t:.1f} ms; TX silenciado a <= t_DL + {t + toff:.1f} ms {'<-- > 60 ms' if t + toff > 60 else ''}")
# Exposicion: balizas tras una sola confirmacion
pr("=== Tiempo de emision tras una sola confirmacion (comparar con el presupuesto de evacuacion ~300 ms)")
for nom, d in (("fase 1 (X)", 300), ("fase 2 (arranque)", 600), ("fase 3 (rafaga)", 20)):
    pr(f"  {nom}: {d} ms {'<-- > 300 ms' if d > 300 else ''}")
# Condicion de encuentro de la fase 3, con T_on/T_off del Gateway y el retune del Cliente
pr("=== Fase 3: C_G y condicion D_C >= 2 C_G + 20 (y la necesaria, D_C - T_ret_C >= C_G + 20)")
for TR in (1.0, 3.6, 10.0, 28.0):
    for TONOFF in (0.0, 4.313):
        cg = 9 * (TR + 4.17 + 4.40 + TONOFF + 20)
        pr(f"  T_retune {TR:4.1f} ms, T_on+T_off {TONOFF:.3f}: C_G = {cg:6.1f} ms; 2 C_G + 20 = {2*cg+20:6.1f} {'OK' if 600 >= 2*cg+20 else 'NO'}; "
           f"1 pasada: C_G + 20 + T_ret = {cg+20+TR:6.1f} {'OK' if 600 >= cg + 20 + TR else 'NO'}")
open("/tmp/claude-1000/s/890697729072/scratchpad/verif16/logs/t16v.txt", "w").write("\n".join(out) + "\n")

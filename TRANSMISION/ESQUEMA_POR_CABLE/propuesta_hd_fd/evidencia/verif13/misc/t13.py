"""verif13: modelo propio de tiempos (muestras a 6.144 MSPS). Evacuacion = espera de 70 tramas + Formato A desde el DL elegido
+ 20 ciclos del Formato A (t_hop) + 10 ms (re-sintonia/arranque en B), igual convencion que la ESPEC (ultima fila de verif12)."""
import numpy as np
from scipy.stats import beta
FS = 6.144e6; P = 13230; C = 2 * P; ms = lambda s: s / FS * 1e3
CAP = 4.17; PER = 35
def proximo_dl(t_listo_ms, paso_tramas, desde):
    k = desde
    while ms(k * P) < t_listo_ms - 1e-12: k += paso_tramas
    return k
def evac(k): return ms(70 * P) + ms(k * P) + ms(20 * C) + 10.0
print("== FD nominal")
sil0 = (P + 6400); sil = 3 * P - 6400
for etiqueta, m_ini in (("margen 0.1 ms (v11)", 0.1), ("centrada R12-4 (624 us)", (ms(sil) - CAP) / 2)):
    fin = ms(sil0) + m_ini + CAP
    for Lp in (0.11, 0.62, 1.15, 4.42):
        k2 = proximo_dl(fin + Lp, 2, 4); k1 = proximo_dl(fin + Lp, 1, 4)
        print(f"  {etiqueta:26s} fin captura {fin:.3f} ms, L_p {Lp:4.2f}: DL de inicio de ciclo j+{k2} -> {evac(k2):.1f} ms ; si vale DL impar j+{k1} -> {evac(k1):.1f} ms")
print(f"  silencio VS1 FD {ms(sil):.4f} ms; centrado por lado {(ms(sil)-CAP)/2*1e3:.1f} us")
print("== HD, VS1 en j+18 (silencio desde 17P+12800 hasta 20P)")
s0 = 17 * P + 12800; s1 = 20 * P
print(f"  silencio {ms(s1-s0):.4f} ms; centrado por lado {(ms(s1-s0)-CAP)/2*1e3:.2f} us")
for etiqueta, m_ini in (("margen 0.1 ms", 0.1), ("centrada", (ms(s1 - s0) - CAP) / 2)):
    fin = ms(s0) + m_ini + CAP
    hol = ms(s1) - fin
    print(f"  {etiqueta:14s}: fin {fin:.4f} ms, holgura hasta DL j+20 {hol*1e3:.1f} us; L_p max para j+22 = {ms(22*P)-fin:.4f} ms")
    for Lp in (0.11, 4.41, 4.42, 8.73):
        k = proximo_dl(fin + Lp, 2, 20); print(f"      L_p {Lp:5.2f} -> DL j+{k}: evacuacion {evac(k):.1f} ms")
print("== R11-4 / M7")
print(f"  251.2 + 34.5 = {ms(70*P)+ms(2*P)+ms(20*C)+10 + 8*ms(C):.1f}  (nominal HD + 8 ciclos);  255.5+34.5 = {255.5+34.5:.1f}")
disp = 7 * ms(C) + ms(430); need = 2 * 1.0 + CAP + 2 * 0.1
print(f"  T_off+T_on max = {disp:.2f} - {need:.2f} = {disp-need:.2f} ms ; con T_retune 3.1: {disp-(2*3.1+CAP+0.2):.2f} ; 3.3: {disp-(2*3.3+CAP+0.2):.2f}")
print("== R12-3 en FD: 2 VS1 extra via extension (Cliente cae al respaldo tras N_conf=4 DL perdidos)")
fin_ext = ms(9 * P + 6400) + 0.1 + CAP; fin_ext2 = fin_ext + CAP
for nombre, fin in (("1 extra (DL j+4..j+11)", fin_ext), ("2 extra (DL j+4..j+13)", fin_ext2)):
    k = proximo_dl(fin + 4.42, 2, 4); print(f"  {nombre}: fin {fin:.2f} ms -> DL j+{k}: evac {evac(k):.1f} ms (ESPEC: 268.4)")
print("== Clopper-Pearson una cola 95 %")
for k, n in ((0, 17600), (0, 70000), (5, 18000), (3, 12000), (5, 105600), (2, 93600)):
    print(f"  {k}/{n}: tasa {k/n:.2e} cota {beta.ppf(0.95, k+1, n-k):.2e}")
print(f"  n minimo con 0 marcas para cota <= 1e-4: {int(np.ceil(np.log(0.05)/np.log(1-1e-4)))}")
for k in range(0, 6):
    lo, hi = 1000, 10**7
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if beta.ppf(0.95, k + 1, mid - k) <= 1e-3: hi = mid
        else: lo = mid
    print(f"  VS2 con adyacente, cota <= 1e-3 con {k} marcas: n >= {hi}")

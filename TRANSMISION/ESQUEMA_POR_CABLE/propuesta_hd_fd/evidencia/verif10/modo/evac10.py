"""verif10: R9-8 evacuacion recalculada en muestras (6.144 MSPS), y capturas por VS2 de d=2 en FD.
Supuestos de arquitectura_enlace_datos.md §2.5: <=150 ms (aqui 70 tramas FD = 150.7 ms) hasta la VS1, A x 20 = 86.1 ms,
10 ms de guarda de salto. La captura VS1 dura 4.17 ms = 25620 muestras. El Formato A sale en el primer DL tras la captura."""
P = 13230; MS = 1 / 6.144e3; CAP = 25620
def ms(x): return x * MS
espera = 70 * P; A = 20 * 2 * P; G = 10.0
# FD nominal: ventana desde (j+1)P+6400; DL vuelve en j+4
fin_cap = 1 * P + 6400 + CAP; dl_A = 4 * P
print(f"FD nominal: fin de captura {ms(fin_cap):.2f} ms tras j; Formato A desde DL j+4 ({ms(dl_A):.2f} ms); evacuacion {ms(espera + dl_A + A) + G:.1f} ms")
# HD nominal (ref. 250): VS1 = omitir DL c; ventana desde fin del UL c-1 ((2c-1)P+12800) hasta DL c+1; A desde DL c+1
fin_cap_hd = -P + 12800 + CAP; print(f"HD nominal: fin de captura {ms(fin_cap_hd):.2f} ms tras el DL omitido; evacuacion {ms(70*P + 2*P + A) + G:.1f} ms")
# FD con extension fallida y VS1 HD en j+16 (tolera 1 cabecera modo=0 perdida) o j+18 (tolera 2) -- modelo modo10.py
for vs1hd, tol in ((16, 1), (18, 2)):
    fin = (vs1hd - 1) * P + 12800 + CAP      # peor caso del modelo: fin del UL HD en (vs1hd-1)P+12800
    print(f"FD extension fallida, VS1 HD en j+{vs1hd} (tolera {tol} cabecera(s) modo=0 perdida(s)): fin de captura {ms(fin):.2f} ms; "
          f"Formato A desde DL j+{vs1hd+2} ({ms((vs1hd+2)*P):.2f} ms); evacuacion {ms(espera + (vs1hd+2)*P + A) + G:.1f} ms")
# VS2 d=2 en FD: silencio comun garantizado con delta = -1..+1
w = (2 * 2) * P + 430
for tr in (0.5, 1.0, 1.5, 2.0):
    n = int((ms(w) - tr) // (tr + 1.0))
    print(f"VS2 FD d=2: ventana comun {w} muestras = {ms(w):.2f} ms; con T_retune {tr} ms caben {n} capturas de 1 ms (n(T_r+1)+T_r)")

"""verif12: cuentas de tiempo de R11-4 (captura con TX deshabilitado en HD) y de la evacuacion (M2) con la colocacion de R11-2."""
FS = 6.144e6; P = 13230; C = 2 * P; ms = lambda s: s / FS * 1e3
CAP = 4.17; MARG = 0.1; TR = 1.0
print(f"ciclo {ms(C):.4f} ms; 8 ciclos {8*ms(C):.2f} ms; timeout 12 ciclos {12*ms(C):.2f} ms")
# R11-4: ultimo DL en el ciclo c-1 (inicio (c-1)C); UL c-1 termina en cC - 430 muestras. Siguiente DL en (c+7)C (8 ciclos).
disp = 7 * ms(C) + ms(430)
need = 2 * TR + CAP + 2 * MARG
print(f"R11-4: desde fin del UL c-1 hasta el DL c+7: {disp:.2f} ms; sin T_off/T_on hace falta {need:.2f} ms -> T_off+T_on <= {disp-need:.2f} ms (espec: 19.5, con 2 ciclos de alineacion)")
print(f"R11-4: margen contra el timeout si la D0 se pierde: {12-8} ciclos = {4*ms(C):.1f} ms")
# Silencio de la VS1 HD y colocacion
sil_hd = C + 430
print(f"VS1 HD: silencio {ms(sil_hd):.3f} ms; con 4.17 + 2x0.1 sobran {ms(sil_hd)-CAP-2*MARG:.3f} ms")
# Evacuacion: espera 70 tramas + Formato A desde DL j+x + A x 20 + 10 ms
base = lambda x: ms(70 * P) + ms(x * P) + ms(20 * C) + 10.0
for nombre, j_cap, x in (("FD nominal (captura desde (j+1)P+6400)", ms(P + 6400) + MARG + CAP, 4),
                         ("HD VS1 en j+18", ms(17 * P + 12800) + MARG + CAP, 20),
                         ("3 perdidas, VS1 HD repetida en j+22 (DL j+20 transmitido)", ms(21 * P + 12800) + MARG + CAP, 24)):
    dl = ms(x * P)
    print(f"{nombre}: fin captura {j_cap:.2f} ms tras j; Formato A en DL j+{x} ({dl:.2f} ms): holgura de proceso {dl-j_cap:.2f} ms; evacuacion {base(x):.1f} ms; "
          f"con 1 ciclo mas por latencia de proceso: {base(x+2):.1f} ms")

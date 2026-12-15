"""verif14: tiempos propios (muestras a 6.144 MSPS). Convencion de la ESPEC: evac = 70P + kP (DL del Formato A, par) + 20 ciclos + 10 ms."""
FS=6.144e6; P=13230; C=2*P; ms=lambda s: s/FS*1e3; CAP=4.17; LP=4.41
def dl_par(t, desde):
    k=desde
    while ms(k*P) < t-1e-9: k+=2
    return k
ev=lambda k: ms(70*P)+ms(k*P)+ms(20*C)+10.0
fin_vs1 = ms(P+6400) + (ms(3*P-6400)-CAP)/2 + CAP
print(f"VS1 FD: fin captura {fin_vs1:.3f} ms; listo {fin_vs1+LP:.3f}; DL j+4 empieza {ms(4*P):.3f}, j+5 {ms(5*P):.3f}, j+6 {ms(6*P):.3f}")
print(f"  nominal FD: j+{dl_par(fin_vs1+LP,4)} -> {ev(dl_par(fin_vs1+LP,4)):.1f} ms")
def extras(primer_dl_omitido):
    # Cliente en FD confirmado: deja de transmitir UL tras 4 DL esperados perdidos (no cuentan j..j+3)
    d=primer_dl_omitido; ult_ul = d+3   # UL d+3 aun se transmite (ultimo DL valido antes de d); UL d+4 no
    ini = ms((ult_ul+1)*P+6400)+0.1
    out=[]
    for n in (1,2):
        fin = ini + n*CAP
        k=dl_par(fin+LP, d); out.append((n, fin, k, ev(k)))
    return out
for d, et in ((4,"extension desde DL j+4 (supone decision antes de 8.61 ms, L_p<=0.62)"),(6,"extension desde DL j+6 (L_p = 4.41 ms coherente)")):
    for n,fin,k,e in extras(d):
        print(f"  {et}: D1 con la extra {n}: fin {fin:.2f} ms -> DL j+{k}: {e:.1f} ms; DL omitidos j+{d}..j+{k-1} = {k-d} tramas (max R8-4: 8)")
# Camino contaminado con L_p coherente: VS1 HD en j+18 -> j+20
for j18 in (18,20):
    s0=(j18-1)*P+12800; fin=ms(s0)+(ms((j18+2)*P-s0)-CAP)/2+CAP
    k=dl_par(fin+LP, j18+2); print(f"VS1 HD en j+{j18}: Formato A j+{k}: {ev(k):.1f} ms")
# Modo VS1 con TX deshabilitado (R13-1 paso 4)
hd_nom = ev(4)  # nominal HD con L_p
print(f"HD nominal con L_p: {hd_nom:.1f} ms; modo TX off estacionario (+8 ciclos): {hd_nom+8*ms(C):.1f} ms")
print(f"  con la VS1 de medicion (1 de cada 10, no juzga) en el medio: +35 ciclos -> {hd_nom+8*ms(C)+35*ms(C):.1f} ms")
cap_disp = 7*ms(C)+ms(430) - 19.5 - 0.2
print(f"  capturas que caben en 8 ciclos sin re-sintonia con T_off+T_on=19.5: {cap_disp:.2f} ms -> {int(cap_disp//CAP)} capturas (VS1 + 2 extras = 3 no caben)")
print(f"  confirmacion con 2 extras en ventanas TX-off separadas (2 x 8 ciclos mas): {hd_nom+3*8*ms(C):.1f} ms")
# Entrada FD -> modo TX off (VS1 FD j con L_DC>45 no juzga)
for ini,et in ((10,"optimista: ventana TX-off desde j+10 (2 cabeceras modo=0 en j+6, j+8)"),(18,"como el camino j+18 (tolera 2 cabeceras perdidas)")):
    fin_ventana = ini + 16   # 8 ciclos
    k = fin_ventana + (2 if True else 0)
    print(f"Entrada FD->TX off, {et}: TX vuelve en j+{fin_ventana}, Formato A j+{k}: {ev(k):.1f} ms")

"""v14 (opcion S): tiempos de evacuacion con la convencion del verificador (verif14/misc/t14v.py):
evac = 70P + kP + 20 ciclos + 10 ms, k = trama del DL que lleva el 1.er Formato A (par), contada desde la VS1 j.
Captura colocada lo mas tarde posible (fin = inicio del 1.er DL tras el silencio - 0.1 ms); L_p = 4.40 ms."""
FS=6.144e6; P=13230; C=2*P; ms=lambda s: s/FS*1e3; CAP=4.17; M=0.1
import sys
LP=float(sys.argv[1]) if len(sys.argv)>1 else 4.40
def dl_par(t, desde):
    k=desde
    while ms(k*P) < t-1e-9: k+=2
    return k
ev=lambda k: ms(70*P)+ms(k*P)+ms(20*C)+10.0
print(f"L_p = {LP} ms")
# presupuestos de silencio (T_off del Cliente al inicio + max(T_on) al final)
fd = lambda N: ms(13230*(N-1)-6400)
hd = lambda n: ms((2*n+1)*P - 12800)   # desde el fin del UL c-1 hasta el DL c+n (n DL omitidos)
for N in (4,6,8): print(f"FD N={N}: silencio {fd(N):.3f} ms; presupuesto T_off+T_on = {fd(N)-CAP-2*M:.3f} ms; costo {N}/70 = {100*N/70:.2f} %")
for n in (1,2,3): print(f"HD {n} ciclo(s): silencio {hd(n):.3f} ms; presupuesto = {hd(n)-CAP-2*M:.3f} ms; costo {n}/35 = {100*n/35:.2f} %")
def fin_ult(dl_reanuda): return ms(dl_reanuda*P)-M
rows=[]
# 1 FD nominal N=4: silencio hasta DL j+4
f=fin_ult(4); k=dl_par(f+LP,4); rows.append(("FD nominal, N = 4", f, k))
f=fin_ult(6); k=dl_par(f+LP,6); rows.append(("FD nominal, N = 6 (variante)", f, k))
# 2 HD nominal 2 ciclos: DL j y j+2 omitidos, reanuda DL j+4
f=fin_ult(4); k=dl_par(f+LP,4); rows.append(("HD nominal, VS1 de 2 ciclos", f, k))
# 3 FD extras por la extension desde DL j+6 (Cliente callado tras N_conf): ultimo UL j+9
ini=ms(10*P+6400)+M
for n in (1,2):
    f=ini+n*CAP; k=dl_par(f+LP,6); rows.append((f"FD confirmacion, D1 con la extra {n} (N = 4); DL omitidos j+6..j+{k-1} = {k-6}", f, k))
ini6=ms(12*P+6400)+M
for n in (1,2):
    f=ini6+n*CAP; k=dl_par(f+LP,8); rows.append((f"FD confirmacion, extra {n}, variante N = 6; DL omitidos j+8..j+{k-1} = {k-8}", f, k))
# 4 HD extras: DL j+4 sale (decision llega despues); el Gateway omite desde j+6; ultimo UL del Cliente = UL tras DL j+4 (trama j+5)
ini=ms(5*P+12800)+M
for n in (1,2):
    f=ini+n*CAP; k=dl_par(f+LP,6); rows.append((f"HD confirmacion, D1 con la extra {n}; DL omitidos j+6..j+{k-2} ({(k-6)//2} ciclos)", f, k))
TOFF=hd(2)-CAP-2*M
ini2=max(ms(5*P+12800), ms(4*P+12800)+TOFF)+M
for n in (1,2):
    f=ini2+n*CAP; k=dl_par(f+LP,6); rows.append((f"HD confirmacion con T_off del Gateway = {TOFF:.2f} ms (todo el presupuesto), extra {n}", f, k))
# 5 camino contaminado: FD VS1 j marcada, extension R8-4 (8 tramas), HD con VS1 de 2 ciclos en j+18 (DL j+18, j+20 omitidos)
f=fin_ult(22); k=dl_par(f+LP,22); rows.append(("FD contaminada -> extension sin exito -> VS1 HD de 2 ciclos en j+18", f, k))
f=fin_ult(24); k=dl_par(f+LP,24); rows.append(("idem con la VS1 FD de N = 6 (VS1 HD en j+20)", f, k))
for r,f,k in rows: print(f"{r}: fin de la ultima captura {f:.3f} ms, listo {f+LP:.3f}, Formato A en DL j+{k} ({ms(k*P):.3f} ms): evacuacion {ev(k):.1f} ms")
print(f"R11-4 (captura de X con TX off en HD planificado, <= 8 ciclos sin VS1 de A): {ev(dl_par(fin_ult(4)+LP,4))+8*ms(C):.1f} ms")
# holgura de L_p en el camino contaminado
f=fin_ult(22); print(f"holgura de L_p en el camino contaminado: DL j+24 en {ms(24*P):.3f}, fin captura {f:.3f} -> L_p max {ms(24*P)-f:.4f} ms")
f=fin_ult(4); print(f"holgura de L_p en el nominal: DL j+6 en {ms(6*P):.3f} -> L_p max {ms(6*P)-f:.4f} ms")
# regla final de la v14: T_off de los dos nodos empieza con el silencio comun (fin del ultimo UL recibido)
print("Con T_off despues del ultimo UL de la extension:")
for N,ini_ul,desde,T in ((4,10,6,1.048),(6,12,8,5.355)):
    for n in (1,2):
        f=ms(ini_ul*P+6400)+M+T+n*CAP; k=dl_par(f+LP,desde)
        print(f"  FD N={N}, T_off={T} ms, extra {n}: fin {f:.3f}, listo {f+LP:.3f} -> DL j+{k}: {ev(k):.1f} ms")

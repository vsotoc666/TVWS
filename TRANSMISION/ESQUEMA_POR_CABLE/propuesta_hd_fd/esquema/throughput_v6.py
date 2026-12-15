"""v6: capacidad y throughput con la numerologia unica (CP 1/4, 20 simbolos, ciclo 26460 muestras).
HD: 1 slot por direccion por ciclo. FD: 1 trama por direccion cada medio ciclo (13230 muestras).
Goodput = MAC x (1 - VS1 - VS2) x 0.9 (OLLA a ~10 % BLER de primer intento). VS1: HD 1/35 ciclos;
FD 4/70 tramas. VS2 0.6 %. MT-02: bits de informacion por segundo que decodifica un nodo en MCS9."""
import numpy as np
from phy import datos, offset, POOL, MCS, MODS, TASA_NUM, CICLO_MUESTRAS, TRAMA_FD, N_SIM_SLOT
FS = 6.144e6
SC = sum(len(datos(offset(n), POOL)) for n in range(2, N_SIM_SLOT))
TC = CICLO_MUESTRAS / FS

def mac_slot(bits):
    for nf in range(1, 5):
        disp = (bits - nf * 6) / 8 - nf * 5
        if disp / nf <= 2042 or nf == 4:
            return int(disp), nf

print(f"{SC} sc de datos por slot; ciclo {CICLO_MUESTRAS} muestras = {TC*1e3:.9f} ms; trama FD {TRAMA_FD} muestras = {TRAMA_FD/FS*1e3:.6f} ms")
print("MCS | B MAC/slot (frames) | frag 1500 B | MAC HD | goodput HD | MAC FD | goodput FD | info HD Mbit/s | info FD por dir")
for m in range(10):
    b = SC * MODS[MCS[m][0]] * TASA_NUM[MCS[m][1]]
    bm, nf = mac_slot(b)
    nfrag = int(np.ceil(1500 / bm)) if bm < 1500 else 1
    hd = bm * 8 / TC / 1e6
    fd = 2 * hd
    print(f"{m:3d} | {bm:5d} ({nf}) | {nfrag} | {hd:6.2f} | {hd*(1-1/35-0.006)*0.9:6.2f} | {fd:6.2f} | {fd*(1-4/70-0.006)*0.9:6.2f} | {b/TC/1e6:6.2f} | {2*b/TC/1e6:6.2f}")

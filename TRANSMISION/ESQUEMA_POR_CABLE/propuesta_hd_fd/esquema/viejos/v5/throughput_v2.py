"""Throughput y capacidad por slot para las dos numerologias (rejilla comun 454).
Banco: CP 64, slot 22 sim, ciclo 26496 muestras (HD) / trama 23 sim (FD).
Campo: CP 128, slot 20 sim, ciclo 26460 muestras (HD).
Capacidad MAC por slot = payload MAC (sin cabecera MAC de 5 B ni cola de 6 bits)
con N frames, N = minimo que respeta largo <= 2047 B (11 b)."""
import numpy as np
from phy import datos, offset, POOL, MCS, MODS, TASA_NUM
FS = 6.144e6
VAR = {"banco CP1/8": dict(nsim=22, lsim=576, ciclo=26496, trama=23 * 576),
       "campo CP1/4": dict(nsim=20, lsim=640, ciclo=26460, trama=None)}

def sc(nsim): return sum(len(datos(offset(n), POOL)) for n in range(2, nsim))

def mac_slot(bits):
    for nf in range(1, 5):
        disp = (bits - nf * 6) / 8 - nf * 5
        if disp / nf <= 2042 or nf == 4:
            return int(disp), nf

if __name__ == "__main__":
    for nom, v in VAR.items():
        s = sc(v["nsim"]); tc = v["ciclo"] / FS
        print(f"== {nom}: {s} sc datos/slot, ciclo {tc*1e3:.5f} ms, n=1: {len(datos(offset(1), POOL))} sc")
        print("MCS | B MAC/slot (frames) | frag. de 1500 B | MAC HD Mbit/s | goodput HD | MAC FD | goodput FD")
        for m in range(10):
            b = s * MODS[MCS[m][0]] * TASA_NUM[MCS[m][1]]
            bm, nf = mac_slot(b)
            nfrag = int(np.ceil(1500 / bm)) if bm < 1500 else 1
            hd = bm * 8 / tc / 1e6
            ghd = hd * (1 - 1 / 35 - 0.006) * 0.9
            if v["trama"]:
                fd = bm * 8 / (v["trama"] / FS) / 1e6
                gfd = fd * (1 - 4 / 70 - 0.006) * 0.9
                f = f"{fd:6.2f} | {gfd:6.2f}"
            else:
                f = "   -   |   -"
            print(f"{m:3d} | {bm:5d} ({nf}) | {nfrag} | {hd:6.2f} | {ghd:6.2f} | {f}")

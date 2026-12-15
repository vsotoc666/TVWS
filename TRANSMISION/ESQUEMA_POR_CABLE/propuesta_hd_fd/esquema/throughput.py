"""Throughput por MCS y modo (usado por olla.py). v6/v7: numerologia unica de campo,
7150 subportadoras de datos por slot (n = 2..19), ciclo de 26460 muestras
(4.306640625 ms) y trama FD de 13230 muestras, ambos leidos de phy.py (ESQ_CP=18
reproduce la v2-v5: 7944 sc, 26496 / 13248 muestras). Cola CC_TERMINATED de 6
bits, cabecera MAC 5 B. HD: 1 slot por direccion por ciclo. FD: 1 trama por
direccion cada medio ciclo. VS1 cada ~150 ms (HD: 1 ciclo; FD: 4 tramas DL + 4
UL), VS2 ~0.6 %. Goodput con OLLA a 10 % de BLER en primer intento y HARQ:
~(1 - 0.10) de la capacidad de slots - ver olla.py para la cifra simulada."""
import json
import numpy as np
from phy import MCS, MODS, TASA_NUM, capacidad_slot_sc, LSIM, FS

SC = capacidad_slot_sc()
T_SIM = LSIM / FS
from phy import CICLO_MUESTRAS, TRAMA_FD
T_CICLO = CICLO_MUESTRAS / FS   # v6: 26460 muestras (CP 1/4); ESQ_CP=18: 26496
T_TRAMA = TRAMA_FD / FS         # v6: 13230 muestras
VS1_HD = 1 / 35            # 1 ciclo cada ~150 ms
VS1_FD = 4 / 70            # 4 tramas de 70 (~150 ms)
VS2 = 0.006
L_FRAME_MAX = 2047


def bits_info_slot(m):
    mod, t = MCS[m]
    return SC * MODS[mod] * TASA_NUM[t]


def bytes_mac_slot(m):
    """Bytes de payload MAC (sin cabecera MAC ni cola) que caben en un slot,
    con frames de <= 2047 B y a lo sumo 4 frames."""
    cap = bits_info_slot(m)
    for nf in range(1, 5):
        disp = (cap - nf * 6) / 8 - nf * 5            # cola 6 bits + cabecera MAC 5 B por frame
        if disp / nf <= L_FRAME_MAX - 5 or nf == 4:
            return int(disp), nf
    return int(disp), 4


if __name__ == "__main__":
    ref = {}
    try:
        ref.update(json.load(open("per_awgn_a.json")))
        ref.update(json.load(open("per_awgn_b.json")))
    except Exception:
        pass
    print(f"T_simbolo {T_SIM*1e6:.2f} us, slot 22 sim {22*T_SIM*1e3:.4f} ms, ciclo {T_CICLO*1e3:.4f} ms, trama FD {T_TRAMA*1e3:.4f} ms")
    print(f"Subportadoras de datos por slot: {SC}")
    print("MCS | mod tasa | bits info/slot | B MAC/slot (frames) | PHY HD | MAC HD | goodput HD* | MAC FD | goodput FD* | SNR10% +0.5")
    for m in range(10):
        b = bits_info_slot(m)
        bm, nf = bytes_mac_slot(m)
        phy_hd = b / T_CICLO / 1e6
        mac_hd = bm * 8 / T_CICLO / 1e6
        g_hd = mac_hd * (1 - VS1_HD - VS2) * 0.9
        mac_fd = bm * 8 / T_TRAMA / 1e6
        g_fd = mac_fd * (1 - VS1_FD - VS2) * 0.9
        u = ref.get(str(m), {}).get("u10")
        print(f"{m:3d} | {MCS[m][0]:6s} {MCS[m][1]} | {b:8.0f} | {bm:5d} ({nf}) | {phy_hd:5.2f} | {mac_hd:5.2f} | {g_hd:5.2f} | {mac_fd:5.2f} | {g_fd:5.2f} | {u+0.5 if u else float('nan'):5.1f}")
    print("* goodput = MAC x (1 - VS1 - VS2) x 0.9 (OLLA 10 % BLER, reintentos HARQ ocupan capacidad)")

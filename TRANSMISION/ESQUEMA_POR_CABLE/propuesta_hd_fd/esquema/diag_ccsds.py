import numpy as np
from sim_mcs import simular
from phy import MCS
casos = [(1, 4.5, None), (2, 8.0, None), (3, 10.5, None), (0, 5.0, "3/4"), (0, 5.0, "3/4_hoy"), (1, 8.0, "3/4"), (1, 6.0, None)]
for mcs, s, t in casos:
    for dec in ("cc", "ccsds"):
        fila = []
        for esc in (1, 2, 4, 8, 12, 16):
            per, e, n = simular(mcs, s, 120, rng=np.random.default_rng(3), dec=dec, escala=esc, tasa_override=t)
            fila.append(f"{esc}:{per:.2f}")
        print(f"MCS{mcs}{MCS[mcs]} tasa={t} @{s}dB {dec:5s}", " ".join(fila), flush=True)

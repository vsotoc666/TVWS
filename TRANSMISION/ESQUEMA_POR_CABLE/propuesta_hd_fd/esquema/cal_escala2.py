import numpy as np
from sim_mcs import simular
for mcs, s in ((0, 1.5), (4, 13.0), (7, 19.5), (9, 26.5)):
    fila = []
    for esc in (5, 6, 8, 10, 12):
        per, e, n = simular(mcs, s, 800, rng=np.random.default_rng(11), dec="cc", escala=esc)
        fila.append(f"{esc}:{per:.3f}")
    print(f"MCS{mcs} @{s}", " ".join(fila), flush=True)

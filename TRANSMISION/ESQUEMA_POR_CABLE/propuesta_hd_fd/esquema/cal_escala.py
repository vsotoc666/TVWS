"""Calibra la escala LLR -> entrada [-1,1] de los Viterbi de GNU Radio."""
import numpy as np, time
from sim_mcs import simular
pts = {0: 1.5, 4: 13.0, 7: 19.5, 9: 26.5}
for mcs, s in pts.items():
    for dec in ("cc", "ccsds"):
        fila = []
        for esc in (2, 4, 8, 16, 32, 64):
            per, e, n = simular(mcs, s, 300, rng=np.random.default_rng(7), dec=dec, escala=esc)
            fila.append(f"{esc}:{per:.3f}")
        print(f"MCS{mcs} @ {s} dB  {dec:5s} ", " ".join(fila), flush=True)

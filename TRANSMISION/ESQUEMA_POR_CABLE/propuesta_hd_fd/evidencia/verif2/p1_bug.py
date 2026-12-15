import sys, time, numpy as np
sys.path.insert(0, "/home/victors/Desktop/VRI/TVWS/TRANSMISION/pruebas/fase1_unitarias/prueba05_fec_roundtrip")
import ccsds_fec as R
rng = np.random.default_rng(1)
L = 1500
fr = rng.integers(0, 256, L, dtype=np.uint8).tobytes()
soft = np.array(R.simbolos_a_soft(R.codificar(fr)), np.float32)   # sin ruido
ruido = (soft + 0.5*rng.standard_normal(len(soft))).astype(np.float32)
tot = 0; t0=time.time(); primer=None
for i in range(600):
    s = soft if i % 2 else ruido
    out = R.decodificar(s.tolist(), L)
    tot += len(s)
    ok = out == fr
    if not ok and primer is None:
        primer = tot; print(f"PRIMER FALLO llamada {i} tras {tot/1e6:.3f} M simbolos (2^{np.log2(tot):.3f})", flush=True)
    if i % 50 == 0 or (not ok and i < primer_i+5 if (primer_i:=globals().get('primer_i')) else False):
        print(i, f"{tot/1e6:.2f}M ok={ok}", flush=True)
    if primer is not None:
        # unas llamadas mas para ver si es permanente
        fails = sum(R.decodificar(soft.tolist(), L) != fr for _ in range(5))
        print("tras el fallo, 5 llamadas sin ruido fallidas:", fails); break
print("tiempo", time.time()-t0)

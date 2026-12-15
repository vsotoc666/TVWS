import sys, numpy as np
sys.path.insert(0, "/home/victors/Desktop/VRI/TVWS/TRANSMISION/pruebas/fase1_unitarias/prueba05_fec_roundtrip")
import ccsds_fec as R
from gnuradio import gr, fec, blocks
rng = np.random.default_rng(1); L=1500
fr = rng.integers(0,256,L,dtype=np.uint8).tobytes()
soft = np.array(R.simbolos_a_soft(R.codificar(fr)), np.float32)
tot=0
for i in range(420):
    out = R.decodificar(soft.tolist(), L); tot+=len(soft)
    if out != fr:
        d = R._dec_snk  # tras reset
        print("fallo en", tot, "len out", len(out), "bytes distintos", sum(a!=b for a,b in zip(out,fr)), "primeros", out[:8].hex(), fr[:8].hex()); break
# un top_block nuevo, un solo run continuo de 25M simbolos sin ruido
N = 1100
s = np.tile(soft, N)
tb = gr.top_block(); src = blocks.vector_source_f(s, False); d = fec.decode_ccsds_27_fb(); snk = blocks.vector_sink_b()
tb.connect(src, d, snk); tb.run(); o = bytes(snk.data())
p=4; bad=None
for i in range(N):
    if o[p:p+L] != fr: bad=i; break
    p += L+4
print("run continuo", len(s)/1e6, "M simb; primer frame malo:", bad, None if bad is None else f"{bad*len(soft)/1e6:.3f} M")
# ¿un top_block NUEVO tras el fallo funciona? (recrea el decoder del wrapper)
R._dec_tb = None
print("wrapper tras recrear decoder ok:", R.decodificar(soft.tolist(), L) == fr)

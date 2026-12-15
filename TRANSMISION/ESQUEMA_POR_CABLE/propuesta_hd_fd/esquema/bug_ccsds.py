"""Reproduce: decode_ccsds_27_fb en un top_block persistente (patron de
TRANSMISION/pruebas/.../ccsds_fec.py) deja de decodificar tras ~2^24 simbolos."""
import numpy as np
from phy import bits_madre_frame, gr_decode_lote, _dec
rng = np.random.default_rng(0)
fr = [rng.integers(0, 256, 1500, dtype=np.uint8).tobytes() for _ in range(50)]
ll = [(2.0 * bits_madre_frame(f) - 1) * 0.8 + 0.3 * rng.standard_normal(24064) for f in fr]
total = 0
for it in range(40):
    out = gr_decode_lote(ll, [1500] * 50, escala=1.0)
    total += 50 * 24064
    per = np.mean([o != f for o, f in zip(out, fr)])
    if it % 2 == 0 or per > 0:
        print(f"lote {it:2d}: simbolos acumulados {total/1e6:6.2f} M (2^{np.log2(total):.2f})  PER {per:.2f}", flush=True)
    if per > 0.5:
        break

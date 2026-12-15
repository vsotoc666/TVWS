"""Un solo tb.run() continuo de ~20 M simbolos: se comprueba en que punto del
flujo deja de decodificar (streaming real, sin re-ejecutar el top_block)."""
import numpy as np
from gnuradio import gr, fec, blocks
from phy import bits_madre_frame
rng = np.random.default_rng(0)
NF = 800
fr = [rng.integers(0, 256, 1500, dtype=np.uint8).tobytes() for _ in range(NF)]
soft = np.concatenate([(2.0 * bits_madre_frame(f) - 1) * 0.8 + 0.3 * rng.standard_normal(24064) for f in fr]).astype(np.float32)
for amp_tag, s in (("ruido 0.3", soft), ("sin ruido", np.sign(soft) * 0.8)):
    tb = gr.top_block(); src = blocks.vector_source_f(s.astype(np.float32), False)
    d = fec.decode_ccsds_27_fb(); snk = blocks.vector_sink_b(); tb.connect(src, d, snk); tb.run()
    out = bytes(snk.data())
    p = 4; malo = None
    for i, f in enumerate(fr):
        if out[p:p + 1500] != f and malo is None:
            malo = i
        p += 1504
    print(f"{amp_tag}: {len(s)/1e6:.1f} M simbolos en un run; primer frame erroneo: {malo} "
          f"(~{(malo or 0)*24064/1e6:.2f} M simbolos)", flush=True)

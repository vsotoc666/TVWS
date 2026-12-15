import sys, numpy as np
sys.path.insert(0, "/home/victors/Desktop/VRI/TVWS/TRANSMISION/pruebas/fase1_unitarias/prueba05_fec_roundtrip")
import ccsds_fec as R
from gnuradio import gr, fec, blocks
rng = np.random.default_rng(7)
payload = rng.integers(0, 256, 300, dtype=np.uint8).tobytes()
ccsds = np.array(R.codificar(payload), np.uint8)       # incluye 4 bytes de pad
bits = np.unpackbits(np.frombuffer(payload + bytes(4), np.uint8))
nb = len(bits)
enc = fec.cc_encoder.make(nb, 7, 2, [109, 79], 0, fec.CC_TERMINATED, False)
tb = gr.top_block(); src = blocks.vector_source_b(bits.tolist(), False)
e = fec.extended_encoder(enc, threading=None, puncpat='11'); snk = blocks.vector_sink_b()
tb.connect(src, e, snk); tb.run()
cc = np.array(snk.data(), np.uint8)
print("len ccsds", len(ccsds), "len cc", len(cc))
n = min(len(ccsds), len(cc))
print("iguales en los primeros", n, ":", np.array_equal(ccsds[:2*nb], cc[:2*nb]))
# mi codificador propio: g1=133, g2=171 octal, bit nuevo = MSB
def mine(b, g1=0o133, g2=0o171):
    out=[];s=0
    for x in b:
        r=(int(x)<<6)|s
        out += [bin(r&g1).count('1')&1, bin(r&g2).count('1')&1]; s=r>>1
    return np.array(out,np.uint8)
m = mine(bits)
print("ccsds == propio(133,171):", np.array_equal(ccsds[:2*nb], m))
print("cc    == propio(133,171):", np.array_equal(cc[:2*nb], m))
print("109 =", oct(109), bin(109), " 79 =", oct(79), bin(79), " rev7(0o133)=", int(format(0o133,'07b')[::-1],2), " rev7(0o171)=", int(format(0o171,'07b')[::-1],2))

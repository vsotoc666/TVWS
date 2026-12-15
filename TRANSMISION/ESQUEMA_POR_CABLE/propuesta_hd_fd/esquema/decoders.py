"""Dos Viterbi blandos de GNU Radio para el mismo codigo K=7 (133,171):
 - ccsds: fec.decode_ccsds_27_fb (el del repo, streaming, cola de 4 bytes)
 - cc:    fec.cc_decoder (API FEC extendida, VOLK SIMD, CC_TERMINATED, cola 6 bits)
Ambos reciben LLR (>0 -> bit 1) escalados a r = clip(LLR/escala, +-1.27)."""
import numpy as np
from gnuradio import gr, fec, blocks
from phy import encode_fast, bytes_a_bits, gr_decode_lote, PAD_BYTES

POLYS_CC = [109, 79]    # convencion de GNU Radio (bits invertidos) == (133, 171) octal
_cc = {}


def bits_madre_cc(payload: bytes):
    """frame + 6 bits de cola (CC_TERMINATED)."""
    b = np.concatenate([bytes_a_bits(payload), np.zeros(6, np.uint8)])
    return encode_fast(b)


def bits_madre_ccsds(payload: bytes):
    return encode_fast(bytes_a_bits(bytes(payload) + bytes(PAD_BYTES)))


def _cc_tb(nbits):
    if nbits not in _cc:
        dec = fec.cc_decoder.make(nbits, 7, 2, POLYS_CC, 0, 0, fec.CC_TERMINATED, False)
        tb = gr.top_block()
        src = blocks.vector_source_f([], False)
        d = fec.extended_decoder(dec, threading=None, ann=None, puncpat='11')
        snk = blocks.vector_sink_b()
        tb.connect(src, d, snk)
        _cc[nbits] = (tb, src, snk)
    return _cc[nbits]


def decode_cc_lote(llrs, n_bytes, escala=16.0):
    """Todos los frames del lote deben tener el mismo largo."""
    nb = n_bytes * 8
    tb, src, snk = _cc_tb(nb)
    soft = np.concatenate([np.clip(l / escala, -1.27, 1.27) for l in llrs]).astype(np.float32)
    src.set_data(soft)
    tb.run()
    out = np.array(snk.data(), np.uint8)
    snk.reset()
    return [np.packbits(out[i * nb:(i + 1) * nb]).tobytes() for i in range(len(llrs))]


def decode_ccsds_lote(llrs, n_bytes, escala=16.0):
    return gr_decode_lote(llrs, [n_bytes] * len(llrs), escala)


DECODERS = {"cc": (bits_madre_cc, decode_cc_lote), "ccsds": (bits_madre_ccsds, decode_ccsds_lote)}


def decode_cc_bits(llrs, nbits, escala=10.0):
    """Como decode_cc_lote pero con frame de nbits (no multiplo de 8); devuelve arrays de bits."""
    tb, src, snk = _cc_tb(nbits)
    soft = np.concatenate([np.clip(l / escala, -1.27, 1.27) for l in llrs]).astype(np.float32)
    src.set_data(soft)
    tb.run()
    out = np.array(snk.data(), np.uint8)
    snk.reset()
    return [out[i * nbits:(i + 1) * nbits] for i in range(len(llrs))]

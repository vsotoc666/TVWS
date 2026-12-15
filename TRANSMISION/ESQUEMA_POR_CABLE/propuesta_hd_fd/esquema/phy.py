"""Libreria de simulacion del esquema propuesto (banco 4a-3/4a-4).

No modifica el repo: importa ccsds/mac/ofdm de TRANSMISION/pruebas solo para
comparar. Todo lo nuevo (numerologia, MCS, entrelazador, LLR, perforado 802.11,
decodificador GNU Radio por lotes) vive aqui. v6/v7: numerologia unica de campo
(CP 1/4, 20 simbolos, ciclo 26460 muestras, trama FD 13230); ESQ_CP=18 reproduce
las corridas v2-v5 con CP 1/8 (descartado en la ronda 6).
"""
import os
import sys
import numpy as np

REPO = "/home/victors/Desktop/VRI/TVWS"
for p in ("TRANSMISION/pruebas/fase1_unitarias/prueba04_mac_encap_decap",
          "TRANSMISION/pruebas/fase1_unitarias/prueba05_fec_roundtrip",
          "TRANSMISION/pruebas/fase2_integracion_por_pares/prueba10_ofdm_tx",
          "TRANSMISION/pruebas/fase3_loopback_completo/prueba16_trama_slot", ""):
    q = os.path.join(REPO, p)
    if q not in sys.path:
        sys.path.insert(0, q)

from gnuradio import gr, fec, blocks  # noqa: E402

# ─── Codigo convolucional K=7 (133, 171) octal, orden de GNU Radio ───────────
G1, G2 = 0o133, 0o171
K = 7


def _parity(x):
    x ^= x >> 4
    x ^= x >> 2
    x ^= x >> 1
    return x & 1


_OUT = np.zeros((64, 2, 2), np.uint8)   # [estado, bit] -> (a, b)
_NEXT = np.zeros((64, 2), np.int64)
for s in range(64):
    for b in range(2):
        reg = (b << 6) | s      # bit nuevo en MSB del registro de 7
        _OUT[s, b] = (_parity(reg & G1), _parity(reg & G2))
        _NEXT[s, b] = reg >> 1


def encode(bits):
    """bits 0/1 (np.uint8) -> 2*len bits, pares (G1, G2). Estado inicial 0."""
    out = np.empty(2 * len(bits), np.uint8)
    s = 0
    for i, b in enumerate(bits):
        out[2 * i:2 * i + 2] = _OUT[s, b]
        s = _NEXT[s, b]
    return out


# version vectorizada (mucho mas rapida): convolucion GF(2)
_g1 = np.array([(G1 >> (6 - i)) & 1 for i in range(7)], np.uint8)
_g2 = np.array([(G2 >> (6 - i)) & 1 for i in range(7)], np.uint8)


def encode_fast(bits):
    bits = np.asarray(bits, np.int64)
    a = np.convolve(bits, _g1)[:len(bits)] & 1
    b = np.convolve(bits, _g2)[:len(bits)] & 1
    out = np.empty(2 * len(bits), np.uint8)
    out[0::2] = a
    out[1::2] = b
    return out


# ─── Perforado (patrones sobre la secuencia intercalada A0 B0 A1 B1 ...) ─────
PATRONES = {
    "1/2": (1, 1),
    "2/3": (1, 1, 1, 0),                       # 802.11: se perfora B1
    "3/4": (1, 1, 1, 0, 0, 1),                 # 802.11: se perforan B1, A2
    "3/4_hoy": (1, 1, 1, 0, 1, 0),             # ccsds_fec.PATRON_PERFORADO_3_4
    "5/6": (1, 1, 1, 0, 0, 1, 1, 0, 0, 1),     # 802.11: A0 B0 A1 B2 A3 B4
}


def perforar(c, tasa):
    p = np.array(PATRONES[tasa], bool)
    m = np.resize(p, len(c))
    return c[m]


def despuncturar(llr, n_madre, tasa):
    p = np.array(PATRONES[tasa], bool)
    m = np.resize(p, n_madre)
    out = np.zeros(n_madre)
    out[m] = llr
    return out


def n_perforado(n_madre, tasa):
    p = np.array(PATRONES[tasa], bool)
    return int(np.resize(p, n_madre).sum())


def dfree(tasa, max_peso=20):
    """Distancia libre del codigo perforado: minimo peso de un camino que sale
    del estado 0 y vuelve a 0, minimizado sobre las fases de perforado."""
    import heapq
    pat = PATRONES[tasa]
    per = len(pat) // 2     # bits de entrada por periodo
    best = 99
    for fase in range(per):
        # nodo: (peso, estado, fase_actual); primer bit = 1 desde estado 0
        def peso_rama(s, b, f):
            a, bb = _OUT[s, b]
            return a * pat[2 * f] + bb * pat[2 * f + 1]
        h = [(peso_rama(0, 1, fase), int(_NEXT[0, 1]), (fase + 1) % per)]
        vist = {}
        while h:
            w, s, f = heapq.heappop(h)
            if w >= best or w > max_peso:
                break
            if s == 0:
                best = min(best, w)
                break
            if vist.get((s, f), 1e9) <= w:
                continue
            vist[(s, f)] = w
            for b in (0, 1):
                heapq.heappush(h, (w + peso_rama(s, b, f), int(_NEXT[s, b]), (f + 1) % per))
    return best


# ─── Decodificador Viterbi blando de GNU Radio (por lotes) ──────────────────
PAD_BYTES = 4
_dec = {}


def _decoder():
    if not _dec:
        tb = gr.top_block()
        src = blocks.vector_source_f([], False)
        d = fec.decode_ccsds_27_fb()
        snk = blocks.vector_sink_b()
        tb.connect(src, d, snk)
        _dec.update(tb=tb, src=src, snk=snk)
    return _dec["tb"], _dec["src"], _dec["snk"]


ESCALA_LLR = 16.0   # r = LLR / ESCALA, recortado a [-1.27, 1.27] (ver calibracion)


def llr_a_soft(llr, escala=None):
    escala = ESCALA_LLR if escala is None else escala
    return np.clip(llr / escala, -1.27, 1.27)


def gr_decode_lote(llr_madre_lista, n_bytes_lista, escala=None):
    """Decodifica varios frames de una vez: cada LLR madre (tasa 1/2,
    convencion LLR>0 -> bit 1) incluye ya los PAD_BYTES de cola. Devuelve
    lista de bytes (sin la cola)."""
    tb, src, snk = _decoder()
    soft = np.concatenate([llr_a_soft(l, escala) for l in llr_madre_lista]).astype(np.float32)
    src.set_data(soft.tolist())
    tb.run()
    out = bytes(snk.data())
    snk.reset()
    # salida retrasada PAD_BYTES; cada frame ocupa n+PAD bytes en la salida
    res, p = [], PAD_BYTES
    for n in n_bytes_lista:
        res.append(out[p:p + n])
        p += n + PAD_BYTES
    return res


def bytes_a_bits(b):
    return np.unpackbits(np.frombuffer(bytes(b), np.uint8))


def bits_madre_frame(payload: bytes):
    """Bits codificados tasa 1/2 del frame + PAD_BYTES de cola (ceros)."""
    return encode_fast(bytes_a_bits(bytes(payload) + bytes(PAD_BYTES)))


# ─── Constelaciones Gray normalizadas (Es = 1) ──────────────────────────────
def _gray_pam(m_bits):
    """niveles PAM (sin normalizar) indexados por el valor de los bits (MSB primero), Gray."""
    M = 1 << m_bits
    niveles = np.zeros(M)
    for i in range(M):           # i = posicion en el eje (0..M-1)
        g = i ^ (i >> 1)          # codigo Gray de la posicion
        niveles[g] = 2 * i - M + 1
    return niveles


MODS = {"BPSK": 1, "QPSK": 2, "16QAM": 4, "64QAM": 6, "256QAM": 8}


class Constelacion:
    def __init__(self, nombre):
        self.nombre = nombre
        self.nb = MODS[nombre]
        if self.nb == 1:
            self.pam = np.array([-1.0, 1.0])
            self.norm = 1.0
            self.ejes = 1
        else:
            h = self.nb // 2
            self.pam = _gray_pam(h)
            M = 1 << self.nb
            self.norm = 1 / np.sqrt(2 * (M - 1) / 3)
            self.ejes = 2
        # para LLR: por eje y por bit, niveles con bit 0 / bit 1
        mb = self.nb if self.ejes == 1 else self.nb // 2
        self.mb = mb
        vals = np.arange(1 << mb)
        self.s0 = [self.pam[vals[((vals >> (mb - 1 - j)) & 1) == 0]] * self.norm for j in range(mb)]
        self.s1 = [self.pam[vals[((vals >> (mb - 1 - j)) & 1) == 1]] * self.norm for j in range(mb)]

    def mapear(self, bits):
        bits = np.asarray(bits, np.int64).reshape(-1, self.nb)
        pesos = 1 << np.arange(self.mb - 1, -1, -1)
        if self.ejes == 1:
            return self.pam[bits @ pesos].astype(complex)
        i = bits[:, :self.mb] @ pesos
        q = bits[:, self.mb:] @ pesos
        return (self.pam[i] + 1j * self.pam[q]) * self.norm

    def llr(self, z, w):
        """z: simbolos ecualizados; w = |H|^2/sigma^2 por simbolo (SINR).
        Max-log: LLR = w*(min_{x en S0}|z-x|^2 - min_{x en S1}|z-x|^2), >0 -> 1."""
        z = np.asarray(z)
        w = np.asarray(w) * np.ones(len(z))
        out = np.empty((len(z), self.nb))
        ejes = [z.real] if self.ejes == 1 else [z.real, z.imag]
        for e, comp in enumerate(ejes):
            for j in range(self.mb):
                d0 = np.min((comp[:, None] - self.s0[j][None, :]) ** 2, axis=1)
                d1 = np.min((comp[:, None] - self.s1[j][None, :]) ** 2, axis=1)
                out[:, e * self.mb + j] = w * (d0 - d1)
        return out.reshape(-1)


# ─── Tabla MCS ──────────────────────────────────────────────────────────────
MCS = [("BPSK", "1/2"), ("QPSK", "1/2"), ("QPSK", "3/4"), ("16QAM", "1/2"), ("16QAM", "3/4"),
       ("64QAM", "2/3"), ("64QAM", "3/4"), ("64QAM", "5/6"), ("256QAM", "3/4"), ("256QAM", "5/6")]
TASA_NUM = {"1/2": 0.5, "2/3": 2 / 3, "3/4": 0.75, "5/6": 5 / 6, "3/4_hoy": 0.75}


# ─── Entrelazador estilo 802.11 (2 permutaciones), podado ───────────────────
N_COL = 16


def perm_80211(n_cbps, n_bpsc, n_col=N_COL):
    """k (indice de bit codificado dentro del simbolo) -> j (posicion de salida)."""
    s = max(n_bpsc // 2, 1)
    k = np.arange(n_cbps)
    i = (n_cbps // n_col) * (k % n_col) + k // n_col
    j = s * (i // s) + (i + n_cbps - (n_col * i) // n_cbps) % s
    return j


_cache_perm = {}


def permutacion(n_sd, n_bpsc):
    """Permutacion para un simbolo de n_sd subportadoras de datos. Definida para
    400 subportadoras y podada (se saltan las salidas >= n_sd*n_bpsc)."""
    key = (n_sd, n_bpsc)
    if key not in _cache_perm:
        j = perm_80211(400 * n_bpsc, n_bpsc)
        j = j[j < n_sd * n_bpsc]
        _cache_perm[key] = j
    return _cache_perm[key]


def entrelazar(bits, n_sd, n_bpsc):
    j = permutacion(n_sd, n_bpsc)
    out = np.empty_like(bits)
    out[j] = bits
    return out


def desentrelazar(vals, n_sd, n_bpsc):
    j = permutacion(n_sd, n_bpsc)
    return vals[j]


# ─── Numerologia propuesta ──────────────────────────────────────────────────
FFT = 512
# v6: CP 1/4 en banco y campo (D-B rechazada). ESQ_CP=18 reproduce las corridas v2-v5 (CP 1/8).
if os.environ.get("ESQ_CP", "14") == "18":
    CP = 64
    N_SIM_SLOT = 22
    CICLO_MUESTRAS = 46 * (FFT + CP)    # 26496
else:
    CP = 128
    N_SIM_SLOT = 20
    CICLO_MUESTRAS = 26460              # 2 x 12800 + 2 x 430 = 4.306640625 ms
LSIM = FFT + CP              # 640 (576 con CP 1/8)
SLOT_MUESTRAS = N_SIM_SLOT * LSIM   # 12800 (12672)
TRAMA_FD = CICLO_MUESTRAS // 2      # 13230: trama FD = slot + 430 muestras de guarda comun
FS = 6.144e6
DC = 256
CTRL_DL = (254, 255, 257)
CTRL_UL = (252, 253, 259)
POOL_HOY = list(range(26, 254)) + list(range(258, 487))          # 457
POOL = [k for k in POOL_HOY if k not in CTRL_UL]                  # 454 (rejilla comun DL/UL)
STRIDE = 8


def pilotos(off, pool=POOL):
    return pool[off::STRIDE]


def datos(off, pool=POOL):
    ps = set(pilotos(off, pool))
    return [k for k in pool if k not in ps]


def offset(n):
    return (n - 1) % STRIDE


def valores_piloto(n_p):
    return np.where(np.arange(n_p) % 2 == 0, 1.0, -1.0)


SIMB_DATOS = list(range(2, N_SIM_SLOT))       # n = 2..19 (CP 1/4); 2..21 con ESQ_CP=18


def capacidad_slot_sc(pool=POOL):
    return sum(len(datos(offset(n), pool)) for n in SIMB_DATOS)

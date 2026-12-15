"""Trama de slot completa (cerrada 10/12/2026): preambulo Schmidl-Cox,
cabecera PHY, control in-band alineado al slot, datos y ecualizacion por
pilotos. Especificacion: README.md S5.2 y S5.4,
claudedocs/arquitectura_enlace_datos.md S2.1. Las constantes de estructura
(indices, offsets de pilotos, simbolos del slot) viven en
`fase2_integracion_por_pares/prueba10_ofdm_tx/ofdm_symbol.py`; este modulo
solo las usa.

Slot = 20 simbolos OFDM, n = 0..19:
  n = 0      preambulo: BPSK PN (PRBS-9) en las subportadoras PARES del rango
             ocupado (26..486, sin el DC), x sqrt(2); las impares en 0. En el
             tiempo da dos mitades identicas (Schmidl-Cox). Secuencia distinta
             por direccion: DL (Gateway) y UL (Cliente), para que un nodo no
             se sincronice con su propio preambulo.
  n = 1      cabecera PHY (ver `codificar_cabecera`), BPSK, offset de pilotos 0.
  n = 2..19  datos (frames MAC enteros, cada uno con su FEC), BPSK en esta
             implementacion de referencia.
  Control:   mensaje de 32 bits + 1 de relleno en n = 1..11, referencia
             conocida en n = 12..19 (SDR/inband_control.py).
  Pilotos:   offset = (n - 1) % 8 en n = 1..19.
"""
import os
import struct
import sys

import numpy as np

_AQUI = os.path.dirname(os.path.abspath(__file__))
_PRUEBAS = '/home/victors/Desktop/VRI/TVWS/TRANSMISION/pruebas'
_RAIZ = os.path.abspath(os.path.join(_PRUEBAS, "..", ".."))
for _p in (
    os.path.join(_PRUEBAS, "fase1_unitarias", "prueba04_mac_encap_decap"),
    os.path.join(_PRUEBAS, "fase1_unitarias", "prueba05_fec_roundtrip"),
    os.path.join(_PRUEBAS, "fase2_integracion_por_pares", "prueba10_ofdm_tx"),
    _RAIZ,
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from ccsds_fec import codificar, decodificar  # noqa: E402
from mac_frame import crc16_ccitt  # noqa: E402
from ofdm_symbol import (  # noqa: E402
    CONTROL_IDX,
    CP_LEN,
    DATOS_IDX_POR_OFFSET,
    DC_IDX,
    FFT_LEN,
    GUARDA_INF,
    GUARDA_SUP,
    N_SIMBOLOS_SLOT,
    PILOTOS_POR_OFFSET,
    SIMBOLO_CABECERA,
    SIMBOLOS_DATOS,
    SIMBOLOS_MENSAJE_CONTROL,
    SIMBOLOS_REFERENCIA_CONTROL,
    armar_simbolo_ofdm,
    ifft_mas_cp,
    offset_piloto_slot,
)
from SDR.inband_control import (  # noqa: E402
    AMPLITUD_CONTROL,
    InbandControlRx,
    InbandControlTx,
    InbandSymbolBuffer,
)

LARGO_SIMBOLO = FFT_LEN + CP_LEN  # 640
DIRECCIONES = ("DL", "UL")
_SEMILLA_PN = {"DL": 0x1FF, "UL": 0x0A5}   # estados iniciales del PRBS-9

# Subportadoras pares del rango ocupado (26..486), sin el DC
IDX_PREAMBULO = [k for k in range(GUARDA_INF.stop, GUARDA_SUP.start)
                 if k % 2 == 0 and k != DC_IDX and k not in (252,253,254,255,257,259)]


def prbs9(n: int, semilla: int) -> list:
    """PRBS-9 (x^9 + x^5 + 1), salida 0/1. Portable a C++/GNU Radio."""
    estado = semilla & 0x1FF
    if estado == 0:
        raise ValueError("semilla del PRBS-9 no puede ser 0")
    salida = []
    for _ in range(n):
        bit = ((estado >> 8) ^ (estado >> 4)) & 1
        salida.append(estado & 1)
        estado = ((estado << 1) | bit) & 0x1FF
    return salida


def simbolo_preambulo(direccion: str) -> np.ndarray:
    """Vector de frecuencia (512, convencion centrada) del preambulo."""
    if direccion not in DIRECCIONES:
        raise ValueError(f"direccion debe ser una de {DIRECCIONES}")
    bits = prbs9(len(IDX_PREAMBULO), _SEMILLA_PN[direccion])
    v = np.zeros(FFT_LEN, dtype=complex)
    for k, b in zip(IDX_PREAMBULO, bits):
        v[k] = np.sqrt(2) * (1.0 if b else -1.0)
    return v


# ── Cabecera PHY ─────────────────────────────────────────────────────────────
# 9 bytes: [Mod 2 | Tasa 1 | N_frames 3 | L1 12 | L2 12 | L3 12 | L4 12 |
#           Reservado 2] (56 bits, MSB primero) + CRC-16/CCITT-FALSE (2 B).
# N_frames = 0..4; 0 = slot solo de control (sin trafico, el Gateway igual
# envia sus repeticiones de A/D). FEC CCSDS K=7 tasa 1/2 (208 bits
# codificados) repetidos ciclicamente sobre las 399 subportadoras de datos del
# offset 0 (191 bits con 2 copias y 17 con 1); el RX promedia las copias.
MAX_FRAMES_POR_SLOT = 4
BYTES_CABECERA = 9
MOD_BPSK, MOD_QPSK, MOD_16QAM = 0, 1, 2


def codificar_cabecera(mod: int, tasa_34: int, largos: list) -> bytes:
    if mod not in (MOD_BPSK, MOD_QPSK, MOD_16QAM) or tasa_34 not in (0, 1):
        raise ValueError("mod 0-2, tasa_34 0/1")
    if not 0 <= len(largos) <= MAX_FRAMES_POR_SLOT or any(not 1 <= L <= 4095 for L in largos):
        raise ValueError("0 a 4 frames por slot, cada uno de 1 a 4095 bytes")
    ls = list(largos) + [0] * (MAX_FRAMES_POR_SLOT - len(largos))
    v = (mod << 54) | (tasa_34 << 53) | (len(largos) << 50)
    for i, L in enumerate(ls):
        v |= L << (38 - 12 * i)
    cuerpo = v.to_bytes(7, "big")
    return cuerpo + struct.pack("!H", crc16_ccitt(cuerpo))


def decodificar_cabecera(datos: bytes):
    """-> dict, o None si el CRC no valida o los campos no son coherentes
    (mod 3, N_frames > 4, largo 0 en un frame usado, largo no nulo en uno
    no usado, o frames que no caben en el slot)."""
    cuerpo, crc = datos[:7], struct.unpack("!H", datos[7:9])[0]
    if crc16_ccitt(cuerpo) != crc:
        return None
    v = int.from_bytes(cuerpo, "big")
    mod, tasa, n = (v >> 54) & 0x3, (v >> 53) & 1, (v >> 50) & 0x7
    todos = [(v >> (38 - 12 * i)) & 0xFFF for i in range(MAX_FRAMES_POR_SLOT)]
    if mod > MOD_16QAM or n > MAX_FRAMES_POR_SLOT:
        return None
    largos = todos[:n]
    if any(L == 0 for L in largos) or any(L != 0 for L in todos[n:]):
        return None
    if mod == MOD_BPSK and tasa == 0 and \
            sum(16 * (L + 4) for L in largos) > capacidad_datos_slot_bpsk12():
        return None
    return {"mod": mod, "tasa_34": tasa, "largos": largos}


def _bits_a_bpsk(bits):
    return [1.0 if b else -1.0 for b in bits]


def capacidad_datos_slot_bpsk12() -> int:
    """Bits codificados que caben en n = 2..19 con BPSK (uno por subportadora)."""
    return sum(len(DATOS_IDX_POR_OFFSET[offset_piloto_slot(n)]) for n in SIMBOLOS_DATOS)


# ── TX ───────────────────────────────────────────────────────────────────────

def armar_slot(direccion: str, frames_mac: list, word_control, mod: int = MOD_BPSK, tasa_34: int = 0) -> list:
    """-> lista de 20 vectores de frecuencia (n = 0..19). Esta implementacion
    de referencia modula datos solo en BPSK 1/2 (el unico modo cableado de
    punta a punta hoy, Prueba 15); la cabecera ya declara cualquier modo."""
    if mod != MOD_BPSK or tasa_34 != 0:
        raise NotImplementedError("referencia: solo BPSK 1/2 en datos")
    cabecera = codificar_cabecera(mod, tasa_34, [len(f) for f in frames_mac])
    cod_cab = codificar(cabecera)
    n_cab = len(DATOS_IDX_POR_OFFSET[offset_piloto_slot(SIMBOLO_CABECERA)])
    cab_rep = [cod_cab[i % len(cod_cab)] for i in range(n_cab)]

    datos = []
    for f in frames_mac:
        datos += codificar(f)
    if len(datos) > capacidad_datos_slot_bpsk12():
        raise ValueError(f"{len(datos)} bits codificados no caben en el slot "
                         f"({capacidad_datos_slot_bpsk12()})")

    vectores = [simbolo_preambulo(direccion)]
    puntero = 0
    for n in range(1, N_SIMBOLOS_SLOT):
        off = offset_piloto_slot(n)
        if n == SIMBOLO_CABECERA:
            simbolos = _bits_a_bpsk(cab_rep)
        else:
            cap = len(DATOS_IDX_POR_OFFSET[off])
            simbolos = _bits_a_bpsk(datos[puntero:puntero + cap])
            puntero += cap
        v = armar_simbolo_ofdm(simbolos, (1, 1, 1), indice_simbolo=off)
        idx_msg = n - 1   # 0..10 mensaje, 11..18 referencia
        InbandControlTx.inject(v, word_control, idx_msg)
        vectores.append(v)
    return vectores


def slot_a_tiempo(vectores: list) -> np.ndarray:
    return np.concatenate([ifft_mas_cp(v) for v in vectores])


# ── RX ───────────────────────────────────────────────────────────────────────

def _preambulo_tiempo(direccion: str) -> np.ndarray:
    return ifft_mas_cp(simbolo_preambulo(direccion))[CP_LEN:]


MAX_CANDIDATOS = 8


def sincronizar(r: np.ndarray, direccion_esperada: str, umbral_sc: float = 0.6, umbral_xc: float = 0.5):
    """Schmidl-Cox (deteccion y CFO fraccional) + correlacion cruzada con el
    preambulo de la direccion esperada (temporizacion fina y validacion).

    Se resta la media del buffer (fuga DC) y se prueban hasta MAX_CANDIDATOS
    maximos de la metrica, separados al menos un simbolo: un preambulo de la
    direccion contraria mas fuerte (p. ej. el propio, acoplado) no tapa al
    esperado.

    Devuelve (inicio_util_preambulo, cfo_subportadoras) o None si no hay un
    preambulo de esa direccion. inicio_util = indice de la primera muestra
    de la parte util (sin CP) del simbolo n = 0.
    """
    L = FFT_LEN // 2
    n = len(r) - 2 * L
    if n <= 0:
        return None
    r = r - np.mean(r)
    prod = np.conj(r[:-L]) * r[L:]
    P = np.convolve(prod, np.ones(L), "valid")[:n]
    # Normalizada con la energia de AMBAS mitades: M <= 1 (Cauchy-Schwarz).
    # La forma clasica |P|^2 / R2^2 se dispara en los bordes de la senal.
    e = np.abs(r) ** 2
    R1 = np.convolve(e[:-L], np.ones(L), "valid")[:n]
    R2 = np.convolve(e[L:], np.ones(L), "valid")[:n]
    M = np.abs(P) ** 2 / np.maximum(R1 * R2, 1e-30)
    ref = _preambulo_tiempo(direccion_esperada)
    nref = np.linalg.norm(ref)
    t = np.arange(len(r))
    M_rest = M.copy()
    for _ in range(MAX_CANDIDATOS):
        d = int(np.argmax(M_rest))
        if M_rest[d] < umbral_sc:
            return None
        M_rest[max(0, d - LARGO_SIMBOLO):d + LARGO_SIMBOLO] = 0
        eps = float(np.angle(P[d]) / np.pi)      # CFO en unidades de subportadora
        rc = r * np.exp(-2j * np.pi * eps * t / FFT_LEN)
        ini = max(0, d - CP_LEN - 16)
        fin = min(len(rc) - FFT_LEN, d + CP_LEN + 16)
        mejor, pos = 0.0, None
        for k in range(ini, fin + 1):
            seg = rc[k:k + FFT_LEN]
            c = abs(np.vdot(ref, seg)) / (nref * max(np.linalg.norm(seg), 1e-12))
            if c > mejor:
                mejor, pos = c, k
        if pos is not None and mejor >= umbral_xc:
            return pos, eps
    return None


def _estimar_canal(Y: np.ndarray, n: int) -> np.ndarray:
    """LS en los pilotos del simbolo n (y en la referencia de control en
    n = 12..19), interpolacion lineal en frecuencia (parte real e imaginaria)."""
    off = offset_piloto_slot(n)
    idx = list(PILOTOS_POR_OFFSET[off])
    val = [1.0 if i % 2 == 0 else -1.0 for i in range(len(idx))]
    if n in SIMBOLOS_REFERENCIA_CONTROL:
        idx += list(CONTROL_IDX)
        val += [AMPLITUD_CONTROL] * len(CONTROL_IDX)
    orden = np.argsort(idx)
    idx = np.array(idx)[orden]
    H_p = Y[idx] / np.array(val)[orden]
    k = np.arange(FFT_LEN)
    return np.interp(k, idx, H_p.real) + 1j * np.interp(k, idx, H_p.imag)


def errores_piloto_loo(Y: np.ndarray, n: int) -> np.ndarray:
    """Error de cada piloto del simbolo n ecualizado con el canal interpolado
    de sus 4 vecinos (a -16, -8, +8 y +16 subportadoras; Lagrange cubico en
    el punto medio, pesos -1/6, 2/3, 2/3, -1/6), sin usar su propio valor.
    Con la ecualizacion LS que pasa por los pilotos, |y_p - p| seria 0; por
    eso el SNR se mide asi (README S7.3)."""
    off = offset_piloto_slot(n)
    idx = np.array(PILOTOS_POR_OFFSET[off])
    p = np.array([1.0 if i % 2 == 0 else -1.0 for i in range(len(idx))])
    H = Y[idx] / p
    # Solo pilotos con 2 vecinos a cada lado a paso 8 (el peine se abre a 12
    # junto al campo de control: esos se excluyen)
    sel = [i for i in range(2, len(idx) - 2)
           if np.array_equal(np.diff(idx[i - 2:i + 3]), [8, 8, 8, 8])]
    sel = np.array(sel, dtype=int)
    H_loo = (-H[sel - 2] + 4 * H[sel - 1] + 4 * H[sel + 1] - H[sel + 2]) / 6
    return Y[idx[sel]] / H_loo - p[sel]


# Varianza del error = ruido x (1 + suma de pesos^2) = 1 + 2(4/9 + 1/36) = 1.944
FACTOR_LOO = 1 + 2 * (4 / 9 + 1 / 36)


def snr_pilotos_db(errores: np.ndarray) -> float:
    return float(10 * np.log10(FACTOR_LOO / np.mean(np.abs(errores) ** 2)))


def demodular_slot(r: np.ndarray, direccion_esperada: str):
    """Recibe muestras que contienen un slot completo. Devuelve dict con
    cabecera, palabra de control (o None), frames MAC y diagnostico; o None
    si no se detecta el preambulo de la direccion esperada."""
    sync = sincronizar(r, direccion_esperada)
    if sync is None:
        return None
    pos, eps = sync
    t = np.arange(len(r))
    rc = (r - np.mean(r)) * np.exp(-2j * np.pi * eps * t / FFT_LEN)
    inicio_slot = pos - CP_LEN
    # n = 0 no se demodula: basta con que n = 1..19 esten en el buffer (en
    # la practica, el buffer puede empezar dentro del CP del preambulo; si
    # empieza en su parte util, sincronizar() devuelve None)
    if inicio_slot + LARGO_SIMBOLO < 0 or inicio_slot + N_SIMBOLOS_SLOT * LARGO_SIMBOLO > len(rc):
        return None

    buf = InbandSymbolBuffer()
    buf.reset()
    soft_cab = None
    soft_datos = []
    errores = []
    for n in range(1, N_SIMBOLOS_SLOT):
        a = inicio_slot + n * LARGO_SIMBOLO + CP_LEN
        Y = np.fft.fftshift(np.fft.fft(rc[a:a + FFT_LEN]))
        H = _estimar_canal(Y, n)
        Z = Y / H
        off = offset_piloto_slot(n)
        didx = DATOS_IDX_POR_OFFSET[off]
        if n in SIMBOLOS_MENSAJE_CONTROL:
            buf.push(*InbandControlRx.extract(Z))
        if n == SIMBOLO_CABECERA:
            soft_cab = Z[didx].real
        else:
            soft_datos.extend(Z[didx].real)
        errores.append(errores_piloto_loo(Y, n))
    word = buf.flush()

    cod_len = len(codificar(bytes(BYTES_CABECERA)))
    acum = np.zeros(cod_len)
    cuenta = np.zeros(cod_len)
    for i, s in enumerate(soft_cab):
        acum[i % cod_len] += s
        cuenta[i % cod_len] += 1
    cab = decodificar_cabecera(decodificar(list(acum / cuenta), BYTES_CABECERA))
    frames = []
    if cab is not None:
        p = 0
        for L in cab["largos"]:
            nb = len(codificar(bytes(L)))
            frames.append(decodificar(soft_datos[p:p + nb], L))
            p += nb
    snr_db = snr_pilotos_db(np.concatenate(errores))
    return {"cabecera": cab, "control": word, "frames": frames,
            "cfo_subportadoras": eps, "inicio_slot": inicio_slot, "snr_db": snr_db}

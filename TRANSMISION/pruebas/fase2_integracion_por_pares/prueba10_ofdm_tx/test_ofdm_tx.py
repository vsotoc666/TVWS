#!/usr/bin/env python3
"""Prueba 10 - Fase 2: TX completo hasta antes del SDR (incluye IFFT+CP).

Criterio del plan: estructura del simbolo OFDM correcta -- guardas en
cero, subportadoras de control en su indice, CP de longitud correcta.

Encadena la salida de la Prueba 9 (simbolos BPSK ya moduladados, via
MAC->FEC->MOD) con el Carrier Allocator + IFFT + CP de esta prueba.

Requiere el venv ~/envs/SDR (numpy + la cadena de la Prueba 9). No
requiere tun0 ni sudo.

Uso:
    ~/envs/SDR/bin/python test_ofdm_tx.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from ofdm_symbol import (
    AMPLITUD_CONTROL,
    CAMPO_CONTROL,
    CONTROL_EVITADA,
    CONTROL_IDX,
    CP_LEN,
    DATOS_IDX,
    DATOS_IDX_POR_OFFSET,
    DC_IDX,
    FFT_LEN,
    GUARDA_INF,
    GUARDA_SUP,
    N_DATOS_POR_SIMBOLO_POR_OFFSET,
    PILOTO_STRIDE,
    PILOTOS_POR_OFFSET,
    armar_simbolo_ofdm,
    dividir_en_simbolos_ofdm,
    ifft_mas_cp,
    quitar_cp_y_fft,
)

_PRUEBA09 = os.path.join(os.path.dirname(__file__), "..", "prueba09_mac_fec_mod_stream")
sys.path.insert(0, os.path.abspath(_PRUEBA09))
from cadena import payload_a_simbolos  # noqa: E402
from flowgraph_prueba09 import PAQUETE_PRUEBA3  # noqa: E402

BITS_CONTROL = (1, 0, 1)  # placeholder fijo -- InbandControlTX no esta implementado todavia


def _check(nombre, condicion):
    estado = "OK" if condicion else "FALLO"
    print(f"[{estado}] {nombre}")
    return condicion


def test_guardas_en_cero(simbolos_freq):
    ok = True
    for i, vec in enumerate(simbolos_freq):
        for idx in list(GUARDA_INF) + list(GUARDA_SUP):
            ok = ok and vec[idx] == 0j
    return _check(
        f"guardas (indices 0-25 y 487-511) en cero en los {len(simbolos_freq)} simbolos OFDM",
        ok,
    )


def test_control_en_indice_correcto(simbolos_freq):
    esperado = {idx: (AMPLITUD_CONTROL if bit else -AMPLITUD_CONTROL) for idx, bit in zip(CONTROL_IDX, BITS_CONTROL)}
    esperado[CONTROL_EVITADA] = 0.0
    ok = True
    for vec in simbolos_freq:
        for idx in CAMPO_CONTROL:
            ok = ok and vec[idx] == esperado[idx]
    return _check(
        f"subportadoras de control (#254/#255/#257=BPSK +3 dB del mensaje, DC #{CONTROL_EVITADA}=0) en su indice",
        ok,
    )


def test_dc_es_indice_256():
    """El indice 256 del vector centrado es la frecuencia 0: un 1 ahi da una
    senal constante en el tiempo; un 1 en el #255 no (hallazgo 10/12/2026)."""
    v = np.zeros(FFT_LEN, dtype=complex)
    v[DC_IDX] = 1.0
    t = ifft_mas_cp(v)[CP_LEN:]
    v2 = np.zeros(FFT_LEN, dtype=complex)
    v2[255] = 1.0
    t2 = ifft_mas_cp(v2)[CP_LEN:]
    return _check(
        "el DC del vector centrado es el indice 256 (y no el 255)",
        np.allclose(t, t[0]) and abs(t2.mean()) < 1e-12 and DC_IDX == 256,
    )


def test_datos_no_tocan_guardas_ni_control(simbolos_freq, simbolos_esperados):
    """Los simbolos de datos deben caer EXACTO en DATOS_IDX_POR_OFFSET del
    offset de cada simbolo (indice_simbolo % 8), ni uno mas ni uno menos,
    sin pisar guardas, control ni las posiciones piloto de ese offset."""
    ok = True
    puntero = 0
    for indice_simbolo, vec in enumerate(simbolos_freq):
        offset = indice_simbolo % PILOTO_STRIDE
        datos_idx = DATOS_IDX_POR_OFFSET[offset]
        n_datos = len(datos_idx)
        chunk = simbolos_esperados[puntero:puntero + n_datos]
        for pos, idx in enumerate(datos_idx):
            esperado = chunk[pos] if pos < len(chunk) else 0j
            ok = ok and vec[idx] == esperado
        puntero += n_datos
    return _check(
        "simbolos de datos ubicados exacto en los slots de datos por-offset (sin pisar guardas/control/pilotos)",
        ok,
    )


def test_pilotos_en_posiciones_correctas(offsets_a_probar=(0, 1, 3, 7)):
    """Para varios offsets del ciclo de 8, arma un simbolo OFDM sintetico
    (datos = ceros, para no confundir con pilotos) y verifica que las
    posiciones piloto de PILOTOS_POR_OFFSET[offset] contengan valores
    BPSK (+-1.0), no cero ni el patron de otro offset."""
    ok = True
    for offset in offsets_a_probar:
        n_datos = N_DATOS_POR_SIMBOLO_POR_OFFSET[offset]
        vec = armar_simbolo_ofdm([0j] * n_datos, (1, 0, 1), indice_simbolo=offset)
        pilotos_idx = PILOTOS_POR_OFFSET[offset]
        for idx in pilotos_idx:
            ok = ok and vec[idx] in (1.0 + 0j, -1.0 + 0j)
        # las posiciones piloto de otro offset NO deben coincidir 1:1 con este
        otro_offset = (offset + 1) % PILOTO_STRIDE
        ok = ok and set(pilotos_idx) != set(PILOTOS_POR_OFFSET[otro_offset])
    return _check(
        f"posiciones piloto correctas (valores BPSK) para offsets {offsets_a_probar}",
        ok,
    )


def test_valores_piloto_alternan():
    """Los valores piloto dentro de un mismo simbolo deben alternar
    +1.0/-1.0 empezando en +1.0, en el orden ascendente de indice FFT."""
    ok = True
    for offset in range(PILOTO_STRIDE):
        n_datos = N_DATOS_POR_SIMBOLO_POR_OFFSET[offset]
        vec = armar_simbolo_ofdm([0j] * n_datos, (1, 0, 1), indice_simbolo=offset)
        pilotos_idx = PILOTOS_POR_OFFSET[offset]
        for pos, idx in enumerate(pilotos_idx):
            esperado = 1.0 if pos % 2 == 0 else -1.0
            ok = ok and vec[idx] == esperado
    return _check(
        "valores piloto BPSK alternan +1.0/-1.0 empezando en +1.0, en todos los offsets",
        ok,
    )


def test_pilotos_mas_datos_suman_457():
    """Para cada offset del ciclo de 8, pilotos + datos deben cubrir
    exactamente el pool de 457 posiciones, sin solape ni faltantes."""
    ok = True
    for offset in range(PILOTO_STRIDE):
        pilotos = set(PILOTOS_POR_OFFSET[offset])
        datos = set(DATOS_IDX_POR_OFFSET[offset])
        ok = ok and len(pilotos & datos) == 0
        ok = ok and (pilotos | datos) == set(DATOS_IDX)
        ok = ok and (len(pilotos) + len(datos)) == 457
    return _check(
        "pilotos + datos suman exactamente 457 (pool completo, sin solape) en los 8 offsets",
        ok,
    )


def test_longitud_simbolo_y_cp(simbolos_tiempo):
    ok = all(len(s) == FFT_LEN + CP_LEN for s in simbolos_tiempo)
    return _check(f"cada simbolo OFDM con CP mide {FFT_LEN}+{CP_LEN}={FFT_LEN + CP_LEN} muestras", ok)


def test_cp_es_copia_de_la_cola(simbolos_tiempo):
    """El prefijo ciclico, por definicion, es una copia exacta de las
    ultimas CP_LEN muestras del simbolo IFFT -- no basta con que mida
    128 muestras, tienen que ser las correctas."""
    ok = True
    for s in simbolos_tiempo:
        cp = s[:CP_LEN]
        cola = s[CP_LEN:][-CP_LEN:]
        ok = ok and np.allclose(cp, cola)
    return _check("el CP es copia exacta de la cola del simbolo IFFT (no solo la longitud)", ok)


def test_round_trip_quitar_cp_y_fft(simbolos_tiempo, simbolos_freq):
    ok = True
    for s_tiempo, s_freq in zip(simbolos_tiempo, simbolos_freq):
        recuperado = quitar_cp_y_fft(s_tiempo)
        ok = ok and np.allclose(recuperado, s_freq, atol=1e-9)
    return _check("round-trip (quitar CP + FFT) recupera el vector de frecuencia original", ok)


def main():
    _, _, simbolos_bpsk = payload_a_simbolos(PAQUETE_PRUEBA3, seq_num=9, frag_flags=0)
    print(f"[prueba10] {len(simbolos_bpsk)} simbolos BPSK de entrada (Prueba 9)")

    simbolos_freq = dividir_en_simbolos_ofdm(simbolos_bpsk, BITS_CONTROL)
    capacidades = ", ".join(f"offset{off}={N_DATOS_POR_SIMBOLO_POR_OFFSET[off]}" for off in range(PILOTO_STRIDE))
    print(f"[prueba10] repartidos en {len(simbolos_freq)} simbolos OFDM (datos por-offset: {capacidades})")

    simbolos_tiempo = [ifft_mas_cp(v) for v in simbolos_freq]

    resultados = [
        test_guardas_en_cero(simbolos_freq),
        test_control_en_indice_correcto(simbolos_freq),
        test_dc_es_indice_256(),
        test_datos_no_tocan_guardas_ni_control(simbolos_freq, simbolos_bpsk),
        test_longitud_simbolo_y_cp(simbolos_tiempo),
        test_cp_es_copia_de_la_cola(simbolos_tiempo),
        test_round_trip_quitar_cp_y_fft(simbolos_tiempo, simbolos_freq),
        test_pilotos_en_posiciones_correctas(),
        test_valores_piloto_alternan(),
        test_pilotos_mas_datos_suman_457(),
    ]

    total = len(resultados)
    aprobadas = sum(resultados)
    print(f"\n{aprobadas}/{total} casos aprobados")
    sys.exit(0 if aprobadas == total else 1)


if __name__ == "__main__":
    main()

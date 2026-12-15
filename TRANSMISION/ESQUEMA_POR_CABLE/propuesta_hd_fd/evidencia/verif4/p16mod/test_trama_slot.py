#!/usr/bin/env python3
"""Prueba 16 - Fase 3: trama de slot completa sobre canal sintetico.

Criterio: con CFO, multitrayecto dentro del CP, retardo desconocido y ruido
blanco, el receptor (a) detecta el preambulo de la direccion correcta y
rechaza el de la contraria, (b) estima el CFO, (c) decodifica la cabecera
PHY, (d) recupera la palabra de control alineada al slot y (e) recupera los
frames MAC bit a bit tras ecualizar con los pilotos. Ademas verifica la
estructura del slot (DC nulo, control en #254/#255/#257, referencia en
n = 12..19, preambulo con dos mitades identicas).

Uso:
    ~/envs/SDR/bin/python test_trama_slot.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from trama_slot import (  # noqa: E402
    CP_LEN, FFT_LEN, LARGO_SIMBOLO, N_SIMBOLOS_SLOT, armar_slot, capacidad_datos_slot_bpsk12,
    codificar_cabecera, decodificar_cabecera, demodular_slot, simbolo_preambulo, slot_a_tiempo,
    crc16_ccitt,
)
import struct  # noqa: E402
from ofdm_symbol import AMPLITUD_CONTROL, CONTROL_IDX, DC_IDX, ifft_mas_cp  # noqa: E402
from mac_frame import MOD_BPSK, decapsular, encapsular  # noqa: E402
from SDR.inband_control import InbandPacketBuilder  # noqa: E402


def _check(nombre, cond):
    print(f"[{'OK' if cond else 'FALLO'}] {nombre}")
    return bool(cond)


def _canal(x, rng, cfo_sub=0.08, snr_db=20.0, retardo=700, taps=((0, 1.0), (9, 0.35 * np.exp(1j * 1.1)))):
    """Retardo + multitrayecto (dentro del CP) + CFO + ruido blanco."""
    h = np.zeros(max(d for d, _ in taps) + 1, complex)
    for d, a in taps:
        h[d] = a
    y = np.convolve(x, h)
    y = np.concatenate([np.zeros(retardo, complex), y, np.zeros(400, complex)])
    t = np.arange(len(y))
    y = y * np.exp(2j * np.pi * cfo_sub * t / FFT_LEN) * np.exp(1j * 0.7)
    p = np.mean(np.abs(x) ** 2)
    ruido = np.sqrt(p / 10 ** (snr_db / 10) / 2) * (rng.standard_normal(len(y)) + 1j * rng.standard_normal(len(y)))
    return y + ruido


def main():
    rng = np.random.default_rng(16)
    frames = [encapsular(bytes(rng.integers(0, 256, 120, dtype=np.uint8)), 3, 0, MOD_BPSK),
              encapsular(bytes(rng.integers(0, 256, 60, dtype=np.uint8)), 4, 0, MOD_BPSK)]
    word = InbandPacketBuilder.build_format_a_canal(33, 21)
    vect = armar_slot("DL", frames, word)
    res = []

    res.append(_check("slot de 20 simbolos, 12 800 muestras",
                      len(vect) == N_SIMBOLOS_SLOT and len(slot_a_tiempo(vect)) == N_SIMBOLOS_SLOT * LARGO_SIMBOLO))
    res.append(_check("DC (#256) nulo en los 20 simbolos", all(v[DC_IDX] == 0 for v in vect)))
    ref_ok = all(all(vect[n][k] == AMPLITUD_CONTROL for k in CONTROL_IDX) for n in range(12, 20))
    res.append(_check("referencia de control (+3 dB) en n = 12..19", ref_ok))
    pre_t = ifft_mas_cp(simbolo_preambulo("DL"))[CP_LEN:]
    res.append(_check("preambulo: dos mitades identicas en el tiempo",
                      np.allclose(pre_t[:FFT_LEN // 2], pre_t[FFT_LEN // 2:])))
    cab = codificar_cabecera(0, 0, [len(f) for f in frames])
    res.append(_check("cabecera PHY: 9 bytes, round-trip con CRC",
                      len(cab) == 9 and decodificar_cabecera(cab)["largos"] == [len(f) for f in frames]))
    res.append(_check(f"capacidad de datos BPSK 1/2 del slot = 7198 bits codificados ({capacidad_datos_slot_bpsk12()})",
                      capacidad_datos_slot_bpsk12() == 7198))

    x = slot_a_tiempo(vect)
    y = _canal(x, rng)
    out = demodular_slot(y, "DL")
    res.append(_check("preambulo DL detectado", out is not None))
    if out is not None:
        res.append(_check(f"CFO estimado {out['cfo_subportadoras']:.3f} ~ 0.08 subportadoras",
                          abs(out["cfo_subportadoras"] - 0.08) < 0.01))
        res.append(_check("cabecera PHY decodificada", out["cabecera"] is not None and out["cabecera"]["largos"] == [len(f) for f in frames]))
        res.append(_check("palabra de control recuperada (alineada al slot)", out["control"] == word))
        ok = len(out["frames"]) == 2
        for a, b in zip(out["frames"], frames):
            ok = ok and a == b
        res.append(_check("2 frames MAC bit a bit tras ecualizar", ok))
        # SNR teorico por subportadora: |H|^2 medio / varianza del ruido por bin
        sigma2 = np.mean(np.abs(x) ** 2) / 10 ** (20.0 / 10)
        teorico = 10 * np.log10((1 + 0.35 ** 2) / (FFT_LEN * sigma2))
        res.append(_check(f"SNR por pilotos (dejar uno afuera) {out['snr_db']:.1f} dB ~ teorico {teorico:.1f} dB",
                          abs(out["snr_db"] - teorico) < 1.5))
        res.append(_check("CRC MAC valido en ambos frames", ok and all(decapsular(f) for f in out["frames"])))
    # SNR por pilotos en canal plano, a 3 SNR
    for snr in (10.0, 20.0, 30.0):
        yp = _canal(x, rng, snr_db=snr, taps=((0, 1.0),))
        o = demodular_slot(yp, "DL")
        sig2 = np.mean(np.abs(x) ** 2) / 10 ** (snr / 10)
        teo = 10 * np.log10(1 / (FFT_LEN * sig2))
        res.append(_check(f"canal plano, SNR {snr:.0f} dB: por pilotos {o['snr_db']:.1f} dB ~ teorico {teo:.1f} dB",
                          o is not None and abs(o["snr_db"] - teo) < 1.0))
    res.append(_check("un receptor que espera UL no se sincroniza con un preambulo DL",
                      demodular_slot(y, "UL") is None))
    res.append(_check("ruido puro: no hay deteccion de preambulo",
                      demodular_slot(0.1 * (rng.standard_normal(30000) + 1j * rng.standard_normal(30000)), "DL") is None))

    # Slot solo de control (sin trafico): el Formato A igual viaja
    xc = slot_a_tiempo(armar_slot("DL", [], word))
    oc = demodular_slot(_canal(xc, rng), "DL")
    res.append(_check("slot solo de control (N_frames = 0): cabecera y Formato A recuperados",
                      oc is not None and oc["cabecera"] is not None and oc["cabecera"]["largos"] == []
                      and oc["control"] == word))

    # Preambulo UL fuerte (x1.5) seguido del DL esperado, en el mismo buffer
    xu = slot_a_tiempo(armar_slot("UL", frames[1:], None))
    mezcla = np.concatenate([1.5 * xu, np.zeros(200, complex), x])
    om = demodular_slot(_canal(mezcla, rng, retardo=50), "DL")
    res.append(_check("UL fuerte + DL en el mismo buffer: se sincroniza con el DL",
                      om is not None and om["control"] == word and om["frames"] == frames))

    # Fuga DC del mismo nivel que la senal y CFO cerca del limite
    p_sig = np.sqrt(np.mean(np.abs(x) ** 2))
    od = demodular_slot(_canal(x, rng) + p_sig, "DL")
    res.append(_check("fuga DC a 0 dB relativo: detecta y recupera los frames",
                      od is not None and od["frames"] == frames))
    ok_cfo = True
    for cfo in (-0.45, 0.45):
        o = demodular_slot(_canal(x, rng, cfo_sub=cfo), "DL")
        ok_cfo = ok_cfo and o is not None and abs(o["cfo_subportadoras"] - cfo) < 0.01 and o["frames"] == frames
    res.append(_check("CFO de +-0.45 subportadoras estimado y corregido", ok_cfo))

    # Buffer que empieza a mitad del CP del preambulo
    om2 = demodular_slot(_canal(x, rng, retardo=0)[60:], "DL")
    res.append(_check("buffer que empieza a mitad del CP del preambulo: se demodula",
                      om2 is not None and om2["frames"] == frames))

    # Cabecera a SNR baja (5 dB por muestra, canal plano)
    o5 = demodular_slot(_canal(x, rng, snr_db=5.0, taps=((0, 1.0),)), "DL")
    res.append(_check("cabecera PHY a SNR de 5 dB decodificada",
                      o5 is not None and o5["cabecera"] is not None))

    # Cabeceras invalidas con CRC correcto: el RX las descarta
    def _con_crc(v):
        cuerpo = v.to_bytes(7, "big")
        return cuerpo + struct.pack("!H", crc16_ccitt(cuerpo))
    mod3 = _con_crc((3 << 54) | (1 << 50) | (100 << 38))
    largo0 = _con_crc((1 << 50))
    sobra = _con_crc((1 << 50) | (100 << 38) | (100 << 26))
    grande = _con_crc((1 << 50) | (4000 << 38))
    res.append(_check("cabeceras invalidas (mod 3, largo 0, largo de mas, no cabe) rechazadas",
                      all(decodificar_cabecera(c) is None for c in (mod3, largo0, sobra, grande))))

    total, ok = len(res), sum(res)
    print(f"\n{ok}/{total} casos aprobados")
    return 0 if ok == total else 1


if __name__ == "__main__":
    sys.exit(main())

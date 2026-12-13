"""
SDR/test_inband_control.py
==========================
Pruebas unitarias para validar la lógica del canal de control In-Band.
Para ejecutar: python3 -m unittest SDR/test_inband_control.py
"""

import unittest
import numpy as np
from SDR.inband_control import (
    crc16, 
    InbandPacketBuilder, 
    InbandSymbolBuffer, 
    InbandControlTx,
    InbandControlRx,
    ConfirmadorControl,
    PlanificadorControl,
    campos,
    CONTROL_IDX,
    AMPLITUD_CONTROL,
)

class TestInbandControl(unittest.TestCase):

    def test_crc16(self):
        # Prueba básica para verificar que el CRC funciona
        data = b"TVWS"
        crc = crc16(data)
        self.assertTrue(isinstance(crc, int))
        self.assertTrue(0 <= crc <= 0xFFFF)

    def test_format_a_generation(self):
        # Generar un Formato A: next_ch = 36, t_hop = 10
        word = InbandPacketBuilder.build_format_a(36, 10)
        
        # Desarmar el word
        payload = word & 0xFFFF
        flag = payload & 0x3
        next_ch = (payload >> 2) & 0x3F
        t_hop = (payload >> 8) & 0xFF
        
        self.assertEqual(flag, 0b00)
        self.assertEqual(next_ch, 36)
        self.assertEqual(t_hop, 10)

        # Verificar CRC interno
        crc_recibido = (word >> 16) & 0xFFFF
        crc_calculado = crc16(payload.to_bytes(2, 'big'))
        self.assertEqual(crc_recibido, crc_calculado)

    def test_buffer_alineado_al_slot(self):
        # El mensaje viaja en n = 1..11; el CRC se prueba una sola vez (10/12/2026)
        buffer = InbandSymbolBuffer()
        word_original = InbandPacketBuilder.build_format_a(42, 5)
        bits_msg = InbandPacketBuilder.word_to_bpsk_bits(word_original, 32) + [0]
        buffer.reset()
        for i in range(0, len(bits_msg), 3):
            buffer.push(bits_msg[i], bits_msg[i+1], bits_msg[i+2])
        self.assertEqual(buffer.flush(), word_original)
        # Un símbolo de más sin reset() es un error de uso, no se desliza
        buffer.reset()
        for i in range(0, len(bits_msg), 3):
            buffer.push(bits_msg[i], bits_msg[i+1], bits_msg[i+2])
        with self.assertRaises(ValueError):
            buffer.push(0, 0, 0)
        # Slot cortado a mitad: flush devuelve None y vacía
        buffer.reset()
        buffer.push(1, 0, 1)
        self.assertIsNone(buffer.flush())
        self.assertFalse(buffer.is_complete())

    def test_ruido_no_genera_mensajes_falsos_frecuentes(self):
        # Con ruido puro y decodificación alineada: 1 prueba de CRC por slot,
        # ~2^-16 por slot (antes: por símbolo, 11 veces más y sin preámbulo).
        rng = np.random.default_rng(7)
        buffer = InbandSymbolBuffer()
        falsos = 0
        n_slots = 50_000
        for _ in range(n_slots):
            buffer.reset()
            for _ in range(11):
                buffer.push(*rng.integers(0, 2, 3))
            falsos += buffer.flush() is not None
        self.assertLessEqual(falsos, 5)   # esperado ~0.76

    def test_ofdm_round_trip(self):
        word_tx = InbandPacketBuilder.build_format_b(rank=1, channel=18, mod=0, power=1, quiet=1)
        buffer = InbandSymbolBuffer()
        buffer.reset()
        for symbol_index in range(11):
            frame_tx = np.random.randn(512) + 1j * np.random.randn(512)
            frame_rx = InbandControlTx.inject(frame_tx, word_tx, symbol_index)
            self.assertEqual(frame_rx[256], frame_tx[256])   # el DC no se toca
            buffer.push(*InbandControlRx.extract(frame_rx))
        self.assertEqual(buffer.flush(), word_tx)
        # n = 12..19: referencia conocida (+AMPLITUD_CONTROL)
        frame = InbandControlTx.inject(np.zeros(512, complex), word_tx, 11)
        self.assertTrue(all(frame[k] == AMPLITUD_CONTROL for k in CONTROL_IDX))

    def test_indices_coinciden_con_ofdm_symbol(self):
        import os, sys
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "TRANSMISION",
                                        "pruebas", "fase2_integracion_por_pares", "prueba10_ofdm_tx"))
        import ofdm_symbol as o
        self.assertEqual(tuple(o.CONTROL_IDX), CONTROL_IDX)
        self.assertEqual(o.AMPLITUD_CONTROL, AMPLITUD_CONTROL)
        self.assertNotIn(o.DC_IDX, CONTROL_IDX)

    def test_confirmacion_doble_formato_a(self):
        conf = ConfirmadorControl()
        b = InbandPacketBuilder
        # Repeticiones con t_hop descontado: mismo ciclo absoluto (100 + 21 = 101 + 20)
        self.assertIsNone(conf.recibir(b.build_format_a_canal(30, 21), 100))
        r = conf.recibir(b.build_format_a_canal(30, 20), 101)
        self.assertEqual((r["fmt"], r["next_ch"], r["ciclo_evento"]), ("A", 16, 121))
        # Repeticiones posteriores no se entregan otra vez
        self.assertIsNone(conf.recibir(b.build_format_a_canal(30, 19), 102))
        # Dos mensajes A distintos y aislados no se confirman entre sí
        conf2 = ConfirmadorControl()
        self.assertIsNone(conf2.recibir(b.build_format_a_canal(30, 21), 100))
        self.assertIsNone(conf2.recibir(b.build_format_a_canal(31, 20), 101))
        self.assertIsNone(conf2.recibir(b.build_format_a_canal(30, 40), 102))
        # El Formato C pasa directo
        self.assertEqual(conf.recibir(b.build_format_c(0b10, 0, -66, 39), 103)["fmt"], "C")

    def test_confirmacion_cambio_x_y_x(self):
        # Formato B: rango 0 pasa 20 -> 25 -> 20; D1: mod 1 -> 2 -> 1
        b = InbandPacketBuilder
        conf = ConfirmadorControl()
        entregas = []
        secuencia = [20, 20, 25, 25, 20, 20]
        for ciclo, canal in enumerate(secuencia):
            r = conf.recibir(b.build_format_b(0, b.canal_a_id(canal), 1, 0, 0), ciclo)
            if r:
                entregas.append(b.id_a_canal(r["channel"]))
        self.assertEqual(entregas, [20, 25, 20])
        mods = []
        for ciclo, mod in enumerate([1, 1, 2, 2, 1, 1], start=10):
            r = conf.recibir(b.build_format_d_ajuste_ul(mod, 0, 3), ciclo)
            if r:
                mods.append(r["mod"])
        self.assertEqual(mods, [1, 2, 1])
        # Observación vieja de X no confirma con una sola recepción tras Y
        conf2 = ConfirmadorControl()
        bx = b.build_format_b(0, b.canal_a_id(20), 1, 0, 0)
        by = b.build_format_b(0, b.canal_a_id(25), 1, 0, 0)
        self.assertIsNone(conf2.recibir(bx, 0))
        conf2.recibir(by, 4)
        self.assertIsNotNone(conf2.recibir(by, 8))
        self.assertIsNone(conf2.recibir(bx, 12))

    def test_confirmacion_duplicado_mismo_ciclo_y_reinicio(self):
        b = InbandPacketBuilder
        conf = ConfirmadorControl()
        w = b.build_format_a_canal(30, 21)
        self.assertIsNone(conf.recibir(w, 100))
        self.assertIsNone(conf.recibir(w, 100))     # duplicado: no confirma
        self.assertIsNotNone(conf.recibir(b.build_format_a_canal(30, 20), 101))
        # Contador reiniciado: estado descartado, se confirma de nuevo desde cero
        self.assertIsNone(conf.recibir(b.build_format_a_canal(30, 21), 5))
        self.assertIsNotNone(conf.recibir(b.build_format_a_canal(30, 20), 6))

    def test_confirmacion_a_con_2_de_20_repeticiones(self):
        b = InbandPacketBuilder
        conf = ConfirmadorControl()
        p = PlanificadorControl()
        p.programar_salto(40, 0)
        palabras = [p.siguiente_palabra(c) for c in range(20)]
        recibidas = {7, 15}                        # se pierden 18 de 20
        evento = [conf.recibir(w, c) for c, w in enumerate(palabras) if c in recibidas]
        self.assertEqual(evento[1]["ciclo_evento"], 21)

    def test_planificador_exclusiones(self):
        p = PlanificadorControl()
        p.programar_silencio(0, 10, 3)
        cancelado = p.programar_salto(40, 1)       # el salto cancela el silencio y lo devuelve
        self.assertEqual(cancelado, (10, 3))
        with self.assertRaises(ValueError):
            p.programar_silencio(2, 5, 3)          # no se descarta en silencio
        with self.assertRaises(ValueError):
            p.programar_salto(41, 2)               # salto en curso
        p.programar_salto(41, 2, reemplazar=True)
        with self.assertRaises(ValueError):
            p.actualizar_respaldo(5, 20, 1, 0, 0)  # rango fuera de 0-3

    def test_planificador_prioridad_y_repeticiones(self):
        b = InbandPacketBuilder
        p = PlanificadorControl()
        p.actualizar_respaldo(0, 20, 1, 0, 0)
        p.actualizar_respaldo(1, 25, 1, 0, 0)
        self.assertEqual(campos(p.siguiente_palabra(0))["fmt"], "B")
        p.programar_silencio(1, 5, 3)
        self.assertEqual(campos(p.siguiente_palabra(1))["fmt"], "D0")
        p.programar_salto(40, 2)            # t_hop por defecto: 21 ciclos
        conf = ConfirmadorControl()
        evento = None
        tipos = []
        for ciclo in range(2, 40):
            w = p.siguiente_palabra(ciclo)
            c = campos(w)
            tipos.append(c["fmt"])
            r = conf.recibir(w, ciclo)
            if r and r["fmt"] == "A":
                evento = r
        self.assertEqual(tipos[:20], ["A"] * 20)          # 20 repeticiones seguidas
        self.assertNotIn("A", tipos[20:])
        self.assertEqual(evento["ciclo_evento"], 23)        # 2 + 21
        self.assertEqual(b.id_a_canal(evento["next_ch"]), 40)

    def test_format_c_telemetria_sin_saturar(self):
        # Mapeo corregido 09/11/2026 (README §7.3): los valores esperados a
        # 4 km (PRx -66 dBm, SNR ~39 dB) ya no caen en los extremos.
        b = InbandPacketBuilder
        word = b.build_format_c(0b10, 0, -66.2, 39.0)
        self.assertEqual(word & 0x3, 0b10)
        rssi, snr, rssi_cens, snr_cens = b.decode_format_c_metricas(word)
        self.assertFalse(rssi_cens)
        self.assertFalse(snr_cens)
        self.assertLessEqual(abs(rssi - (-66.2)), 1.5)   # media del paso de 3 dB
        self.assertLessEqual(abs(snr - 39.0), 0.75)      # media del paso de 1.5 dB
        # CRC del payload de 16 bits
        self.assertEqual(word >> 16, crc16((word & 0xFFFF).to_bytes(2, 'big')))

    def test_format_c_extremos_censurados(self):
        b = InbandPacketBuilder
        rssi, snr, rc, sc = b.decode_format_c_metricas(b.build_format_c(0, 0, -10.0, 60.0))
        self.assertEqual((rssi, snr), (-22.0, 43.5))
        self.assertTrue(rc and sc)
        rssi, snr, rc, sc = b.decode_format_c_metricas(b.build_format_c(0, 0, -130.0, -10.0))
        self.assertEqual((rssi, snr), (-115.0, -3.0))
        self.assertTrue(rc and sc)

    def test_format_d_silencio(self):
        word = InbandPacketBuilder.build_format_d_silencio(5, 100)
        payload = word & 0xFFFF
        self.assertEqual(payload & 0x3, 0b11)
        self.assertEqual((payload >> 2) & 0x3, 0b00)
        self.assertEqual((payload >> 4) & 0x1F, 5)
        self.assertEqual((payload >> 9) & 0x7F, 100)
        self.assertEqual(word >> 16, crc16(payload.to_bytes(2, 'big')))
        with self.assertRaises(ValueError):
            InbandPacketBuilder.build_format_d_silencio(0, 0)

    def test_format_d_ajuste_ul(self):
        word = InbandPacketBuilder.build_format_d_ajuste_ul(2, 1, 17)
        payload = word & 0xFFFF
        self.assertEqual(payload & 0x3, 0b11)
        self.assertEqual((payload >> 2) & 0x3, 0b01)
        self.assertEqual((payload >> 4) & 0x3, 2)
        self.assertEqual((payload >> 6) & 0x1, 1)
        self.assertEqual((payload >> 7) & 0x1F, 17)
        self.assertEqual(payload >> 12, 0)
        with self.assertRaises(ValueError):
            InbandPacketBuilder.build_format_d_ajuste_ul(3, 0, 0)

    def test_format_a_canal_e_id(self):
        # Channel_ID = canal - 14; t_hop en ciclos TDD (corregido 07/12/2026)
        b = InbandPacketBuilder
        word = b.build_format_a_canal(51, 11)
        payload = word & 0xFFFF
        self.assertEqual((payload >> 2) & 0x3F, 37)
        self.assertEqual(b.id_a_canal((payload >> 2) & 0x3F), 51)
        self.assertEqual((payload >> 8) & 0xFF, 11)
        self.assertEqual(b.ms_a_ciclos(47.0), 11)   # conversión ms -> ciclos (47 ms = 11 ciclos)
        for malo in (13, 52):
            with self.assertRaises(ValueError):
                b.build_format_a_canal(malo, 10)
        with self.assertRaises(ValueError):
            b.build_format_a_canal(20, 256)

if __name__ == '__main__':
    unittest.main()

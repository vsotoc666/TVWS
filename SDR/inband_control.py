"""
SDR/inband_control.py
=====================
Capa de Control In-Band para Radio Cognitiva TVWS.
Implementa el empaquetado, inyección y extracción de bits de control
en las subportadoras OFDM #254, #255 y #257 (el #256 es el DC y queda nulo;
corregido 10/12/2026), el decodificador alineado al slot, la confirmación
doble y el planificador de mensajes del Gateway.

Diseño basado en el README Punto 7: 4 Formatos de Control (A-D; D agregado
09/11/2026) y Contingencia Rendezvous.
"""

import numpy as np
from typing import Optional, Tuple, List

# ─────────────────────────────────────────────────────────────────────────────
# 1. UTILIDADES CRIPTOGRÁFICAS LIGERAS (Sin dependencias externas)
# ─────────────────────────────────────────────────────────────────────────────

def crc16(data: bytes) -> int:
    """
    Calcula el CRC-16/CCITT-FALSE estándar.
    Polinomio: 0x1021, Valor inicial: 0xFFFF.
    Es el mismo algoritmo estandarizado que se usa en tarjetas SD y Bluetooth.
    """
    crc = 0xFFFF
    for byte in data:
        crc ^= (byte << 8)
        for _ in range(8):
            if crc & 0x8000:
                crc = ((crc << 1) ^ 0x1021)
            else:
                crc = (crc << 1)
            crc &= 0xFFFF
    return crc

# ─────────────────────────────────────────────────────────────────────────────
# 2. CONSTRUCTOR DE PAQUETES (El empacador de bits)
# ─────────────────────────────────────────────────────────────────────────────

class InbandPacketBuilder:
    """
    Construye las palabras de 32 bits (words) para los 4 formatos del protocolo.
    Estructura general: [Payload 16 bits] + [CRC-16 16 bits] = 32 bits.
    """

    # Convenciones de los campos de canal y tiempo (corregidas 07/12/2026,
    # README §7.1): Channel_ID = canal − 14 (0-37 para los canales 14-51 de la
    # banda legal); t_hop en ciclos TDD de ~4.307 ms (máx. 255 ≈ 1.1 s). Antes
    # el código enviaba el número de canal y el README decía "slots de 10 ms".
    CANAL_BASE = 14
    CANAL_MAX = 51
    CICLO_TDD_MS = 4.307

    @staticmethod
    def canal_a_id(canal: int) -> int:
        b = InbandPacketBuilder
        if not b.CANAL_BASE <= canal <= b.CANAL_MAX:
            raise ValueError(f"canal {canal} fuera de la banda TVWS legal (14-51)")
        return canal - b.CANAL_BASE

    @staticmethod
    def id_a_canal(channel_id: int) -> int:
        return channel_id + InbandPacketBuilder.CANAL_BASE

    @staticmethod
    def ms_a_ciclos(t_ms: float) -> int:
        """Milisegundos -> ciclos TDD enteros (redondeo hacia arriba), validado a 8 bits."""
        ciclos = int(np.ceil(t_ms / InbandPacketBuilder.CICLO_TDD_MS))
        if not 0 <= ciclos <= 255:
            raise ValueError("t_hop fuera de rango: 0-255 ciclos (~0-1.1 s)")
        return ciclos

    @staticmethod
    def build_format_a(next_ch: int, t_hop: int) -> int:
        """
        Formato A: Salto Inmediato. (Flag 00)
        GW -> Cliente.
        next_ch: Channel_ID (canal − 14, 0-37). t_hop: ciclos TDD hasta el salto.
        Preferir build_format_a_canal, que valida y convierte.
        """
        payload = (0b00) | ((next_ch & 0x3F) << 2) | ((t_hop & 0xFF) << 8)
        crc = crc16(payload.to_bytes(2, 'big'))
        return payload | (crc << 16)

    @staticmethod
    def build_format_a_canal(canal: int, t_hop_ciclos: int) -> int:
        """Formato A a partir del número de canal (14-51) y ciclos TDD (0-255)."""
        if not 0 <= t_hop_ciclos <= 255:
            raise ValueError("t_hop fuera de rango: 0-255 ciclos")
        b = InbandPacketBuilder
        return b.build_format_a(b.canal_a_id(canal), t_hop_ciclos)

    @staticmethod
    def build_format_b(rank: int, channel: int, mod: int, power: int, quiet: int) -> int:
        """
        Formato B: Actualización de Respaldo Proactiva. (Flag 01)
        GW -> Cliente. (Top-4 Targeted Rendezvous).
        channel: Channel_ID (canal − 14), igual que en el Formato A.
        quiet=1: el primer ciclo en el canal nuevo es una VS1 (README §7.2).
        """
        payload = (0b01) | ((rank & 0x3) << 2) | ((channel & 0x3F) << 4)
        payload |= ((mod & 0x3) << 10) | ((power & 0x1) << 12) | ((quiet & 0x1) << 13)
        crc = crc16(payload.to_bytes(2, 'big'))
        return payload | (crc << 16)

    # Mapeo de telemetría del Formato C (corregido 09/11/2026, README §7.3).
    # El mapeo anterior (RSSI -100..-68 dBm, SNR 0..31 dB) se saturaba en
    # operación normal: a 4 km la PRx es -64..-68 dBm y el SNR térmico ~39 dB.
    # Los códigos 0 y 31 son valores censurados (<= mínimo / >= máximo).
    RSSI_MIN_DBM = -115.0
    RSSI_PASO_DB = 3.0      # código 31 -> -22 dBm
    SNR_MIN_DB = -3.0
    SNR_PASO_DB = 1.5       # código 31 -> 43.5 dB

    @staticmethod
    def _cuantizar(valor: float, minimo: float, paso: float) -> int:
        return int(min(31, max(0, round((valor - minimo) / paso))))

    @staticmethod
    def build_format_c(ack_type: int, rank_ack: int, rssi_dbm: float, snr_db: float) -> int:
        """
        Formato C: ACK y Métricas Uplink. (Flag 10)
        Cliente -> GW.
        RSSI (dBm, referido al conector de antena): código k = -115 + 3k.
        SNR (dB, post-ecualización sobre pilotos del slot): código k = -3 + 1.5k.
        """
        b = InbandPacketBuilder
        rssi_bits = b._cuantizar(rssi_dbm, b.RSSI_MIN_DBM, b.RSSI_PASO_DB)
        snr_bits = b._cuantizar(snr_db, b.SNR_MIN_DB, b.SNR_PASO_DB)

        payload = (0b10) | ((ack_type & 0x3) << 2) | ((rank_ack & 0x3) << 4)
        payload |= ((rssi_bits & 0x1F) << 6) | ((snr_bits & 0x1F) << 11)
        crc = crc16(payload.to_bytes(2, 'big'))
        return payload | (crc << 16)

    @staticmethod
    def decode_format_c_metricas(word: int) -> Tuple[float, float, bool, bool]:
        """
        Devuelve (rssi_dbm, snr_db, rssi_censurado, snr_censurado) de un
        Formato C. "censurado" = el código está en un extremo (0 o 31), así
        que el valor real puede estar más allá del reportado.
        """
        b = InbandPacketBuilder
        payload = word & 0xFFFF
        rssi_bits = (payload >> 6) & 0x1F
        snr_bits = (payload >> 11) & 0x1F
        rssi = b.RSSI_MIN_DBM + b.RSSI_PASO_DB * rssi_bits
        snr = b.SNR_MIN_DB + b.SNR_PASO_DB * snr_bits
        return rssi, snr, rssi_bits in (0, 31), snr_bits in (0, 31)

    @staticmethod
    def build_format_d_silencio(inicio_ciclos: int, duracion_ciclos: int) -> int:
        """
        Formato D, subtipo 00: Silencio programado (VS2). (Flag 11)
        GW -> Cliente. Agregado 09/11/2026 (README §7.4b).
        inicio: ciclos TDD hasta el silencio (0-31); duración: ciclos (1-127).
        """
        if not 0 <= inicio_ciclos <= 31 or not 1 <= duracion_ciclos <= 127:
            raise ValueError("inicio 0-31 y duración 1-127 ciclos")
        payload = (0b11) | (0b00 << 2) | ((inicio_ciclos & 0x1F) << 4)
        payload |= ((duracion_ciclos & 0x7F) << 9)
        crc = crc16(payload.to_bytes(2, 'big'))
        return payload | (crc << 16)

    @staticmethod
    def build_format_d_ajuste_ul(mod: int, tasa_34: int, atenuacion_db: int) -> int:
        """
        Formato D, subtipo 01: Ajuste de enlace UL. (Flag 11)
        GW -> Cliente. Agregado 09/11/2026 (README §7.4b).
        mod: 0=BPSK, 1=QPSK, 2=16QAM; tasa_34: 0=1/2, 1=3/4;
        atenuacion_db: atenuación de la ganancia TX del Cliente (0-31 dB).
        """
        if mod not in (0, 1, 2) or tasa_34 not in (0, 1) or not 0 <= atenuacion_db <= 31:
            raise ValueError("mod 0-2, tasa_34 0/1, atenuación 0-31 dB")
        payload = (0b11) | (0b01 << 2) | ((mod & 0x3) << 4) | ((tasa_34 & 0x1) << 6)
        payload |= ((atenuacion_db & 0x1F) << 7)  # bits 12-15 reservados (0)
        crc = crc16(payload.to_bytes(2, 'big'))
        return payload | (crc << 16)

    @staticmethod
    def word_to_bpsk_bits(word: int, n_bits: int = 32) -> List[int]:
        """Desensambla la palabra en bits, MSB primero (orden de transmisión,
        README §7): bits 31-16 = CRC-16, bits 15-0 = payload; Flag_Type son
        los bits 1-0 del payload, así que se transmiten al final."""
        return [(word >> i) & 1 for i in range(n_bits - 1, -1, -1)]

    @staticmethod
    def bpsk_bits_to_word(bits: List[int]) -> int:
        """Reensambla un array de 32 bits a un entero puro."""
        word = 0
        for bit in bits:
            word = (word << 1) | (bit & 1)
        return word

# ─────────────────────────────────────────────────────────────────────────────
# 3. DECODIFICADOR ALINEADO AL SLOT (reemplaza la ventana deslizante, 10/12/2026)
# ─────────────────────────────────────────────────────────────────────────────
#
# Estructura del slot (README §5.4): el mensaje de 32 bits + 1 bit de relleno
# viaja en los símbolos n = 1..11 del slot (3 bits por símbolo); el receptor
# conoce n porque detectó el preámbulo (n = 0). Por eso se prueba el CRC una
# sola vez por slot, en la posición correcta. La versión anterior probaba una
# ventana desalineada por cada símbolo: con solo ruido aceptaba un mensaje
# falso cada ~2^16 símbolos (~1 orden de salto falsa por minuto).

N_SIMBOLOS_MENSAJE = 11
N_BITS_MENSAJE = 33          # 32 de la palabra + 1 de relleno (0)


class InbandSymbolBuffer:
    """Acumula los 3 bits de control de los símbolos n = 1..11 de UN slot.

    Uso por slot: reset() al detectar el preámbulo; push() en n = 1..11;
    flush() una vez, después de n = 11. Si el slot se pierde a mitad (no hay
    más símbolos), se llama reset() en el próximo preámbulo y lo parcial se
    descarta.
    """
    def __init__(self):
        self.bits: List[int] = []

    def reset(self):
        self.bits = []

    def push(self, bit0: int, bit1: int, bit2: int):
        """Añade los 3 bits (CONTROL_IDX #254, #255, #257) de un símbolo."""
        if len(self.bits) >= N_BITS_MENSAJE:
            raise ValueError("más de 11 símbolos de control en un slot: falta reset()")
        self.bits.extend([int(bit0) & 1, int(bit1) & 1, int(bit2) & 1])

    def is_complete(self) -> bool:
        return len(self.bits) == N_BITS_MENSAJE

    def flush(self) -> Optional[int]:
        """Valida el CRC-16 una sola vez y vacía el buffer. Devuelve la palabra
        de 32 bits si el CRC es válido; None si no (o si el slot quedó corto)."""
        if not self.is_complete():
            self.bits = []
            return None
        word = InbandPacketBuilder.bpsk_bits_to_word(self.bits[:32])   # bit 33 = relleno
        self.bits = []
        payload = word & 0xFFFF
        if (word >> 16) & 0xFFFF == crc16(payload.to_bytes(2, 'big')):
            return word
        return None


# ─────────────────────────────────────────────────────────────────────────────
# 4. CONFIRMACIÓN DOBLE (10/12/2026, README §7.6)
# ─────────────────────────────────────────────────────────────────────────────

FLAG_A, FLAG_B, FLAG_C, FLAG_D = 0b00, 0b01, 0b10, 0b11


def campos(word: int) -> dict:
    """Decodifica los campos del payload según Flag_Type (README §7)."""
    p = word & 0xFFFF
    f = p & 0x3
    if f == FLAG_A:
        return {"fmt": "A", "next_ch": (p >> 2) & 0x3F, "t_hop": (p >> 8) & 0xFF}
    if f == FLAG_B:
        return {"fmt": "B", "rank": (p >> 2) & 0x3, "channel": (p >> 4) & 0x3F,
                "mod": (p >> 10) & 0x3, "power": (p >> 12) & 1, "quiet": (p >> 13) & 1}
    if f == FLAG_C:
        return {"fmt": "C", "ack_type": (p >> 2) & 0x3, "rank_ack": (p >> 4) & 0x3,
                "rssi_code": (p >> 6) & 0x1F, "snr_code": (p >> 11) & 0x1F}
    sub = (p >> 2) & 0x3
    if sub == 0b00:
        return {"fmt": "D0", "inicio": (p >> 4) & 0x1F, "duracion": (p >> 9) & 0x7F}
    if sub == 0b01:
        return {"fmt": "D1", "mod": (p >> 4) & 0x3, "tasa_34": (p >> 6) & 1,
                "atenuacion": (p >> 7) & 0x1F}
    return {"fmt": "D?", "subtipo": sub}


class ConfirmadorControl:
    """Exige 2 decodificaciones válidas y coherentes antes de actuar sobre los
    Formatos A, B y D (README §7.6). El Formato C (métricas) pasa directo.

    Coherencia: para A y D0 se compara el ciclo ABSOLUTO del evento
    (ciclo de recepción + t_hop / inicio), con tolerancia de ±1 ciclo, porque
    cada repetición lleva el contador ya descontado. Para B y D1, el contenido
    completo. Las 2 recepciones deben venir de ciclos distintos (una palabra
    duplicada por el pipeline no confirma). Cada acción confirmada se entrega
    una sola vez; un B nuevo de un rango reemplaza al anterior de ese rango y
    un D1 nuevo al D1 anterior, así un cambio X → Y → X se entrega completo.
    Si el contador de ciclos retrocede (reinicio), se descarta el estado.
    """
    TOLERANCIA_CICLOS = 1
    VIDA_CICLOS = 64     # una observación no confirmada caduca a los ~276 ms

    def __init__(self, n_confirmaciones: int = 2):
        self.n = n_confirmaciones
        self._vistos = []        # [clave, ciclo_ref, cuenta, ciclo_ultimo]
        self._entregados = []    # [clave, ciclo_ref, ciclo_ultimo]
        self._ultimo_ciclo = None

    @staticmethod
    def _grupo(clave):
        """Entregas que se reemplazan entre sí: B por rango, D1 único."""
        if clave[0] == "B":
            return ("B", clave[1])
        if clave[0] == "D1":
            return ("D1",)
        return None

    @staticmethod
    def _clave(c: dict, ciclo: int):
        if c["fmt"] == "A":
            return ("A", c["next_ch"]), ciclo + c["t_hop"]
        if c["fmt"] == "D0":
            return ("D0", c["duracion"]), ciclo + c["inicio"]
        if c["fmt"] == "B":
            return ("B", c["rank"], c["channel"], c["mod"], c["power"], c["quiet"]), None
        if c["fmt"] == "D1":
            return ("D1", c["mod"], c["tasa_34"], c["atenuacion"]), None
        return None, None

    def _coincide(self, k1, r1, k2, r2) -> bool:
        if k1 != k2:
            return False
        return r1 is None or abs(r1 - r2) <= self.TOLERANCIA_CICLOS

    def recibir(self, word: int, ciclo: int) -> Optional[dict]:
        """word: palabra con CRC válido recibida en el ciclo TDD `ciclo`.
        Devuelve los campos (más 'ciclo_evento' para A y D0) cuando la acción
        queda confirmada; None mientras tanto."""
        c = campos(word)
        if c["fmt"] == "C":
            return c
        clave, ref = self._clave(c, ciclo)
        if clave is None:
            return None
        if self._ultimo_ciclo is not None and ciclo < self._ultimo_ciclo:
            self._vistos, self._entregados = [], []
        self._ultimo_ciclo = ciclo
        self._vistos = [v for v in self._vistos if ciclo - v[3] <= self.VIDA_CICLOS]
        self._entregados = [e for e in self._entregados
                            if (e[1] is not None and ciclo <= e[1] + self.TOLERANCIA_CICLOS)
                            or (e[1] is None and ciclo - e[2] <= self.VIDA_CICLOS)]
        for e in self._entregados:
            if self._coincide(e[0], e[1], clave, ref):
                e[2] = ciclo
                return None
        for v in self._vistos:
            if self._coincide(v[0], v[1], clave, ref):
                if ciclo == v[3]:
                    return None          # duplicado en el mismo ciclo
                v[2] += 1
                v[3] = ciclo
                if v[2] >= self.n:
                    self._vistos.remove(v)
                    g = self._grupo(clave)
                    if g is not None:
                        self._entregados = [e for e in self._entregados
                                            if self._grupo(e[0]) != g]
                        self._vistos = [w for w in self._vistos if self._grupo(w[0]) != g]
                    self._entregados.append([clave, ref, ciclo])
                    if ref is not None:
                        c["ciclo_evento"] = ref
                    return c
                return None
        self._vistos.append([clave, ref, 1, ciclo])
        if self.n <= 1:
            self._vistos.pop()
            g = self._grupo(clave)
            if g is not None:
                self._entregados = [e for e in self._entregados if self._grupo(e[0]) != g]
            self._entregados.append([clave, ref, ciclo])
            if ref is not None:
                c["ciclo_evento"] = ref
            return c
        return None


# ─────────────────────────────────────────────────────────────────────────────
# 5. PLANIFICADOR DE CONTROL DEL GATEWAY (DL, 10/12/2026, README §7.5)
# ─────────────────────────────────────────────────────────────────────────────

class PlanificadorControl:
    """Elige la palabra de control de cada slot DL. Se llama UNA vez por slot,
    antes de n = 1, así que la palabra nunca cambia a mitad de un mensaje.

    Prioridad: A (salto) > D0 (silencio programado) > D1 (ajuste UL) > B
    (lista de respaldo, ronda por los rangos). Repeticiones: A hasta 20 o
    hasta que falte 1 ciclo; D0 en cada slot hasta el inicio; D1 4 veces.

    Exclusiones (nada se descarta en silencio):
    - No se programa un silencio (D0) mientras hay un salto en curso: un
      silencio en el canal que se abandona no sirve y el A lo taparía.
      programar_silencio lanza ValueError; se reprograma tras el salto.
      Un silencio nuevo reemplaza al pendiente y lo devuelve.
    - Programar un salto con otro en curso lanza ValueError salvo
      reemplazar=True. Un salto cancela un silencio pendiente y lo devuelve.
    """
    REPETICIONES_A = 20
    REPETICIONES_D1 = 4

    def __init__(self):
        self._salto = None       # (canal, ciclo_objetivo, enviadas)
        self._silencio = None    # (ciclo_inicio, duracion)
        self._ajuste = None      # [word, restantes]
        self._respaldo = {}      # rank -> word
        self._ronda = 0

    def salto_en_curso(self, ciclo_actual: int) -> bool:
        return self._salto is not None and self._salto[1] > ciclo_actual

    def programar_salto(self, canal: int, ciclo_actual: int, t_hop_ciclos: int = REPETICIONES_A + 1,
                        reemplazar: bool = False):
        """Devuelve el silencio pendiente que cancela (ciclo_inicio, duracion) o None."""
        if t_hop_ciclos < 2 or t_hop_ciclos > 255:
            raise ValueError("t_hop entre 2 y 255 ciclos")
        InbandPacketBuilder.canal_a_id(canal)   # valida la banda
        if self.salto_en_curso(ciclo_actual) and not reemplazar:
            raise ValueError("ya hay un salto en curso (usar reemplazar=True)")
        self._salto = [canal, ciclo_actual + t_hop_ciclos, 0]
        cancelado, self._silencio = self._silencio, None
        return cancelado

    def programar_silencio(self, ciclo_actual: int, inicio_ciclos: int, duracion_ciclos: int):
        """Devuelve el silencio pendiente que reemplaza (ciclo_inicio, duracion) o None."""
        InbandPacketBuilder.build_format_d_silencio(inicio_ciclos, duracion_ciclos)   # valida
        if self.salto_en_curso(ciclo_actual):
            raise ValueError("salto en curso: programar el silencio después del salto")
        reemplazado, self._silencio = self._silencio, (ciclo_actual + inicio_ciclos, duracion_ciclos)
        return reemplazado

    def programar_ajuste_ul(self, mod: int, tasa_34: int, atenuacion_db: int):
        self._ajuste = [InbandPacketBuilder.build_format_d_ajuste_ul(mod, tasa_34, atenuacion_db),
                        self.REPETICIONES_D1]

    def actualizar_respaldo(self, rank: int, canal: int, mod: int, power: int, quiet: int):
        if rank not in (0, 1, 2, 3) or mod not in (0, 1, 2) or power not in (0, 1) or quiet not in (0, 1):
            raise ValueError("rank 0-3, mod 0-2, power y quiet 0/1")
        b = InbandPacketBuilder
        self._respaldo[rank] = b.build_format_b(rank, b.canal_a_id(canal), mod, power, quiet)

    def siguiente_palabra(self, ciclo: int) -> Optional[int]:
        b = InbandPacketBuilder
        if self._salto is not None:
            canal, objetivo, enviadas = self._salto
            t_hop = objetivo - ciclo
            if t_hop >= 1 and enviadas < self.REPETICIONES_A:
                self._salto[2] += 1
                return b.build_format_a_canal(canal, t_hop)
            if t_hop < 1:
                self._salto = None
        if self._silencio is not None:
            inicio, dur = self._silencio
            faltan = inicio - ciclo
            if 0 <= faltan <= 31:
                return b.build_format_d_silencio(faltan, dur)
            if faltan < 0:
                self._silencio = None
        if self._ajuste is not None and self._ajuste[1] > 0:
            self._ajuste[1] -= 1
            return self._ajuste[0]
        if self._respaldo:
            ranks = sorted(self._respaldo)
            word = self._respaldo[ranks[self._ronda % len(ranks)]]
            self._ronda += 1
            return word
        return None


# ─────────────────────────────────────────────────────────────────────────────
# 6. INYECTOR OFDM (TRANSMISOR)
# ─────────────────────────────────────────────────────────────────────────────
#
# Deben coincidir con TRANSMISION/pruebas/fase2_integracion_por_pares/
# prueba10_ofdm_tx/ofdm_symbol.py (CONTROL_IDX, AMPLITUD_CONTROL); lo verifica
# SDR/test_inband_control.py. El #256 es el DC y no lleva control.

CONTROL_IDX = (254, 255, 257)
AMPLITUD_CONTROL = float(np.sqrt(2))


class InbandControlTx:
    """Se ejecuta en el Transmisor, JUSTO ANTES del OFDM Carrier Allocator."""

    @staticmethod
    def inject(frame: np.ndarray, word: Optional[int], symbol_index: int) -> np.ndarray:
        """
        Escribe los 3 bits que tocan en el símbolo `symbol_index` del mensaje
        (0..10 = símbolos n = 1..11 del slot). Con word=None (sin mensaje) o
        symbol_index 11..18 (n = 12..19) escribe la referencia conocida
        (bits en 1).
        """
        if word is None or symbol_index >= N_SIMBOLOS_MENSAJE:
            tri = (1, 1, 1)
        else:
            bits = InbandPacketBuilder.word_to_bpsk_bits(word, 32) + [0]
            idx = symbol_index * 3
            tri = tuple(bits[idx:idx + 3])
        for k, bit in zip(CONTROL_IDX, tri):
            frame[k] = complex(AMPLITUD_CONTROL if bit else -AMPLITUD_CONTROL, 0)
        return frame


# ─────────────────────────────────────────────────────────────────────────────
# 7. EXTRACTOR OFDM (RECEPTOR)
# ─────────────────────────────────────────────────────────────────────────────

class InbandControlRx:
    """Se ejecuta en el Receptor, DESPUÉS de la FFT y de la ecualización."""

    @staticmethod
    def extract(frame_ecualizado: np.ndarray) -> Tuple[int, int, int]:
        """Decisión BPSK dura (> 0 → 1) en #254, #255 y #257 de un vector YA
        ecualizado (fase corregida). Sin ecualizar, la rotación del canal y
        el CFO residual invierten los bits."""
        return tuple(1 if frame_ecualizado[k].real > 0 else 0 for k in CONTROL_IDX)

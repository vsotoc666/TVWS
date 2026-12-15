"""Piezas comunes de los testeos iniciales de los bladeRF 2.0 micro xA4.

Contiene:

- ``Tarjeta``: envoltorio mínimo de libbladeRF por ctypes. Se usa ctypes y no
  SoapySDR porque el módulo Soapy instalado (0.4.1) no expone el bias-tee, que
  hace falta para el BT-100 y el BT-200; y no hay bindings oficiales de Python
  instalados. Solo depende de ``libbladeRF.so.2`` (paquete ``libbladerf2``).
- ``TarjetaSimulada`` + ``BancoSimulado``: el mismo interfaz sin hardware, para
  probar los scripts con ``--simular`` antes de enchufar nada. Los números que
  produce son inventados: sirven para ver que el código corre, nunca como
  resultado.
- Análisis: PSD en dBFS, potencia y frecuencia de un tono, recorte, pico DC.
- Bitácora: cada test guarda un JSON (y un PNG) en ``resultados/<etiqueta>/``.

Convenciones (las mismas de ``claudedocs/protocolo_mediciones.md`` §1.2):
tasa 18.432 MSPS, BW 18 MHz, ganancia manual, SC16 Q11, descartar las primeras
8192 muestras. Puertos: ``rx1``, ``rx2``, ``tx1``, ``tx2``.

Los enums, las estructuras y las firmas de las funciones se compararon el
14/12/2026 con ``libbladeRF.h`` (paquete ``libbladerf-dev`` 0.2021.10-2) y
coinciden. **Sin verificar en hardware**: el primer test con placa
(``t01_identificar.py``) es también la prueba de este archivo.
"""

from __future__ import annotations

import argparse
import ctypes as C
import ctypes.util
import datetime as _dt
import json
import os
import platform
import socket
import threading
import time
from pathlib import Path

import numpy as np

# --------------------------------------------------------------------------
# Constantes del proyecto
# --------------------------------------------------------------------------

FS_HZ = 18_432_000            # tasa de interfaz fija (arquitectura_enlace_datos.md §2.5)
BW_HZ = 18_000_000            # BW analógico (IA/nucleo.py::BW_RF_RX2_HZ_DEFECTO)
DESCARTE = 8192               # transitorio tras arrancar el RX
ARRANQUE = 65536              # muestras que se leen y tiran antes (3.6 ms): al habilitar el RX hay un
                              # salto de timestamp en las primeras 16256 (medido el 14/12/2026, placa A)
CANALES_PRUEBA_HZ = {14: 473e6, 33: 587e6, 51: 695e6}   # protocolo_mediciones.md §1.2

# Potencia TX del bladeRF: ≈ +6 dBm a 66 dB, ≈ 0 dBm a 60 dB (SPECS EQUIPOS/SDR_ENLACE,
# foro de Nuand, sin confirmar en la banda). Se supone 1 dB/dB para las cotas de seguridad.
P_TX_MAX_DBM = 6.0
G_TX_MAX_DB = 66
P_RX_MAX_SEGURO_DBM = -20.0   # objetivo de trabajo de protocolo_mediciones.md §1.1
ATENUACION_MINIMA_DB = 30.0   # configuración C1 del protocolo

DIR_RESULTADOS = Path(__file__).resolve().parent / "resultados"

PUERTOS = {"rx1": (0, "rx"), "rx2": (1, "rx"), "tx1": (0, "tx"), "tx2": (1, "tx")}


def p_tx_estimada_dbm(ganancia_tx_db: float) -> float:
    """Cota de la potencia TX del bladeRF (1 dB/dB desde +6 dBm a 66 dB)."""
    return P_TX_MAX_DBM - (G_TX_MAX_DB - ganancia_tx_db)


# --------------------------------------------------------------------------
# libbladeRF por ctypes
# --------------------------------------------------------------------------

class _Version(C.Structure):
    _fields_ = [("major", C.c_uint16), ("minor", C.c_uint16),
                ("patch", C.c_uint16), ("describe", C.c_char_p)]


class _Meta(C.Structure):
    _fields_ = [("timestamp", C.c_uint64), ("flags", C.c_uint32),
                ("status", C.c_uint32), ("actual_count", C.c_uint),
                ("reserved", C.c_uint8 * 32)]


class _Rango(C.Structure):
    _fields_ = [("min", C.c_int64), ("max", C.c_int64),
                ("step", C.c_int64), ("scale", C.c_float)]


class _ModoLoopback(C.Structure):
    _fields_ = [("name", C.c_char_p), ("mode", C.c_int)]


# enums de libbladeRF.h 2.x
_RX_X1, _TX_X1 = 0, 1
_SC16_Q11, _SC16_Q11_META = 0, 1
_GAIN_MGC = 1
_META_FLAG_RX_NOW = 1 << 31
_META_STATUS_OVERRUN = 1 << 0
_VELOCIDAD = {0: "desconocida", 1: "HighSpeed (USB 2)", 2: "SuperSpeed (USB 3)"}

_lib = None


def _cargar_lib():
    global _lib
    if _lib is not None:
        return _lib
    nombre = ctypes.util.find_library("bladeRF") or "libbladeRF.so.2"
    L = C.CDLL(nombre)
    dev = C.c_void_p
    sig = {
        "bladerf_open": (C.c_int, [C.POINTER(C.c_void_p), C.c_char_p]),
        "bladerf_close": (None, [dev]),
        "bladerf_strerror": (C.c_char_p, [C.c_int]),
        "bladerf_version": (None, [C.POINTER(_Version)]),
        "bladerf_fw_version": (C.c_int, [dev, C.POINTER(_Version)]),
        "bladerf_fpga_version": (C.c_int, [dev, C.POINTER(_Version)]),
        "bladerf_is_fpga_configured": (C.c_int, [dev]),
        "bladerf_get_fpga_size": (C.c_int, [dev, C.POINTER(C.c_int)]),
        "bladerf_device_speed": (C.c_int, [dev]),
        "bladerf_get_serial": (C.c_int, [dev, C.c_char_p]),
        "bladerf_get_rfic_temperature": (C.c_int, [dev, C.POINTER(C.c_float)]),
        "bladerf_set_frequency": (C.c_int, [dev, C.c_int, C.c_uint64]),
        "bladerf_get_frequency": (C.c_int, [dev, C.c_int, C.POINTER(C.c_uint64)]),
        "bladerf_set_sample_rate": (C.c_int, [dev, C.c_int, C.c_uint32, C.POINTER(C.c_uint32)]),
        "bladerf_set_bandwidth": (C.c_int, [dev, C.c_int, C.c_uint32, C.POINTER(C.c_uint32)]),
        "bladerf_set_gain_mode": (C.c_int, [dev, C.c_int, C.c_int]),
        "bladerf_set_gain": (C.c_int, [dev, C.c_int, C.c_int]),
        "bladerf_get_gain": (C.c_int, [dev, C.c_int, C.POINTER(C.c_int)]),
        "bladerf_get_gain_range": (C.c_int, [dev, C.c_int, C.POINTER(C.POINTER(_Rango))]),
        "bladerf_set_bias_tee": (C.c_int, [dev, C.c_int, C.c_bool]),
        "bladerf_get_bias_tee": (C.c_int, [dev, C.c_int, C.POINTER(C.c_bool)]),
        "bladerf_get_loopback_modes": (C.c_int, [dev, C.POINTER(C.POINTER(_ModoLoopback))]),
        "bladerf_set_loopback": (C.c_int, [dev, C.c_int]),
        "bladerf_sync_config": (C.c_int, [dev, C.c_int, C.c_int, C.c_uint, C.c_uint, C.c_uint, C.c_uint]),
        "bladerf_enable_module": (C.c_int, [dev, C.c_int, C.c_bool]),
        "bladerf_sync_rx": (C.c_int, [dev, C.c_void_p, C.c_uint, C.POINTER(_Meta), C.c_uint]),
        "bladerf_sync_tx": (C.c_int, [dev, C.c_void_p, C.c_uint, C.POINTER(_Meta), C.c_uint]),
    }
    for nombre_f, (res, args) in sig.items():
        f = getattr(L, nombre_f)
        f.restype, f.argtypes = res, args
    _lib = L
    return L


class ErrorBladeRF(RuntimeError):
    pass


def _ok(codigo: int, que: str) -> int:
    if codigo < 0:
        msg = _cargar_lib().bladerf_strerror(codigo).decode(errors="replace")
        raise ErrorBladeRF(f"{que}: {msg} ({codigo})")
    return codigo


def _canal(puerto: str) -> int:
    idx, direc = PUERTOS[puerto]
    return (idx << 1) | (1 if direc == "tx" else 0)


def _ver(v: _Version) -> str:
    d = v.describe.decode() if v.describe else ""
    return f"{v.major}.{v.minor}.{v.patch}" + (f" ({d})" if d else "")


def version_libbladerf() -> str:
    v = _Version()
    _cargar_lib().bladerf_version(C.byref(v))
    return _ver(v)


class Tarjeta:
    """Un bladeRF abierto por libbladeRF. Usar con ``with``."""

    simulada = False

    def __init__(self, serial: str | None = None):
        L = _cargar_lib()
        self._L = L
        self._dev = C.c_void_p()
        ident = f"*:serial={serial}".encode() if serial else None
        _ok(L.bladerf_open(C.byref(self._dev), ident), "abrir bladeRF")
        self._tx_hilos: dict[str, tuple[threading.Thread, threading.Event]] = {}

    # --- ciclo de vida ---
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.cerrar()

    def cerrar(self):
        if self._dev:
            for p in list(self._tx_hilos):
                self.tx_parar(p)
            for p in PUERTOS:
                try:
                    self._L.bladerf_enable_module(self._dev, _canal(p), False)
                except Exception:
                    pass
            self._L.bladerf_close(self._dev)
            self._dev = C.c_void_p()

    # --- información ---
    def serial(self) -> str:
        buf = C.create_string_buffer(64)
        _ok(self._L.bladerf_get_serial(self._dev, buf), "serial")
        return buf.value.decode()

    def info(self) -> dict:
        L, d = self._L, self._dev
        fw, fpga = _Version(), _Version()
        _ok(L.bladerf_fw_version(d, C.byref(fw)), "versión FX3")
        configurada = L.bladerf_is_fpga_configured(d) == 1
        if configurada:
            _ok(L.bladerf_fpga_version(d, C.byref(fpga)), "versión FPGA")
        tam = C.c_int()
        L.bladerf_get_fpga_size(d, C.byref(tam))
        temp = C.c_float(float("nan"))
        if configurada:
            L.bladerf_get_rfic_temperature(d, C.byref(temp))
        return {
            "serial": self.serial(),
            "usb": _VELOCIDAD.get(L.bladerf_device_speed(d), "?"),
            "libbladerf": version_libbladerf(),
            "firmware_fx3": _ver(fw),
            "fpga_cargada": configurada,
            "fpga": _ver(fpga) if configurada else None,
            "fpga_tamano_kle": tam.value,
            "temperatura_rfic_c": round(float(temp.value), 1),
        }

    def rango_ganancia(self, puerto: str) -> tuple[float, float, float]:
        r = C.POINTER(_Rango)()
        _ok(self._L.bladerf_get_gain_range(self._dev, _canal(puerto), C.byref(r)), "rango de ganancia")
        s = r.contents.scale or 1.0
        return (r.contents.min * s, r.contents.max * s, r.contents.step * s)

    def temperatura(self) -> float:
        t = C.c_float()
        _ok(self._L.bladerf_get_rfic_temperature(self._dev, C.byref(t)), "temperatura")
        return float(t.value)

    # --- configuración ---
    def configurar(self, puerto: str, freq_hz: float, ganancia_db: float,
                   fs_hz: int = FS_HZ, bw_hz: int = BW_HZ) -> dict:
        L, d, ch = self._L, self._dev, _canal(puerto)
        fs_real, bw_real = C.c_uint32(), C.c_uint32()
        _ok(L.bladerf_set_sample_rate(d, ch, int(fs_hz), C.byref(fs_real)), "tasa")
        _ok(L.bladerf_set_bandwidth(d, ch, int(bw_hz), C.byref(bw_real)), "ancho de banda")
        _ok(L.bladerf_set_frequency(d, ch, int(round(freq_hz))), "frecuencia")
        if PUERTOS[puerto][1] == "rx":
            _ok(L.bladerf_set_gain_mode(d, ch, _GAIN_MGC), "AGC apagado")
        _ok(L.bladerf_set_gain(d, ch, int(round(ganancia_db))), "ganancia")
        # En RX, la ganancia releída aquí es la de la última vez que el receptor estuvo
        # activo (visto el 14/12/2026): la pedida se aplica al habilitarlo. La lectura
        # válida es ``ganancia_en_rx_db``, que devuelve ``rx()``.
        f_leida, g_leida = C.c_uint64(), C.c_int()
        _ok(L.bladerf_get_frequency(d, ch, C.byref(f_leida)), "leer frecuencia")
        _ok(L.bladerf_get_gain(d, ch, C.byref(g_leida)), "leer ganancia")
        return {"puerto": puerto, "fs_hz": fs_real.value, "bw_hz": bw_real.value,
                "freq_pedida_hz": float(freq_hz), "freq_leida_hz": int(f_leida.value),
                "ganancia_pedida_db": float(ganancia_db), "ganancia_leida_db": g_leida.value}

    def biastee(self, puerto: str, encendido: bool) -> bool:
        L, d, ch = self._L, self._dev, _canal(puerto)
        _ok(L.bladerf_set_bias_tee(d, ch, bool(encendido)), "bias-tee")
        estado = C.c_bool()
        _ok(L.bladerf_get_bias_tee(d, ch, C.byref(estado)), "leer bias-tee")
        return bool(estado.value)

    def modos_loopback(self) -> dict[str, int]:
        p = C.POINTER(_ModoLoopback)()
        n = _ok(self._L.bladerf_get_loopback_modes(self._dev, C.byref(p)), "modos de loopback")
        return {p[i].name.decode(): p[i].mode for i in range(n)}

    def loopback(self, nombre: str):
        modos = self.modos_loopback()
        if nombre not in modos:
            raise ErrorBladeRF(f"loopback '{nombre}' no soportado; hay: {sorted(modos)}")
        _ok(self._L.bladerf_set_loopback(self._dev, modos[nombre]), "loopback")

    # --- recepción ---
    def rx(self, puerto: str, n: int, descartar: int = DESCARTE) -> tuple[np.ndarray, dict]:
        """Captura ``n`` muestras de un RX. Devuelve IQ complejo (1.0 = fondo de escala)
        y estadísticas de continuidad: muestras perdidas por timestamp y overruns. Las del
        arranque (primeras ``ARRANQUE`` muestras) se tiran y se informan aparte."""
        L, d, ch = self._L, self._dev, _canal(puerto)
        bloque = 32768
        _ok(L.bladerf_sync_config(d, _RX_X1, _SC16_Q11_META, 32, bloque, 16, 3500), "sync_config RX")
        _ok(L.bladerf_enable_module(d, ch, True), "habilitar RX")
        total = n + descartar
        buf = np.empty(2 * bloque, dtype=np.int16)
        salida = np.empty(2 * (total + bloque), dtype=np.int16)
        llenas, perdidas, overruns, ts_esperado = 0, 0, 0, None
        tiradas, perdidas_arranque = 0, 0
        t0 = time.time()
        try:
            while llenas < total:
                meta = _Meta()
                meta.flags = _META_FLAG_RX_NOW
                _ok(L.bladerf_sync_rx(d, buf.ctypes.data, bloque, C.byref(meta), 5000), "sync_rx")
                k = meta.actual_count
                if tiradas < ARRANQUE:
                    if ts_esperado is not None:
                        perdidas_arranque += int(meta.timestamp) - int(ts_esperado)
                    ts_esperado = meta.timestamp + k
                    tiradas += k
                    continue
                if meta.status & _META_STATUS_OVERRUN:
                    overruns += 1
                if meta.timestamp != ts_esperado:
                    perdidas += int(meta.timestamp) - int(ts_esperado)
                ts_esperado = meta.timestamp + k
                salida[2 * llenas:2 * (llenas + k)] = buf[:2 * k]
                llenas += k
            g_rx = C.c_int()
            _ok(L.bladerf_get_gain(d, ch, C.byref(g_rx)), "leer ganancia en RX")
        finally:
            L.bladerf_enable_module(d, ch, False)
        dur = time.time() - t0
        iq = salida[2 * descartar:2 * total].astype(np.float32).view(np.complex64) / 2048.0
        return iq, {"muestras": int(n), "perdidas_por_timestamp": int(perdidas),
                    "overruns": int(overruns), "segundos": round(dur, 3),
                    "perdidas_en_arranque": int(perdidas_arranque),
                    "ganancia_en_rx_db": g_rx.value}

    # --- transmisión de un tono continuo (hilo) ---
    def tx_tono(self, puerto: str, offset_hz: float, amplitud: float = 0.5, fs_hz: int = FS_HZ):
        bloque = _bloque_tono(offset_hz, amplitud, fs_hz)
        L, d, ch = self._L, self._dev, _canal(puerto)
        _ok(L.bladerf_sync_config(d, _TX_X1, _SC16_Q11, 32, 16384, 16, 3500), "sync_config TX")
        _ok(L.bladerf_enable_module(d, ch, True), "habilitar TX")
        parar = threading.Event()
        errores: list[str] = []

        def bucle():
            try:
                while not parar.is_set():
                    _ok(L.bladerf_sync_tx(d, bloque.ctypes.data, len(bloque) // 2, None, 5000), "sync_tx")
                cero = np.zeros_like(bloque)
                for _ in range(4):        # vaciar los buffers con ceros antes de apagar
                    L.bladerf_sync_tx(d, cero.ctypes.data, len(cero) // 2, None, 5000)
            except Exception as e:      # noqa: BLE001 — se reporta al parar
                errores.append(str(e))

        hilo = threading.Thread(target=bucle, daemon=True)
        hilo.errores = errores  # type: ignore[attr-defined]
        hilo.start()
        self._tx_hilos[puerto] = (hilo, parar)
        time.sleep(0.2)                 # que el tono esté saliendo antes de medir

    def tx_parar(self, puerto: str):
        if puerto not in self._tx_hilos:
            return
        hilo, parar = self._tx_hilos.pop(puerto)
        parar.set()
        hilo.join(timeout=10)
        self._L.bladerf_enable_module(self._dev, _canal(puerto), False)
        if hilo.errores:  # type: ignore[attr-defined]
            raise ErrorBladeRF("TX: " + "; ".join(hilo.errores))  # type: ignore[attr-defined]


def _bloque_tono(offset_hz: float, amplitud: float, fs_hz: int) -> np.ndarray:
    """1 ms de tono complejo, entero en ciclos → se repite sin saltos de fase."""
    n = fs_hz // 1000
    if abs(offset_hz) % 1000:
        raise ValueError("el offset del tono debe ser múltiplo de 1 kHz")
    if not 0 < amplitud <= 0.9:
        raise ValueError("amplitud entre 0 y 0.9 del fondo de escala")
    t = np.arange(n)
    s = amplitud * np.exp(2j * np.pi * offset_hz * t / fs_hz)
    iq = np.empty(2 * n, dtype=np.int16)
    iq[0::2] = np.round(s.real * 2047)
    iq[1::2] = np.round(s.imag * 2047)
    return iq


def listar_serials() -> list[str]:
    """Serials de los bladeRF conectados, vía ``bladeRF-cli -p``."""
    import subprocess
    try:
        out = subprocess.run(["bladeRF-cli", "-p"], capture_output=True, text=True, timeout=20).stdout
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return []
    return [ln.split(":", 1)[1].strip() for ln in out.splitlines() if ln.strip().startswith("Serial")]


# --------------------------------------------------------------------------
# Simulador (solo para probar los scripts sin placas)
# --------------------------------------------------------------------------

class BancoSimulado:
    """Estado compartido entre tarjetas simuladas: qué está conectado a qué.

    ``cables``: (serial_tx, puerto_tx) → (serial_rx, puerto_rx, atenuación_dB).
    ``antena``: (serial, puerto) → True si el RX tiene antena (ve el "aire").
    ``accesorio``: (serial, puerto) → "bt100" | "bt200".
    """
    cables: dict = {}
    antena: dict = {}
    accesorio: dict = {}
    # emisoras inventadas del "aire": (f_centro_Hz, ancho_Hz, dBm en la entrada del RX)
    aire = [(98.1e6, 0.2e6, -45.0), (101.7e6, 0.2e6, -55.0), (587.14e6, 5.6e6, -62.0),
            (771e6, 10e6, -58.0), (881.5e6, 5e6, -52.0), (1960e6, 15e6, -60.0)]
    ppm = {}            # serial → error de reloj en ppm
    tx_activos: dict = {}   # (serial, puerto) → (freq_abs_Hz, p_dBm)


class TarjetaSimulada:
    simulada = True

    def __init__(self, serial: str | None = None):
        self._serial = serial or "SIMULADA-A"
        self._cfg: dict = {}
        self._bias: dict = {}
        self._rng = np.random.default_rng(abs(hash(self._serial)) % 2**32)
        BancoSimulado.ppm.setdefault(self._serial, float(self._rng.uniform(-1, 1)))

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.cerrar()

    def cerrar(self):
        for k in [k for k in BancoSimulado.tx_activos if k[0] == self._serial]:
            BancoSimulado.tx_activos.pop(k)

    def serial(self):
        return self._serial

    def info(self):
        return {"serial": self._serial, "usb": "SuperSpeed (USB 3)", "libbladerf": "simulada",
                "firmware_fx3": "simulada", "fpga_cargada": True, "fpga": "simulada",
                "fpga_tamano_kle": 49, "temperatura_rfic_c": 45.0}

    def rango_ganancia(self, puerto):
        return (-15.0, 60.0, 1.0) if PUERTOS[puerto][1] == "rx" else (-23.75, 66.0, 0.25)

    def temperatura(self):
        return 45.0

    def configurar(self, puerto, freq_hz, ganancia_db, fs_hz=FS_HZ, bw_hz=BW_HZ):
        self._cfg[puerto] = (float(freq_hz), float(ganancia_db))
        return {"puerto": puerto, "fs_hz": fs_hz, "bw_hz": bw_hz, "freq_pedida_hz": float(freq_hz),
                "freq_leida_hz": int(round(freq_hz)), "ganancia_pedida_db": float(ganancia_db),
                "ganancia_leida_db": int(round(ganancia_db))}

    def biastee(self, puerto, encendido):
        self._bias[puerto] = bool(encendido)
        return bool(encendido)

    def modos_loopback(self):
        return {"none": 0, "firmware": 1, "rfic_bist": 9}

    def loopback(self, nombre):
        self._loopback = nombre

    def _ganancia_accesorio(self, puerto):
        acc = BancoSimulado.accesorio.get((self._serial, puerto))
        on = self._bias.get(puerto, False)
        if acc == "bt200":
            return 20.0 if on else -4.0
        if acc == "bt100":
            return 15.0 if on else -25.0
        return 0.0

    def rx(self, puerto, n, descartar=DESCARTE):
        f0, g = self._cfg[puerto]
        fs = FS_HZ
        mi_err = BancoSimulado.ppm[self._serial] * 1e-6
        t = np.arange(n) / fs
        g_acc = self._ganancia_accesorio(puerto)
        # dBm en la entrada → dBFS: dBFS = dBm + g − 10 (convención del simulador)
        ruido_dbm = -174 + 6 + 10 * np.log10(fs) + max(g_acc, 0)
        p_ruido = 10 ** ((ruido_dbm + g - 10) / 10) + 10 ** (-72 / 10)   # + piso del ADC
        x = np.sqrt(p_ruido / 2) * (self._rng.standard_normal(n) + 1j * self._rng.standard_normal(n))
        x += 10 ** (-55 / 20)                                             # fuga DC
        if BancoSimulado.antena.get((self._serial, puerto)):
            for fc, ancho, p_dbm in BancoSimulado.aire:
                df = fc - f0 * (1 + mi_err)
                if abs(df) < fs / 2 - ancho / 2:
                    amp = 10 ** ((p_dbm + g + g_acc - 10) / 20)
                    k = max(1, int(ancho / 50e3))
                    for off in np.linspace(-ancho / 2, ancho / 2, k):
                        x += amp / np.sqrt(k) * np.exp(1j * (2 * np.pi * (df + off) * t + self._rng.uniform(0, 6.3)))
        for (s_tx, p_tx), (f_tx, p_dbm) in BancoSimulado.tx_activos.items():
            destino = BancoSimulado.cables.get((s_tx, p_tx))
            if destino and destino[0] == self._serial and destino[1] == puerto:
                tx_err = BancoSimulado.ppm[s_tx] * 1e-6
                df = f_tx * (1 + tx_err) - f0 * (1 + mi_err)
                tx_acc = 0.0
                if BancoSimulado.accesorio.get((s_tx, p_tx)) == "bt100":
                    tx_acc = 15.0 if BancoSimulado.tx_bias.get((s_tx, p_tx)) else -25.0
                amp = 10 ** ((p_dbm + tx_acc - destino[2] + g - 10) / 20)
                x += amp * np.exp(2j * np.pi * df * t)
                x += amp * 10 ** (-45 / 20) * np.exp(-2j * np.pi * df * t)   # imagen IQ
        xi = np.clip(np.round(x.real * 2048), -2048, 2047)
        xq = np.clip(np.round(x.imag * 2048), -2048, 2047)
        iq = ((xi + 1j * xq) / 2048).astype(np.complex64)
        return iq, {"muestras": int(n), "perdidas_por_timestamp": 0, "overruns": 0, "segundos": n / fs,
                    "ganancia_en_rx_db": int(round(g))}

    def tx_tono(self, puerto, offset_hz, amplitud=0.5, fs_hz=FS_HZ):
        _bloque_tono(offset_hz, amplitud, fs_hz)       # mismas validaciones
        f0, g = self._cfg[puerto]
        p = p_tx_estimada_dbm(g) + 20 * np.log10(amplitud / 0.5)
        BancoSimulado.tx_activos[(self._serial, puerto)] = (f0 + offset_hz, p)
        BancoSimulado.tx_bias[(self._serial, puerto)] = self._bias.get(puerto, False)

    def tx_parar(self, puerto):
        BancoSimulado.tx_activos.pop((self._serial, puerto), None)


BancoSimulado.tx_bias = {}


def abrir(serial: str | None, simular: bool):
    return TarjetaSimulada(serial) if simular else Tarjeta(serial)


# --------------------------------------------------------------------------
# Análisis
# --------------------------------------------------------------------------

_ENBW_HANN = 1.5


def psd_dbfs(iq: np.ndarray, nfft: int = 4096, fs: float = FS_HZ) -> tuple[np.ndarray, np.ndarray]:
    """Welch (Hann, 50 %) normalizada para que un tono de fondo de escala marque 0 dBFS
    en su pico. Devuelve (frecuencias relativas Hz, dBFS por bin), con DC al centro."""
    w = np.hanning(nfft).astype(np.float32)
    paso = nfft // 2
    nseg = max(1, (len(iq) - nfft) // paso + 1)
    acc = np.zeros(nfft)
    for i in range(nseg):
        seg = iq[i * paso:i * paso + nfft]
        acc += np.abs(np.fft.fft(seg * w)) ** 2
    p = acc / nseg / (w.sum() ** 2)
    f = np.fft.fftshift(np.fft.fftfreq(nfft, 1 / fs))
    return f, 10 * np.log10(np.fft.fftshift(p) + 1e-20)


def piso_dbfs(psd_db: np.ndarray) -> float:
    """Piso como mediana de la PSD (robusta a tonos y al pico DC)."""
    return float(np.median(psd_db))


def tono(iq: np.ndarray, offset_hz: float, busqueda_hz: float = 50e3, fs: float = FS_HZ,
         nfft: int = 4096) -> dict:
    """Potencia (dBFS) del tono más fuerte cerca de ``offset_hz`` y su SNR contra el piso
    por bin. La potencia integra ±3 bins y corrige por el ENBW de la ventana Hann."""
    f, p = psd_dbfs(iq, nfft, fs)
    lin = 10 ** (p / 10)
    sel = np.where(np.abs(f - offset_hz) <= busqueda_hz)[0]
    k = sel[np.argmax(p[sel])]
    pot = lin[max(0, k - 3):k + 4].sum() / _ENBW_HANN
    piso = piso_dbfs(p)
    return {"f_pico_hz": float(f[k]), "potencia_dbfs": float(10 * np.log10(pot)),
            "piso_dbfs_por_bin": piso, "snr_db": float(10 * np.log10(pot) - piso)}


def frecuencia_fina(iq: np.ndarray, offset_aprox_hz: float, fs: float = FS_HZ) -> float:
    """Frecuencia de un tono con resolución de ~1 Hz: FFT larga + interpolación parabólica."""
    n = 1 << int(np.floor(np.log2(min(len(iq), 1 << 21))))
    x = iq[:n] * np.hanning(n)
    X = np.abs(np.fft.fft(x))
    f = np.fft.fftfreq(n, 1 / fs)
    vent = np.where(np.abs(f - offset_aprox_hz) < 100e3)[0]
    k = vent[np.argmax(X[vent])]
    a, b, c = np.log(X[k - 1] + 1e-20), np.log(X[k] + 1e-20), np.log(X[(k + 1) % n] + 1e-20)
    delta = 0.5 * (a - c) / (a - 2 * b + c) if (a - 2 * b + c) != 0 else 0.0
    return float(f[k] + delta * fs / n)


def recorte(iq: np.ndarray) -> float:
    """Fracción de muestras con I o Q en el fondo de escala (ADC saturado)."""
    lim = 2046 / 2048
    return float(np.mean((np.abs(iq.real) >= lim) | (np.abs(iq.imag) >= lim)))


def rms_dbfs(iq: np.ndarray) -> float:
    return float(10 * np.log10(np.mean(np.abs(iq) ** 2) + 1e-20))


def pico_dc_db(f: np.ndarray, p: np.ndarray) -> float:
    """Altura del bin DC sobre el piso (dB): diagnóstico de la fuga DC (MT-09 la mide bien)."""
    return float(p[np.argmin(np.abs(f))] - piso_dbfs(p))


# --------------------------------------------------------------------------
# Bitácora, argumentos y salida
# --------------------------------------------------------------------------

def argumentos_comunes(descripcion: str) -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=descripcion,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--serial", help="serial completo (bladeRF-cli -p). Sin él se abre la primera placa")
    ap.add_argument("--etiqueta", default=None,
                    help="nombre físico de la placa (A/B, pegado con cinta). Por defecto, el serial")
    ap.add_argument("--puertos", default="",
                    help='estado de cada puerto para la bitácora, p.ej. "rx1=antena,rx2=50ohm,tx1=abierto"')
    ap.add_argument("--nota", default="", help="comentario libre para la bitácora")
    ap.add_argument("--simular", action="store_true",
                    help="sin hardware: prueba el script con una placa simulada (cifras inventadas)")
    return ap


def guardar(test: str, etiqueta: str, datos: dict, args, figura=None) -> Path:
    """Escribe ``resultados/<etiqueta>/<test>_<fecha>.json`` (+ .png) y devuelve la ruta."""
    sello = _dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    carpeta = DIR_RESULTADOS / (("SIM_" if args.simular else "") + etiqueta)
    carpeta.mkdir(parents=True, exist_ok=True)
    ruta = carpeta / f"{test}_{sello}.json"
    registro = {
        "test": test, "fecha": _dt.datetime.now().isoformat(timespec="seconds"),
        "host": socket.gethostname(), "plataforma": platform.platform(),
        "simulado": bool(args.simular), "etiqueta": etiqueta,
        "puertos": args.puertos, "nota": args.nota, **datos,
    }
    ruta.write_text(json.dumps(registro, indent=2, ensure_ascii=False, default=_json_default))
    if figura is not None:
        figura.savefig(ruta.with_suffix(".png"), dpi=110, bbox_inches="tight")
    return ruta


def _json_default(o):
    if isinstance(o, (np.floating, np.integer)):
        return o.item()
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, Path):
        return str(o)
    raise TypeError(type(o))


def veredicto(nombre: str, ok: bool, detalle: str = "") -> dict:
    marca = "PASA " if ok else "FALLA"
    print(f"  [{marca}] {nombre}" + (f" — {detalle}" if detalle else ""))
    return {"criterio": nombre, "pasa": bool(ok), "detalle": detalle}


def resumen(criterios: list[dict]) -> bool:
    ok = all(c["pasa"] for c in criterios)
    print(f"\nResultado: {'APROBADO' if ok else 'NO APROBADO'} "
          f"({sum(c['pasa'] for c in criterios)}/{len(criterios)} criterios)")
    return ok


def figura():
    import matplotlib
    if os.environ.get("MPLBACKEND") is None:
        matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    return plt


def confirmar(texto: str, auto: bool) -> None:
    """Pausa para que el operador arme la conexión física. ``auto`` la salta (simulación)."""
    print(f"\n>>> {texto}")
    if not auto:
        input(">>> Enter cuando esté listo (Ctrl-C para abortar) ")

"""
generar_dataset_sintetico.py
============================
Generador de dataset sintético v3 (07/12/2026): capturas I/Q de 18.432 MHz.

Por qué cambió (reformulación del 09/11/2026, `IA/README.md`):
  - El bladeRF ya no puede capturar 56 MHz en campo (LO compartido RX1/RX2,
    tasa de interfaz fija de 18.432 MSPS). Cada captura ve 2-3 canales.
  - El generador v2 dibujaba el espectro directamente en dB, con un solo
    periodograma de ruido (otra estadística que la de calcular_psd), fuga al
    vecino invertida y SNR de ocupados entre 10 y 35 dB: el AUC de 1.0 del
    modelo v2 medía una tarea demasiado fácil.

Qué hace v3:
  - Simula MUESTRAS I/Q y las pasa por el mismo `calcular_psd` que la
    inferencia, así que la estadística del ruido es la real.
  - Geometrías VS2 (LO en el borde entre dos canales, 1 ms) y VS1 (LO en el
    centro del canal activo, ~4.17 ms).
  - ISDB-Tb: meseta de 5.572 MHz desplazada +1/7 MHz del centro del canal
    (`claudedocs/espectro_tv_digital_peru.md` §3.1), multitrayecto y hombros
    de intermodulación que decaen al alejarse del canal.
  - NTSC-M opcional (--prob_ntsc): portadoras de video, color y audio
    (posiciones del estándar; niveles supuestos, ver F_VIDEO_NTSC).
  - Opciones del 09/12/2026 (default apagadas, el default reproduce
    dataset_v3 bit a bit): --ntsc_fuera_canal (hombros de un NTSC sobre sus
    canales vecinos; un vecino libre sigue libre y su margen_db refleja la
    potencia) y --refuerzo_vecinos_vs2/_vs1 (casos "débil o libre junto a
    vecinos fuertes", ver SLOTS_REFUERZO).
  - Receptor: filtro del AD9361 (ondulación + caída en los bordes), piso de
    cuantización, fuga DC del LO e imagen I/Q.
  - El piso calibrado que ve el modelo tiene error de calibración (±0.25 dB)
    y no incluye el ruido ambiente (0-3 dB en la mitad de las capturas), que
    en campo sube el piso real por encima de la calibración con carga de 50 Ω.
  - SNR de ocupados de -8 a +50 dB (SNR de canal: potencia del primario sobre
    el ruido en 5.572 MHz), con 40 % de los casos bajo +6 dB.

Etiquetas por captura (N_SLOTS=4 slots; ver nucleo.offsets_geometria):
  etiquetas (4,)  1 ocupado, 0 libre, -1 sin etiqueta (slot vacío o canal
                  visible en menos del 30 %)
  margen_db (4,)  -10·log10(1 + potencia media sobre el piso en la ventana
                  del canal): 0 = limpio, negativo = hay potencia (del primario
                  si está ocupado, residual de vecinos/imagen si está libre)
  snr_db (4,)     SNR de canal del primario (NaN si libre)
  fraccion (4,)   fracción visible de la ventana del canal
  tipo_senal (4,) -1 sin slot, 0 libre, 1 ISDB-Tb, 2 NTSC-M

Uso:
  python generar_dataset_sintetico.py --n_muestras 12000 --salida ./dataset_v3
  python generar_dataset_sintetico.py --n_muestras 12000 --prob_ntsc 0.15 --salida ./dataset_v3_ntsc
  python generar_dataset_sintetico.py --n_muestras 12000 --prob_ntsc 0.25 --ntsc_fuera_canal \
      --refuerzo_vecinos_vs2 0.3 --refuerzo_vecinos_vs1 0.1 --salida ./dataset_v3b
"""

import os
import json
import argparse
from functools import lru_cache
import numpy as np
from tqdm import tqdm

from nucleo import (
    FS_SENSADO_HZ, PSD_LENGTH, MUESTRAS_VS1, MUESTRAS_VS2, N_SLOTS,
    GEOMETRIA_VS1, GEOMETRIA_VS2, MEDIA_VENTANA_CANAL_MHZ, MEDIA_ZONA_DC_MHZ,
    MEDIA_BANDA_UTIL_MHZ, ERROR_CALIBRACION_PISO_DB, caida_banda_util_db,
    borde_banda_util, UMBRAL_BORDE_BANDA_DB,
    FRACCION_MIN_ETIQUETA, offsets_geometria, fraccion_visible,
    iq_a_psd_rel_db, frecuencias_bins_mhz,
)

FS_MHZ = FS_SENSADO_HZ / 1e6

# ISDB-Tb (ABNT NBR 15601): meseta de 5.572 MHz, centro desplazado +1/7 MHz
ANCHO_ISDB_MHZ = 5.572
OFFSET_ISDB_MHZ = 1.0 / 7.0

# NTSC-M respecto al centro del canal (borde inferior + 1.25 / 4.83 / 5.75):
# posiciones del estándar (claudedocs/espectro_tv_digital_peru.md §4.2).
# Los NIVELES relativos y las formas de las bandas laterales de este modelo
# son rangos SUPUESTOS por nosotros, sin captura real ni norma nacional detrás
# (§8.2): portadora de video = mitad de la potencia del canal; luminancia
# continua 35 % (banda lateral vestigial que cae 20-30 dB/MHz bajo la
# portadora hasta -1.25 MHz; superior 4-9 dB/MHz hasta +4.2 MHz); color
# 15-25 dB bajo el video; audio FM 7-15 dB bajo la luminancia (gaussiana de
# 25 kHz).
F_VIDEO_NTSC = 1.25 - 3.0
F_COLOR_NTSC = 4.83 - 3.0
F_AUDIO_NTSC = 5.75 - 3.0

# Emisión fuera de canal de un transmisor NTSC (opción ntsc_fuera_canal,
# 09/12/2026). Sin ella, un NTSC fuerte no deja nada en los canales vecinos,
# a diferencia del ISDB-Tb (que tiene hombros de intermodulación). Rango
# SUPUESTO, de la misma familia que los hombros ISDB: arranca 38-55 dB bajo
# la densidad pico de luminancia en el borde del canal y cae 6-10 dB/MHz.
# No encontramos la máscara analógica que exige el MTC.
ARRANQUE_HOMBRO_NTSC_DB = (38.0, 55.0)
CAIDA_HOMBRO_NTSC_DB_MHZ = (6.0, 10.0)

# Refuerzo de casos difíciles (opción refuerzo_vecinos_*, 09/12/2026). El
# diagnóstico del modelo v3 (val+test de dataset_v3) mostró que los 17
# ocupados VS2 que se escapan (p < UMBRAL_LIBRE) tienen todos SNR < -4 dB;
# 16/17 tienen un canal adyacente ocupado y 11/17 uno fuerte (>= 20 dB): un
# factor de riesgo, no el único caso. En
# contrafactuales pareados, con los demás canales libres la tasa de escape en
# VS2 cae de ~5 % a ~1 % y con vecinos fuertes sube a 21-39 %. La fuga DC no
# influyó, pero solo porque la sintética es un tono de ancho cero que
# corregir_dc_offset borra: una fuga real con ancho queda por medir (4a-0).
# Un canal libre junto a un vecino fuerte tiene energía de los hombros del
# vecino y está etiquetado libre; el modelo aprende a ignorar energía débil junto a un vecino fuerte.
# Con probabilidad refuerzo_vecinos_vs2 (o _vs1) por captura se elige un slot
# que decide (VS2: ±3; VS1: ±6), sus dos adyacentes se ponen ocupados y
# fuertes con probabilidad PROB_VECINO_FUERTE cada uno, y el slot queda
# ocupado débil o libre con 50/50 (pares contrastivos: sin los libres, el
# modelo aprendería "vecinos fuertes => ocupado").
SLOTS_REFUERZO = {GEOMETRIA_VS2: (-3.0, 3.0), GEOMETRIA_VS1: (-6.0, 6.0)}
PROB_VECINO_FUERTE = 0.8
SNR_VECINO_FUERTE_DB = (20.0, 50.0)
SNR_REFUERZO_DEBIL_DB = (-8.0, -3.0)

TIPO_SIN_SLOT, TIPO_LIBRE, TIPO_ISDB, TIPO_NTSC = -1, 0, 1, 2

# Canales simulados por geometría (offset del centro respecto al LO, MHz).
# Incluyen canales sin etiqueta cuyos hombros llegan a la banda capturada.
OFFSETS_SIMULADOS = {
    GEOMETRIA_VS2: [-15.0, -9.0, -3.0, 3.0, 9.0, 15.0],
    GEOMETRIA_VS1: [-12.0, -6.0, 0.0, 6.0, 12.0],
}


# ─────────────────────────────────────────────────────────────────────────────
# COMPONENTES ESPECTRALES (densidad relativa al ruido térmico, lineal)
# ─────────────────────────────────────────────────────────────────────────────

def densidad_isdb(f: np.ndarray, offset: float, snr_db: float,
                  rng: np.random.Generator) -> np.ndarray:
    """
    Densidad de un ISDB-Tb centrado en `offset` (centro del canal). Dentro de
    la meseta vale 10^(snr/10) en promedio, de modo que la potencia sobre
    5.572 MHz es la SNR de canal pedida.
    """
    fc = offset + OFFSET_ISDB_MHZ
    d = np.abs(f - fc)
    media = ANCHO_ISDB_MHZ / 2
    nivel = 10 ** (snr_db / 10)

    # Meseta con bordes de ~30 kHz (filtro de máscara del transmisor)
    borde = 0.03
    meseta = 0.5 * (1.0 - np.tanh((d - media) / (borde / 2)))   # logística sin overflow

    # Multitrayecto: 1-2 ecos con retardo 0.3-5 µs -> ondulación en frecuencia
    h = np.ones_like(f, dtype=complex)
    for _ in range(int(rng.integers(0, 3))):
        a = rng.uniform(0.05, 0.5)
        tau_us = rng.uniform(0.3, 5.0)
        h += a * np.exp(-2j * np.pi * (f - fc) * tau_us + 1j * rng.uniform(0, 2 * np.pi))
    rizo = np.abs(h) ** 2
    rizo /= np.mean(rizo[d <= media]) if np.any(d <= media) else 1.0

    # Hombros de intermodulación del transmisor: arrancan 38-55 dB bajo la
    # meseta en el borde del canal y caen ~6-10 dB/MHz al alejarse
    arranque = rng.uniform(38, 55)
    caida = rng.uniform(6, 10)
    fuera = np.clip(d - media, 0, None)
    hombro = 10 ** (-(arranque + caida * fuera) / 10) * (d > media)

    return nivel * (meseta * rizo + hombro)


def densidad_ntsc_continua(f: np.ndarray, offset: float, p_total: float,
                           rng: np.random.Generator, fuera_canal: bool = False) -> np.ndarray:
    """
    Parte continua de un NTSC-M (bandas laterales de luminancia y audio FM),
    como densidad relativa al ruido. Las portadoras van aparte como tonos.
    p_total: potencia total del canal relativa a N0·1 MHz.
    fuera_canal: agrega la emisión fuera de canal (hombros a ambos lados del
    canal, ARRANQUE/CAIDA_HOMBRO_NTSC). Sus sorteos van DESPUÉS de los de
    siempre, así que con False la salida y el RNG no cambian.
    """
    fv = offset + F_VIDEO_NTSC
    fa = offset + F_AUDIO_NTSC
    dist = f - fv
    caida_inf = rng.uniform(20, 30)    # dB/MHz (banda lateral vestigial)
    caida_sup = rng.uniform(4, 9)      # dB/MHz
    forma = np.where(dist < 0, 10 ** (caida_inf * dist / 10), 10 ** (-caida_sup * dist / 10))
    forma[(dist > 4.2) | (dist < -1.25)] = 0.0
    lum = forma / (np.sum(forma) * (f[1] - f[0]) + 1e-12)          # integra a 1 (por MHz)
    audio = np.exp(-0.5 * ((f - fa) / 0.025) ** 2)
    audio /= np.sum(audio) * (f[1] - f[0]) + 1e-12
    rel_audio = 10 ** (-rng.uniform(7, 15) / 10)
    dens = p_total * (0.35 * lum + 0.5 * rel_audio * audio)
    if fuera_canal:
        arranque = rng.uniform(*ARRANQUE_HOMBRO_NTSC_DB)
        caida = rng.uniform(*CAIDA_HOMBRO_NTSC_DB_MHZ)
        fuera = np.abs(f - offset) - 3.0                           # MHz fuera del canal
        pico = p_total * 0.35 * float(np.max(lum))
        dens = dens + pico * 10 ** (-(arranque + caida * np.clip(fuera, 0, None)) / 10) * (fuera > 0)
    return dens


def parametros_ad9361(rng: np.random.Generator) -> dict:
    """Sortea los parámetros del filtro de recepción (mismo orden de sorteo que siempre)."""
    amp = rng.uniform(0.1, 0.4)
    ciclos = rng.uniform(0.05, 0.15)
    fase = rng.uniform(0, 2 * np.pi)
    inicio = rng.uniform(7.6, 8.0)
    fondo = rng.uniform(20, 30)
    return {"ripple_db": float(amp), "ripple_ciclos_por_mhz": float(ciclos),
            "ripple_fase": float(fase), "inicio_caida_mhz": float(inicio),
            "fondo_db": float(fondo)}


def respuesta_ad9361_params(f: np.ndarray, p: dict) -> np.ndarray:
    """|H(f)|² del filtro de recepción: ondulación suave y caída en los bordes."""
    ripple = p["ripple_db"] * np.sin(2 * np.pi * p["ripple_ciclos_por_mhz"] * f
                                     + p["ripple_fase"])
    inicio = p["inicio_caida_mhz"]
    fondo = p["fondo_db"]
    caida = -fondo * np.clip((np.abs(f) - inicio) / (FS_MHZ / 2 - inicio), 0, None) ** 2
    return 10 ** ((ripple + caida) / 10)


@lru_cache(maxsize=None)
def _pisos_equipos_generador(n_equipos: int = 4000, semilla: int = 0) -> np.ndarray:
    """
    (n_equipos, PSD_LENGTH): piso calibrado 10·log10(|H|² + q) en los bins de
    la PSD (el que ve el modelo al entrenar) para `n_equipos` sorteos de
    parametros_ad9361. Determinista (semilla propia, no toca ningún RNG del
    generador). Base de los rangos que usa calibrar_piso.py.
    """
    rng = np.random.default_rng(semilla)
    fb_ = frecuencias_bins_mhz()
    q = 10 ** (Q_CUANTIZACION_DB / 10)
    return np.array([10 * np.log10(respuesta_ad9361_params(fb_, parametros_ad9361(rng)) + q)
                     for _ in range(n_equipos)])


@lru_cache(maxsize=None)
def rango_caida_banda_util_db(n_equipos: int = 4000, semilla: int = 0,
                              media_banda_mhz: float = MEDIA_BANDA_UTIL_MHZ) -> tuple:
    """
    Rango (mín, máx) de la caída del piso calibrado en ±media_banda_mhz que
    produce el modelo de receptor de este generador (ambos lados), medida
    igual que en campo: nucleo.caida_banda_util_db sobre
    _pisos_equipos_generador. calibrar_piso.py compara la caída medida en
    banco contra este rango.
    """
    caidas = [c for p in _pisos_equipos_generador(n_equipos, semilla)
              for c in caida_banda_util_db(p, media_banda_mhz)]
    return float(np.min(caidas)), float(np.max(caidas))


@lru_cache(maxsize=None)
def rango_borde_banda_util_mhz(n_equipos: int = 4000, semilla: int = 0,
                               umbral_db: float = UMBRAL_BORDE_BANDA_DB) -> tuple:
    """
    Rango (mín, máx) del borde de -umbral_db (|borde|, ambos lados) que
    produce el modelo de receptor de este generador, con la MISMA medida que
    calibrar_piso.py (nucleo.borde_banda_util) sobre
    _pisos_equipos_generador. La caída en ±8.6 MHz sola no basta: un filtro
    que empieza a caer antes pero más suave puede dar la misma caída ahí.
    """
    fb_ = frecuencias_bins_mhz()
    bordes = []
    for p in _pisos_equipos_generador(n_equipos, semilla):
        b = borde_banda_util(fb_, p, umbral_db)
        bordes += [abs(b["borde_izq_mhz"]), b["borde_der_mhz"]]
    return float(np.min(bordes)), float(np.max(bordes))


def respuesta_ad9361(f: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """|H(f)|² con parámetros sorteados (un "equipo" distinto por captura)."""
    return respuesta_ad9361_params(f, parametros_ad9361(rng))


# ─────────────────────────────────────────────────────────────────────────────
# UNA CAPTURA
# ─────────────────────────────────────────────────────────────────────────────

def _snr_aleatoria(rng: np.random.Generator) -> float:
    return rng.uniform(-8, 6) if rng.random() < 0.4 else rng.uniform(6, 50)


# Nivel del piso de cuantización del modelo de receptor (relativo al ruido
# térmico de una muestra) — constante del simulador, no del sistema.
Q_CUANTIZACION_DB = -25.0


def sortear_ocupacion(offsets: list, p_sesion: float, rng: np.random.Generator,
                      prob_ntsc: float = 0.0) -> tuple:
    """Estado, tipo y SNR de cada offset simulado (dicts indexados por offset)."""
    estado, tipo, snr = {}, {}, {}
    for off in offsets:
        ocupado = rng.random() < p_sesion
        estado[off] = int(ocupado)
        if ocupado:
            tipo[off] = TIPO_NTSC if (prob_ntsc > 0 and rng.random() < prob_ntsc) else TIPO_ISDB
            snr[off] = _snr_aleatoria(rng)
        else:
            tipo[off] = TIPO_LIBRE
            snr[off] = np.nan
    return estado, tipo, snr


def aplicar_refuerzo_vecinos(geometria: int, estado: dict, tipo: dict, snr: dict,
                             rng: np.random.Generator, prob_ntsc: float = 0.0) -> float:
    """
    Caso difícil "débil o libre junto a vecinos fuertes" (ver SLOTS_REFUERZO).
    Modifica estado/tipo/snr en el lugar. Devuelve el offset del slot elegido.
    """
    def _tipo():
        return TIPO_NTSC if (prob_ntsc > 0 and rng.random() < prob_ntsc) else TIPO_ISDB
    slots = SLOTS_REFUERZO[geometria]
    obj = slots[int(rng.integers(len(slots)))]
    for d in (-6.0, 6.0):
        v = obj + d
        if v in estado and rng.random() < PROB_VECINO_FUERTE:
            estado[v], tipo[v], snr[v] = 1, _tipo(), rng.uniform(*SNR_VECINO_FUERTE_DB)
    if rng.random() < 0.5:
        estado[obj], tipo[obj], snr[obj] = 1, _tipo(), rng.uniform(*SNR_REFUERZO_DEBIL_DB)
    else:
        estado[obj], tipo[obj], snr[obj] = 0, TIPO_LIBRE, np.nan
    return obj


def senal_primarios(f: np.ndarray, offsets: list, estado: dict, tipo: dict, snr: dict,
                    rng: np.random.Generator, rngs_forma: dict = None,
                    ntsc_fuera_canal: bool = False) -> tuple:
    """
    Señal compleja de los primarios en banda base (unidades: varianza del
    ruido térmico = 1 por muestra), antes del receptor.

    Args:
        f:          frecuencias en orden FFT (MHz), longitud n
        rngs_forma: opcional {offset: Generator} para sortear la forma de cada
                    primario (multitrayecto, hombros, NTSC) con un RNG propio;
                    así un mismo transmisor se ve igual en todas las capturas
                    de una sesión simulada. Sin él, todo sale de `rng` en el
                    orden histórico del generador.
        ntsc_fuera_canal: emisión fuera de canal de los NTSC (default False).

    Returns: (sig (n,) complejo, dens (n,) densidad relativa, tonos [(f, p)])
    """
    n = len(f)
    dens = np.zeros(n)
    tonos = []   # (f_mhz, potencia relativa a la varianza del ruido)
    b_ref = ANCHO_ISDB_MHZ / FS_MHZ      # fracción de la banda que ocupa B_ref
    for off in offsets:
        if not estado[off]:
            continue
        r = rngs_forma[off] if rngs_forma is not None else rng
        if tipo[off] == TIPO_ISDB:
            dens += densidad_isdb(f, off, snr[off], r)
        else:
            p_tot = 10 ** (snr[off] / 10) * ANCHO_ISDB_MHZ      # en unidades N0·MHz
            dens += densidad_ntsc_continua(f, off, p_tot, r, fuera_canal=ntsc_fuera_canal)
            p_var = 10 ** (snr[off] / 10) * b_ref               # en unidades de varianza
            tonos.append((off + F_VIDEO_NTSC, 0.5 * p_var))
            tonos.append((off + F_COLOR_NTSC, 0.5 * p_var * 10 ** (-r.uniform(15, 25) / 10)))

    # Señal en el tiempo: ruido gaussiano coloreado por la densidad
    x_f = (rng.standard_normal(n) + 1j * rng.standard_normal(n)) / np.sqrt(2)
    sig = np.sqrt(n) * np.fft.ifft(np.sqrt(dens) * x_f)
    t = np.arange(n) / FS_MHZ    # µs
    for f_t, p_t in tonos:
        if abs(f_t) < FS_MHZ / 2:
            sig += np.sqrt(p_t) * np.exp(2j * np.pi * f_t * t + 1j * rng.uniform(0, 2 * np.pi))
    return sig, dens, tonos


def receptor_ad9361(sig: np.ndarray, f: np.ndarray, rng: np.random.Generator,
                    equipo: dict = None, ambiente_db: float = None) -> tuple:
    """
    Cadena de recepción simulada: imagen I/Q, ruido térmico + ambiente, filtro
    del AD9361, piso de cuantización y fuga DC. Devuelve I/Q crudo en unidades
    de varianza del ruido térmico (sin escalar a SC16).

    Args:
        equipo: None -> cada parámetro del receptor se sortea en esta captura
                (orden histórico del generador). Si es un dict, fija el
                "equipo" (un bladeRF concreto): claves `ad9361` (dict de
                parametros_ad9361), `eps_iq` (amplitud de la imagen),
                `dc_db` (fuga DC sobre el ruido de un bin de 48 kHz), `dc_fase`
                y opcional `q_db` (piso de cuantización).
        ambiente_db: None -> se sortea (0-3 dB en la mitad de los casos);
                un número lo fija (0 para una carga de 50 Ω).

    Returns: (rx (n,) complejo, info dict con eps, ambiente_db, h2, q, dc_db)
    """
    n = len(f)
    # Imagen I/Q (rechazo 50-65 dB tras la calibración de seguimiento)
    eps = equipo["eps_iq"] if equipo is not None else 10 ** (-rng.uniform(50, 65) / 20)
    sig = sig + eps * np.conj(sig)

    # Ruido térmico + ambiente (este último no lo incluye la calibración)
    if ambiente_db is None:
        ambiente_db = rng.uniform(0, 3) if rng.random() < 0.5 else 0.0
    ruido = (rng.standard_normal(n) + 1j * rng.standard_normal(n)) / np.sqrt(2)
    ruido *= np.sqrt(10 ** (ambiente_db / 10))

    # Filtro del receptor sobre señal + ruido, luego cuantización y fuga DC
    h2 = respuesta_ad9361(f, rng) if equipo is None else respuesta_ad9361_params(f, equipo["ad9361"])
    rx = np.fft.ifft(np.sqrt(h2) * np.fft.fft(sig + ruido))
    q_db = Q_CUANTIZACION_DB if equipo is None else equipo.get("q_db", Q_CUANTIZACION_DB)
    q = 10 ** (q_db / 10)
    rx += np.sqrt(q) * (rng.standard_normal(n) + 1j * rng.standard_normal(n)) / np.sqrt(2)
    if equipo is None:
        dc_db = rng.uniform(0, 15)     # sobre el ruido de un bin de 48 kHz
        dc_fase = rng.uniform(0, 2 * np.pi)
    else:
        dc_db, dc_fase = equipo["dc_db"], equipo["dc_fase"]
    dc_ancho_khz = 0.0 if equipo is None else float(equipo.get("dc_ancho_khz", 0.0))
    if dc_ancho_khz > 0:
        # Fuga DC con ancho (solo para simular un equipo concreto, p. ej. en
        # simular_sesion_bladerf.py): ruido complejo de espectro rectangular
        # |f| <= dc_ancho_khz con la misma potencia total que el tono. El
        # camino equipo=None (dataset sintético) no pasa por acá.
        x = rng.standard_normal(n) + 1j * rng.standard_normal(n)
        x = np.fft.ifft(np.fft.fft(x) * (np.abs(f) <= dc_ancho_khz / 1e3))
        x *= np.sqrt(10 ** (dc_db / 10) / PSD_LENGTH / max(float(np.mean(np.abs(x) ** 2)), 1e-30))
        rx += x
    else:
        rx += np.sqrt(10 ** (dc_db / 10) / PSD_LENGTH) * np.exp(1j * dc_fase)
    return rx, {"eps": eps, "ambiente_db": ambiente_db, "h2": h2, "q": q, "dc_db": dc_db}


def generar_captura(geometria: int, ocupacion_media: float,
                    rng: np.random.Generator, prob_ntsc: float = 0.0,
                    ntsc_fuera_canal: bool = False, refuerzo_vecinos_vs2: float = 0.0,
                    refuerzo_vecinos_vs1: float = 0.0) -> dict:
    """
    Una captura sintética. Con ntsc_fuera_canal=False y refuerzo_vecinos_* = 0
    (defaults) no se hace ningún sorteo extra: reproduce dataset_v3 bit a bit.
    """
    n = MUESTRAS_VS2 if geometria == GEOMETRIA_VS2 else MUESTRAS_VS1
    f = np.fft.fftfreq(n, d=1.0 / FS_MHZ)          # MHz, orden FFT

    # Ocupación de la sesión (Beta centrada en ocupacion_media)
    a, b = ocupacion_media * 6, (1 - ocupacion_media) * 6
    p_sesion = rng.beta(max(a, 0.5), max(b, 0.5))

    offsets = OFFSETS_SIMULADOS[geometria]
    estado, tipo, snr = sortear_ocupacion(offsets, p_sesion, rng, prob_ntsc)
    q_ref = refuerzo_vecinos_vs2 if geometria == GEOMETRIA_VS2 else refuerzo_vecinos_vs1
    refuerzo = bool(q_ref > 0 and rng.random() < q_ref)
    if refuerzo:
        aplicar_refuerzo_vecinos(geometria, estado, tipo, snr, rng, prob_ntsc)
    sig, dens, tonos = senal_primarios(f, offsets, estado, tipo, snr, rng,
                                       ntsc_fuera_canal=ntsc_fuera_canal)
    rx, rxinfo = receptor_ad9361(sig, f, rng)
    eps, ambiente_db, h2, q = rxinfo["eps"], rxinfo["ambiente_db"], rxinfo["h2"], rxinfo["q"]

    # Piso calibrado (carga de 50 Ω: térmico + filtro + cuantización), con
    # error de calibración; no ve el ruido ambiente
    fb = frecuencias_bins_mhz()
    h2_b = np.interp(fb, np.fft.fftshift(f), np.fft.fftshift(h2))
    piso_cal = 10 * np.log10(h2_b + q) + rng.normal(0, ERROR_CALIBRACION_PISO_DB)

    # PSD por el mismo camino que la inferencia
    psd_rel = iq_a_psd_rel_db(rx, piso_cal)

    # Etiquetas por slot
    dens_img = dens + eps ** 2 * dens[(-np.arange(n)) % n]      # imagen en -f
    etiquetas = np.full(N_SLOTS, -1.0, np.float32)
    margen = np.zeros(N_SLOTS, np.float32)
    snr_out = np.full(N_SLOTS, np.nan, np.float32)
    fraccion = np.zeros(N_SLOTS, np.float32)
    tipo_out = np.full(N_SLOTS, TIPO_SIN_SLOT, np.int8)
    offs_out = np.full(N_SLOTS, np.nan, np.float32)
    for s, off in enumerate(offsets_geometria(geometria)):
        fr = fraccion_visible(off)
        offs_out[s] = off
        fraccion[s] = fr
        if fr < FRACCION_MIN_ETIQUETA:
            continue
        etiquetas[s] = estado[off]
        snr_out[s] = snr[off]
        tipo_out[s] = tipo[off]
        # Misma ventana que nucleo.mascara_bins: banda útil y sin zona DC
        ventana = (np.abs(f - off) <= MEDIA_VENTANA_CANAL_MHZ) & (np.abs(f) >= MEDIA_ZONA_DC_MHZ) \
            & (np.abs(f) <= MEDIA_BANDA_UTIL_MHZ)
        exceso = np.mean(dens_img[ventana])
        # Un tono de varianza p_t equivale a densidad media p_t·n/W en la ventana
        for f_t, p_t in tonos:
            if (abs(f_t - off) <= MEDIA_VENTANA_CANAL_MHZ and MEDIA_ZONA_DC_MHZ <= abs(f_t)
                    <= MEDIA_BANDA_UTIL_MHZ):
                exceso += p_t * n / max(int(np.sum(ventana)), 1)
        margen[s] = -10 * np.log10(1 + exceso)

    out = {
        "psd_rel_db": psd_rel.astype(np.float32),
        "geometria":  np.int8(geometria),
        "offsets":    offs_out,
        "etiquetas":  etiquetas,
        "margen_db":  margen,
        "snr_db":     snr_out,
        "fraccion":   fraccion,
        "tipo_senal": tipo_out,
        "ambiente_db": np.float32(ambiente_db),
    }
    if refuerzo_vecinos_vs2 > 0 or refuerzo_vecinos_vs1 > 0:
        out["refuerzo"] = np.int8(refuerzo)     # solo con la opción activa (v3 no lo trae)
    return out


# ─────────────────────────────────────────────────────────────────────────────
# CONSTRUCCIÓN DEL DATASET
# ─────────────────────────────────────────────────────────────────────────────

def construir_dataset(n_muestras: int = 12000, ocupacion_media: float = 0.4,
                      salida: str = "./dataset_v3", semilla: int = 42,
                      prob_ntsc: float = 0.0, ntsc_fuera_canal: bool = False,
                      refuerzo_vecinos_vs2: float = 0.0, refuerzo_vecinos_vs1: float = 0.0) -> dict:
    rng = np.random.default_rng(semilla)
    splits = {"train": 0.70, "val": 0.15, "test": 0.15}
    for split in splits:
        os.makedirs(os.path.join(salida, split), exist_ok=True)

    n_train = int(n_muestras * splits["train"])
    n_val = int(n_muestras * splits["val"])
    plan = ["train"] * n_train + ["val"] * n_val + ["test"] * (n_muestras - n_train - n_val)
    rng.shuffle(plan)
    contadores = {s: 0 for s in splits}

    n_valid = n_ocup = n_ntsc = n_debil = n_ref = 0
    print(f"\nGenerando {n_muestras} capturas sintéticas v3 (18.432 MHz, VS1/VS2)...")
    print(f"  Ocupación media: {ocupacion_media:.0%} | NTSC-M: {prob_ntsc:.0%}"
          f" | NTSC fuera de canal: {ntsc_fuera_canal} | refuerzo vecinos VS2/VS1: "
          f"{refuerzo_vecinos_vs2:.0%}/{refuerzo_vecinos_vs1:.0%}")
    for split in tqdm(plan, desc="Generando"):
        geometria = GEOMETRIA_VS2 if rng.random() < 0.5 else GEOMETRIA_VS1
        m = generar_captura(geometria, ocupacion_media, rng, prob_ntsc, ntsc_fuera_canal,
                            refuerzo_vecinos_vs2, refuerzo_vecinos_vs1)
        ruta = os.path.join(salida, split, f"muestra_{contadores[split]:06d}.npz")
        np.savez_compressed(ruta, **m)
        contadores[split] += 1
        val = m["etiquetas"] >= 0
        n_valid += int(val.sum())
        n_ocup += int((m["etiquetas"] == 1).sum())
        n_ntsc += int((m["tipo_senal"] == TIPO_NTSC).sum())
        n_debil += int(np.sum((m["etiquetas"] == 1) & (m["snr_db"] < 6)))
        n_ref += int(m.get("refuerzo", 0))

    meta = {
        "version": "v3",
        "n_muestras": n_muestras, "splits": contadores, "semilla": semilla,
        "ocupacion_media": ocupacion_media, "prob_ntsc": prob_ntsc,
        "ntsc_fuera_canal": bool(ntsc_fuera_canal),
        "refuerzo_vecinos_vs2": refuerzo_vecinos_vs2, "refuerzo_vecinos_vs1": refuerzo_vecinos_vs1,
        "capturas_con_refuerzo": n_ref,
        "fs_hz": FS_SENSADO_HZ, "psd_length": PSD_LENGTH,
        "muestras_vs2": MUESTRAS_VS2, "muestras_vs1": MUESTRAS_VS1,
        "etiquetas_validas": n_valid, "balance_ocupado": round(n_ocup / max(n_valid, 1), 3),
        "ocupados_ntsc": n_ntsc, "ocupados_snr_bajo_6db": n_debil,
        "nota": "psd_rel_db en dB sobre el piso calibrado; entrada = nucleo.escalar_entrada(psd_rel_db)",
    }
    with open(os.path.join(salida, "metadata.json"), "w") as fh:
        json.dump(meta, fh, indent=2)
    print(f"\nListo: {contadores} | balance ocupado {meta['balance_ocupado']:.1%} | "
          f"ocupados con SNR < 6 dB: {n_debil} | NTSC: {n_ntsc}")
    return meta


def visualizar(salida: str, n: int = 6):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from nucleo import frecuencias_bins_mhz
    d = os.path.join(salida, "train")
    archivos = sorted(os.listdir(d))[:n]
    fig, ejes = plt.subplots(n, 1, figsize=(10, 2.2 * n), sharex=True)
    fb = frecuencias_bins_mhz()
    for ax, a in zip(ejes, archivos):
        m = np.load(os.path.join(d, a))
        ax.plot(fb, m["psd_rel_db"], lw=0.7)
        txt = " | ".join(
            f"{o:+.0f}MHz:{'O' if e == 1 else 'L'}{'' if np.isnan(s) else f'({s:.0f}dB)'}"
            for o, e, s in zip(m["offsets"], m["etiquetas"], m["snr_db"]) if e >= 0)
        ax.set_title(f"{'VS1' if m['geometria'] else 'VS2'}  {txt}", fontsize=8)
        ax.set_ylabel("dB/piso")
    ejes[-1].set_xlabel("MHz respecto al LO")
    plt.tight_layout()
    ruta = os.path.join(salida, "verificacion_visual_v3.png")
    plt.savefig(ruta, dpi=110)
    print(f"Figura: {ruta}")


def main():
    p = argparse.ArgumentParser(description="Dataset sintético v3 (capturas I/Q de 18.432 MHz)")
    p.add_argument("--n_muestras", type=int, default=12000)
    p.add_argument("--ocupacion_media", type=float, default=0.4)
    p.add_argument("--salida", default="./dataset_v3")
    p.add_argument("--semilla", type=int, default=42)
    p.add_argument("--prob_ntsc", type=float, default=0.0,
                   help="probabilidad de que un canal ocupado sea NTSC-M (default 0)")
    p.add_argument("--ntsc_fuera_canal", action="store_true",
                   help="emisión fuera de canal de los NTSC (hombros sobre los canales vecinos)")
    p.add_argument("--refuerzo_vecinos_vs2", type=float, default=0.0,
                   help="prob. por captura VS2 del caso 'débil o libre junto a vecinos fuertes' (default 0)")
    p.add_argument("--refuerzo_vecinos_vs1", type=float, default=0.0,
                   help="idem para VS1 (slots ±6), default 0")
    p.add_argument("--visualizar", action="store_true")
    a = p.parse_args()
    construir_dataset(a.n_muestras, a.ocupacion_media, a.salida, a.semilla, a.prob_ntsc,
                      a.ntsc_fuera_canal, a.refuerzo_vecinos_vs2, a.refuerzo_vecinos_vs1)
    if a.visualizar:
        visualizar(a.salida)


if __name__ == "__main__":
    main()

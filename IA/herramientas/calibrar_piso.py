"""
calibrar_piso.py
================
Calibración del piso de ruido de RX2 del bladeRF con una carga de 50 Ω en
lugar de la antena, una ganancia fija por vez (AGC apagado), a 18.432 MSPS
y ancho de banda RF de 18 MHz por defecto. Produce los archivos de piso que
consumen las sesiones del dataset real v3 (`formato_bladerf.py`):

    pisos/piso_rx2_<serie>_g<G>.npz   (+ .json y .png de resumen)

**Qué va en la cadena durante la calibración.** El piso tiene que ser el de
la cadena de campo SIN la antena: si en campo hay LNA alimentado por el
bias-tee, la carga de 50 Ω va en la ENTRADA del LNA y el bias-tee queda
encendido (el piso lo domina el LNA). Si la sesión no usa LNA, la carga va
directo en RX2 y el bias-tee va APAGADO (con bias-tee encendido la carga
recibe 3.3 V DC). El archivo de piso guarda `lna` y `bias_tee`.

Modos:

  capturar   Escribe una carpeta de carga por ganancia (mismo layout que
             `simular_sesion_bladerf.py carga`: carga.json, capturas.csv,
             iq/*.sc16) con N capturas en cada uno de 2-3 LO de la banda.
             --backend bladerf-cli (default) usa
             formato_bladerf.generar_script_bladerf (SIN VERIFICAR EN
             HARDWARE); con --dry-run solo imprime el script.
             --backend simulado usa simular_sesion_bladerf.simular_carga
             (el simulador elige sus propios LO: k = i mod 19).
             --procesar encadena `procesar` sobre lo capturado.
  procesar   Desde carpetas de carga ya capturadas (reales o simuladas)
             escribe el piso y el diagnóstico.
  tono       TODO (no implementado, ver abajo).

Piso
----
piso_db = 10·log10( media LINEAL sobre capturas de 10^(PSD_i/10) ), con
PSD_i = nucleo.iq_a_psd_rel_db(iq_i, 0) = calcular_psd + corregir_dc_offset,
o sea exactamente el camino de la inferencia. Se promedia en potencia
lineal porque es la misma convención que usa el generador sintético con el
que se entrenó el modelo (`piso_cal = 10·log10(|H|² + q)`, el valor
esperado lineal de la PSD de ruido): así, en campo, psd_sobre_piso de una
captura de solo ruido queda con la misma media que en el entrenamiento. La
media en dB (que usaba el primer `derivar_piso_desde_carga`, ahora delegado aquí)
queda sesgada hacia abajo en ~10·log10(e)/(2·K_eq) ≈ 0.02-0.03 dB para una
captura VS2 (K_eq ≈ 90 segmentos equivalentes de Welch): despreciable
frente al ±0.25 dB de error de calibración que asume el generador, pero
inconsistente con él sin necesidad.

Diagnóstico (todo se reporta; NADA modifica nucleo.py):
  - piso_std_db (384,): dispersión entre capturas de la PSD en dB. Incluye
    la varianza propia del estimador de Welch de UNA captura (teórica
    ≈ 4.34/sqrt(K_eq) dB, también reportada). Lo comparable con el
    ±0.25 dB del generador (un desplazamiento ESCALAR del piso por
    captura) es la deriva de nivel entre capturas (std del nivel medio en
    banda de cada captura) y la diferencia de nivel entre LO.
  - Rechazo: si hay muestras saturadas, o la deriva de nivel entre
    capturas o la diferencia de nivel entre LO superan
    FACTOR_RECHAZO_CALIBRACION (4) × nucleo.ERROR_CALIBRACION_PISO_DB, el
    piso NO se escribe (ErrorCalibracion, código de salida ≠ 0). `--forzar`
    lo escribe con forzado=True y los motivos; el recolector no lo ofrece.
  - Banda útil: se mide la caída del piso en ±nucleo.MEDIA_BANDA_UTIL_MHZ
    respecto de la mediana central (0.2-4 MHz, sin DC), con
    nucleo.caida_banda_util_db, y se compara con el rango que produce el
    modelo de filtro del generador sintético
    (generar_dataset_sintetico.rango_caida_banda_util_db, ±TOLERANCIA_CAIDA_DB).
    Además se mide el borde de -3 dB (nucleo.borde_banda_util, región
    contigua sobre ref - --umbral_banda_db) y se compara con el rango de
    bordes del mismo generador (rango_borde_banda_util_mhz,
    ±TOLERANCIA_BORDE_MHZ): la caída en un solo punto no distingue un filtro
    que empieza antes pero cae más suave. Se avisa BANDA si cualquiera de
    los dos criterios sale de rango (evaluar_banda).
    LIMITACIÓN: con 50 Ω se mide la FORMA DEL RUIDO a la salida del filtro,
    no la respuesta del filtro a una señal. Donde el ruido analógico cae
    hasta el piso de cuantización/ruido de la etapa digital, la curva deja
    de bajar y la caída medida es menor que la real; y si el ruido de
    entrada es comparable con la cuantización (ganancia baja), la forma se
    aplana entera y el borde sale mal. Por eso se reporta `ruido_rms_lsb` y
    el margen sobre la cuantización. La medida directa de la respuesta es
    el modo `tono` (TODO).
  - Fuga DC: PSD SIN corregir_dc_offset, FFT de --n_fft_dc (4096) puntos
    (4.5 kHz por bin). Ancho = bins contiguos alrededor de DC que superan
    el piso local (mediana de un anillo --anillo_dc_mhz, 0.4-0.8 MHz) en
    más de --umbral_dc_db (3). Se compara el medio ancho con
    nucleo.MEDIA_ZONA_DC_MHZ (0.2 MHz) y con los ±3 bins (±144 kHz de
    centros, ±168 kHz de bordes) que interpola corregir_dc_offset. Con la
    ventana Hann, un tono puro ya ocupa ±2 bins: anchos de hasta ~±9 kHz
    son el límite de resolución, no un ancho medido: el resumen dice
    "≤ resolución, no resuelto" y el .npz trae dc_resuelta=False.

TODO modo `tono` (no implementado a propósito): medir la respuesta real del
filtro con un generador de señales externo, barriendo un tono CW de nivel
conocido (atenuado: ver la potencia máxima de entrada RX en
`SPECS EQUIPOS/SDR_ENLACE`) por offsets de -9.2 a +9.2 MHz respecto del
LO, una captura por offset, y tomando el pico de la PSD de 4096 puntos.
Requiere un generador que no está en `SPECS EQUIPOS/` y un procedimiento
de seguridad de nivel; no se escribe sin poder probarlo.

Uso:
  python herramientas/calibrar_piso.py capturar --serie 104e... --ganancias 20 30 40 \\
      --salida ~/tvws_capturas/bladerf/cargas_50ohm --dry-run
  python herramientas/calibrar_piso.py capturar --backend simulado --serie SIM0001 \\
      --ganancias 30 40 --salida /tmp/cargas --procesar --pisos /tmp/pisos
  python herramientas/calibrar_piso.py procesar --carga /tmp/cargas/carga_SIM0001_g40 \\
      --pisos /tmp/pisos
"""

import argparse
import csv
import datetime as dt
import json
import os
import sys

import numpy as np

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
sys.path.append(os.path.abspath(os.path.dirname(__file__)))
from nucleo import (  # noqa: E402
    FS_SENSADO_HZ, PSD_LENGTH, MUESTRAS_VS2, POSICIONES_VS2, BW_RF_RX2_HZ_DEFECTO,
    DESCARTE_INICIAL_MUESTRAS, ESCALA_SC16, MEDIA_BANDA_UTIL_MHZ, MEDIA_ZONA_DC_MHZ,
    BIN_MHZ, BINS_POR_TRAMO, N_BINS_MASCARA_DC, REF_CENTRAL_BANDA_MHZ, ERROR_CALIBRACION_PISO_DB,
    frecuencias_bins_mhz, calcular_psd, iq_a_psd_rel_db, caida_banda_util_db,
    borde_banda_util, UMBRAL_BORDE_BANDA_DB,
)
import formato_bladerf as fb  # noqa: E402

from generar_dataset_sintetico import rango_caida_banda_util_db, rango_borde_banda_util_mhz  # noqa: E402

UMBRAL_BANDA_DB = UMBRAL_BORDE_BANDA_DB
UMBRAL_DC_DB = 3.0
N_FFT_DC = 4096
ANILLO_DC_MHZ = (0.4, 0.8)
REF_CENTRAL_MHZ = REF_CENTRAL_BANDA_MHZ       # mediana de referencia de la banda útil
# Tolerancia sobre el rango de caída en ±MEDIA_BANDA_UTIL_MHZ que produce el
# generador: cubre el error estándar del piso medido por bin (~0.08 dB con
# 30 capturas), el suavizado de la ventana Hann y el redondeo SC16 que el
# piso del generador no incluye (~0.3 dB a 11 dB de caída con 6 LSB rms).
TOLERANCIA_CAIDA_DB = 1.0
# Tolerancia sobre el rango de bordes de -3 dB del generador. El borde medido
# sobre cargas simuladas difiere del analítico en <= 0.02 MHz (error estándar
# del piso ~0.08 dB por bin con una pendiente de ~10-15 dB/MHz en el borde,
# más la interpolación entre bins de 48 kHz); 0.1 MHz es 5 veces eso y sigue
# lejos de un filtro distinto (caída desde 7.0 MHz -> borde <= 7.86 MHz;
# desde 8.9 MHz -> borde >= 9.0 MHz).
TOLERANCIA_BORDE_MHZ = 0.1
# Rechazo del piso (ver procesar_carga). Umbral de inestabilidad: 4 veces el
# error de calibración que asume el generador. La deriva de nivel por
# captura que deja solo el estimador de Welch es ~0.04 dB (nivel medio en
# ~350 bins), así que >1 dB es inestabilidad real (ganancia que cambia,
# interferencia conducida intermitente, AGC encendido), no ruido de medida;
# un piso así no representa la cadena y el modelo se entrenó con ±0.25 dB.
FACTOR_RECHAZO_CALIBRACION = 4.0
# LO por defecto: extremos y centro de la banda (posiciones VS2 k=0, 9, 18)
LO_DEFECTO_MHZ = tuple(POSICIONES_VS2[k]["centro_mhz"] for k in (0, 9, 18))
N_POR_LO_DEFECTO = 10
# Ruido rms complejo (LSB) por debajo del cual la cuantización (1/6 LSB²
# complejo) queda a menos de ~13 dB del ruido y la forma medida se aplana.
RUIDO_RMS_MIN_LSB = 1.8
VERSION_PISO = "calibrar_piso-1"


class ErrorCalibracion(ValueError):
    pass


# ─────────────────────────────────────────────────────────────────────────────
# CAPTURA DE CARGA
# ─────────────────────────────────────────────────────────────────────────────

def nombre_dir_carga(serie: str, ganancia_db: float, lna: bool = True) -> str:
    return f"carga_{serie}_g{float(ganancia_db):g}" + ("" if lna else "_sinlna")


def _carpeta_libre(d: str, sobrescribir: bool) -> None:
    if os.path.isfile(os.path.join(d, "capturas.csv")) and not sobrescribir:
        raise ErrorCalibracion(f"{d} ya tiene capturas; usar --sobrescribir")
    os.makedirs(os.path.join(d, "iq"), exist_ok=True)


def capturar_carga(salida: str, serie: str, ganancia_db: float, lo_mhz=LO_DEFECTO_MHZ,
                   n_por_lo: int = N_POR_LO_DEFECTO, n_muestras: int = MUESTRAS_VS2,
                   bw_rf_hz: float = BW_RF_RX2_HZ_DEFECTO, lna: bool = True,
                   bias_tee: bool = True, backend: str = "bladerf-cli",
                   dry_run: bool = False, semilla: int = 0,
                   descarte: int = DESCARTE_INICIAL_MUESTRAS,
                   sobrescribir: bool = False) -> str:
    """
    Una carpeta de carga para una ganancia. Devuelve su ruta. En dry-run
    (solo bladerf-cli) escribe e imprime el script y no deja capturas.
    """
    d = os.path.join(salida, nombre_dir_carga(serie, ganancia_db, lna))
    if not lna and bias_tee:
        print("ADVERTENCIA: lna=False con bias_tee=True: la carga de 50 Ω directa en RX2 "
              "recibiría 3.3 V DC. Usar --sin_bias_tee si no hay LNA en la cadena.")
    meta = {"tipo": "carga_50ohm", "serie_bladerf": serie, "ganancia_db": float(ganancia_db),
            "fs_hz": int(FS_SENSADO_HZ), "bw_rf_hz": int(bw_rf_hz),
            "canal_rx": fb.CANAL_RX_SENSADO, "descarte_muestras": int(descarte),
            "lna": bool(lna), "bias_tee": bool(bias_tee), "backend": backend,
            "fecha": dt.datetime.now().isoformat(timespec="seconds")}

    if backend == "simulado":
        import simular_sesion_bladerf as sim
        _carpeta_libre(d, sobrescribir)
        sim.simular_carga(d, serie, ganancia_db, n_capturas=n_por_lo * len(lo_mhz),
                          semilla=semilla, bw_rf_hz=bw_rf_hz, descarte=descarte)
        with open(os.path.join(d, "carga.json")) as fh:
            meta_sim = json.load(fh)
        meta_sim.update({k: meta[k] for k in ("lna", "bias_tee", "backend", "fecha")})
        meta_sim["nota"] = "el simulador elige sus LO (k = i mod 19), no los de --lo_mhz"
        with open(os.path.join(d, "carga.json"), "w") as fh:
            json.dump(meta_sim, fh, indent=2)
        return d

    if backend != "bladerf-cli":
        raise ErrorCalibracion(f"backend desconocido: {backend}")
    if not dry_run:
        _carpeta_libre(d, sobrescribir)
    else:
        os.makedirs(d, exist_ok=True)
    capturas, filas = [], []
    i = 0
    for f_mhz in lo_mhz:
        for _ in range(n_por_lo):
            nombre = os.path.join("iq", f"carga_{i:04d}_lo{f_mhz:g}.sc16")
            capturas.append({"ruta": os.path.abspath(os.path.join(d, nombre)),
                             "f_lo_hz": f_mhz * 1e6, "n_muestras": n_muestras})
            filas.append({"archivo": nombre, "geometria": "carga", "f_lo_hz": int(round(f_mhz * 1e6)),
                          "n_muestras": n_muestras, "timestamp": meta["fecha"], "repeticion": 0})
            i += 1
    script = fb.generar_script_bladerf(capturas, ganancia_db, bw_rf_hz=bw_rf_hz,
                                       descarte=descarte, bias_tee=bias_tee)
    rc = fb.ejecutar_script_bladerf(script, os.path.join(d, "captura_carga.bladerf"),
                                    serie=serie, dry_run=dry_run)
    if dry_run:
        return d
    if rc != 0:
        raise ErrorCalibracion(f"bladeRF-cli terminó con código {rc}")
    esperado = 4 * (n_muestras + descarte)
    for c in capturas:
        if not os.path.isfile(c["ruta"]) or os.path.getsize(c["ruta"]) != esperado:
            raise ErrorCalibracion(f"{c['ruta']}: falta o no tiene {esperado} bytes")
    fb.escribir_capturas_csv(d, filas)
    with open(os.path.join(d, "carga.json"), "w") as fh:
        json.dump(meta, fh, indent=2)
    return d


# ─────────────────────────────────────────────────────────────────────────────
# ANÁLISIS
# ─────────────────────────────────────────────────────────────────────────────

def _db(x):
    return 10 * np.log10(np.maximum(x, 1e-30))


def std_teorica_welch_db(n_muestras: int, n_fft: int = PSD_LENGTH, solape: float = 0.5) -> float:
    """Desvío en dB de la PSD de Welch (Hann) de ruido blanco, aproximación de K grande."""
    paso = max(1, int(n_fft * (1 - solape)))
    k = 1 + (n_muestras - n_fft) // paso
    w2 = np.hanning(n_fft) ** 2
    rho = np.sum(w2[paso:] * w2[:-paso]) / np.sum(w2 ** 2) if paso < n_fft else 0.0
    k_eq = k / (1 + 2 * rho ** 2 * (k - 1) / k)
    return float(10 / np.log(10) / np.sqrt(k_eq))


def ancho_fuga_dc(f_mhz: np.ndarray, psd_db: np.ndarray, umbral_db: float = UMBRAL_DC_DB,
                  anillo_mhz=ANILLO_DC_MHZ) -> dict:
    """
    Fuga DC sobre una PSD de alta resolución SIN corregir_dc_offset.
    Returns {piso_local_db, exceso_db (pico sobre el piso local),
    media_ancho_khz (mayor extensión a un lado, hasta el borde del último
    bin que supera), ancho_khz (izq + der), n_bins_izq/der, resolucion_khz}.
    """
    bin_khz = float(np.median(np.diff(f_mhz))) * 1e3
    anillo = (np.abs(f_mhz) >= anillo_mhz[0]) & (np.abs(f_mhz) <= anillo_mhz[1])
    piso_local = float(np.median(psd_db[anillo]))
    exceso = psd_db - piso_local
    c = int(np.argmin(np.abs(f_mhz)))
    cerca = np.abs(f_mhz) <= 2.5 * bin_khz / 1e3
    pico = float(np.max(exceso[cerca]))
    if exceso[c] <= umbral_db:
        n_izq = n_der = -1                       # el bin central no supera: no detectada
    else:
        n_der = 0
        while c + n_der + 1 < len(exceso) and exceso[c + n_der + 1] > umbral_db:
            n_der += 1
        n_izq = 0
        while c - n_izq - 1 >= 0 and exceso[c - n_izq - 1] > umbral_db:
            n_izq += 1
    if n_izq < 0:
        media, ancho = 0.0, 0.0
    else:
        media = (max(n_izq, n_der) + 0.5) * bin_khz
        ancho = (n_izq + n_der + 1) * bin_khz
    return {"piso_local_db": piso_local, "exceso_db": pico, "media_ancho_khz": float(media),
            "ancho_khz": float(ancho), "n_bins_izq": int(n_izq), "n_bins_der": int(n_der),
            "resolucion_khz": bin_khz, "detectada": n_izq >= 0}


def _leer_carga(dir_carga: str) -> tuple:
    ruta = os.path.join(dir_carga, "carga.json")
    if not os.path.isfile(ruta):
        raise ErrorCalibracion(f"{dir_carga}: no tiene carga.json")
    with open(ruta) as fh:
        meta = json.load(fh)
    for k in ("serie_bladerf", "ganancia_db", "fs_hz", "bw_rf_hz", "descarte_muestras"):
        if k not in meta:
            raise ErrorCalibracion(f"{ruta}: falta '{k}'")
    if abs(float(meta["fs_hz"]) - FS_SENSADO_HZ) > 0.5:
        raise ErrorCalibracion(f"{ruta}: fs_hz={meta['fs_hz']}, el modelo v3 requiere {FS_SENSADO_HZ:.0f}")
    if meta.get("agc", False):
        raise ErrorCalibracion(f"{ruta}: agc=true; el piso exige ganancia fija")
    ruta_csv = os.path.join(dir_carga, "capturas.csv")
    if not os.path.isfile(ruta_csv):
        raise ErrorCalibracion(f"{dir_carga}: no tiene capturas.csv")
    with open(ruta_csv, newline="") as fh:
        filas = list(csv.DictReader(fh))
    if len(filas) < 2:
        raise ErrorCalibracion(f"{ruta_csv}: hacen falta al menos 2 capturas, hay {len(filas)}")
    return meta, filas


def analizar_carga(dir_carga: str, umbral_banda_db: float = UMBRAL_BANDA_DB,
                   umbral_dc_db: float = UMBRAL_DC_DB, n_fft_dc: int = N_FFT_DC,
                   anillo_dc_mhz=ANILLO_DC_MHZ) -> dict:
    """Lee una carpeta de carga y calcula piso + diagnóstico. No escribe nada."""
    meta, filas = _leer_carga(dir_carga)
    descarte = int(meta["descarte_muestras"])
    psd384, psd_hi, lo, n_sat, p_lsb, ns = [], [], [], 0, [], []
    for f in filas:
        n = int(f["n_muestras"])
        iq = fb.leer_sc16(os.path.join(dir_carga, f["archivo"]), descarte, n)
        crudo = np.round(np.concatenate([iq.real, iq.imag]) * ESCALA_SC16)
        n_sat += int(np.count_nonzero((crudo >= ESCALA_SC16 - 1) | (crudo <= -ESCALA_SC16)))
        p_lsb.append(float(np.mean(np.abs(iq - iq.mean()) ** 2)) * ESCALA_SC16 ** 2)
        psd384.append(iq_a_psd_rel_db(iq, 0.0))                # camino de la inferencia
        psd_hi.append(10 ** (calcular_psd(iq, n_fft=n_fft_dc) / 10))   # SIN corregir DC
        lo.append(float(f["f_lo_hz"]))
        ns.append(n)
    psd384 = np.array(psd384)
    lin = 10 ** (psd384 / 10)
    piso_db = _db(lin.mean(axis=0))
    piso_std_db = psd384.std(axis=0, ddof=1)
    f_mhz = frecuencias_bins_mhz()
    lo = np.array(lo)

    # Banda útil: caída en ±MEDIA_BANDA_UTIL_MHZ (criterio de aviso) y borde de
    # -umbral_banda_db (solo dato)
    banda = borde_banda_util(f_mhz, piso_db, umbral_banda_db)
    banda["caida_izq_db"], banda["caida_der_db"] = caida_banda_util_db(piso_db)
    banda["rango_generador_db"] = list(rango_caida_banda_util_db())
    banda["rango_borde_generador_mhz"] = list(rango_borde_banda_util_mhz(umbral_db=float(umbral_banda_db)))
    en_banda = (np.abs(f_mhz) >= MEDIA_ZONA_DC_MHZ) & (np.abs(f_mhz) <= min(
        banda["media_banda_mhz"], MEDIA_BANDA_UTIL_MHZ))

    # Nivel por captura (escalar, comparable al error de calibración del generador)
    nivel_cap = _db(lin[:, en_banda].mean(axis=1))
    deriva_std = float(np.std(nivel_cap, ddof=1))

    # Por LO
    lo_unicos = np.unique(lo)
    piso_lo, nivel_lo = [], []
    for v in lo_unicos:
        m = lo == v
        pl = _db(lin[m].mean(axis=0))
        piso_lo.append(pl)
        nivel_lo.append(float(_db(lin[m][:, en_banda].mean())))
    piso_lo = np.array(piso_lo)
    # diferencia por tramo de 4 bins (192 kHz) para no medir solo varianza de Welch
    def tramo(x):
        return _db((10 ** (x / 10)).reshape(*x.shape[:-1], -1, BINS_POR_TRAMO).mean(axis=-1))
    tramo_en_banda = en_banda.reshape(-1, BINS_POR_TRAMO).all(axis=1)
    dif_bin = (float(np.max(np.abs(tramo(piso_lo) - tramo(piso_db))[:, tramo_en_banda]))
               if len(lo_unicos) > 1 else 0.0)

    # Fuga DC (alta resolución, sin corrección)
    f_hi = (np.arange(n_fft_dc) - n_fft_dc // 2) * FS_SENSADO_HZ / n_fft_dc / 1e6
    psd_hi = np.array(psd_hi)
    dc = ancho_fuga_dc(f_hi, _db(psd_hi.mean(axis=0)), umbral_dc_db, anillo_dc_mhz)
    dc_por_lo = [ancho_fuga_dc(f_hi, _db(psd_hi[lo == v].mean(axis=0)), umbral_dc_db,
                               anillo_dc_mhz)["exceso_db"] for v in lo_unicos]
    # Residuo en el piso de 384 tras corregir_dc_offset (lo que ve el modelo)
    anillo384 = (np.abs(f_mhz) >= anillo_dc_mhz[0]) & (np.abs(f_mhz) <= anillo_dc_mhz[1])
    zona = np.abs(f_mhz) <= MEDIA_ZONA_DC_MHZ + 0.1
    dc_residuo = float(np.max(piso_db[zona]) - np.median(piso_db[anillo384]))

    ruido_rms_lsb = float(np.sqrt(np.median(p_lsb)))
    std_teor = std_teorica_welch_db(int(np.median(ns)))
    return {
        "meta": meta, "f_mhz": f_mhz, "piso_db": piso_db, "piso_std_db": piso_std_db,
        "n_capturas": len(filas), "lo_hz": lo_unicos, "piso_lo_db": piso_lo,
        "nivel_lo_db": np.array(nivel_lo), "dif_nivel_lo_db": float(np.ptp(nivel_lo)),
        "dif_max_lo_db": float(dif_bin), "nivel_captura_db": nivel_cap,
        "deriva_nivel_std_db": deriva_std, "piso_std_mediana_db": float(np.median(piso_std_db[en_banda])),
        "piso_std_teorica_db": std_teor,
        "error_estandar_piso_db": float(np.median(piso_std_db[en_banda]) / np.sqrt(len(filas))),
        "banda": banda, "dc": dc, "dc_exceso_db_por_lo": np.array(dc_por_lo),
        "dc_residuo_384_db": dc_residuo, "f_hi_mhz": f_hi, "psd_hi_db": _db(psd_hi.mean(axis=0)),
        "ruido_rms_lsb": ruido_rms_lsb,
        "margen_cuantizacion_db": float(_db(ruido_rms_lsb ** 2 / (1 / 6))),
        "muestras_saturadas": n_sat, "umbral_banda_db": umbral_banda_db,
        "umbral_dc_db": umbral_dc_db, "n_fft_dc": n_fft_dc, "anillo_dc_mhz": list(anillo_dc_mhz),
    }


def dc_resuelta(dc: dict) -> bool:
    """False si el ancho medido no supera el lóbulo principal de la Hann (±2 bins): no resuelto."""
    return bool(dc["detectada"] and dc["media_ancho_khz"] > 2.5 * dc["resolucion_khz"])


def motivos_rechazo(a: dict) -> list:
    """Motivos por los que el piso no debe usarse (vacío = aceptable)."""
    lim = FACTOR_RECHAZO_CALIBRACION * ERROR_CALIBRACION_PISO_DB
    m = []
    if a["muestras_saturadas"] > 0:
        m.append(f"{a['muestras_saturadas']} componentes I/Q saturadas con la carga de 50 Ω "
                 f"(ganancia demasiado alta o interferencia conducida): el piso no es el ruido de la cadena")
    if a["deriva_nivel_std_db"] > lim:
        m.append(f"deriva de nivel entre capturas {a['deriva_nivel_std_db']:.2f} dB > {lim:.2f} dB "
                 f"({FACTOR_RECHAZO_CALIBRACION:g}× ERROR_CALIBRACION_PISO_DB)")
    if a["dif_nivel_lo_db"] > lim:
        m.append(f"diferencia de nivel entre LO {a['dif_nivel_lo_db']:.2f} dB > {lim:.2f} dB "
                 f"({FACTOR_RECHAZO_CALIBRACION:g}× ERROR_CALIBRACION_PISO_DB)")
    return m


def evaluar_banda(caidas_db, bordes_mhz, umbral_db: float = UMBRAL_BANDA_DB) -> dict:
    """
    Compara la forma del piso con el modelo de filtro del generador por dos
    criterios: caída en ±MEDIA_BANDA_UTIL_MHZ y borde de -umbral_db (|izq|,
    der), cada uno contra el rango del generador ± su tolerancia. Hacen falta
    los dos: un filtro que empieza a caer antes pero más suave puede dar la
    misma caída en ±8.6 MHz (p. ej. inicio 7.0 MHz con fondo ~20 dB).
    Returns {fuera_caida: [...], fuera_borde: [...], aviso: bool}.
    """
    lo_c, hi_c = rango_caida_banda_util_db()
    lo_b, hi_b = rango_borde_banda_util_mhz(umbral_db=float(umbral_db))
    fc = [(lado, c) for lado, c in zip(("izq", "der"), caidas_db)
          if not (lo_c - TOLERANCIA_CAIDA_DB <= c <= hi_c + TOLERANCIA_CAIDA_DB)]
    fbd = [(lado, abs(x)) for lado, x in zip(("izq", "der"), bordes_mhz)
           if not (lo_b - TOLERANCIA_BORDE_MHZ <= abs(x) <= hi_b + TOLERANCIA_BORDE_MHZ)]
    return {"fuera_caida": fc, "fuera_borde": fbd, "aviso": bool(fc or fbd)}


def advertencias(a: dict) -> list:
    """Comparaciones contra los supuestos de nucleo.py y del generador. Solo texto."""
    av = []
    b, dc = a["banda"], a["dc"]
    lo_g, hi_g = b["rango_generador_db"]
    lo_b, hi_b = b["rango_borde_generador_mhz"]
    ev = evaluar_banda((b["caida_izq_db"], b["caida_der_db"]), (b["borde_izq_mhz"], b["borde_der_mhz"]),
                       a["umbral_banda_db"])
    if ev["aviso"]:
        av.append(f"BANDA: la forma del piso no es la del filtro entrenado. Caída en ±{MEDIA_BANDA_UTIL_MHZ} MHz "
                  f"izq {b['caida_izq_db']:.2f} / der {b['caida_der_db']:.2f} dB (generador {lo_g:.2f}-"
                  f"{hi_g:.2f} ± {TOLERANCIA_CAIDA_DB:g} dB{'; FUERA' if ev['fuera_caida'] else ''}); borde de "
                  f"-{a['umbral_banda_db']:g} dB izq {b['borde_izq_mhz']:.2f} / der {b['borde_der_mhz']:.2f} MHz "
                  f"(generador ±{lo_b:.2f}-{hi_b:.2f} ± {TOLERANCIA_BORDE_MHZ:g} MHz"
                  f"{'; FUERA' if ev['fuera_borde'] else ''}) -> decidir si cambiar MEDIA_BANDA_UTIL_MHZ o el "
                  f"modelo de filtro del generador (implica regenerar el dataset sintético y reentrenar). "
                  f"Con 50 Ω se mide la forma del ruido, no la respuesta a una señal.")
    if dc_resuelta(dc) and dc["media_ancho_khz"] > 1e3 * MEDIA_ZONA_DC_MHZ:
        av.append(f"DC: la fuga DC mide ±{dc['media_ancho_khz']:.0f} kHz a +{a['umbral_dc_db']:g} dB, "
                  f"más que nucleo.MEDIA_ZONA_DC_MHZ = ±{1e3 * MEDIA_ZONA_DC_MHZ:.0f} kHz -> decidir "
                  f"si cambiar MEDIA_ZONA_DC_MHZ (y la máscara de corregir_dc_offset); implica "
                  f"regenerar el dataset y reentrenar.")
    borde_mascara_khz = (N_BINS_MASCARA_DC + 0.5) * 1e3 * BIN_MHZ
    if dc_resuelta(dc) and dc["media_ancho_khz"] > borde_mascara_khz:
        av.append(f"DC: la fuga (±{dc['media_ancho_khz']:.0f} kHz) excede los ±{N_BINS_MASCARA_DC} "
                  f"bins que interpola corregir_dc_offset (bordes ±{borde_mascara_khz:.0f} kHz): "
                  f"queda residuo en la entrada del modelo (residuo medido en el piso de 384: "
                  f"{a['dc_residuo_384_db']:+.2f} dB).")
    if a["dc_residuo_384_db"] > 1.0:
        av.append(f"DC: tras corregir_dc_offset el piso de 384 puntos sigue {a['dc_residuo_384_db']:.2f} dB "
                  f"sobre el piso local cerca de DC.")
    for nombre, v in (("deriva de nivel entre capturas (std)", a["deriva_nivel_std_db"]),
                      ("diferencia de nivel entre LO (máx-mín)", a["dif_nivel_lo_db"])):
        if v > ERROR_CALIBRACION_PISO_DB:
            av.append(f"CALIBRACIÓN: {nombre} = {v:.2f} dB > ±{ERROR_CALIBRACION_PISO_DB} dB que "
                      f"asume el generador sintético -> el error de calibración real es mayor que el "
                      f"entrenado; evaluar ampliar ese supuesto o calibrar por LO.")
    if a["ruido_rms_lsb"] < RUIDO_RMS_MIN_LSB:
        av.append(f"CUANTIZACIÓN: ruido de {a['ruido_rms_lsb']:.2f} LSB rms (margen sobre la "
                  f"cuantización {a['margen_cuantizacion_db']:.1f} dB): la forma del piso está "
                  f"aplanada por la cuantización y la banda útil medida no es confiable; subir la ganancia.")
    return av


def _json_ok(x):
    if isinstance(x, dict):
        return {k: _json_ok(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_json_ok(v) for v in x]
    if isinstance(x, np.ndarray):
        return [_json_ok(v) for v in x.tolist()]
    if isinstance(x, (np.floating, float)):
        return None if not np.isfinite(x) else round(float(x), 4)
    if isinstance(x, (np.integer, np.bool_)):
        return x.item()
    return x


def _graficar(a: dict, ruta_png: str, titulo: str) -> None:
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    fig = Figure(figsize=(11, 7), dpi=100)
    FigureCanvasAgg(fig)
    ax1, ax2 = fig.add_subplot(211), fig.add_subplot(212)
    f, p, s = a["f_mhz"], a["piso_db"], a["piso_std_db"]
    ax1.fill_between(f, p - s, p + s, color="0.85", label="± std entre capturas")
    ax1.plot(f, p, color="C0", lw=1.2, label="piso (media lineal)")
    b = a["banda"]
    ax1.axhline(b["ref_db"] - a["umbral_banda_db"], color="C3", ls=":", lw=1,
                label=f"ref - {a['umbral_banda_db']:g} dB")
    for x in (b["borde_izq_mhz"], b["borde_der_mhz"]):
        ax1.axvline(x, color="C3", lw=1)
    for x in (-MEDIA_BANDA_UTIL_MHZ, MEDIA_BANDA_UTIL_MHZ):
        ax1.axvline(x, color="k", ls="--", lw=0.8)
    ax1.set_xlabel("offset respecto del LO (MHz)")
    ax1.set_ylabel("dB (escala de calcular_psd)")
    ax1.set_title(f"{titulo} — banda útil medida ±{b['media_banda_mhz']:.2f} MHz "
                  f"(nucleo: ±{MEDIA_BANDA_UTIL_MHZ}, línea discontinua)")
    ax1.legend(fontsize=8, loc="lower center")
    zoom = np.abs(a["f_hi_mhz"]) <= 1.0
    dc = a["dc"]
    ax2.plot(a["f_hi_mhz"][zoom] * 1e3, a["psd_hi_db"][zoom], color="C0", lw=1)
    ax2.axhline(dc["piso_local_db"] + a["umbral_dc_db"], color="C3", ls=":", lw=1,
                label=f"piso local + {a['umbral_dc_db']:g} dB")
    for x, c, lab in ((1e3 * MEDIA_ZONA_DC_MHZ, "k", "MEDIA_ZONA_DC"),
                      ((N_BINS_MASCARA_DC + 0.5) * 1e3 * BIN_MHZ, "C2", "máscara corregir_dc_offset")):
        ax2.axvline(x, color=c, ls="--", lw=0.8, label=lab)
        ax2.axvline(-x, color=c, ls="--", lw=0.8)
    ax2.set_xlabel("offset (kHz)")
    ax2.set_ylabel("dB")
    ax2.set_title(f"Fuga DC sin corregir (FFT {a['n_fft_dc']}): ±{dc['media_ancho_khz']:.1f} kHz, "
                  f"pico {dc['exceso_db']:+.1f} dB sobre el piso local")
    ax2.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(ruta_png)


def ruta_piso(dir_pisos: str, serie: str, ganancia_db: float, lna: bool = True) -> str:
    return os.path.join(dir_pisos, fb.nombre_archivo_piso(serie, ganancia_db, lna=lna))


def _exigir_libre(ruta: str, sobrescribir: bool) -> None:
    if os.path.exists(ruta) and not sobrescribir:
        raise ErrorCalibracion(
            f"{ruta} ya existe. Las sesiones que lo usan guardan su sha256 y dejarían de "
            f"verificar si se reemplaza; usar --sobrescribir solo si ninguna sesión lo referencia "
            f"(o mover el viejo a un archivo aparte).")


def procesar_carga(dir_carga: str, dir_pisos: str, sobrescribir: bool = False,
                   graficar: bool = True, forzar: bool = False, **kw_analisis) -> dict:
    """
    Analiza una carpeta de carga y escribe piso .npz + .json (+ .png).
    Devuelve el resumen. Si hay motivos de rechazo (saturación, deriva o
    diferencia entre LO > FACTOR_RECHAZO_CALIBRACION × ERROR_CALIBRACION_PISO_DB)
    levanta ErrorCalibracion y no escribe nada, salvo `forzar=True`: entonces
    escribe el piso con forzado=True y los motivos (pisos_compatibles del
    recolector lo excluye por defecto).
    """
    a = analizar_carga(dir_carga, **kw_analisis)
    meta = a["meta"]
    serie, g = str(meta["serie_bladerf"]), float(meta["ganancia_db"])
    ruta = ruta_piso(dir_pisos, serie, g, bool(meta.get("lna", True)))
    _exigir_libre(ruta, sobrescribir)
    rechazo = motivos_rechazo(a)
    if rechazo and not forzar:
        raise ErrorCalibracion(f"{dir_carga}: piso RECHAZADO, no se escribe: " + "; ".join(rechazo)
                               + ". Repetir la captura; --forzar lo escribe marcado como forzado.")
    av = advertencias(a)
    av = [f"FORZADO: piso aceptado con --forzar pese a: {m}" for m in rechazo] + av
    b, dc = a["banda"], a["dc"]
    extra = {
        "piso_std_db": a["piso_std_db"], "n_capturas": np.int64(a["n_capturas"]),
        "lo_hz": a["lo_hz"], "dif_max_lo_db": np.float64(a["dif_max_lo_db"]),
        "dif_nivel_lo_db": np.float64(a["dif_nivel_lo_db"]),
        "deriva_nivel_std_db": np.float64(a["deriva_nivel_std_db"]),
        "banda_util_mhz_medida": np.float64(b["media_banda_mhz"]),
        "banda_util_bordes_mhz": np.array([b["borde_izq_mhz"], b["borde_der_mhz"]]),
        "dc_ancho_khz_medido": np.float64(dc["ancho_khz"]),
        "dc_media_ancho_khz_medido": np.float64(dc["media_ancho_khz"]),
        "dc_exceso_db": np.float64(dc["exceso_db"]),
        "dc_resuelta": np.bool_(dc_resuelta(dc)),
        "caida_banda_util_db": np.array([b["caida_izq_db"], b["caida_der_db"]]),
        "forzado": np.bool_(bool(rechazo)),
        "motivos_rechazo": np.str_(" | ".join(rechazo)),
        "dc_residuo_384_db": np.float64(a["dc_residuo_384_db"]),
        "ruido_rms_lsb": np.float64(a["ruido_rms_lsb"]),
        "fecha": np.str_(dt.datetime.now().isoformat(timespec="seconds")),
        "fecha_captura": np.str_(meta.get("fecha", "")),
        "metodo": np.str_(f"{VERSION_PISO}: media lineal de iq_a_psd_rel_db(iq, 0) sobre capturas "
                          f"de carga de 50 Ω"),
        "origen": np.str_(meta.get("tipo", "")),
    }
    for k in ("lna", "bias_tee"):            # solo si se conocen (la carga simulada de la Fase A no los trae)
        if k in meta:
            extra[k] = np.bool_(meta[k])
    sha = fb.escribir_piso(ruta, a["piso_db"], g, serie, bw_rf_hz=float(meta["bw_rf_hz"]),
                           fs_hz=float(meta["fs_hz"]), **extra)
    resumen = {
        "archivo_piso": ruta, "sha256": sha, "dir_carga": os.path.abspath(dir_carga),
        "serie": serie, "ganancia_db": g, "bw_rf_hz": meta["bw_rf_hz"],
        "lna": meta.get("lna"), "bias_tee": meta.get("bias_tee"), "origen": meta.get("tipo"),
        "n_capturas": a["n_capturas"], "lo_mhz": a["lo_hz"] / 1e6,
        "nivel_lo_db": a["nivel_lo_db"], "dif_nivel_lo_db": a["dif_nivel_lo_db"],
        "dif_max_lo_db_por_tramo": a["dif_max_lo_db"],
        "deriva_nivel_std_db": a["deriva_nivel_std_db"],
        "piso_std_mediana_db": a["piso_std_mediana_db"],
        "piso_std_teorica_welch_db": a["piso_std_teorica_db"],
        "error_estandar_piso_db": a["error_estandar_piso_db"],
        "error_calibracion_supuesto_db": ERROR_CALIBRACION_PISO_DB,
        "forzado": bool(rechazo), "motivos_rechazo": rechazo,
        "banda_util": {**b, "umbral_db": a["umbral_banda_db"],
                       "nucleo_MEDIA_BANDA_UTIL_MHZ": MEDIA_BANDA_UTIL_MHZ},
        "fuga_dc": {**dc, "umbral_db": a["umbral_dc_db"], "n_fft": a["n_fft_dc"],
                    "anillo_mhz": a["anillo_dc_mhz"], "exceso_db_por_lo": a["dc_exceso_db_por_lo"],
                    "residuo_384_db": a["dc_residuo_384_db"], "resuelta": dc_resuelta(dc),
                    "nucleo_MEDIA_ZONA_DC_MHZ": MEDIA_ZONA_DC_MHZ,
                    "mascara_corregir_dc_offset_khz": N_BINS_MASCARA_DC * 1e3 * BIN_MHZ},
        "ruido_rms_lsb": a["ruido_rms_lsb"], "margen_cuantizacion_db": a["margen_cuantizacion_db"],
        "muestras_saturadas": a["muestras_saturadas"], "advertencias": av,
        "fecha": str(extra["fecha"]),
    }
    base = os.path.splitext(ruta)[0]
    with open(base + ".json", "w") as fh:
        json.dump(_json_ok(resumen), fh, indent=2, ensure_ascii=False)
    if graficar:
        _graficar(a, base + ".png", f"{serie} g{g:g} dB ({a['n_capturas']} capturas)")
    return resumen


def texto_resumen(r: dict) -> str:
    b, dc = r["banda_util"], r["fuga_dc"]
    lineas = [
        f"{r['archivo_piso']}  sha256={r['sha256'][:16]}…",
        f"  {r['n_capturas']} capturas en LO {', '.join(f'{x:g}' for x in r['lo_mhz'])} MHz; "
        f"ruido {r['ruido_rms_lsb']:.2f} LSB rms (margen cuantización {r['margen_cuantizacion_db']:.1f} dB), "
        f"saturadas {r['muestras_saturadas']}",
        f"  dispersión: std por bin {r['piso_std_mediana_db']:.3f} dB (Welch teórico "
        f"{r['piso_std_teorica_welch_db']:.3f}); deriva de nivel {r['deriva_nivel_std_db']:.3f} dB; "
        f"nivel entre LO {r['dif_nivel_lo_db']:.3f} dB (supuesto del generador ±"
        f"{r['error_calibracion_supuesto_db']} dB); error estándar del piso {r['error_estandar_piso_db']:.3f} dB",
        f"  banda útil: caída en ±{b['nucleo_MEDIA_BANDA_UTIL_MHZ']} MHz izq {b['caida_izq_db']:.2f} dB, "
        f"der {b['caida_der_db']:.2f} dB (generador {b['rango_generador_db'][0]:.2f}-"
        f"{b['rango_generador_db'][1]:.2f} dB); borde de -{b['umbral_db']:g} dB: "
        f"izq {b['borde_izq_mhz']:.3f}, der {b['borde_der_mhz']:.3f} MHz (generador "
        f"±{b['rango_borde_generador_mhz'][0]:.2f}-{b['rango_borde_generador_mhz'][1]:.2f})",
        f"  fuga DC (+{dc['umbral_db']:g} dB, {dc['resolucion_khz']:.2f} kHz/bin): "
        + ((f"±{dc['media_ancho_khz']:.1f} kHz (total {dc['ancho_khz']:.1f})" if dc["resuelta"] else
            f"≤ resolución, no resuelto (≤ ±{2.5 * dc['resolucion_khz']:.1f} kHz, lóbulo de la Hann)")
           + f", pico {dc['exceso_db']:+.1f} dB"
           if dc["detectada"] else f"no detectada (pico {dc['exceso_db']:+.1f} dB)")
        + f"; residuo tras corregir_dc_offset {dc['residuo_384_db']:+.2f} dB "
          f"(nucleo ±{1e3 * dc['nucleo_MEDIA_ZONA_DC_MHZ']:.0f} kHz, máscara ±{dc['mascara_corregir_dc_offset_khz']:.0f} kHz)",
    ]
    lineas += [f"  ADVERTENCIA {x}" for x in r["advertencias"]]
    return "\n".join(lineas)


def calibrar(salida_cargas: str, dir_pisos: str, serie: str, ganancias: list,
             backend: str = "bladerf-cli", dry_run: bool = False, sobrescribir: bool = False,
             progreso=None, **kw_captura) -> list:
    """
    capturar + procesar para cada ganancia (lo usa también recolector_app.py).
    Comprueba ANTES de capturar que ningún piso de destino exista (salvo
    sobrescribir): no se gasta una calibración que después no se puede guardar.
    """
    forzar = kw_captura.pop("forzar", False)
    if not dry_run:
        for g in ganancias:
            _exigir_libre(ruta_piso(dir_pisos, serie, g, kw_captura.get("lna", True)), sobrescribir)
    resumenes = []
    for i, g in enumerate(ganancias):
        if progreso:
            progreso(i, len(ganancias), f"capturando carga con ganancia {g:g} dB")
        d = capturar_carga(salida_cargas, serie, g, backend=backend, dry_run=dry_run,
                           sobrescribir=sobrescribir, **kw_captura)
        if dry_run:
            continue
        if progreso:
            progreso(i, len(ganancias), f"procesando {os.path.basename(d)}")
        resumenes.append(procesar_carga(d, dir_pisos, sobrescribir=sobrescribir, forzar=forzar))
    return resumenes


# ─────────────────────────────────────────────────────────────────────────────
# CLI
# ─────────────────────────────────────────────────────────────────────────────

def _args_analisis(p):
    p.add_argument("--umbral_banda_db", type=float, default=UMBRAL_BANDA_DB)
    p.add_argument("--umbral_dc_db", type=float, default=UMBRAL_DC_DB)
    p.add_argument("--n_fft_dc", type=int, default=N_FFT_DC)
    p.add_argument("--anillo_dc_mhz", type=float, nargs=2, default=list(ANILLO_DC_MHZ))
    p.add_argument("--sin_png", action="store_true")
    p.add_argument("--forzar", action="store_true",
                   help="escribir el piso aunque se rechace (saturación/deriva); queda forzado=True")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    pc = sub.add_parser("capturar", help="capturas de carga de 50 Ω por ganancia")
    pc.add_argument("--serie", required=True)
    pc.add_argument("--ganancias", type=float, nargs="+", required=True)
    pc.add_argument("--salida", required=True, help="carpeta padre de las carpetas carga_<serie>_g<G>")
    pc.add_argument("--lo_mhz", type=float, nargs="+", default=list(LO_DEFECTO_MHZ))
    pc.add_argument("--n_por_lo", type=int, default=N_POR_LO_DEFECTO)
    pc.add_argument("--n_muestras", type=int, default=MUESTRAS_VS2)
    pc.add_argument("--bw_rf_hz", type=float, default=BW_RF_RX2_HZ_DEFECTO)
    pc.add_argument("--sin_lna", action="store_true", help="la cadena de campo no usa LNA")
    pc.add_argument("--sin_bias_tee", action="store_true")
    pc.add_argument("--backend", choices=("bladerf-cli", "simulado"), default="bladerf-cli")
    pc.add_argument("--dry-run", dest="dry_run", action="store_true",
                    help="bladerf-cli: solo imprime el script")
    pc.add_argument("--semilla", type=int, default=0, help="solo backend simulado")
    pc.add_argument("--sobrescribir", action="store_true")
    pc.add_argument("--procesar", action="store_true", help="encadenar procesar")
    pc.add_argument("--pisos", help="carpeta de pisos (con --procesar)")
    _args_analisis(pc)

    pp = sub.add_parser("procesar", help="piso + diagnóstico desde carpetas de carga")
    pp.add_argument("--carga", nargs="+", required=True)
    pp.add_argument("--pisos", required=True)
    pp.add_argument("--sobrescribir", action="store_true")
    _args_analisis(pp)

    sub.add_parser("tono", help="TODO: respuesta del filtro con generador externo (no implementado)")

    a = ap.parse_args()
    if a.cmd == "tono":
        sys.exit("Modo 'tono' no implementado (TODO documentado en el docstring del módulo).")
    kw = {}
    if a.cmd in ("capturar", "procesar"):
        kw = dict(umbral_banda_db=a.umbral_banda_db, umbral_dc_db=a.umbral_dc_db,
                  n_fft_dc=a.n_fft_dc, anillo_dc_mhz=tuple(a.anillo_dc_mhz))
    try:
        if a.cmd == "capturar":
            if a.procesar and not a.pisos:
                ap.error("--procesar requiere --pisos")
            if a.procesar and not a.dry_run:      # antes de capturar nada
                for g in a.ganancias:
                    _exigir_libre(ruta_piso(a.pisos, a.serie, g, not a.sin_lna), a.sobrescribir)
            dirs = [capturar_carga(a.salida, a.serie, g, lo_mhz=a.lo_mhz, n_por_lo=a.n_por_lo,
                                   n_muestras=a.n_muestras, bw_rf_hz=a.bw_rf_hz,
                                   lna=not a.sin_lna, bias_tee=not a.sin_bias_tee,
                                   backend=a.backend, dry_run=a.dry_run, semilla=a.semilla,
                                   sobrescribir=a.sobrescribir) for g in a.ganancias]
            if a.dry_run:
                return
            for d in dirs:
                print(f"Carga: {d}")
                if a.procesar:
                    print(texto_resumen(procesar_carga(d, a.pisos, a.sobrescribir,
                                                       not a.sin_png, a.forzar, **kw)))
        else:
            for d in a.carga:
                print(texto_resumen(procesar_carga(d, a.pisos, a.sobrescribir, not a.sin_png,
                                                   a.forzar, **kw)))
    except (ErrorCalibracion, fb.ErrorSesion) as e:
        sys.exit(f"ERROR: {e}")


if __name__ == "__main__":
    main()

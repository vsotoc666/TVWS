"""
nucleo.py
=========
Núcleo de SpectralSense: constantes del sistema, preprocesamiento I/Q -> PSD,
geometría de captura, arquitectura del modelo (SpectralSenseCNN), agrupación
de tramos en canales y funciones de pérdida.

Formato v3 (07/12/2026, reformulación del 09/11/2026):
  - Capturas de 18.432 MHz (la tasa de interfaz fija del bladeRF, igual para
    RX1 y RX2 porque comparten LO y tasa; ver `SPECS EQUIPOS/SDR_ENLACE`).
  - Dos geometrías: VS2 (centrada en el borde entre dos canales) y VS1
    (centrada en el canal activo, sin re-sintonía). Ver
    `claudedocs/arquitectura_enlace_datos.md` §2.5.
  - FFT de 384 puntos -> 48 kHz por punto, exactamente 125 puntos por canal.
  - Entrada en dB sobre el piso de ruido calibrado (no normalizada por
    percentiles: con 2 canales por captura, la normalización relativa pierde
    la referencia de ruido cuando ambos están ocupados).
  - El modelo no sabe de canales: da una salida por tramo de 192 kHz, y
    `agrupar_por_canal` las combina según la geometría. Así un solo modelo
    sirve para VS1, VS2 y canales vistos a medias.

CRÍTICO: calcular_psd() y escalar_entrada() deben ser IDÉNTICAS en el
generador sintético, el entrenamiento y la inferencia.

Formato v2 (56 MHz, 512 puntos, 9 canales) queda solo como legado de la
cadena de captura RTL-SDR (`herramientas/`), con sufijo _V2.
"""

import numpy as np
import torch
import torch.nn as nn


# ─────────────────────────────────────────────────────────────────────────────
# CONSTANTES DEL SISTEMA
# ─────────────────────────────────────────────────────────────────────────────

# Banda legal TVWS (DS 024-2021-MTC, Art. 4): 470-698 MHz = canales 14-51.
# El 52 (698-704 MHz) queda fuera (espectro_tv_digital_peru.md §7.1). El 37
# no está atribuido a TV digital pero se sensa igual: la autorización la
# decide la base de datos, no el sensado.
CANAL_MIN, CANAL_MAX = 14, 51
CANALES_TVWS_PE = list(range(CANAL_MIN, CANAL_MAX + 1))   # 38 canales
ANCHO_CANAL_MHZ = 6.0
F_BORDE_INFERIOR_MHZ = 470.0

# Captura
FS_SENSADO_HZ = 18.432e6         # tasa de interfaz fija (3 x 6.144 MSPS)
PSD_LENGTH    = 384              # puntos de FFT -> 48 kHz por punto
BIN_MHZ       = FS_SENSADO_HZ / 1e6 / PSD_LENGTH    # 0.048
MUESTRAS_VS2  = 18_432           # captura de 1 ms por posición en VS2
MUESTRAS_VS1  = 76_800           # ~4.17 ms útiles de una VS1

# Banda útil: hasta dónde (respecto del LO) se considera visible un canal
# (fraccion_visible, mascara_bins, ventana de energía). No es un borde de
# -3 dB: en el modelo de receptor del generador sintético el filtro del
# AD9361 ya atenúa el piso entre ~4.4 y ~11.6 dB a ±8.6 MHz respecto del
# centro (generar_dataset_sintetico.rango_caida_banda_util_db, 4000
# equipos sorteados), y su punto de -3 dB cae en ~±8.1-8.5 MHz. Supuesto a
# confirmar en banco (Prueba 4a-0): calibrar_piso.py mide la caída real en
# ±8.6 MHz y avisa si sale de ese rango.
MEDIA_BANDA_UTIL_MHZ = 8.6

# Tramos de salida del modelo: 2 MaxPool de 2 -> 384/4 = 96 tramos de 192 kHz
BINS_POR_TRAMO = 4
N_TRAMOS       = PSD_LENGTH // BINS_POR_TRAMO
# Zona DC excluida al agrupar (fuga del LO del receptor de conversión directa)
MEDIA_ZONA_DC_MHZ = 0.2
# Bins que corregir_dc_offset interpola a cada lado del central (±144 kHz de
# centros, ±168 kHz de bordes). Por la ventana Hann de 384 puntos, los bins
# de ±192 kHz que usa la interpolación solo quedan limpios si la fuga real no
# pasa de ~±100 kHz (calibrar_piso.py lo mide).
N_BINS_MASCARA_DC = 3
# Referencia "central" del piso para medir la caída en los bordes de banda
# (excluye la zona DC). La usan calibrar_piso.py y el generador sintético.
REF_CENTRAL_BANDA_MHZ = (MEDIA_ZONA_DC_MHZ, 4.0)
# Error de calibración del piso que asume el generador sintético: desvío
# (dB) de un desplazamiento escalar del piso por captura.
ERROR_CALIBRACION_PISO_DB = 0.25
# Umbral (dB bajo la mediana central) que define el borde de la banda en
# borde_banda_util (calibrar_piso.py y rango del generador).
UMBRAL_BORDE_BANDA_DB = 3.0
# Ventana de cada canal usada al agrupar: centro ± 2.8 MHz (deja 0.2 MHz de
# guarda por borde; cubre la meseta ISDB-Tb, desplazada +1/7 MHz, y las
# portadoras NTSC de video a -1.75 MHz y audio a +2.75 MHz del centro).
MEDIA_VENTANA_CANAL_MHZ = 2.8

# Slots de etiqueta por captura: VS2 tiene 4 canales con algo visible (2
# completos + 2 vecinos parciales); VS1 tiene 3 (activo + 2 vecinos).
N_SLOTS = 4
FRACCION_MIN_ETIQUETA = 0.3     # por debajo, el canal no recibe etiqueta
FRACCION_DECISION     = 0.9     # desde aquí la lectura cuenta para decidir

GEOMETRIA_VS2, GEOMETRIA_VS1 = 0, 1

# Escala de entrada: dB sobre el piso, recortado y llevado a [-0.2, 1]
ENTRADA_DB_MIN, ENTRADA_DB_MAX = -10.0, 50.0

UMBRAL_LIBRE       = 0.20   # prob_ocupado < 0.20 -> canal libre (asimetría regulatoria)
UMBRAL_SOSPECHOSO  = 0.65   # -> VS1 extra para confirmar (disparador D1)
UMBRAL_EMERGENCIA  = 0.95   # -> salto inmediato (disparador D1)

# ── Captura real con bladeRF (dataset real v3) ───────────────────────────────
# Formato de muestras: SC16 Q11 crudo, el que escribe `bladeRF-cli rx config
# format=bin`: int16 little-endian intercalado I,Q, sin cabecera. El ADC de
# 12 bits del AD9361 ocupa -2048..2047, así que 1.0 de escala completa = 2048.
ESCALA_SC16 = 2048.0
CANAL_RX_SENSADO = 2             # RX2 (`channel=2` en `rx config`)
BW_RF_RX2_HZ_DEFECTO = 18e6      # ancho de banda RF analógico de RX2
# Muestras descartadas al inicio de cada captura (transitorio tras `rx start`).
# Se graban en el archivo y se recortan al leer.
DESCARTE_INICIAL_MUESTRAS = 8192
# Tolerancia para reconocer el LO de una captura como una geometría del modelo
TOLERANCIA_LO_HZ = 1e3
# QA del etiquetado real: un canal "tiene energía" si la energía media sobre el
# piso en su ventana supera este umbral. Solo marca desacuerdos con el RNF.
UMBRAL_ENERGIA_QA_DB = 3.0
# Piso de log para snr_est_db = 10·log10(max(10^(E/10) - 1, EPS_SNR_EST))
EPS_SNR_EST = 1e-3

# Franjas horarias del protocolo de campo (protocolo_dataset_real.md §1):
# (nombre, inicio "HH:MM" inclusive, fin "HH:MM" exclusivo). Noche cruza la
# medianoche.
FRANJAS_HORARIAS = [
    ("manana",   "06:00", "09:00"),
    ("mediodia", "12:00", "14:00"),
    ("prime",    "19:00", "22:00"),
    ("noche",    "23:00", "01:00"),
]
# Metas del dataset real (protocolo_dataset_real.md §4, columna "Mínimo")
METAS_DATASET_REAL = {
    "muestras_validas": 30_000,
    "fraccion_ocupados": 0.20,
    "ubicaciones": 2,
    "franjas": 3,
    "canales": 20,
}


def franja_horaria(hora_hhmm: str) -> str:
    """Franja del protocolo para una hora "HH:MM"; "fuera_de_franja" si no cae en ninguna."""
    h, m = (int(x) for x in hora_hhmm.strip().split(":"))
    if not (0 <= h < 24 and 0 <= m < 60):
        raise ValueError(f"Hora inválida: {hora_hhmm!r}")
    t = 60 * h + m
    for nombre, ini, fin in FRANJAS_HORARIAS:
        a = 60 * int(ini[:2]) + int(ini[3:])
        b = 60 * int(fin[:2]) + int(fin[3:])
        if (a <= t < b) if a < b else (t >= a or t < b):
            return nombre
    return "fuera_de_franja"


def centro_canal_mhz(canal: int) -> float:
    return F_BORDE_INFERIOR_MHZ + ANCHO_CANAL_MHZ * (canal - CANAL_MIN) + ANCHO_CANAL_MHZ / 2


# Posiciones de VS2: centradas en el borde entre dos canales, para que la
# fuga DC caiga en el hueco entre ellos. 19 posiciones cubren 14-51.
POSICIONES_VS2 = [
    {"centro_mhz": F_BORDE_INFERIOR_MHZ + ANCHO_CANAL_MHZ * (2 * k + 1),
     "canales": [CANAL_MIN + 2 * k, CANAL_MIN + 2 * k + 1]}
    for k in range(len(CANALES_TVWS_PE) // 2)
]


NOMBRES_GEOMETRIA = {GEOMETRIA_VS2: "VS2", GEOMETRIA_VS1: "VS1"}

# Umbral de "libre" por geometría (09/12/2026). Hoy los dos valen UMBRAL_LIBRE:
# la estructura existe para que recalibrar_umbral.py pueda proponer un valor
# distinto para VS2 (1 ms, la mitad de canales completos que VS1) sin tocar
# VS1. Cambiar un valor es una decisión humana (ver recalibrar_umbral.py).
UMBRAL_LIBRE_POR_GEOMETRIA = {
    GEOMETRIA_VS2: UMBRAL_LIBRE,
    GEOMETRIA_VS1: UMBRAL_LIBRE,
}
# Geometría desconocida en inferencia (LO que no es VS1 ni VS2): se usa el
# umbral más conservador de los dos (el menor: declara libre menos veces).
UMBRAL_LIBRE_GEOMETRIA_DESCONOCIDA = min(UMBRAL_LIBRE_POR_GEOMETRIA.values())

# Confirmación con VS1 antes de liberar (09/12/2026). En VS2 (1 ms) el modelo
# no llega a la cota CP95 ≤ 1 % de ocupados declarados libres sin ~10-18 % de
# Pfa (ocupado débil junto a un vecino fuerte; IA/README.md §Métricas). Regla
# de SpectralOccupancyMap: un "libre" que solo viene de VS2 deja el canal en
# ESTADO_PENDIENTE_VS1; pasa a libre solo si una VS1 que lo ve completo
# (fracción ≥ FRACCION_DECISION) también lo declara libre, y cualquier lectura
# completa posterior (VS1 o VS2) que lo declare ocupado revoca la confirmación.
# La VS2 queda como filtro de candidatos; la decisión de liberar la toma la VS1.
REQUERIR_CONFIRMACION_VS1 = True
ESTADO_PENDIENTE_VS1 = "pendiente_vs1"
# Vigencia de una confirmación VS1, en segundos. PROVISIONAL: 30 s = el
# período más largo del nivel 3 (banda completa cada ~10-30 s,
# claudedocs/arquitectura_enlace_datos.md §2.5). Razón: lo que la VS1 corrige
# es un error estático de la escena (débil junto a vecino fuerte, que no cambia
# mientras los primarios son casi estáticos); un primario que APARECE después
# de la confirmación lo ve la siguiente VS2 de nivel 2 (Top 4 cada ~1-2 s) y
# esa lectura revoca. Vencida, el canal vuelve a la cola de confirmación. A
# revisar con el período real de las VS una vez medido T_retune (4a-0).
EDAD_MAX_CONFIRMACION_VS1_S = 30.0


def _geometria_id(geometria) -> int:
    """Acepta GEOMETRIA_VS2/GEOMETRIA_VS1 o su nombre "VS2"/"VS1"."""
    if isinstance(geometria, str):
        for g, nom in NOMBRES_GEOMETRIA.items():
            if geometria.strip().upper() == nom:
                return g
        raise ValueError(f"Geometría desconocida: {geometria!r}")
    g = int(geometria)
    if g not in NOMBRES_GEOMETRIA:
        raise ValueError(f"Geometría desconocida: {geometria!r}")
    return g


def umbral_libre(geometria=None) -> float:
    """
    Umbral de "libre" (p < umbral) para una geometría (id o "VS2"/"VS1").
    Sin geometría (None) devuelve UMBRAL_LIBRE, el comportamiento anterior.
    """
    if geometria is None:
        return UMBRAL_LIBRE
    return UMBRAL_LIBRE_POR_GEOMETRIA[_geometria_id(geometria)]


def clasificar_estado(prob_ocupado: float, geometria=None, umbral: float = None) -> str:
    """
    Estado operativo de un canal según los umbrales de nucleo. `geometria`
    (id o "VS2"/"VS1") elige el umbral de "libre" de
    UMBRAL_LIBRE_POR_GEOMETRIA; sin ella se usa UMBRAL_LIBRE. `umbral`, si se
    da, reemplaza al de la geometría (p. ej. UMBRAL_LIBRE_GEOMETRIA_DESCONOCIDA).
    """
    u_libre = umbral_libre(geometria) if umbral is None else float(umbral)
    if prob_ocupado >= UMBRAL_EMERGENCIA:
        return "emergencia"
    if prob_ocupado >= UMBRAL_SOSPECHOSO:
        return "sospechoso"
    if prob_ocupado < u_libre:
        return "libre"
    return "ocupado"


def geometria_de_lo(f_centro_mhz: float, tolerancia_hz: float = None) -> dict:
    """
    Geometría de una captura a partir de su LO (MHz): VS2 si el LO es una de
    las POSICIONES_VS2 (borde entre dos canales), VS1 si es el centro de un
    canal 14-51, con tolerancia TOLERANCIA_LO_HZ. Cualquier otro LO levanta
    ValueError (el modelo no conoce otras geometrías; quien llama decide el
    fallback, p. ej. inferencia.py usa UMBRAL_LIBRE_GEOMETRIA_DESCONOCIDA).
    No mira la longitud de la captura: eso lo valida
    herramientas/formato_bladerf.clasificar_geometria, que usa esta función.

    Returns: {geometria, nombre ("VS2"|"VS1"), k (posición VS2 o None), canal (VS1 o None)}
    """
    tol_mhz = (TOLERANCIA_LO_HZ if tolerancia_hz is None else tolerancia_hz) / 1e6
    f = float(f_centro_mhz)
    for k, pos in enumerate(POSICIONES_VS2):
        if abs(f - pos["centro_mhz"]) <= tol_mhz:
            return {"geometria": GEOMETRIA_VS2, "nombre": "VS2", "k": k, "canal": None}
    for canal in CANALES_TVWS_PE:
        if abs(f - centro_canal_mhz(canal)) <= tol_mhz:
            return {"geometria": GEOMETRIA_VS1, "nombre": "VS1", "k": None, "canal": canal}
    raise ValueError(
        f"LO {f:.6f} MHz no es ninguna posición VS2 (bordes 476, 488, ... 692 MHz) "
        f"ni el centro de un canal 14-51 (VS1), con tolerancia ±{tol_mhz * 1e6:.0f} Hz")


# ─────────────────────────────────────────────────────────────────────────────
# GEOMETRÍA: qué canales ve una captura y qué tramos/bins les corresponden
# ─────────────────────────────────────────────────────────────────────────────

def frecuencias_bins_mhz() -> np.ndarray:
    """Frecuencia relativa al LO de cada bin (orden fftshift), en MHz."""
    return (np.arange(PSD_LENGTH) - PSD_LENGTH // 2) * BIN_MHZ


def borde_banda_util(f_mhz: np.ndarray, piso_db: np.ndarray, umbral_db: float = UMBRAL_BORDE_BANDA_DB,
                     ref_mhz=REF_CENTRAL_BANDA_MHZ, media_dc_mhz: float = MEDIA_ZONA_DC_MHZ) -> dict:
    """
    Bordes de la región contigua (desde el centro, fuera de la zona DC) en
    que piso_db >= ref - umbral_db. Interpola linealmente el cruce entre
    bins. Returns {ref_db, borde_izq_mhz (<0), borde_der_mhz, media_banda_mhz,
    satura_izq/der (True si no cae antes del último bin)}.
    La usan calibrar_piso.py (piso medido) y el generador sintético (rango
    de bordes de su modelo de filtro): misma medida en los dos lados.
    """
    central = (np.abs(f_mhz) >= ref_mhz[0]) & (np.abs(f_mhz) <= ref_mhz[1])
    ref = float(np.median(piso_db[central]))
    nivel = ref - umbral_db
    out = {"ref_db": ref}
    for lado, signo in (("der", 1), ("izq", -1)):
        idx = np.where(signo * f_mhz >= media_dc_mhz)[0]
        idx = idx[np.argsort(signo * f_mhz[idx])]          # del centro hacia afuera
        borde, satura = float(signo * np.abs(f_mhz[idx[-1]])), True
        for a, b in zip(idx[:-1], idx[1:]):
            if piso_db[b] < nivel:
                ya, yb = piso_db[a], piso_db[b]
                t = (ya - nivel) / (ya - yb) if ya != yb else 0.0
                borde, satura = float(f_mhz[a] + t * (f_mhz[b] - f_mhz[a])), False
                break
        out[f"borde_{lado}_mhz"] = borde
        out[f"satura_{lado}"] = satura
    out["media_banda_mhz"] = float(min(abs(out["borde_izq_mhz"]), out["borde_der_mhz"]))
    return out


def caida_banda_util_db(piso_db: np.ndarray, media_banda_mhz: float = MEDIA_BANDA_UTIL_MHZ) -> tuple:
    """
    Caída (dB, positiva = más bajo) de un piso (PSD_LENGTH,) en
    -media_banda_mhz y +media_banda_mhz, relativa a la mediana del piso en
    REF_CENTRAL_BANDA_MHZ (excluye DC). Interpola linealmente entre bins.
    Returns: (caida_izq_db, caida_der_db)
    """
    f = frecuencias_bins_mhz()
    piso_db = np.asarray(piso_db, dtype=np.float64)
    central = (np.abs(f) >= REF_CENTRAL_BANDA_MHZ[0]) & (np.abs(f) <= REF_CENTRAL_BANDA_MHZ[1])
    ref = float(np.median(piso_db[central]))
    return (ref - float(np.interp(-media_banda_mhz, f, piso_db)),
            ref - float(np.interp(media_banda_mhz, f, piso_db)))


def frecuencias_tramos_mhz() -> np.ndarray:
    """Frecuencia central relativa al LO de cada tramo de salida, en MHz."""
    f = frecuencias_bins_mhz()
    return f.reshape(N_TRAMOS, BINS_POR_TRAMO).mean(axis=1)


def fraccion_visible(offset_mhz: float) -> float:
    """Fracción de la ventana del canal (centro ± 2.8 MHz) dentro de la banda útil."""
    lo = max(offset_mhz - MEDIA_VENTANA_CANAL_MHZ, -MEDIA_BANDA_UTIL_MHZ)
    hi = min(offset_mhz + MEDIA_VENTANA_CANAL_MHZ, MEDIA_BANDA_UTIL_MHZ)
    return max(0.0, hi - lo) / (2 * MEDIA_VENTANA_CANAL_MHZ)


def _mascara(f: np.ndarray, offset_mhz: float) -> np.ndarray:
    return ((np.abs(f - offset_mhz) <= MEDIA_VENTANA_CANAL_MHZ)
            & (np.abs(f) <= MEDIA_BANDA_UTIL_MHZ)
            & (np.abs(f) >= MEDIA_ZONA_DC_MHZ)).astype(np.float32)


def mascara_tramos(offset_mhz: float) -> np.ndarray:
    """(N_TRAMOS,) 1 en los tramos que pertenecen al canal centrado en offset_mhz."""
    return _mascara(frecuencias_tramos_mhz(), offset_mhz)


def mascara_bins(offset_mhz: float) -> np.ndarray:
    """(PSD_LENGTH,) igual que mascara_tramos pero por bin (detector de energía)."""
    return _mascara(frecuencias_bins_mhz(), offset_mhz)


def offsets_geometria(geometria: int) -> list:
    """Offsets (MHz, centro de canal respecto al LO) de los slots de etiqueta."""
    if geometria == GEOMETRIA_VS2:
        return [-9.0, -3.0, 3.0, 9.0]
    return [-6.0, 0.0, 6.0]


def canal_en_frecuencia(f_mhz: float) -> int:
    """Número de canal (fórmula del plan UHF, sin recortar a 14-51) cuyo centro es f_mhz."""
    return int(round((f_mhz - F_BORDE_INFERIOR_MHZ - ANCHO_CANAL_MHZ / 2) / ANCHO_CANAL_MHZ)) + CANAL_MIN


def slots_captura(f_lo_mhz: float, geometria: int) -> list:
    """
    Slots de etiqueta de una captura real, en el orden de offsets_geometria.

    Returns: lista de N_SLOTS dicts {offset_mhz, fraccion, canal, etiquetable}.
    Los slots que la geometría no usa (el 4º de VS1) traen offset NaN,
    fracción 0 y canal -1. `etiquetable` es False si el canal cae fuera de
    14-51 o su fracción visible es menor que FRACCION_MIN_ETIQUETA.
    """
    slots = []
    for off in offsets_geometria(geometria):
        canal = canal_en_frecuencia(f_lo_mhz + off)
        fr = fraccion_visible(off)
        slots.append({"offset_mhz": float(off), "fraccion": float(fr), "canal": canal,
                      "etiquetable": bool(CANAL_MIN <= canal <= CANAL_MAX
                                          and fr >= FRACCION_MIN_ETIQUETA)})
    while len(slots) < N_SLOTS:
        slots.append({"offset_mhz": float("nan"), "fraccion": 0.0, "canal": -1,
                      "etiquetable": False})
    return slots


def canales_visibles(f_centro_mhz: float) -> list:
    """
    Canales 14-51 con al menos FRACCION_MIN_ETIQUETA de su ventana dentro de
    la banda útil de una captura con LO en f_centro_mhz.

    Returns: lista de dicts {canal, offset_mhz, fraccion}
    """
    vis = []
    for canal in CANALES_TVWS_PE:
        off = centro_canal_mhz(canal) - f_centro_mhz
        fr = fraccion_visible(off)
        if fr >= FRACCION_MIN_ETIQUETA:
            vis.append({"canal": canal, "offset_mhz": off, "fraccion": fr})
    return vis


# ─────────────────────────────────────────────────────────────────────────────
# PREPROCESAMIENTO — idéntico en generador, entrenamiento e inferencia
# ─────────────────────────────────────────────────────────────────────────────

def calcular_psd(iq: np.ndarray, n_fft: int = PSD_LENGTH, solape: float = 0.5) -> np.ndarray:
    """
    PSD por Welch sobre TODA la captura (ventana Hann, solape del 50 %),
    en dB, con fftshift. La escala es potencia por bin con la normalización
    de la ventana; la referencia absoluta la da el piso calibrado
    (`psd_sobre_piso`), no esta función.

    Args:
        iq:     array complejo (N,) o real (N, 2) con columnas [I, Q]
        n_fft:  puntos de la FFT
        solape: fracción de solape entre segmentos

    Returns:
        psd_db: (n_fft,)
    """
    if iq.ndim == 2:
        iq = iq[:, 0] + 1j * iq[:, 1]
    if len(iq) < n_fft:
        raise ValueError(f"Vector I/Q demasiado corto: {len(iq)} muestras para n_fft={n_fft}")

    paso = max(1, int(n_fft * (1 - solape)))
    n_seg = 1 + (len(iq) - n_fft) // paso
    idx = np.arange(n_fft)[None, :] + paso * np.arange(n_seg)[:, None]
    ventana = np.hanning(n_fft)
    segmentos = iq[idx] * ventana
    espectro = np.fft.fftshift(np.fft.fft(segmentos, axis=1), axes=1)
    psd_lineal = np.mean(np.abs(espectro) ** 2, axis=0) / np.sum(ventana ** 2)
    return 10 * np.log10(psd_lineal + 1e-20)


def corregir_dc_offset(psd: np.ndarray, n_bins_mascara: int = N_BINS_MASCARA_DC) -> np.ndarray:
    """Enmascara el bin central de DC (LO leakage del SDR) interpolando linealmente."""
    psd_c  = psd.copy()
    centro = len(psd) // 2
    inicio = max(0, centro - n_bins_mascara)
    fin    = min(len(psd), centro + n_bins_mascara + 1)
    izq    = psd[max(0, inicio - 1)]
    der    = psd[min(len(psd) - 1, fin)]
    psd_c[inicio:fin] = np.linspace(izq, der, fin - inicio)
    return psd_c


def psd_sobre_piso(psd_db: np.ndarray, piso_db) -> np.ndarray:
    """
    dB sobre el piso de ruido calibrado. `piso_db` es un escalar o un vector
    (PSD_LENGTH,) medido con la misma ganancia fija de RX2 y una carga de
    50 Ω en lugar de la antena (incluye la forma del filtro del AD9361).
    """
    return psd_db - np.asarray(piso_db, dtype=np.float64)


def escalar_entrada(psd_rel_db: np.ndarray) -> np.ndarray:
    """dB sobre el piso -> entrada del modelo en [-0.2, 1]."""
    x = np.clip(psd_rel_db, ENTRADA_DB_MIN, ENTRADA_DB_MAX) / ENTRADA_DB_MAX
    return x.astype(np.float32)


def iq_a_psd_rel_db(iq: np.ndarray, piso_db) -> np.ndarray:
    """
    I/Q crudo + piso calibrado -> PSD en dB sobre el piso (lo que guardan los
    .npz v3). Único camino I/Q -> psd_rel_db: lo usan el generador sintético,
    `construir_dataset.py`, el etiquetado real y la inferencia (vía
    iq_a_entrada).
    """
    return psd_sobre_piso(corregir_dc_offset(calcular_psd(iq)), piso_db)


def iq_a_entrada(iq: np.ndarray, piso_db) -> np.ndarray:
    """Pipeline completo v3: I/Q crudo + piso calibrado -> entrada de la CNN."""
    return escalar_entrada(iq_a_psd_rel_db(iq, piso_db))


def snr_estimado_db(energia_db: float) -> float:
    """
    SNR de canal estimado desde la energía media sobre el piso en la ventana
    del canal: 10·log10(max(10^(E/10) - 1, EPS_SNR_EST)). Es lo que el
    dataset real usa como eje del Pd vs SNR (no hay SNR verdadero).
    """
    return float(10 * np.log10(max(10 ** (energia_db / 10) - 1.0, EPS_SNR_EST)))


def energia_canal_db(psd_rel_db: np.ndarray, offset_mhz: float) -> float:
    """
    Detector de energía de referencia: potencia media sobre el piso dentro
    de la ventana del canal, en dB. Es la línea base contra la que se
    compara la CNN.
    """
    m = mascara_bins(offset_mhz) > 0
    if not m.any():
        return float("nan")
    return float(10 * np.log10(np.mean(10 ** (psd_rel_db[m] / 10))))


# ─────────────────────────────────────────────────────────────────────────────
# MODELO — SpectralSenseCNN por tramos (ocupación + margen)
# ─────────────────────────────────────────────────────────────────────────────

class SpectralSenseCNN(nn.Module):
    """
    1D-CNN totalmente convolucional: una salida por tramo de 192 kHz.

      - logits_ocupacion: evidencia de primario por tramo
      - margen_db:        margen por tramo, en dB (0 = limpio, negativo =
                          hay potencia sobre el piso; ver generar_dataset)

    El modelo no sabe de canales. `agrupar_por_canal` combina los tramos de
    cada canal según la geometría de la captura, dentro del grafo de
    entrenamiento y en Python durante la inferencia (misma función).

    Input:  (batch, 384) — escalar_entrada(psd_sobre_piso(...))
    Output: (logits (batch, 96), margen_db (batch, 96))
    """

    def __init__(self, dropout: float = 0.3):
        super().__init__()

        # Bloque 1: silueta gruesa. k=101 a 48 kHz/bin ≈ 4.8 MHz, el mismo
        # campo receptivo en MHz que el modelo v2 (k=45 a 109 kHz/bin).
        self.bloque1 = nn.Sequential(
            nn.Conv1d(1, 32, kernel_size=101, padding=50),
            nn.BatchNorm1d(32),
            nn.ReLU(inplace=True),
            nn.MaxPool1d(kernel_size=2, stride=2)       # 384 -> 192
        )

        # Bloque 2: textura intra-canal (~0.9 MHz)
        self.bloque2 = nn.Sequential(
            nn.Conv1d(32, 64, kernel_size=9, padding=4),
            nn.BatchNorm1d(64),
            nn.ReLU(inplace=True),
            nn.Conv1d(64, 64, kernel_size=9, padding=4),
            nn.BatchNorm1d(64),
            nn.ReLU(inplace=True),
            nn.MaxPool1d(kernel_size=2, stride=2)       # 192 -> 96 tramos
        )

        # Bloque 3: contexto entre canales con dilatación (~3 MHz extra)
        self.bloque3 = nn.Sequential(
            nn.Conv1d(64, 96, kernel_size=5, padding=2),
            nn.BatchNorm1d(96),
            nn.ReLU(inplace=True),
            nn.Conv1d(96, 96, kernel_size=5, padding=8, dilation=4),
            nn.BatchNorm1d(96),
            nn.ReLU(inplace=True),
        )

        self.tronco = nn.Sequential(
            nn.Conv1d(96, 64, kernel_size=1),
            nn.BatchNorm1d(64),
            nn.ReLU(inplace=True),
            nn.Dropout(p=dropout),
        )
        self.cabeza_ocupacion = nn.Conv1d(64, 1, kernel_size=1)
        self.cabeza_margen    = nn.Conv1d(64, 1, kernel_size=1)

        self._inicializar_pesos()

    def _inicializar_pesos(self):
        for m in self.modules():
            if isinstance(m, nn.Conv1d):
                nn.init.kaiming_normal_(m.weight, mode='fan_out', nonlinearity='relu')
                if m.bias is not None:
                    nn.init.zeros_(m.bias)
            elif isinstance(m, nn.BatchNorm1d):
                nn.init.ones_(m.weight)
                nn.init.zeros_(m.bias)

    def forward(self, x: torch.Tensor):
        x = x.unsqueeze(1)                  # (B, 1, 384)
        x = self.bloque1(x)
        x = self.bloque2(x)
        x = self.bloque3(x)                 # (B, 96, 96)
        x = self.tronco(x)                  # (B, 64, 96)
        return self.cabeza_ocupacion(x).squeeze(1), self.cabeza_margen(x).squeeze(1)

    def contar_parametros(self) -> int:
        return sum(p.numel() for p in self.parameters() if p.requires_grad)


REGLAS_ENSAMBLE = ("logits", "probs")


class EnsambleSpectralSense(nn.Module):
    """
    Ensamble de N SpectralSenseCNN con la MISMA interfaz que un modelo solo:
    (B, 384) -> (logits (B, 96), margen_db (B, 96)). Se combina por tramo,
    ANTES de agrupar_por_canal, así la regla de agregación por canal no cambia
    y el ONNX exportado sirve tal cual a ChannelClassifier/evaluar_modelo.

      regla "logits": media de los logits por tramo.
      regla "probs":  logit de la media de las probabilidades por tramo,
                      calculado en espacio log (log-sigmoide estable escrito a mano + logsumexp) para
                      no saturar con logits grandes.
    Margen: media simple de los márgenes por tramo.
    """

    def __init__(self, miembros: list, regla: str = "logits"):
        super().__init__()
        if regla not in REGLAS_ENSAMBLE:
            raise ValueError(f"regla {regla!r} no está en {REGLAS_ENSAMBLE}")
        self.miembros = nn.ModuleList(miembros)
        self.regla = regla

    def forward(self, x: torch.Tensor):
        salidas = [m(x) for m in self.miembros]
        z = torch.stack([s[0] for s in salidas])          # (N, B, 96)
        margen = torch.stack([s[1] for s in salidas]).mean(dim=0)
        if self.regla == "logits":
            return z.mean(dim=0), margen
        # log σ(z) escrito estable a mano: el exportador ONNX traduce
        # logsigmoid como Log(Sigmoid(z)), que da ±inf con |z| ≳ 17 en float32
        # (un canal todo -inf da NaN en agrupar_por_canal_np).
        def log_sigmoide(v):
            return torch.clamp(v, max=0.0) - torch.log(1.0 + torch.exp(-torch.abs(v)))
        log_p = torch.logsumexp(log_sigmoide(z), dim=0)
        log_q = torch.logsumexp(log_sigmoide(-z), dim=0)
        return log_p - log_q, margen          # el log N se cancela

    def contar_parametros(self) -> int:
        return sum(p.numel() for p in self.parameters() if p.requires_grad)


# ─────────────────────────────────────────────────────────────────────────────
# AGRUPACIÓN DE TRAMOS EN CANALES — misma regla en entrenamiento e inferencia
# ─────────────────────────────────────────────────────────────────────────────

def agrupar_por_canal(logits_tramos: torch.Tensor, margen_tramos: torch.Tensor,
                      mascaras: torch.Tensor):
    """
    Args:
        logits_tramos, margen_tramos: (B, N_TRAMOS)
        mascaras: (B, S, N_TRAMOS) con 1 en los tramos de cada slot de canal

    Returns:
        (logits_canal (B, S), margen_canal (B, S))

    Ocupación: log-media-exp de los logits del canal, un "máximo suave" que
    queda entre la media y el máximo. Es conservador: un tramo con evidencia
    fuerte pesa más que muchos tramos limpios. Margen: media simple.
    Slots sin tramos devuelven 0 (se enmascaran en la pérdida).
    """
    m = mascaras
    n = m.sum(dim=-1).clamp(min=1.0)
    z = logits_tramos.unsqueeze(1).expand_as(m)
    z = torch.where(m > 0, z, torch.full_like(z, -1e4))
    logits_canal = torch.logsumexp(z, dim=-1) - torch.log(n)
    logits_canal = torch.where(m.sum(dim=-1) > 0, logits_canal, torch.zeros_like(logits_canal))
    margen_canal = (margen_tramos.unsqueeze(1) * m).sum(dim=-1) / n
    return logits_canal, margen_canal


def agrupar_por_canal_np(logits_tramos: np.ndarray, margen_tramos: np.ndarray,
                         mascara: np.ndarray) -> tuple:
    """Versión NumPy de agrupar_por_canal para UN canal (inferencia)."""
    sel = mascara > 0
    if not sel.any():
        return float("nan"), float("nan")
    z = logits_tramos[sel]
    zmax = z.max()
    logit = zmax + np.log(np.mean(np.exp(z - zmax)))
    return float(logit), float(np.mean(margen_tramos[sel]))


# ─────────────────────────────────────────────────────────────────────────────
# PÉRDIDAS — enmascaran slots con etiqueta desconocida (-1)
# ─────────────────────────────────────────────────────────────────────────────

class BCEWithLogitsLossMasked(nn.Module):
    """
    BCEWithLogitsLoss que ignora posiciones con etiqueta = -1.0 (desconocido).
    Con target=-1 la BCE estándar diverge; se filtran antes de calcular.
    """
    def __init__(self, pos_weight: torch.Tensor = None):
        super().__init__()
        self.pos_weight = pos_weight

    def forward(self, logits: torch.Tensor, etiquetas: torch.Tensor) -> torch.Tensor:
        mascara = etiquetas >= 0
        if mascara.sum() == 0:
            return torch.tensor(0.0, device=logits.device, requires_grad=True)
        return nn.functional.binary_cross_entropy_with_logits(
            logits[mascara], etiquetas[mascara], pos_weight=self.pos_weight)


class MargenLossMasked(nn.Module):
    """
    Huber del margen, enmascarado por la misma validez que la ocupación y por
    `margen_valido` (0 en datos reales etiquetados solo contra el RNF, que
    no traen margen: entrenan la cabeza de ocupación y esta pérdida los
    ignora).
    """
    def forward(self, margen_pred: torch.Tensor, margen_real: torch.Tensor,
                etiquetas: torch.Tensor, margen_valido: torch.Tensor) -> torch.Tensor:
        mascara = (etiquetas >= 0) & (margen_valido > 0)
        if mascara.sum() == 0:
            return torch.tensor(0.0, device=margen_pred.device, requires_grad=True)
        return nn.functional.smooth_l1_loss(margen_pred[mascara], margen_real[mascara], beta=2.0)


# ─────────────────────────────────────────────────────────────────────────────
# LEGADO v2 — solo para la cadena de captura RTL-SDR de `herramientas/`
# ─────────────────────────────────────────────────────────────────────────────
# El formato v2 (sub-bandas de 56 MHz) no es viable en campo con el bladeRF
# (LO compartido RX1/RX2). Se conserva porque `etiquetar_rnf.py` y
# `recolector_app.py` siguen produciendo .npz v2 a partir de capturas
# RTL-SDR de 2.4 MHz, útiles para QA de ocupación contra el RNF. Esos .npz
# NO sirven para entrenar el modelo v3.

PSD_LENGTH_V2    = 512
N_CANALES_MAX_V2 = 9
POSICIONES_BARRIDO_V2 = [
    {"centro_mhz": 498, "canales_globales": list(range(14, 23))},
    {"centro_mhz": 536, "canales_globales": list(range(22, 31))},
    {"centro_mhz": 578, "canales_globales": list(range(30, 39))},
    {"centro_mhz": 626, "canales_globales": list(range(38, 47))},
    {"centro_mhz": 670, "canales_globales": list(range(46, 53))},
]


def normalizar_psd(psd_raw: np.ndarray) -> np.ndarray:
    """Legado v2: normalización por percentiles 5/95 a [0, 1]."""
    psd_min  = np.percentile(psd_raw, 5)
    psd_max  = np.percentile(psd_raw, 95)
    psd_norm = (psd_raw - psd_min) / (psd_max - psd_min + 1e-9)
    return np.clip(psd_norm, 0.0, 1.0).astype(np.float32)


def iq_a_psd_normalizado(iq: np.ndarray, n_fft: int = PSD_LENGTH_V2) -> np.ndarray:
    """Legado v2: I/Q crudo -> PSD normalizado por percentiles (RTL-SDR)."""
    psd_db = calcular_psd(iq, n_fft=n_fft)
    psd_db = corregir_dc_offset(psd_db)
    return normalizar_psd(psd_db)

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

# Banda útil: más allá de ±8.6 MHz el filtro anti-aliasing del AD9361 ya
# atenúa y el piso queda dominado por cuantización. Supuesto a confirmar en
# banco (Prueba 4a-0) junto con la calibración del piso.
MEDIA_BANDA_UTIL_MHZ = 8.6

# Tramos de salida del modelo: 2 MaxPool de 2 -> 384/4 = 96 tramos de 192 kHz
BINS_POR_TRAMO = 4
N_TRAMOS       = PSD_LENGTH // BINS_POR_TRAMO
# Zona DC excluida al agrupar (fuga del LO del receptor de conversión directa)
MEDIA_ZONA_DC_MHZ = 0.2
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


def centro_canal_mhz(canal: int) -> float:
    return F_BORDE_INFERIOR_MHZ + ANCHO_CANAL_MHZ * (canal - CANAL_MIN) + ANCHO_CANAL_MHZ / 2


# Posiciones de VS2: centradas en el borde entre dos canales, para que la
# fuga DC caiga en el hueco entre ellos. 19 posiciones cubren 14-51.
POSICIONES_VS2 = [
    {"centro_mhz": F_BORDE_INFERIOR_MHZ + ANCHO_CANAL_MHZ * (2 * k + 1),
     "canales": [CANAL_MIN + 2 * k, CANAL_MIN + 2 * k + 1]}
    for k in range(len(CANALES_TVWS_PE) // 2)
]


def clasificar_estado(prob_ocupado: float) -> str:
    """Estado operativo de un canal según los umbrales de nucleo."""
    if prob_ocupado >= UMBRAL_EMERGENCIA:
        return "emergencia"
    if prob_ocupado >= UMBRAL_SOSPECHOSO:
        return "sospechoso"
    if prob_ocupado < UMBRAL_LIBRE:
        return "libre"
    return "ocupado"


# ─────────────────────────────────────────────────────────────────────────────
# GEOMETRÍA: qué canales ve una captura y qué tramos/bins les corresponden
# ─────────────────────────────────────────────────────────────────────────────

def frecuencias_bins_mhz() -> np.ndarray:
    """Frecuencia relativa al LO de cada bin (orden fftshift), en MHz."""
    return (np.arange(PSD_LENGTH) - PSD_LENGTH // 2) * BIN_MHZ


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


def corregir_dc_offset(psd: np.ndarray, n_bins_mascara: int = 3) -> np.ndarray:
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


def iq_a_entrada(iq: np.ndarray, piso_db) -> np.ndarray:
    """Pipeline completo v3: I/Q crudo + piso calibrado -> entrada de la CNN."""
    psd_db = corregir_dc_offset(calcular_psd(iq))
    return escalar_entrada(psd_sobre_piso(psd_db, piso_db))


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

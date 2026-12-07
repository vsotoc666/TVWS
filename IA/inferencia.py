"""
inferencia.py
=============
Inferencia en campo (Gateway), formato v3: ChannelClassifier (wrapper ONNX,
una captura de 18.432 MHz por llamada, agrupa los tramos en los canales que
la captura ve) y SpectralOccupancyMap (mapa de los canales 14-51 que consume
el CognitiveEngine, con antigüedad y fuente por canal).

Este módulo solo mide. La decisión (disparador D1, Top 4, Formatos A/B) y su
codificación in-band son responsabilidad del CognitiveEngine. La antigua
`get_control_payload` se eliminó el 07/12/2026: enviaba el número de canal
donde el Formato A espera un ID (canal − 14), usaba `t_hop` en slots de 10 ms
y fijaba BPSK; el reemplazo correcto es `SDR.inband_control.build_format_a_canal`.

Proveedor ONNX Runtime: el Gateway corre Ubuntu 22.04 sobre un Intel Core
Ultra 5 225 — se prioriza OpenVINOExecutionProvider con fallback a CPU.
"""

import time
import numpy as np

from nucleo import (
    iq_a_entrada, canales_visibles, mascara_tramos, agrupar_por_canal_np,
    clasificar_estado, UMBRAL_LIBRE, FRACCION_DECISION, CANALES_TVWS_PE,
)


class ChannelClassifier:
    """
    Uso:
        clf = ChannelClassifier("modelos_v3/spectral_sense.onnx")
        r = clf.classify_captura(iq, f_centro_mhz=476.0, piso_db=piso)
        r["canales"][14]["prob_ocupado"]
    """

    def __init__(self, model_path: str, threshold: float = UMBRAL_LIBRE):
        try:
            import onnxruntime as ort
        except ImportError:
            raise ImportError("Instalar onnxruntime: pip install onnxruntime")

        disponibles = ort.get_available_providers()
        if "OpenVINOExecutionProvider" in disponibles:
            proveedores = ["OpenVINOExecutionProvider", "CPUExecutionProvider"]
        else:
            proveedores = ["CPUExecutionProvider"]
        self.session   = ort.InferenceSession(model_path, providers=proveedores)
        self.threshold = threshold
        self._mascaras: dict = {}

    def classify(self, entrada: np.ndarray) -> tuple:
        """entrada (384,) -> (logits por tramo (96,), margen por tramo (96,), ms)."""
        t0 = time.perf_counter()
        logits, margen = self.session.run(
            ["logits_ocupacion", "margen_db"],
            {"psd_input": entrada[np.newaxis, :].astype(np.float32)})
        return logits[0], margen[0], (time.perf_counter() - t0) * 1000

    def _mascara(self, offset_mhz: float) -> np.ndarray:
        clave = round(offset_mhz, 3)
        if clave not in self._mascaras:
            self._mascaras[clave] = mascara_tramos(offset_mhz)
        return self._mascaras[clave]

    def classify_entrada(self, entrada: np.ndarray, f_centro_mhz: float) -> dict:
        """
        Entrada ya escalada + frecuencia del LO -> resultado por canal visible.

        Returns:
            {
              "canales": {canal: {prob_ocupado, margen_db, fraccion,
                                  decide (fraccion ≥ 0.9), estado}},
              "inference_ms": float,
            }
        """
        logits, margen, ms = self.classify(entrada)
        canales = {}
        for v in canales_visibles(f_centro_mhz):
            lg, mg = agrupar_por_canal_np(logits, margen, self._mascara(v["offset_mhz"]))
            if not np.isfinite(lg):
                continue
            p = float(1.0 / (1.0 + np.exp(-lg)))
            canales[v["canal"]] = {
                "prob_ocupado": p,
                "margen_db":    mg,
                "fraccion":     round(v["fraccion"], 3),
                "decide":       v["fraccion"] >= FRACCION_DECISION,
                "estado":       clasificar_estado(p),
            }
        return {"canales": canales, "inference_ms": round(ms, 3)}

    def classify_captura(self, iq: np.ndarray, f_centro_mhz: float, piso_db) -> dict:
        """I/Q crudo + piso calibrado (escalar o vector de 384) -> por canal."""
        return self.classify_entrada(iq_a_entrada(iq, piso_db), f_centro_mhz)


class SpectralOccupancyMap:
    """
    Mapa de los canales 14-51 armado a partir de capturas de VS1 y VS2.

    Las capturas no son simultáneas y tienen frescura muy distinta según el
    nivel (canal activo cada ~150 ms, Top 4 cada ~1-2 s, banda completa cada
    ~10-30 s; `claudedocs/arquitectura_enlace_datos.md` §2.5). Por eso cada
    canal lleva su antigüedad y la fuente de su última lectura.

    Solo las lecturas con fracción visible ≥ FRACCION_DECISION actualizan la
    decisión de un canal. Las parciales (bordes de una VS2) quedan como
    `evidencia_parcial`, útil para saber si un vecino tiene TV activa
    (`Power_Flag`), pero nunca liberan un canal.

    Uso:
        mapa = SpectralOccupancyMap()
        mapa.actualizar(clf.classify_captura(iq, f_lo, piso), time.time(), "VS2")
        mapa.mapa_actual()
    """

    def __init__(self):
        self._canales: dict = {}
        self._parcial: dict = {}

    def actualizar(self, resultado: dict, timestamp: float, fuente: str) -> None:
        for canal, v in resultado["canales"].items():
            lectura = {"prob_ocupado": v["prob_ocupado"], "margen_db": v["margen_db"],
                       "actualizado_en": timestamp, "fuente": fuente}
            if v["decide"]:
                self._canales[canal] = lectura
            else:
                self._parcial[canal] = lectura

    def mapa_actual(self, ahora: float = None) -> dict:
        """
        Returns:
            {
              "canales": {canal: {prob_ocupado, margen_db, libre, estado,
                                  antiguedad_ms, fuente}},
              "libres_por_indice": [...],   # sin ranking: lo hace el CognitiveEngine
              "sin_lectura": [...],          # canales 14-51 nunca sensados en forma completa
              "evidencia_parcial": {canal: {prob_ocupado, antiguedad_ms}},
            }
        """
        if ahora is None:
            ahora = time.time()
        canales = {}
        for canal, v in sorted(self._canales.items()):
            canales[canal] = {
                "prob_ocupado":  v["prob_ocupado"],
                "margen_db":     v["margen_db"],
                "libre":         v["prob_ocupado"] < UMBRAL_LIBRE,
                "estado":        clasificar_estado(v["prob_ocupado"]),
                "antiguedad_ms": round((ahora - v["actualizado_en"]) * 1000, 1),
                "fuente":        v["fuente"],
            }
        parcial = {c: {"prob_ocupado": v["prob_ocupado"],
                       "antiguedad_ms": round((ahora - v["actualizado_en"]) * 1000, 1)}
                   for c, v in sorted(self._parcial.items())}
        return {
            "canales": canales,
            "libres_por_indice": [c for c, v in canales.items() if v["libre"]],
            "sin_lectura": [c for c in CANALES_TVWS_PE if c not in canales],
            "evidencia_parcial": parcial,
        }

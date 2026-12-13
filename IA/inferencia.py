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
import warnings
import numpy as np

from nucleo import (
    iq_a_entrada, canales_visibles, mascara_tramos, agrupar_por_canal_np,
    clasificar_estado, UMBRAL_LIBRE, FRACCION_DECISION, CANALES_TVWS_PE,
    geometria_de_lo, umbral_libre, UMBRAL_LIBRE_GEOMETRIA_DESCONOCIDA,
    GEOMETRIA_VS1, _geometria_id, REQUERIR_CONFIRMACION_VS1, ESTADO_PENDIENTE_VS1,
    EDAD_MAX_CONFIRMACION_VS1_S,
)


def _umbral_y_geometria_de_lo(f_centro_mhz: float) -> tuple:
    """
    (umbral de libre, geometría o None) para el LO de una captura, según
    nucleo.UMBRAL_LIBRE_POR_GEOMETRIA. Un LO que no es VS1 ni VS2 usa
    UMBRAL_LIBRE_GEOMETRIA_DESCONOCIDA (el más conservador) y avisa.
    """
    try:
        g = geometria_de_lo(f_centro_mhz)["geometria"]
    except ValueError as e:
        warnings.warn(f"{e}; se usa el umbral de libre más conservador "
                      f"({UMBRAL_LIBRE_GEOMETRIA_DESCONOCIDA})", stacklevel=3)
        return UMBRAL_LIBRE_GEOMETRIA_DESCONOCIDA, None
    return umbral_libre(g), g


def _umbral_de_fuente(fuente) -> float:
    """Umbral de libre para la fuente de una lectura del mapa ("VS1"/"VS2")."""
    try:
        return umbral_libre(fuente)
    except (ValueError, TypeError):
        return UMBRAL_LIBRE_GEOMETRIA_DESCONOCIDA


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
              "geometria": id de geometría del LO (nucleo) o None si el LO no es VS1 ni VS2,
            }
        `estado` usa el umbral de libre de la geometría del LO (VS2: LO en
        POSICIONES_VS2; VS1: centro de canal), de
        nucleo.UMBRAL_LIBRE_POR_GEOMETRIA; otro LO usa el más conservador.
        """
        logits, margen, ms = self.classify(entrada)
        # Umbral de libre de la geometría del LO (nucleo.UMBRAL_LIBRE_POR_GEOMETRIA)
        u_libre, geo_lo = _umbral_y_geometria_de_lo(f_centro_mhz)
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
                "estado":       clasificar_estado(p, umbral=u_libre),
            }
        return {"canales": canales, "inference_ms": round(ms, 3), "geometria": geo_lo}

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

    El umbral de libre de cada lectura es el de su geometría
    (nucleo.UMBRAL_LIBRE_POR_GEOMETRIA, elegido por `fuente`).

    Solo las lecturas con fracción visible ≥ FRACCION_DECISION actualizan la
    decisión de un canal. Las parciales (bordes de una VS2) quedan como
    `evidencia_parcial`, útil para saber si un vecino tiene TV activa
    (`Power_Flag`), pero nunca liberan un canal (ni revocan una confirmación).

    Confirmación con VS1 (`requerir_confirmacion_vs1`, default
    nucleo.REQUERIR_CONFIRMACION_VS1 = True). Estado de un canal según su
    última lectura completa:
      - dice ocupado (p ≥ umbral de su geometría) -> ocupado / sospechoso /
        emergencia, como siempre, y se borra cualquier confirmación VS1;
      - dice libre y hay una confirmación VS1 vigente (una VS1 completa que
        lo declaró libre hace ≤ EDAD_MAX_CONFIRMACION_VS1_S, sin lectura
        completa "ocupado" posterior) -> libre;
      - dice libre sin confirmación vigente (solo VS2, fuente desconocida o
        confirmación vencida) -> nucleo.ESTADO_PENDIENTE_VS1: no libre, entra
        en `cola_confirmacion_vs1()`.
    Una VS1 completa que declara libre confirma por sí sola (el flujo solo
    VS1 se comporta como antes). Con requerir_confirmacion_vs1=False el mapa
    reproduce el comportamiento anterior (libre = última lectura completa
    bajo su umbral, sin importar la fuente), salvo que una lectura con
    timestamp anterior a la última del canal se ignora (en ambos modos).

    Uso:
        mapa = SpectralOccupancyMap()
        mapa.actualizar(clf.classify_captura(iq, f_lo, piso), time.time(), "VS2")
        mapa.mapa_actual()
        mapa.cola_confirmacion_vs1()   # canales a confirmar con una VS1
    """

    def __init__(self, requerir_confirmacion_vs1: bool = REQUERIR_CONFIRMACION_VS1,
                 edad_max_confirmacion_s: float = EDAD_MAX_CONFIRMACION_VS1_S):
        self.requerir_confirmacion_vs1 = bool(requerir_confirmacion_vs1)
        self.edad_max_confirmacion_s = float(edad_max_confirmacion_s)
        self._canales: dict = {}
        self._parcial: dict = {}
        self._confirmacion: dict = {}   # canal -> timestamp de la VS1 que lo confirmó

    @staticmethod
    def _es_vs1(fuente, geometria) -> bool:
        try:
            return _geometria_id(fuente if geometria is None else geometria) == GEOMETRIA_VS1
        except (ValueError, TypeError):
            return False

    def actualizar(self, resultado: dict, timestamp: float, fuente: str,
                   geometria=None) -> None:
        """
        `fuente` ("VS1"/"VS2") es también la geometría de la captura y elige
        el umbral de libre de nucleo.UMBRAL_LIBRE_POR_GEOMETRIA. `geometria`
        (id o nombre), si se da, manda sobre `fuente`. Si ninguna es una
        geometría conocida se usa UMBRAL_LIBRE_GEOMETRIA_DESCONOCIDA (y la
        lectura no puede confirmar un canal).

        Si `resultado` trae "geometria" (la que ChannelClassifier deduce del
        LO), solo confirma con VS1 una lectura cuya geometría del LO también
        es VS1: una captura VS2 etiquetada como VS1 no confirma (avisa).
        Una lectura con timestamp anterior a la última del canal se ignora
        (no pisa una lectura más nueva ni confirma con datos viejos).
        """
        u_libre = _umbral_de_fuente(fuente if geometria is None else geometria)
        es_vs1 = self._es_vs1(fuente, geometria)
        if es_vs1 and "geometria" in resultado and resultado["geometria"] != GEOMETRIA_VS1:
            warnings.warn(f"lectura marcada VS1 con LO de geometría {resultado['geometria']}: "
                          "no confirma canales", stacklevel=2)
            es_vs1 = False
        for canal, v in resultado["canales"].items():
            previa = (self._canales if v["decide"] else self._parcial).get(canal)
            if previa is not None and timestamp < previa["actualizado_en"]:
                continue
            lectura = {"prob_ocupado": v["prob_ocupado"], "margen_db": v["margen_db"],
                       "actualizado_en": timestamp, "fuente": fuente, "umbral_libre": u_libre}
            if not v["decide"]:
                self._parcial[canal] = lectura
                continue
            self._canales[canal] = lectura
            if v["prob_ocupado"] >= u_libre:
                self._confirmacion.pop(canal, None)        # "ocupado" revoca
            elif es_vs1:
                self._confirmacion[canal] = timestamp       # VS1 completa y libre confirma

    def _estado_canal(self, canal: int, v: dict, ahora: float) -> tuple:
        """(libre, estado, confirmación vigente o None en segundos de antigüedad)."""
        libre_lectura = v["prob_ocupado"] < v["umbral_libre"]
        estado = clasificar_estado(v["prob_ocupado"], umbral=v["umbral_libre"])
        t_conf = self._confirmacion.get(canal)
        edad_conf = None if t_conf is None else ahora - t_conf
        if not libre_lectura or not self.requerir_confirmacion_vs1:
            return libre_lectura, estado, edad_conf
        # edad negativa = `ahora` anterior a la confirmación: reloj inconsistente, no se da por vigente
        if edad_conf is not None and 0.0 <= edad_conf <= self.edad_max_confirmacion_s:
            return True, estado, edad_conf
        return False, ESTADO_PENDIENTE_VS1, edad_conf

    def mapa_actual(self, ahora: float = None) -> dict:
        """
        Returns:
            {
              "canales": {canal: {prob_ocupado, margen_db, libre, estado,
                                  antiguedad_ms, fuente, confirmado_vs1,
                                  antiguedad_confirmacion_ms}},
              "libres_por_indice": [...],   # solo libres confirmados; sin ranking
              "pendientes_vs1": [...],      # libres según VS2, sin confirmar
              "sin_lectura": [...],          # canales 14-51 nunca sensados en forma completa
              "evidencia_parcial": {canal: {prob_ocupado, antiguedad_ms}},
              "requerir_confirmacion_vs1": bool,
            }
        Con requerir_confirmacion_vs1=False, `pendientes_vs1` queda vacío y
        `libre`/`estado` son los de antes (salvo lecturas viejas, ignoradas).
        """
        if ahora is None:
            ahora = time.time()
        canales = {}
        for canal, v in sorted(self._canales.items()):
            libre, estado, edad_conf = self._estado_canal(canal, v, ahora)
            vigente = edad_conf is not None and 0.0 <= edad_conf <= self.edad_max_confirmacion_s
            canales[canal] = {
                "prob_ocupado":  v["prob_ocupado"],
                "margen_db":     v["margen_db"],
                "libre":         libre,
                "estado":        estado,
                "antiguedad_ms": round((ahora - v["actualizado_en"]) * 1000, 1),
                "fuente":        v["fuente"],
                "confirmado_vs1": bool(vigente and v["prob_ocupado"] < v["umbral_libre"]),
                "antiguedad_confirmacion_ms": (None if edad_conf is None
                                               else round(edad_conf * 1000, 1)),
            }
        parcial = {c: {"prob_ocupado": v["prob_ocupado"],
                       "antiguedad_ms": round((ahora - v["actualizado_en"]) * 1000, 1)}
                   for c, v in sorted(self._parcial.items())}
        return {
            "canales": canales,
            "libres_por_indice": [c for c, v in canales.items() if v["libre"]],
            "pendientes_vs1": [c for c, v in canales.items()
                               if v["estado"] == ESTADO_PENDIENTE_VS1],
            "sin_lectura": [c for c in CANALES_TVWS_PE if c not in canales],
            "evidencia_parcial": parcial,
            "requerir_confirmacion_vs1": self.requerir_confirmacion_vs1,
        }

    def cola_confirmacion_vs1(self, ahora: float = None) -> list:
        """
        Canales que esperan una VS1 para poder liberarse, en el orden en que
        conviene confirmarlos: mayor margen_db primero (canal más limpio, el
        que el CognitiveEngine elegiría con max_margin), luego menor
        prob_ocupado, luego lectura más reciente. El CognitiveEngine decide
        cuándo y cómo programa esas VS1 (una VS1 sobre un canal que no es el
        activo requiere re-sintonía: ver claudedocs/arquitectura_enlace_datos.md §2.5).

        Returns: lista de {canal, margen_db, prob_ocupado, antiguedad_ms,
                 motivo ("candidato_vs2" | "confirmacion_vencida" |
                 "reloj_inconsistente" si `ahora` es anterior a la confirmación)}.
                 Vacía si requerir_confirmacion_vs1=False.
        """
        if not self.requerir_confirmacion_vs1:
            return []
        if ahora is None:
            ahora = time.time()
        cola = []
        for canal, v in self._canales.items():
            libre, estado, edad_conf = self._estado_canal(canal, v, ahora)
            if estado != ESTADO_PENDIENTE_VS1:
                continue
            cola.append({
                "canal": canal,
                "margen_db": v["margen_db"],
                "prob_ocupado": v["prob_ocupado"],
                "antiguedad_ms": round((ahora - v["actualizado_en"]) * 1000, 1),
                "motivo": ("candidato_vs2" if edad_conf is None else
                           "reloj_inconsistente" if edad_conf < 0 else "confirmacion_vencida"),
            })
        cola.sort(key=lambda d: (-d["margen_db"], d["prob_ocupado"], d["antiguedad_ms"]))
        return cola

"""
entrenamiento.py
================
Dataset, bucle de entrenamiento y exportación ONNX de SpectralSenseCNN.

Uso:
  python entrenamiento.py --modo entrenar --dataset ./dataset_v3 --salida ./modelos_v3
  python entrenamiento.py --modo ajustar --checkpoint ./modelos_v3/mejor_modelo.pt \
      --dataset_real ./dataset_real_v3 --mezcla_sintetico ./dataset_v3 --salida ./modelos_ajustados
  python entrenamiento.py --modo exportar --checkpoint ./modelos_v3/mejor_modelo.pt
  python entrenamiento.py --modo ensamblar --miembros ./modelos_v3b_s{1..6}/mejor_modelo.pt \
      --regla logits --salida ./modelos_v3b_ens
  python entrenamiento.py --modo test

--modo ajustar (ajuste fino sobre el dataset real de construir_dataset.py):
  - Parte del checkpoint v3 y entrena con lr baja (default 1e-4, 1/10 de la
    de `entrenar`: con unos cientos o miles de capturas reales una lr de
    1e-3 rehace los filtros aprendidos con 8 400 capturas sintéticas en pocas
    decenas de pasos; 1e-4 está entre la lr inicial y la final (eta_min
    1e-5) del coseno original). Coseno hasta lr/100.
  - --mezcla_sintetico DIR --frac_sintetico F: en cada época, una fracción F
    de las capturas de entrenamiento sale del split train sintético
    (re-muestreado por época con la semilla). Sirve para dos cosas que el
    dataset real no da: la cabeza de margen (en real margen_valido = 0, la
    pérdida de margen solo ve las sintéticas) y los casos débiles (−8 a
    0 dB), que el RNF casi no etiqueta con energía visible.
  - --congelar N: congela los N primeros bloques (bloque1, bloque2, bloque3,
    tronco; 0-4). Sus BatchNorm quedan en modo eval (no actualizan
    estadísticas con el lote real).
  - Selección del mejor modelo (early stopping) sobre la validación REAL
    (sin los slots con qa != ok sin revisar, salvo --val_incluir_qa) con
    una métrica coherente con la asimetría regulatoria: `pfa_a_fnr` = Pfa
    de validación en el mayor umbral t cuyo FNR EMPÍRICO (ocupados con
    p < t, declarados libres) es ≤ --fnr_objetivo (default 1 %); menor es
    mejor. Desempate: ocupados declarados libres con UMBRAL_LIBRE, después
    pérdida de validación. Es independiente del umbral
    (el umbral lo fija después recalibrar_umbral.py, con el mismo criterio
    más la cota de Clopper-Pearson) y premia separar los ocupados más
    difíciles de los libres, no el AUC global. La época 0 (modelo base) es
    la referencia: si ninguna época la mejora, el checkpoint guardado es el
    base y se avisa.
  - Escribe en --salida: mejor_modelo.pt, historial.json (mismas claves que
    `entrenar`, legible por analizar_entrenamiento.py, más las métricas
    asimétricas), spectral_sense.onnx y ajuste_origen.json (checkpoint base
    y su sha256, sha256 del metadata.json del dataset real y del sintético,
    frac sintético, semilla, hiperparámetros, línea base y mejor época).
"""

import os
import sys

# torch trae su propio runtime OpenMP (libiomp5md.dll) y scikit-learn/scipy
# traen otro (libomp.dll); en Windows, cargar ambos en el mismo proceso sin
# limitar hilos provoca contención de hilos que puede terminar en un crash
# nativo (access violation) que el usuario percibe como "error de memoria"
# y que no deja traceback de Python ni flushea stdout. Deben fijarse ANTES
# de importar numpy/torch para que el runtime OpenMP los respete al iniciar.
os.environ.setdefault("OMP_NUM_THREADS", "4")
os.environ.setdefault("MKL_NUM_THREADS", "4")
os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")

import time
import json
import argparse
import numpy as np

if sys.platform == "win32":
    # torch.onnx.export (exportador dynamo) imprime checkmarks Unicode que
    # rompen la consola cp1252 por defecto de Windows.
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader
from sklearn.metrics import roc_auc_score, fbeta_score

torch.set_num_threads(4)

from nucleo import (
    SpectralSenseCNN, EnsambleSpectralSense, REGLAS_ENSAMBLE, BCEWithLogitsLossMasked,
    MargenLossMasked,
    escalar_entrada, mascara_tramos, agrupar_por_canal, PSD_LENGTH, N_TRAMOS, N_SLOTS,
    FRACCION_DECISION, UMBRAL_LIBRE, UMBRAL_LIBRE_POR_GEOMETRIA, NOMBRES_GEOMETRIA,
)


# ─────────────────────────────────────────────────────────────────────────────
# DATASET
# ─────────────────────────────────────────────────────────────────────────────

_CACHE_MASCARAS: dict = {}


def mascaras_slots(offsets: np.ndarray, etiquetas: np.ndarray) -> np.ndarray:
    """(N_SLOTS, N_TRAMOS): máscara de tramos de cada slot con etiqueta válida."""
    m = np.zeros((N_SLOTS, N_TRAMOS), dtype=np.float32)
    for s, (off, e) in enumerate(zip(offsets, etiquetas)):
        if e >= 0 and np.isfinite(off):
            clave = round(float(off), 3)
            if clave not in _CACHE_MASCARAS:
                _CACHE_MASCARAS[clave] = mascara_tramos(float(off))
            m[s] = _CACHE_MASCARAS[clave]
    return m


class TVWSDataset(Dataset):
    """
    Formato v3 (generar_dataset_sintetico.py o captura real con bladeRF):
        psd_rel_db: (384,) float32 — dB sobre el piso calibrado
        offsets:    (4,) float32   — centro de cada slot respecto al LO (MHz)
        etiquetas:  (4,) float32   — 1 ocupado, 0 libre, -1 sin etiqueta
        fraccion:   (4,) float32   — fracción visible de cada slot
        margen_db:  (4,) float32, OPCIONAL — ausente en capturas reales
                    etiquetadas solo contra el RNF: entrenan la cabeza de
                    ocupación y la pérdida de margen las ignora
        snr_db, tipo_senal, geometria: opcionales (solo evaluación)
        snr_est_db: opcional, dataset real (construir_dataset.py): SNR
                    ESTIMADO desde la energía; se usa como `snr` solo si no
                    hay snr_db. `self.snr_fuente` dice cuál se cargó
                    ("real", "estimado", "ninguna" o "mixto").

    Los .npz v1/v2 (PSD de 512 puntos normalizada por percentiles) no son
    compatibles con este modelo y se rechazan con un error explícito.
    """

    def __init__(self, directorio: str, split: str = "train", augmentar: bool = True):
        self.directorio = os.path.join(directorio, split)
        self.augmentar  = augmentar and (split == "train")
        archivos = sorted(f for f in os.listdir(self.directorio) if f.endswith(".npz"))
        if len(archivos) == 0:
            raise RuntimeError(f"No se encontraron archivos .npz en {self.directorio}")

        # Se precarga todo en RAM (pocos MB): evita reabrir .npz en cada época
        cols = {k: [] for k in ("psd", "etiquetas", "margen", "margen_valido", "mascaras",
                                "fraccion", "snr", "tipo", "geometria", "offsets")}
        fuentes = set()
        for archivo in archivos:
            d = np.load(os.path.join(self.directorio, archivo))
            if "psd_rel_db" not in d.files:
                raise RuntimeError(
                    f"{archivo}: formato v1/v2 (sin psd_rel_db). El modelo v3 usa capturas "
                    "de 18.432 MHz en dB sobre el piso; ver IA/README.md.")
            etiq = d["etiquetas"].astype(np.float32)
            cols["psd"].append(d["psd_rel_db"].astype(np.float32))
            cols["etiquetas"].append(etiq)
            cols["mascaras"].append(mascaras_slots(d["offsets"], etiq))
            cols["fraccion"].append(d["fraccion"].astype(np.float32))
            cols["offsets"].append(d["offsets"].astype(np.float32))
            if "margen_db" in d.files:
                cols["margen"].append(d["margen_db"].astype(np.float32))
                cols["margen_valido"].append(np.ones(N_SLOTS, np.float32))
            else:
                cols["margen"].append(np.zeros(N_SLOTS, np.float32))
                cols["margen_valido"].append(np.zeros(N_SLOTS, np.float32))
            if "snr_db" in d.files:
                cols["snr"].append(d["snr_db"].astype(np.float32))
                fuentes.add("real")
            elif "snr_est_db" in d.files:
                cols["snr"].append(d["snr_est_db"].astype(np.float32))
                fuentes.add("estimado")
            else:
                cols["snr"].append(np.full(N_SLOTS, np.nan, np.float32))
                fuentes.add("ninguna")
            cols["tipo"].append(d["tipo_senal"].astype(np.int8) if "tipo_senal" in d.files
                                else np.full(N_SLOTS, -1, np.int8))
            cols["geometria"].append(int(d["geometria"]) if "geometria" in d.files else -1)
        for k, v in cols.items():
            setattr(self, k, np.stack(v) if k != "geometria" else np.array(v))
        self.snr_fuente = fuentes.pop() if len(fuentes) == 1 else "mixto"

    def __len__(self) -> int:
        return len(self.psd)

    def __getitem__(self, idx: int):
        psd = self.psd[idx]
        if self.augmentar:
            psd = self._augmentar(psd)
        return (torch.from_numpy(escalar_entrada(psd)), torch.from_numpy(self.etiquetas[idx]),
                torch.from_numpy(self.margen[idx]), torch.from_numpy(self.margen_valido[idx]),
                torch.from_numpy(self.mascaras[idx]))

    @staticmethod
    def _augmentar(psd: np.ndarray) -> np.ndarray:
        # Aumentos con sentido físico: error de calibración del piso (global)
        # e inclinación leve de la respuesta en frecuencia. Sin desplazamientos:
        # la geometría (qué tramo es qué frecuencia) es fija.
        out = psd + np.random.normal(0, 0.3)
        if np.random.rand() < 0.3:
            out = out + np.linspace(-1, 1, len(psd)) * np.random.uniform(-0.3, 0.3)
        return out.astype(np.float32)


# ─────────────────────────────────────────────────────────────────────────────
# ENTRENAMIENTO
# ─────────────────────────────────────────────────────────────────────────────

def calcular_pos_weight(ds: TVWSDataset) -> torch.Tensor:
    return pos_weight_de_etiquetas(ds.etiquetas)


def pos_weight_de_etiquetas(etiquetas: np.ndarray) -> torch.Tensor:
    e = etiquetas[etiquetas >= 0]
    if e.size == 0 or e.sum() == 0:
        raise RuntimeError("Dataset vacío o sin canales ocupados")
    pw = float(np.clip((e.size - e.sum()) / e.sum(), 0.5, 10.0))
    print(f"pos_weight calculado: {pw:.2f}")
    return torch.tensor(pw, dtype=torch.float32)


def inferir_canales(modelo: nn.Module, loader: DataLoader, device: torch.device):
    """Probabilidad y margen por slot para todo un loader (sin augmentación)."""
    modelo.eval()
    probs, margenes = [], []
    with torch.no_grad():
        for x, _, _, _, masc in loader:
            lt, mt = modelo(x.to(device))
            lc, mc = agrupar_por_canal(lt, mt, masc.to(device))
            probs.append(torch.sigmoid(lc).cpu().numpy())
            margenes.append(mc.cpu().numpy())
    return np.vstack(probs), np.vstack(margenes)


def evaluar(modelo: nn.Module, loader: DataLoader,
            criterio_ocup: nn.Module, criterio_margen: nn.Module,
            device: torch.device, devolver_probs: bool = False):
    """
    AUC y F1(β=2)@0.5 sobre los slots que cuentan para decidir (fracción
    visible ≥ FRACCION_DECISION). Las claves (perdida, auc_media, f1_beta2)
    son las que lee analizar_entrenamiento.py. Con devolver_probs=True
    devuelve (métricas, probs por slot (N, N_SLOTS)) de la misma pasada
    (no se itera el loader otra vez: no consume RNG extra).
    """
    modelo.eval()
    perdida_total = 0.0
    with torch.no_grad():
        for x, etiq, margen, mval, masc in loader:
            x, etiq, margen, mval, masc = (t.to(device) for t in (x, etiq, margen, mval, masc))
            lt, mt = modelo(x)
            lc, mc = agrupar_por_canal(lt, mt, masc)
            perdida_total += (criterio_ocup(lc, etiq)
                              + 0.05 * criterio_margen(mc, margen, etiq, mval)).item()

    probs, _ = inferir_canales(modelo, loader, device)
    ds = loader.dataset
    sel = (ds.etiquetas >= 0) & (ds.fraccion >= FRACCION_DECISION)
    y, p = ds.etiquetas[sel].astype(int), probs[sel]
    auc = roc_auc_score(y, p) if len(np.unique(y)) == 2 else 0.0
    pred = (p >= 0.5).astype(int)
    f1 = fbeta_score(y, pred, beta=2, zero_division=0) if len(np.unique(y)) == 2 else 0.0
    m = {"perdida": perdida_total / len(loader), "auc_media": float(auc), "f1_beta2": float(f1)}
    return (m, probs) if devolver_probs else m


# ─────────────────────────────────────────────────────────────────────────────
# SELECCIÓN DE CHECKPOINT POR SEGURIDAD (asimétrica, por geometría)
# ─────────────────────────────────────────────────────────────────────────────

CRITERIOS_SELECCION = ("auc", "seguridad")


def metricas_seguridad_geometria(ds: "TVWSDataset", probs: np.ndarray, objetivo: float = 0.01,
                                 confianza: float = 0.95, mascara: np.ndarray = None) -> dict:
    """
    Por geometría (VS2, VS1; la de cada captura sale de ds.geometria), con
    el criterio de recalibrar_umbral.proponer: umbral_cp = mayor t con cota
    CP unilateral (confianza) de (ocupados con p < t)/n ≤ objetivo, y la Pfa
    de val en ese t (menor es mejor: es la Pfa que cuesta cumplir la cota).
    Además, ocupados declarados libres y Pfa con el umbral vigente de
    nucleo.UMBRAL_LIBRE_POR_GEOMETRIA.

    pfa_cp_peor_geometria = máximo sobre las geometrías presentes; inf si
    alguna no es factible (n < n mínimo, p. ej. 299 para 95 % / 1 %) o no
    hay ninguna geometría.
    """
    from recalibrar_umbral import proponer
    geo = np.repeat(ds.geometria[:, None], N_SLOTS, axis=1)
    sel = (ds.etiquetas >= 0) & (ds.fraccion >= FRACCION_DECISION) & np.isfinite(probs)
    if mascara is not None:
        sel &= mascara
    out, peor, k_total = {}, None, 0
    for g, nombre in NOMBRES_GEOMETRIA.items():
        m = sel & (geo == g)
        y, p = ds.etiquetas[m].astype(int), probs[m]
        if not np.any(y == 1) and not np.any(y == 0):
            continue
        u_act = UMBRAL_LIBRE_POR_GEOMETRIA[g]
        r = proponer(p[y == 1], p[y == 0], objetivo, confianza, u_act)
        act = r["con_umbral_actual"]
        pfa_cp = r["en_umbral_propuesto"]["pfa"] if r["factible"] else None
        out[nombre] = {"n_ocupados": r["n_ocupados"], "n_libres": r["n_libres"],
                       "umbral_cp": r["umbral_propuesto"], "pfa_umbral_cp": pfa_cp,
                       "umbral_actual": u_act,
                       "ocupados_libres_umbral_actual": act["ocupados_declarados_libres"],
                       "cota_cp_umbral_actual": act["cota_cp_superior"],
                       "pfa_umbral_actual": act["pfa"]}
        k_total += act["ocupados_declarados_libres"]
        v = pfa_cp if (pfa_cp is not None) else float("inf")
        peor = v if peor is None else max(peor, v)
    return {"seguridad_por_geometria": out,
            "pfa_cp_peor_geometria": float("inf") if peor is None else peor,
            "ocupados_libres_umbral_geometria": int(k_total),
            "seguridad_objetivo": objetivo, "seguridad_confianza": confianza}


def clave_seguridad(m: dict) -> tuple:
    """
    Menor es mejor: (Pfa de val en el umbral CP de la PEOR geometría,
    ocupados declarados libres con los umbrales vigentes por geometría,
    pérdida de val). Mismo espíritu que _clave_seleccion de `ajustar`, pero
    con la cota de Clopper-Pearson y por geometría (VS2 manda si es la peor).
    """
    return (m["pfa_cp_peor_geometria"], m["ocupados_libres_umbral_geometria"], m["perdida"])


def fijar_semilla(semilla: int) -> torch.Generator:
    """Siembra random/numpy/torch; devuelve el Generator del barajado del DataLoader."""
    import random
    random.seed(semilla)
    np.random.seed(semilla)
    torch.manual_seed(semilla)
    return torch.Generator().manual_seed(semilla)


def entrenar_una_epoca(modelo: nn.Module, loader: DataLoader, criterio_ocup: nn.Module,
                       criterio_margen: nn.Module, optimizador: torch.optim.Optimizer,
                       device: torch.device, congelados: tuple = ()) -> float:
    """Una pasada de entrenamiento; devuelve la pérdida media por lote.
    `congelados`: módulos que quedan en eval (BatchNorm sin actualizar)."""
    modelo.train()
    for m in congelados:
        m.eval()
    perdida_train = 0.0
    for x, etiq, margen, mval, masc in loader:
        x, etiq, margen, mval, masc = (t.to(device) for t in (x, etiq, margen, mval, masc))
        optimizador.zero_grad()
        lt, mt = modelo(x)
        lc, mc = agrupar_por_canal(lt, mt, masc)
        perdida = criterio_ocup(lc, etiq) + 0.05 * criterio_margen(mc, margen, etiq, mval)
        perdida.backward()
        nn.utils.clip_grad_norm_(modelo.parameters(), max_norm=1.0)
        optimizador.step()
        perdida_train += perdida.item()
    return perdida_train / len(loader)


def entrenar(dataset_dir: str, salida_dir: str,
             epocas: int = 60, batch_size: int = 64,
             lr: float = 1e-3, dispositivo: str = "auto", semilla: int = None,
             criterio_seleccion: str = "auc", paciencia: int = 10,
             objetivo_seguridad: float = 0.01, confianza_seguridad: float = 0.95) -> SpectralSenseCNN:
    """
    criterio_seleccion:
      "auc"       (default, comportamiento histórico): mejor val auc_media.
      "seguridad" : clave_seguridad sobre val (Pfa en el umbral CP de la peor
                    geometría, luego ocupados libres con los umbrales
                    vigentes, luego pérdida). Early stopping con la misma clave.
    semilla: None = sin sembrar (comportamiento histórico); un entero siembra
    random/numpy/torch y el barajado del DataLoader (corridas reproducibles
    en CPU con los mismos hilos).
    """
    import datetime as dt
    if criterio_seleccion not in CRITERIOS_SELECCION:
        raise ValueError(f"criterio_seleccion debe ser uno de {CRITERIOS_SELECCION}")
    os.makedirs(salida_dir, exist_ok=True)
    gen = fijar_semilla(semilla) if semilla is not None else None
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu") if dispositivo == "auto" \
        else torch.device(dispositivo)
    print(f"Entrenando en: {device} | criterio de selección: {criterio_seleccion} | semilla: {semilla}")

    ds_train = TVWSDataset(dataset_dir, split="train", augmentar=True)
    ds_val   = TVWSDataset(dataset_dir, split="val",   augmentar=False)
    n_workers = 0 if os.name == "nt" else 2
    pin = device.type != "cpu"
    loader_train = DataLoader(ds_train, batch_size=batch_size, shuffle=True,
                              num_workers=n_workers, pin_memory=pin, generator=gen)
    loader_val   = DataLoader(ds_val, batch_size=batch_size, shuffle=False,
                              num_workers=n_workers, pin_memory=pin)
    print(f"Train: {len(ds_train)} capturas | Val: {len(ds_val)} capturas")

    modelo = SpectralSenseCNN().to(device)
    print(f"Parámetros entrenables: {modelo.contar_parametros():,}")

    criterio_ocup   = BCEWithLogitsLossMasked(pos_weight=calcular_pos_weight(ds_train).to(device))
    criterio_margen = MargenLossMasked()
    optimizador = torch.optim.AdamW(modelo.parameters(), lr=lr, weight_decay=1e-4)
    scheduler   = torch.optim.lr_scheduler.CosineAnnealingLR(optimizador, T_max=epocas, eta_min=1e-5)

    if criterio_seleccion == "auc":
        def clave(m):
            return (-m["auc_media"],)
    else:
        clave = clave_seguridad
    mejor, epoca_mejor, epocas_sin_mejora = None, 0, 0
    ruta_mejor = os.path.join(salida_dir, "mejor_modelo.pt")
    historial = []

    for epoca in range(1, epocas + 1):
        t0 = time.time()
        perdida_train = entrenar_una_epoca(modelo, loader_train, criterio_ocup, criterio_margen,
                                           optimizador, device)
        scheduler.step()

        mv, probs_val = evaluar(modelo, loader_val, criterio_ocup, criterio_margen, device,
                                devolver_probs=True)
        mv.update(metricas_seguridad_geometria(ds_val, probs_val, objetivo_seguridad,
                                               confianza_seguridad))
        sg = mv["seguridad_por_geometria"]
        if epoca == 1 and criterio_seleccion == "seguridad":
            sin_geo = int(np.sum(~np.isin(ds_val.geometria, list(NOMBRES_GEOMETRIA))))
            no_fact = [g for g in NOMBRES_GEOMETRIA.values() if sg.get(g, {}).get("pfa_umbral_cp") is None]
            if sin_geo or no_fact:
                print(f"AVISO: criterio 'seguridad' degradado en val: {sin_geo} capturas sin geometría "
                      f"(ignoradas); geometrías sin umbral CP factible (pocos ocupados o ausentes): "
                      f"{no_fact or 'ninguna'}. La clave cae a ocupados libres y pérdida.")
        txt_seg = " | ".join(
            f"{g}: t_cp {_fmt(v['umbral_cp'])} Pfa {_fmt(v['pfa_umbral_cp'], '.3f')}, "
            f"libres@{v['umbral_actual']} {v['ocupados_libres_umbral_actual']}/{v['n_ocupados']}"
            for g, v in sg.items())
        print(f"Época {epoca:3d}/{epocas} | Train loss: {perdida_train:.4f} | "
              f"Val loss: {mv['perdida']:.4f} | AUC: {mv['auc_media']:.4f} | "
              f"F1(b=2): {mv['f1_beta2']:.4f} | {txt_seg} | {time.time() - t0:.1f}s")
        historial.append({"epoca": epoca, "perdida_train": perdida_train, **mv})

        # AUC: misma regla que antes (estrictamente mayor que el mejor, arranque en 0.0)
        mejora = (mv["auc_media"] > (mejor["auc_media"] if mejor else 0.0)) \
            if criterio_seleccion == "auc" else (mejor is None or clave(mv) < clave(mejor))
        if mejora:
            mejor, epoca_mejor, epocas_sin_mejora = mv, epoca, 0
            torch.save({"epoca": epoca, "model_state": modelo.state_dict(),
                        "auc": mv["auc_media"], "metricas": mv, "formato": "v3",
                        "criterio_seleccion": criterio_seleccion, "semilla": semilla}, ruta_mejor)
            print(f"  Mejor modelo guardado ({criterio_seleccion}: AUC={mv['auc_media']:.4f}, "
                  f"Pfa CP peor geometría={_fmt(mv['pfa_cp_peor_geometria'], '.4f')})")
        else:
            epocas_sin_mejora += 1
            if epocas_sin_mejora >= paciencia:
                print(f"Early stopping en época {epoca} (sin mejora en {paciencia} épocas)")
                break

    ckpt = torch.load(ruta_mejor, map_location=device, weights_only=True)
    modelo.load_state_dict(ckpt["model_state"])
    print(f"\nEntrenamiento completado. Mejor época {epoca_mejor} ({criterio_seleccion}): "
          f"AUC (val) {mejor['auc_media']:.4f}, Pfa CP peor geometría "
          f"{_fmt(mejor['pfa_cp_peor_geometria'], '.4f')}")
    with open(os.path.join(salida_dir, "historial.json"), "w") as f:
        json.dump(historial, f, indent=2)
    meta_ds = os.path.join(dataset_dir, "metadata.json")
    origen = {
        "modo": "entrenar", "fecha": dt.datetime.now().isoformat(timespec="seconds"),
        "dataset": os.path.abspath(dataset_dir),
        "dataset_metadata_sha256": sha256_archivo(meta_ds) if os.path.isfile(meta_ds) else None,
        "semilla": semilla, "criterio_seleccion": criterio_seleccion,
        "metrica_seleccion": ("auc_media de val (estrictamente mayor)" if criterio_seleccion == "auc" else
                              "clave_seguridad: (Pfa de val en el umbral CP de la peor geometría, "
                              "ocupados libres con UMBRAL_LIBRE_POR_GEOMETRIA, perdida)"),
        "objetivo_seguridad": objetivo_seguridad, "confianza_seguridad": confianza_seguridad,
        "umbral_libre_por_geometria_nucleo": {NOMBRES_GEOMETRIA[g]: u
                                              for g, u in UMBRAL_LIBRE_POR_GEOMETRIA.items()},
        "epocas": epocas, "batch": batch_size, "lr": lr, "paciencia": paciencia,
        "hilos_torch": torch.get_num_threads(),
        "epocas_corridas": len(historial), "mejor_epoca": epoca_mejor, "mejor_metricas": mejor,
        "torch": torch.__version__,
    }
    with open(os.path.join(salida_dir, "entrenamiento_origen.json"), "w") as fh:
        json.dump(origen, fh, indent=2, ensure_ascii=False)
    return modelo


def _fmt(x, fmt=".4f"):
    return "n/a" if x is None else ("inf" if x == float("inf") else format(x, fmt))


# ─────────────────────────────────────────────────────────────────────────────
# AJUSTE FINO SOBRE EL DATASET REAL (--modo ajustar)
# ─────────────────────────────────────────────────────────────────────────────

BLOQUES_CONGELABLES = ("bloque1", "bloque2", "bloque3", "tronco")


def sha256_archivo(ruta: str) -> str:
    import hashlib
    h = hashlib.sha256()
    with open(ruta, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def umbral_fnr_empirico(p_ocupados: np.ndarray, fnr_objetivo: float) -> float:
    """
    Mayor umbral t tal que la fracción de ocupados con p < t (declarados
    libres) sea ≤ fnr_objetivo, en forma empírica (sin cota de confianza).
    Con k = floor(fnr_objetivo · n) errores permitidos, t es el (k+1)-ésimo
    menor p de los ocupados: p < t deja afuera exactamente a los k menores.
    """
    p = np.sort(np.asarray(p_ocupados, dtype=np.float64))
    if p.size == 0:
        return float("nan")
    k = int(np.floor(fnr_objetivo * p.size + 1e-9))
    return float(p[k]) if k < p.size else 1.0


def metricas_asimetricas(y: np.ndarray, p: np.ndarray, fnr_objetivo: float = 0.01,
                         umbral_libre: float = UMBRAL_LIBRE) -> dict:
    """
    Métricas para elegir modelos sin olvidar que declarar libre un ocupado es
    el error caro: pfa_a_fnr (Pfa en el mayor umbral con FNR empírico ≤
    objetivo; menor es mejor) y el punto de operación con umbral_libre.
    """
    ocup, libres = p[y == 1], p[y == 0]
    t = umbral_fnr_empirico(ocup, fnr_objetivo)
    return {
        "n_ocupados": int(ocup.size), "n_libres": int(libres.size),
        "umbral_fnr": t if np.isfinite(t) else None,
        "pfa_a_fnr": float(np.mean(libres >= t)) if libres.size and np.isfinite(t) else None,
        "fnr_umbral_libre": float(np.mean(ocup < umbral_libre)) if ocup.size else None,
        "ocupados_libres_umbral_libre": int(np.sum(ocup < umbral_libre)),
        "pfa_umbral_libre": float(np.mean(libres >= umbral_libre)) if libres.size else None,
    }


def qa_ok_split(directorio: str, split: str) -> np.ndarray:
    """
    (N, N_SLOTS) bool, en el orden de TVWSDataset: True si el slot tiene qa
    "ok" o etiqueta_revisada (campos qa/revisada de construir_dataset.py).
    Los .npz sin qa (sintéticos o construidos antes del 09/12/2026) dan
    todo True. TVWSDataset no lee estos campos.
    """
    d = os.path.join(directorio, split)
    filas = []
    for f in sorted(x for x in os.listdir(d) if x.endswith(".npz")):
        z = np.load(os.path.join(d, f))
        if "qa" not in z.files:
            filas.append(np.ones(N_SLOTS, bool))
            continue
        rev = z["revisada"].astype(bool) if "revisada" in z.files else np.zeros(N_SLOTS, bool)
        filas.append((z["qa"].astype(str) == "ok") | rev)
    return np.stack(filas)


def _probs_decision(modelo: nn.Module, loader: DataLoader, device: torch.device,
                    mascara: np.ndarray = None):
    ds = loader.dataset
    probs, _ = inferir_canales(modelo, loader, device)
    sel = (ds.etiquetas >= 0) & (ds.fraccion >= FRACCION_DECISION)
    if mascara is not None:
        sel &= mascara
    return ds.etiquetas[sel].astype(int), probs[sel], ds.snr[sel], ds.tipo[sel]


def _metricas_sinteticas(modelo, loader, device) -> dict:
    """Vigilancia de olvido en el sintético: Pd con umbral_libre en ocupados débiles (< 0 dB)."""
    y, p, snr, _ = _probs_decision(modelo, loader, device)
    debil = (y == 1) & (snr < 0)
    return {"sint_pd_snr_bajo_umbral_libre": float(np.mean(p[debil] >= UMBRAL_LIBRE)) if debil.any() else None,
            "sint_pfa_umbral_libre": float(np.mean(p[y == 0] >= UMBRAL_LIBRE)) if (y == 0).any() else None,
            "sint_n_debiles": int(debil.sum())}


def _clave_seleccion(m: dict) -> tuple:
    """
    Menor es mejor: (pfa_a_fnr, ocupados declarados libres con UMBRAL_LIBRE,
    pérdida de validación). Con val chica pfa_a_fnr suele empatar (p. ej. 0
    si los ocupados quedan todos por encima de los libres); entonces decide
    el error caro en el umbral vigente y recién después la pérdida. Sin
    pfa_a_fnr (val sin ocupados o sin libres) va al final.
    """
    pfa = m.get("pfa_a_fnr")
    return (pfa if pfa is not None else float("inf"), m["ocupados_libres_umbral_libre"], m["perdida"])


def ajustar(checkpoint: str, dataset_real: str, salida_dir: str, epocas: int = 30,
            batch_size: int = 32, lr: float = 1e-4, mezcla_sintetico: str = None,
            frac_sintetico: float = 0.5, congelar: int = 0, semilla: int = 42,
            paciencia: int = 8, fnr_objetivo: float = 0.01, val_incluir_qa: bool = False,
            dispositivo: str = "auto") -> SpectralSenseCNN:
    import datetime as dt

    if not os.path.isfile(checkpoint):
        raise FileNotFoundError(f"checkpoint base inexistente: {checkpoint}")
    if os.path.realpath(salida_dir) == os.path.realpath(os.path.dirname(os.path.abspath(checkpoint))):
        raise ValueError(f"--salida {salida_dir} es la carpeta del checkpoint base: el ajuste no "
                         "sobrescribe el modelo de partida; elegir otra carpeta")
    if not 0.0 <= frac_sintetico < 1.0:
        raise ValueError("--frac_sintetico tiene que estar en [0, 1)")
    if not 0 <= congelar <= len(BLOQUES_CONGELABLES):
        raise ValueError(f"--congelar tiene que estar entre 0 y {len(BLOQUES_CONGELABLES)}")
    meta_real = os.path.join(dataset_real, "metadata.json")
    if not os.path.isfile(meta_real):
        raise FileNotFoundError(f"{meta_real} no existe: --dataset_real tiene que ser la salida de "
                                "construir_dataset.py")

    os.makedirs(salida_dir, exist_ok=True)
    fijar_semilla(semilla)
    rng = np.random.default_rng(semilla)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu") if dispositivo == "auto" \
        else torch.device(dispositivo)
    print(f"Ajuste fino en: {device} | base: {checkpoint}")

    with open(meta_real) as fh:
        meta = json.load(fh)
    if meta.get("version") != "v3-real":
        print(f"ADVERTENCIA: {meta_real} tiene version={meta.get('version')!r}, se esperaba 'v3-real'")
    if meta.get("hay_sesiones_simuladas"):
        print("AVISO: el dataset 'real' contiene sesiones SIMULADAS (prueba del flujo, no de campo)")

    ds_real = TVWSDataset(dataset_real, split="train", augmentar=True)
    ds_val = TVWSDataset(dataset_real, split="val", augmentar=False)
    # La métrica de selección excluye por defecto los slots con qa != ok (desacuerdo
    # RNF/energía sin revisar): un "autorizado sin energía" etiquetado ocupado
    # fijaría por sí solo el umbral de FNR y volvería ruido la selección.
    mascara_val = None if val_incluir_qa else qa_ok_split(dataset_real, "val")
    if mascara_val is not None:
        dir_val = os.path.join(dataset_real, "val")
        primer = next(f for f in sorted(os.listdir(dir_val)) if f.endswith(".npz"))
        if "qa" not in np.load(os.path.join(dir_val, primer)).files:
            print("ADVERTENCIA: los .npz de val no traen el campo qa (dataset construido antes del "
                  "09/12/2026): la selección no puede excluir los desacuerdos RNF/energía; "
                  "reconstruir el dataset con construir_dataset.py")
        else:
            n_fuera = int((~mascara_val & (ds_val.etiquetas >= 0)).sum())
            print(f"Selección sobre val real sin los {n_fuera} slots etiquetados con qa != ok "
                  "(--val_incluir_qa para incluirlos)")
    ds_sint = ds_sint_val = None
    if mezcla_sintetico and frac_sintetico > 0:
        ds_sint = TVWSDataset(mezcla_sintetico, split="train", augmentar=True)
        ds_sint_val = TVWSDataset(mezcla_sintetico, split="val", augmentar=False)
    elif frac_sintetico > 0 and not mezcla_sintetico:
        print("Sin --mezcla_sintetico: se entrena solo con el dataset real (la cabeza de margen no "
              "recibe gradiente: margen_valido = 0)")
    n_sint = 0
    if ds_sint is not None:
        n_sint = min(len(ds_sint), int(round(len(ds_real) * frac_sintetico / (1 - frac_sintetico))))
    print(f"Train real: {len(ds_real)} capturas | sintéticas por época: {n_sint} | Val real: {len(ds_val)}")

    n_workers = 0 if os.name == "nt" else 2
    pin = device.type != "cpu"
    loader_val = DataLoader(ds_val, batch_size=256, shuffle=False, num_workers=0)
    loader_sint_val = (DataLoader(ds_sint_val, batch_size=256, shuffle=False, num_workers=0)
                       if ds_sint_val is not None else None)

    def loader_epoca():
        if n_sint == 0:
            ds = ds_real
        else:
            idx = rng.choice(len(ds_sint), n_sint, replace=False)
            ds = torch.utils.data.ConcatDataset([ds_real, torch.utils.data.Subset(ds_sint, idx.tolist())])
        return DataLoader(ds, batch_size=batch_size, shuffle=True, num_workers=n_workers,
                          pin_memory=pin, drop_last=len(ds) > batch_size)

    modelo = SpectralSenseCNN().to(device)
    ckpt_base = torch.load(checkpoint, map_location=device, weights_only=True)
    modelo.load_state_dict(ckpt_base["model_state"])
    congelados = tuple(getattr(modelo, n) for n in BLOQUES_CONGELABLES[:congelar])
    for m in congelados:
        for prm in m.parameters():
            prm.requires_grad_(False)
    entrenables = [prm for prm in modelo.parameters() if prm.requires_grad]
    print(f"Congelados: {list(BLOQUES_CONGELABLES[:congelar]) or 'ninguno'} | "
          f"parámetros entrenables: {sum(p.numel() for p in entrenables):,}")

    etiq_pw = ds_real.etiquetas if n_sint == 0 else np.concatenate(
        [ds_real.etiquetas, ds_sint.etiquetas[rng.choice(len(ds_sint), n_sint, replace=False)]])
    criterio_ocup = BCEWithLogitsLossMasked(pos_weight=pos_weight_de_etiquetas(etiq_pw).to(device))
    criterio_margen = MargenLossMasked()
    optimizador = torch.optim.AdamW(entrenables, lr=lr, weight_decay=1e-4)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizador, T_max=max(epocas, 1),
                                                           eta_min=lr / 100)

    def medir(epoca: int, perdida_train=None) -> dict:
        mv = evaluar(modelo, loader_val, criterio_ocup, criterio_margen, device)
        y, p, _, _ = _probs_decision(modelo, loader_val, device, mascara_val)
        mv.update(metricas_asimetricas(y, p, fnr_objetivo))
        if loader_sint_val is not None:
            mv.update(_metricas_sinteticas(modelo, loader_sint_val, device))
        fila = {"epoca": epoca}
        if perdida_train is not None:
            fila["perdida_train"] = perdida_train
        return {**fila, **mv}

    def _f(x, fmt=".4f"):
        return "n/a" if x is None else format(x, fmt)

    def imprimir(m: dict, extra: str = ""):
        print(f"Época {m['epoca']:3d}/{epocas} | " +
              (f"Train loss: {m['perdida_train']:.4f} | " if "perdida_train" in m else "(modelo base) | ") +
              f"Val loss: {m['perdida']:.4f} | AUC: {m['auc_media']:.4f} | "
              f"Pfa@FNR≤{fnr_objetivo:.0%}: {_f(m['pfa_a_fnr'])} | "
              f"p<{UMBRAL_LIBRE}: {m['ocupados_libres_umbral_libre']}/{m['n_ocupados']} ocupados libres, "
              f"Pfa {_f(m['pfa_umbral_libre'])}"
              + (f" | sint Pd<0dB {_f(m.get('sint_pd_snr_bajo_umbral_libre'), '.3f')}"
                 if "sint_pd_snr_bajo_umbral_libre" in m else "") + extra)

    ruta_mejor = os.path.join(salida_dir, "mejor_modelo.pt")

    def guardar(m: dict):
        torch.save({"epoca": m["epoca"], "model_state": modelo.state_dict(), "auc": m["auc_media"],
                    "metricas": m, "formato": "v3", "modo": "ajustar",
                    "metrica_seleccion": f"pfa_a_fnr (FNR empírico ≤ {fnr_objetivo}), desempate "
                                         f"ocupados libres con p < {UMBRAL_LIBRE}, luego perdida"},
                   ruta_mejor)

    base = medir(0)
    imprimir(base)
    if base.get("pfa_a_fnr") is None:
        print("ADVERTENCIA: la validación real no tiene ocupados y libres que decidan a la vez: "
              "la selección de época cae en la pérdida de validación, sin criterio regulatorio. "
              "Capturar más sesiones (o revisar el split) antes de usar este modelo")
    mejor, epoca_mejor, sin_mejora = base, 0, 0
    guardar(base)
    historial = []
    for epoca in range(1, epocas + 1):
        t0 = time.time()
        perdida_train = entrenar_una_epoca(modelo, loader_epoca(), criterio_ocup, criterio_margen,
                                           optimizador, device, congelados)
        scheduler.step()
        m = medir(epoca, perdida_train)
        historial.append(m)
        if _clave_seleccion(m) < _clave_seleccion(mejor):
            mejor, epoca_mejor, sin_mejora = m, epoca, 0
            guardar(m)
            imprimir(m, f" | {time.time() - t0:.1f}s  <- mejor")
        else:
            sin_mejora += 1
            imprimir(m, f" | {time.time() - t0:.1f}s")
            if sin_mejora >= paciencia:
                print(f"Early stopping en época {epoca} (sin mejora en {paciencia} épocas)")
                break

    ckpt = torch.load(ruta_mejor, map_location=device, weights_only=True)
    modelo.load_state_dict(ckpt["model_state"])
    with open(os.path.join(salida_dir, "historial.json"), "w") as fh:
        json.dump(historial, fh, indent=2)
    if epoca_mejor == 0:
        print("\nNINGUNA época mejoró al modelo base en la validación real: el checkpoint guardado "
              "es el BASE sin cambios.")
    else:
        print(f"\nAjuste completado. Mejor época {epoca_mejor}: pfa_a_fnr "
              f"{_f(mejor['pfa_a_fnr'])} (base {_f(base['pfa_a_fnr'])}).")
    if (base.get("sint_pd_snr_bajo_umbral_libre") is not None
            and mejor.get("sint_pd_snr_bajo_umbral_libre") is not None
            and mejor["sint_pd_snr_bajo_umbral_libre"] < base["sint_pd_snr_bajo_umbral_libre"] - 0.05):
        print(f"ADVERTENCIA: Pd sintético < 0 dB con p ≥ {UMBRAL_LIBRE} bajó de "
              f"{base['sint_pd_snr_bajo_umbral_libre']:.3f} a {mejor['sint_pd_snr_bajo_umbral_libre']:.3f} "
              "(olvido de casos débiles): subir --frac_sintetico o bajar --lr")

    origen = {
        "modo": "ajustar", "fecha": dt.datetime.now().isoformat(timespec="seconds"),
        "checkpoint_base": os.path.abspath(checkpoint), "checkpoint_base_sha256": sha256_archivo(checkpoint),
        "dataset_real": os.path.abspath(dataset_real),
        "dataset_real_metadata_sha256": sha256_archivo(meta_real),
        "dataset_real_hay_sesiones_simuladas": bool(meta.get("hay_sesiones_simuladas", False)),
        "mezcla_sintetico": os.path.abspath(mezcla_sintetico) if mezcla_sintetico else None,
        "mezcla_sintetico_metadata_sha256": (
            sha256_archivo(os.path.join(mezcla_sintetico, "metadata.json"))
            if mezcla_sintetico and os.path.isfile(os.path.join(mezcla_sintetico, "metadata.json")) else None),
        "frac_sintetico": frac_sintetico if n_sint else 0.0, "n_sinteticas_por_epoca": n_sint,
        "n_train_real": len(ds_real), "n_val_real": len(ds_val),
        "semilla": semilla, "lr": lr, "batch": batch_size, "epocas": epocas, "paciencia": paciencia,
        "congelar": list(BLOQUES_CONGELABLES[:congelar]), "fnr_objetivo_seleccion": fnr_objetivo,
        "metrica_seleccion": "pfa_a_fnr: Pfa de val real en el mayor umbral con FNR empírico <= "
                             "fnr_objetivo; menor es mejor; desempate por ocupados declarados libres "
                             "con UMBRAL_LIBRE y luego por perdida de val",
        "seleccion_excluye_qa_no_ok": not val_incluir_qa,
        "umbral_libre_nucleo": UMBRAL_LIBRE,
        "linea_base_epoca0": base, "mejor_epoca": epoca_mejor, "mejor_metricas": mejor,
        "mejora_sobre_base": epoca_mejor > 0,
        "torch": torch.__version__,
    }
    with open(os.path.join(salida_dir, "ajuste_origen.json"), "w") as fh:
        json.dump(origen, fh, indent=2, ensure_ascii=False)
    return modelo


# ─────────────────────────────────────────────────────────────────────────────
# CARGA DE CHECKPOINTS (modelo solo o ensamble de semillas)
# ─────────────────────────────────────────────────────────────────────────────

def cargar_modelo(ruta: str) -> nn.Module:
    """
    Carga un mejor_modelo.pt en modo eval. Si el checkpoint es de un ensamble
    (`tipo` = "ensamble", escrito por `--modo ensamblar`) devuelve un
    EnsambleSpectralSense con la misma interfaz que SpectralSenseCNN.
    """
    ckpt = torch.load(ruta, map_location="cpu", weights_only=True)
    if ckpt.get("tipo") == "ensamble":
        modelo = EnsambleSpectralSense([SpectralSenseCNN() for _ in range(ckpt["n_miembros"])],
                                       ckpt["regla"])
    else:
        modelo = SpectralSenseCNN()
    modelo.load_state_dict(ckpt["model_state"])
    return modelo.eval()


def ensamblar(miembros: list, regla: str, salida_dir: str) -> nn.Module:
    """
    Ensamble de semillas: guarda en salida_dir un mejor_modelo.pt que lee
    cargar_modelo (y por lo tanto evaluar_modelo.py) y ensamble_origen.json.
    La combinación es por tramo, antes de agrupar_por_canal (ver
    nucleo.EnsambleSpectralSense). No entrena nada.
    """
    modelos = [cargar_modelo(r) for r in miembros]
    if not all(isinstance(m, SpectralSenseCNN) for m in modelos):
        raise ValueError("los miembros deben ser checkpoints de un modelo solo, no ensambles")
    ens = EnsambleSpectralSense(modelos, regla).eval()
    os.makedirs(salida_dir, exist_ok=True)
    torch.save({"tipo": "ensamble", "regla": regla, "n_miembros": len(modelos),
                "model_state": ens.state_dict()}, os.path.join(salida_dir, "mejor_modelo.pt"))
    with open(os.path.join(salida_dir, "ensamble_origen.json"), "w", encoding="utf-8") as f:
        json.dump({"modo": "ensamblar", "fecha": time.strftime("%Y-%m-%dT%H:%M:%S"),
                   "regla": regla, "combinacion": "por tramo, antes de agrupar_por_canal",
                   "miembros": [{"checkpoint": os.path.abspath(r), "sha256": sha256_archivo(r)}
                                for r in miembros]}, f, indent=2, ensure_ascii=False)
    print(f"Ensamble de {len(modelos)} modelos (regla {regla}): "
          f"{ens.contar_parametros():,} parámetros -> {salida_dir}")
    return ens


# ─────────────────────────────────────────────────────────────────────────────
# EXPORTACIÓN A ONNX
# ─────────────────────────────────────────────────────────────────────────────

def exportar_onnx(modelo: nn.Module, ruta_salida: str = "spectral_sense.onnx") -> str:
    modelo.eval()
    modelo.cpu()

    dummy_input = torch.randn(1, PSD_LENGTH)

    torch.onnx.export(
        modelo, dummy_input, ruta_salida,
        export_params=True,
        input_names=["psd_input"],
        output_names=["logits_ocupacion", "margen_db"],   # por tramo (1, 96)
        opset_version=18,
        do_constant_folding=True,
    )

    tamanio_kb = os.path.getsize(ruta_salida) / 1024
    print(f"Modelo exportado: {ruta_salida} ({tamanio_kb:.1f} KB)")

    try:
        import onnxruntime as ort
        session = ort.InferenceSession(ruta_salida, providers=["CPUExecutionProvider"])
        inp = np.random.randn(1, PSD_LENGTH).astype(np.float32)
        out = session.run(["logits_ocupacion", "margen_db"], {"psd_input": inp})
        print(f"Verificación ONNX OK — shapes: {out[0].shape}, {out[1].shape}")
    except ImportError:
        print("onnxruntime no instalado — omitir verificación")

    return ruta_salida


# ─────────────────────────────────────────────────────────────────────────────
# PUNTO DE ENTRADA
# ─────────────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="SpectralSense — entrenamiento y exportación")
    parser.add_argument("--modo", choices=["entrenar", "ajustar", "exportar", "ensamblar", "test"], default="test")
    parser.add_argument("--dataset", default="./dataset_v3")
    parser.add_argument("--salida", default=None,
                        help="default ./modelos_v3 (entrenar); OBLIGATORIA en ajustar")
    parser.add_argument("--checkpoint", default="./modelos_v3/mejor_modelo.pt")
    parser.add_argument("--epocas", type=int, default=None, help="default 60 (entrenar) / 30 (ajustar)")
    parser.add_argument("--batch", type=int, default=None, help="default 64 (entrenar) / 32 (ajustar)")
    parser.add_argument("--lr", type=float, default=None,
                        help="default 1e-3 (entrenar) / 1e-4 (ajustar)")
    parser.add_argument("--semilla", type=int, default=None,
                        help="siembra random/numpy/torch y el barajado (default: sin sembrar en "
                             "entrenar, 42 en ajustar)")
    parser.add_argument("--paciencia", type=int, default=None,
                        help="épocas sin mejora antes de parar (default 10 entrenar / 8 ajustar)")
    parser.add_argument("--hilos", type=int, default=None,
                        help="torch.set_num_threads (default 4); para corridas en paralelo")
    ge = parser.add_argument_group("--modo entrenar")
    ge.add_argument("--criterio_seleccion", choices=CRITERIOS_SELECCION, default="auc",
                    help="auc (default, histórico) o seguridad: Pfa de val en el umbral con cota "
                         "CP95 <= objetivo en la PEOR geometría (VS2/VS1), desempate ocupados "
                         "libres con UMBRAL_LIBRE_POR_GEOMETRIA y pérdida")
    ge.add_argument("--objetivo_seguridad", type=float, default=0.01,
                    help="cota CP de ocupados declarados libres del criterio seguridad (default 0.01)")
    g = parser.add_argument_group("--modo ajustar")
    g.add_argument("--dataset_real", help="salida de construir_dataset.py")
    g.add_argument("--mezcla_sintetico", default=None, metavar="DIR",
                   help="dataset sintético v3 a mezclar (split train; val para vigilar olvido)")
    g.add_argument("--frac_sintetico", type=float, default=0.5,
                   help="fracción de capturas sintéticas por época (default 0.5)")
    g.add_argument("--congelar", type=int, default=0,
                   help="congelar los N primeros bloques (0-4: bloque1, bloque2, bloque3, tronco)")
    g.add_argument("--sobrescribir", action="store_true",
                   help="permitir --salida con un mejor_modelo.pt previo")
    g.add_argument("--fnr_objetivo", type=float, default=0.01,
                   help="FNR empírico de la métrica de selección (default 0.01)")
    g.add_argument("--val_incluir_qa", action="store_true",
                   help="la métrica de selección incluye los slots de val con qa != ok")
    gs = parser.add_argument_group("--modo ensamblar")
    gs.add_argument("--miembros", nargs="+", metavar="PT",
                    help="checkpoints (mejor_modelo.pt) de las semillas a promediar")
    gs.add_argument("--regla", choices=REGLAS_ENSAMBLE, default="logits",
                    help="combinación por tramo: media de logits (default) o de probabilidades")
    args = parser.parse_args()

    def _o(valor, defecto):
        return defecto if valor is None else valor

    if args.hilos is not None:
        torch.set_num_threads(args.hilos)

    if args.modo == "entrenar":
        salida = args.salida or "./modelos_v3"
        modelo = entrenar(args.dataset, salida, _o(args.epocas, 60), _o(args.batch, 64),
                          _o(args.lr, 1e-3), semilla=args.semilla,
                          criterio_seleccion=args.criterio_seleccion,
                          paciencia=_o(args.paciencia, 10),
                          objetivo_seguridad=args.objetivo_seguridad)
        exportar_onnx(modelo, os.path.join(salida, "spectral_sense.onnx"))

    elif args.modo == "ajustar":
        if not args.dataset_real or not args.salida:
            parser.error("--modo ajustar requiere --dataset_real y --salida")
        if os.path.exists(os.path.join(args.salida, "mejor_modelo.pt")) and not args.sobrescribir:
            sys.exit(f"ERROR: {args.salida} ya tiene mejor_modelo.pt; elegir otra --salida o --sobrescribir")
        try:
            modelo = ajustar(args.checkpoint, args.dataset_real, args.salida, _o(args.epocas, 30),
                             _o(args.batch, 32), _o(args.lr, 1e-4), args.mezcla_sintetico,
                             args.frac_sintetico, args.congelar, _o(args.semilla, 42),
                             _o(args.paciencia, 8),
                             args.fnr_objetivo, args.val_incluir_qa)
        except (ValueError, FileNotFoundError) as e:
            sys.exit(f"ERROR: {e}")
        exportar_onnx(modelo, os.path.join(args.salida, "spectral_sense.onnx"))

    elif args.modo == "exportar":
        print(f"Cargando checkpoint: {args.checkpoint}")
        exportar_onnx(cargar_modelo(args.checkpoint), args.checkpoint.replace(".pt", ".onnx"))

    elif args.modo == "ensamblar":
        if not args.miembros or not args.salida:
            parser.error("--modo ensamblar requiere --miembros y --salida")
        try:
            modelo = ensamblar(args.miembros, args.regla, args.salida)
        except (ValueError, FileNotFoundError) as e:
            sys.exit(f"ERROR: {e}")
        exportar_onnx(modelo, os.path.join(args.salida, "spectral_sense.onnx"))

    elif args.modo == "test":
        print("SpectralSense CNN v3 — smoke test con una captura sintética")
        modelo = SpectralSenseCNN()
        print(f"Parámetros: {modelo.contar_parametros():,}")
        x = torch.rand(4, PSD_LENGTH)
        logits, margen = modelo(x)
        print(f"Input: {tuple(x.shape)} -> tramos: ocupacion={tuple(logits.shape)}, margen={tuple(margen.shape)}")

        os.makedirs("./modelos_test", exist_ok=True)
        ruta = exportar_onnx(modelo, "./modelos_test/spectral_sense_test.onnx")

        import numpy as _np
        from generar_dataset_sintetico import generar_captura
        from inferencia import ChannelClassifier
        from nucleo import POSICIONES_VS2
        try:
            clasificador = ChannelClassifier(ruta)
            cap = generar_captura(0, 0.5, _np.random.default_rng(0))
            r = clasificador.classify_entrada(escalar_entrada(cap["psd_rel_db"]),
                                              POSICIONES_VS2[8]["centro_mhz"])
            for c, v in r["canales"].items():
                print(f"  canal {c}: p={v['prob_ocupado']:.3f} fraccion={v['fraccion']:.2f}")
            print(f"  latencia={r['inference_ms']} ms (modelo sin entrenar)")
        except ImportError:
            print("onnxruntime no disponible — instalar con: pip install onnxruntime")
        print("\nTest completado sin errores.")


if __name__ == "__main__":
    main()

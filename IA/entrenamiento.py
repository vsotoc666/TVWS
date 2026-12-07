"""
entrenamiento.py
================
Dataset, bucle de entrenamiento y exportación ONNX de SpectralSenseCNN.

Uso:
  python entrenamiento.py --modo entrenar --dataset ./dataset_v3 --salida ./modelos_v3
  python entrenamiento.py --modo exportar --checkpoint ./modelos_v3/mejor_modelo.pt
  python entrenamiento.py --modo test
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
    SpectralSenseCNN, BCEWithLogitsLossMasked, MargenLossMasked,
    escalar_entrada, mascara_tramos, agrupar_por_canal, PSD_LENGTH, N_TRAMOS, N_SLOTS,
    FRACCION_DECISION,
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
            cols["snr"].append(d["snr_db"].astype(np.float32) if "snr_db" in d.files
                               else np.full(N_SLOTS, np.nan, np.float32))
            cols["tipo"].append(d["tipo_senal"].astype(np.int8) if "tipo_senal" in d.files
                                else np.full(N_SLOTS, -1, np.int8))
            cols["geometria"].append(int(d["geometria"]) if "geometria" in d.files else -1)
        for k, v in cols.items():
            setattr(self, k, np.stack(v) if k != "geometria" else np.array(v))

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
    e = ds.etiquetas[ds.etiquetas >= 0]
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
            device: torch.device) -> dict:
    """
    AUC y F1(β=2)@0.5 sobre los slots que cuentan para decidir (fracción
    visible ≥ FRACCION_DECISION). Las claves (perdida, auc_media, f1_beta2)
    son las que lee analizar_entrenamiento.py.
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
    return {"perdida": perdida_total / len(loader), "auc_media": float(auc), "f1_beta2": float(f1)}


def entrenar(dataset_dir: str, salida_dir: str,
             epocas: int = 60, batch_size: int = 64,
             lr: float = 1e-3, dispositivo: str = "auto") -> SpectralSenseCNN:
    os.makedirs(salida_dir, exist_ok=True)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu") if dispositivo == "auto" \
        else torch.device(dispositivo)
    print(f"Entrenando en: {device}")

    ds_train = TVWSDataset(dataset_dir, split="train", augmentar=True)
    ds_val   = TVWSDataset(dataset_dir, split="val",   augmentar=False)
    n_workers = 0 if os.name == "nt" else 2
    pin = device.type != "cpu"
    loader_train = DataLoader(ds_train, batch_size=batch_size, shuffle=True,
                              num_workers=n_workers, pin_memory=pin)
    loader_val   = DataLoader(ds_val, batch_size=batch_size, shuffle=False,
                              num_workers=n_workers, pin_memory=pin)
    print(f"Train: {len(ds_train)} capturas | Val: {len(ds_val)} capturas")

    modelo = SpectralSenseCNN().to(device)
    print(f"Parámetros entrenables: {modelo.contar_parametros():,}")

    criterio_ocup   = BCEWithLogitsLossMasked(pos_weight=calcular_pos_weight(ds_train).to(device))
    criterio_margen = MargenLossMasked()
    optimizador = torch.optim.AdamW(modelo.parameters(), lr=lr, weight_decay=1e-4)
    scheduler   = torch.optim.lr_scheduler.CosineAnnealingLR(optimizador, T_max=epocas, eta_min=1e-5)

    mejor_auc, paciencia, epocas_sin_mejora = 0.0, 10, 0
    ruta_mejor = os.path.join(salida_dir, "mejor_modelo.pt")
    historial = []

    for epoca in range(1, epocas + 1):
        modelo.train()
        perdida_train, t0 = 0.0, time.time()
        for x, etiq, margen, mval, masc in loader_train:
            x, etiq, margen, mval, masc = (t.to(device) for t in (x, etiq, margen, mval, masc))
            optimizador.zero_grad()
            lt, mt = modelo(x)
            lc, mc = agrupar_por_canal(lt, mt, masc)
            perdida = criterio_ocup(lc, etiq) + 0.05 * criterio_margen(mc, margen, etiq, mval)
            perdida.backward()
            nn.utils.clip_grad_norm_(modelo.parameters(), max_norm=1.0)
            optimizador.step()
            perdida_train += perdida.item()
        perdida_train /= len(loader_train)
        scheduler.step()

        mv = evaluar(modelo, loader_val, criterio_ocup, criterio_margen, device)
        print(f"Época {epoca:3d}/{epocas} | Train loss: {perdida_train:.4f} | "
              f"Val loss: {mv['perdida']:.4f} | AUC: {mv['auc_media']:.4f} | "
              f"F1(b=2): {mv['f1_beta2']:.4f} | {time.time() - t0:.1f}s")
        historial.append({"epoca": epoca, "perdida_train": perdida_train, **mv})

        if mv["auc_media"] > mejor_auc:
            mejor_auc, epocas_sin_mejora = mv["auc_media"], 0
            torch.save({"epoca": epoca, "model_state": modelo.state_dict(),
                        "auc": mejor_auc, "metricas": mv, "formato": "v3"}, ruta_mejor)
            print(f"  Mejor modelo guardado (AUC={mejor_auc:.4f})")
        else:
            epocas_sin_mejora += 1
            if epocas_sin_mejora >= paciencia:
                print(f"Early stopping en época {epoca} (sin mejora en {paciencia} épocas)")
                break

    ckpt = torch.load(ruta_mejor, map_location=device, weights_only=True)
    modelo.load_state_dict(ckpt["model_state"])
    print(f"\nEntrenamiento completado. Mejor AUC (val): {mejor_auc:.4f}")
    with open(os.path.join(salida_dir, "historial.json"), "w") as f:
        json.dump(historial, f, indent=2)
    return modelo


# ─────────────────────────────────────────────────────────────────────────────
# EXPORTACIÓN A ONNX
# ─────────────────────────────────────────────────────────────────────────────

def exportar_onnx(modelo: SpectralSenseCNN, ruta_salida: str = "spectral_sense.onnx") -> str:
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
    parser.add_argument("--modo", choices=["entrenar", "exportar", "test"], default="test")
    parser.add_argument("--dataset", default="./dataset_v3")
    parser.add_argument("--salida", default="./modelos_v3")
    parser.add_argument("--checkpoint", default="./modelos_v3/mejor_modelo.pt")
    parser.add_argument("--epocas", type=int, default=60)
    parser.add_argument("--batch", type=int, default=64)
    parser.add_argument("--lr", type=float, default=1e-3)
    args = parser.parse_args()

    if args.modo == "entrenar":
        modelo = entrenar(args.dataset, args.salida, args.epocas, args.batch, args.lr)
        exportar_onnx(modelo, os.path.join(args.salida, "spectral_sense.onnx"))

    elif args.modo == "exportar":
        print(f"Cargando checkpoint: {args.checkpoint}")
        modelo = SpectralSenseCNN()
        ckpt = torch.load(args.checkpoint, map_location="cpu", weights_only=True)
        modelo.load_state_dict(ckpt["model_state"])
        exportar_onnx(modelo, args.checkpoint.replace(".pt", ".onnx"))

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

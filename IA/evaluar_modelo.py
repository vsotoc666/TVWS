"""
evaluar_modelo.py
=================
Evaluación del modelo v3 sobre el split de test, comparado contra un
detector de energía (dos líneas base: con el piso calibrado y con el piso
estimado en la propia captura).

Por qué así (07/12/2026): el AUC global del modelo v2 era 1.0 porque los
datos sintéticos solo tenían primarios fuertes. Lo que importa para no
interferir a la TV es cuánto se detecta cerca del ruido, así que la métrica
principal es la **probabilidad de detección (Pd) según el SNR**, con la tasa
de falsas alarmas (Pfa) fijada sobre los canales libres de validación. Si la
CNN no le gana al detector de energía, se usa el detector.

Solo cuentan los slots con fracción visible ≥ FRACCION_DECISION (los que
deciden en campo).

Genera en --salida:
  - evaluacion.json  (todas las cifras)
  - pd_vs_snr.png    (CNN vs energía, Pfa = 5 %)

Uso:
  MPLBACKEND=Agg python evaluar_modelo.py --dataset ./dataset_v3 \
      --checkpoint ./modelos_v3/mejor_modelo.pt --onnx ./modelos_v3/spectral_sense.onnx
"""

import os
import json
import time
import argparse
import numpy as np
import torch
from torch.utils.data import DataLoader
from sklearn.metrics import roc_auc_score
from scipy.stats import spearmanr

from nucleo import (SpectralSenseCNN, UMBRAL_LIBRE, FRACCION_DECISION, PSD_LENGTH,
                    MEDIA_BANDA_UTIL_MHZ, energia_canal_db, frecuencias_bins_mhz)

DETECTORES = ("cnn", "energia", "energia_local")
NOMBRES = {"cnn": "CNN", "energia": "Energía, piso calibrado",
           "energia_local": "Energía, piso estimado en la captura"}
from entrenamiento import TVWSDataset, inferir_canales

TRAMOS_SNR = [(-8, -4), (-4, 0), (0, 3), (3, 6), (6, 10), (10, 20), (20, 51)]
PFA_OBJETIVO = [0.01, 0.05, 0.10]
TIPO_ISDB, TIPO_NTSC = 1, 2


def puntajes(ds: TVWSDataset, modelo: SpectralSenseCNN) -> dict:
    loader = DataLoader(ds, batch_size=256, shuffle=False)
    prob, margen = inferir_canales(modelo, loader, torch.device("cpu"))
    energia = np.full_like(prob, np.nan)
    energia_local = np.full_like(prob, np.nan)
    util = np.abs(frecuencias_bins_mhz()) <= MEDIA_BANDA_UTIL_MHZ
    for i in range(len(ds)):
        # Segunda línea base: piso estimado en la propia captura (percentil 10
        # de la banda útil). Corrige el ruido ambiente que la calibración no
        # ve, pero falla si toda la captura está ocupada.
        piso_local = np.percentile(ds.psd[i][util], 10)
        for s, off in enumerate(ds.offsets[i]):
            if ds.etiquetas[i, s] >= 0:
                energia[i, s] = energia_canal_db(ds.psd[i], float(off))
                energia_local[i, s] = energia_canal_db(ds.psd[i] - piso_local, float(off))
    sel = (ds.etiquetas >= 0) & (ds.fraccion >= FRACCION_DECISION)
    geo = np.repeat(ds.geometria[:, None], ds.etiquetas.shape[1], axis=1)
    return {"y": ds.etiquetas[sel].astype(int), "cnn": prob[sel], "energia": energia[sel],
            "energia_local": energia_local[sel],
            "margen_pred": margen[sel], "margen_real": ds.margen[sel],
            "snr": ds.snr[sel], "tipo": ds.tipo[sel], "geo": geo[sel]}


def umbral_para_pfa(puntaje_libres: np.ndarray, pfa: float) -> float:
    return float(np.quantile(puntaje_libres, 1 - pfa))


def pd_por_snr(snr, puntaje, umbral, mascara) -> list:
    out = []
    for lo, hi in TRAMOS_SNR:
        m = mascara & (snr >= lo) & (snr < hi)
        out.append({"snr_db": f"[{lo},{hi})", "n": int(m.sum()),
                    "pd": float(np.mean(puntaje[m] >= umbral)) if m.any() else None})
    return out


def benchmark_latencia(ruta_onnx: str, n_iter: int = 300) -> dict:
    import onnxruntime as ort
    s = ort.InferenceSession(ruta_onnx, providers=["CPUExecutionProvider"])
    x = np.random.rand(1, PSD_LENGTH).astype(np.float32)
    for _ in range(20):
        s.run(None, {"psd_input": x})
    t = []
    for _ in range(n_iter):
        t0 = time.perf_counter()
        s.run(None, {"psd_input": x})
        t.append((time.perf_counter() - t0) * 1000)
    return {"media_ms": round(float(np.mean(t)), 3), "p99_ms": round(float(np.percentile(t, 99)), 3)}


def main():
    ap = argparse.ArgumentParser(description="Evaluación del modelo v3 (Pd vs SNR, CNN vs energía)")
    ap.add_argument("--dataset", default="./dataset_v3")
    ap.add_argument("--checkpoint", default="./modelos_v3/mejor_modelo.pt")
    ap.add_argument("--onnx", default="./modelos_v3/spectral_sense.onnx")
    ap.add_argument("--salida", default="./graficas_eval_v3")
    a = ap.parse_args()
    os.makedirs(a.salida, exist_ok=True)

    modelo = SpectralSenseCNN()
    modelo.load_state_dict(torch.load(a.checkpoint, map_location="cpu", weights_only=True)["model_state"])
    modelo.eval()

    ds_val, ds_test = (TVWSDataset(a.dataset, s, augmentar=False) for s in ("val", "test"))
    val, test = puntajes(ds_val, modelo), puntajes(ds_test, modelo)

    res = {"n_canales_test": int(len(test["y"])), "ocupados_test": int(test["y"].sum())}
    res["auc"] = {k: round(float(roc_auc_score(test["y"], test[k])), 4) for k in DETECTORES}

    # Umbrales con Pfa fijada sobre los libres de VALIDACIÓN, aplicados a test
    res["por_pfa"] = {}
    for pfa in PFA_OBJETIVO:
        fila = {}
        for k in DETECTORES:
            u = umbral_para_pfa(val[k][val["y"] == 0], pfa)
            libres, ocup = test["y"] == 0, test["y"] == 1
            fila[k] = {
                "umbral": round(u, 4),
                "pfa_test": round(float(np.mean(test[k][libres] >= u)), 4),
                "pd_global": round(float(np.mean(test[k][ocup] >= u)), 4),
                "pd_por_snr_isdb": pd_por_snr(test["snr"], test[k], u, ocup & (test["tipo"] == TIPO_ISDB)),
            }
            if np.any(test["tipo"] == TIPO_NTSC):
                fila[k]["pd_por_snr_ntsc"] = pd_por_snr(test["snr"], test[k], u,
                                                        ocup & (test["tipo"] == TIPO_NTSC))
        res["por_pfa"][f"{pfa:.2f}"] = fila

    # Punto de operación de campo: libre si p < UMBRAL_LIBRE
    oc = test["cnn"] >= UMBRAL_LIBRE
    libres, ocup = test["y"] == 0, test["y"] == 1
    res["umbral_campo"] = {
        "umbral_libre": UMBRAL_LIBRE,
        "pfa": round(float(np.mean(oc[libres])), 4),
        "pd_global": round(float(np.mean(oc[ocup])), 4),
        "pd_por_snr_isdb": pd_por_snr(test["snr"], test["cnn"], UMBRAL_LIBRE, ocup & (test["tipo"] == TIPO_ISDB)),
        "pfa_por_geometria": {g: round(float(np.mean(oc[libres & (test["geo"] == i)])), 4)
                              for i, g in ((0, "VS2"), (1, "VS1"))},
    }

    # Margen: ¿sirve para ordenar canales libres?
    ml = libres
    rho = spearmanr(test["margen_pred"][ml], test["margen_real"][ml]).correlation
    res["margen"] = {
        "mae_db_todos": round(float(np.mean(np.abs(test["margen_pred"] - test["margen_real"]))), 3),
        "spearman_libres": round(float(rho), 4),
    }
    if os.path.exists(a.onnx):
        res["latencia_onnx_cpu"] = benchmark_latencia(a.onnx)

    with open(os.path.join(a.salida, "evaluacion.json"), "w") as fh:
        json.dump(res, fh, indent=2)

    # Consola
    print(f"\nCanales de test que deciden: {res['n_canales_test']} ({res['ocupados_test']} ocupados)")
    print("AUC  " + " | ".join(f"{NOMBRES[k]} {res['auc'][k]:.4f}" for k in DETECTORES))
    f5 = res["por_pfa"]["0.05"]
    print("Pfa objetivo 5 %: " + " | ".join(
        f"{k} Pd {f5[k]['pd_global']:.3f} (Pfa test {f5[k]['pfa_test']:.3f})" for k in DETECTORES))
    print("  Pd ISDB-Tb por SNR      CNN    E.calib  E.local")
    for c, e, l in zip(*(f5[k]["pd_por_snr_isdb"] for k in DETECTORES)):
        if c["pd"] is not None:
            print(f"  {c['snr_db']:>9} dB (n={c['n']:4d})  {c['pd']:.3f}  {e['pd']:.3f}    {l['pd']:.3f}")
    uc = res["umbral_campo"]
    print(f"Umbral de campo p ≥ {UMBRAL_LIBRE}: Pd {uc['pd_global']:.3f}, Pfa {uc['pfa']:.3f} "
          f"(VS2 {uc['pfa_por_geometria']['VS2']:.3f}, VS1 {uc['pfa_por_geometria']['VS1']:.3f})")
    print(f"Margen: MAE {res['margen']['mae_db_todos']} dB, Spearman en libres {res['margen']['spearman_libres']}")
    if "latencia_onnx_cpu" in res:
        print(f"Latencia ONNX CPU: {res['latencia_onnx_cpu']}")

    # Figura
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    x = [np.mean(t) for t in TRAMOS_SNR]
    fig, ax = plt.subplots(figsize=(7, 4))
    for k, est in zip(DETECTORES, ("o-", "s--", "^:")):
        y = [r["pd"] for r in f5[k]["pd_por_snr_isdb"]]
        ax.plot(x, y, est, label=f"{NOMBRES[k]} (Pfa 5 %)")
    ax.set_xlabel("SNR de canal del primario ISDB-Tb (dB)")
    ax.set_ylabel("Probabilidad de detección")
    ax.set_ylim(0, 1.02)
    ax.grid(alpha=0.3)
    ax.legend()
    ax.set_title("Detección vs SNR — dataset sintético v3 (test)")
    plt.tight_layout()
    plt.savefig(os.path.join(a.salida, "pd_vs_snr.png"), dpi=120)
    print(f"Resultados en {a.salida}/")


if __name__ == "__main__":
    main()

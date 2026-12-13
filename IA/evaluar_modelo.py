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

Dataset real (construir_dataset.py): no hay SNR verdadero, solo snr_est_db
(estimado desde la energía del canal sobre el piso). Si los .npz no traen
snr_db, el Pd vs SNR usa snr_est_db y el JSON lo dice en `snr_fuente`
("real" | "estimado" | "ninguna" | "mixto"); la figura también. Sin
tipo_senal (dataset real) el Pd por SNR va en `pd_por_snr_todos` (todos los
ocupados) en lugar de `pd_por_snr_isdb`. Con SNR no real se agrega el tramo
abierto [-inf,-8) (ocupados del RNF sin energía visible) y el tramo
abierto superior [51,inf) (primarios con snr_est >= 51 dB). Sin
margen medido (margen_valido = 0) las métricas de margen se omiten.

Punto de operación de campo: libre si p < umbral de libre de la geometría
del slot (nucleo.UMBRAL_LIBRE_POR_GEOMETRIA, o --umbral_vs2/--umbral_vs1 para
evaluar una propuesta de recalibrar_umbral.py sin tocar nucleo). Reporta Pd,
Pfa y ocupados declarados libres (con cota Clopper-Pearson 95 %) por
geometría, y la tasa de NTSC-M declarado libre si el test tiene NTSC.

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
                    MEDIA_BANDA_UTIL_MHZ, energia_canal_db, frecuencias_bins_mhz,
                    UMBRAL_LIBRE_POR_GEOMETRIA, UMBRAL_LIBRE_GEOMETRIA_DESCONOCIDA,
                    GEOMETRIA_VS2, GEOMETRIA_VS1)
from scipy.stats import beta as _beta

DETECTORES = ("cnn", "energia", "energia_local")
NOMBRES = {"cnn": "CNN", "energia": "Energía, piso calibrado",
           "energia_local": "Energía, piso estimado en la captura"}
from entrenamiento import TVWSDataset, inferir_canales, cargar_modelo

TRAMOS_SNR = [(-8, -4), (-4, 0), (0, 3), (3, 6), (6, 10), (10, 20), (20, 51)]
# Con SNR estimado (dataset real) se antepone un tramo abierto: un ocupado
# según el RNF sin energía visible (snr_est muy bajo) tiene que contar como
# no detectado en el Pd vs SNR, no desaparecer. Con SNR real (sintético) no
# se agrega, para no cambiar las cifras de referencia.
TRAMO_ABIERTO_SNR = (-np.inf, -8)
# Y se agrega un tramo abierto superior desde el último borde: un ocupado con
# snr_est >= 51 dB (primario muy fuerte cerca de la antena) tampoco debe
# desaparecer del Pd vs SNR. Tampoco se agrega con SNR real.
TRAMO_ABIERTO_SUPERIOR_SNR = (TRAMOS_SNR[-1][1], np.inf)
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
            "margen_valido": ds.margen_valido[sel] > 0,
            "snr": ds.snr[sel], "tipo": ds.tipo[sel], "geo": geo[sel]}


def umbral_para_pfa(puntaje_libres: np.ndarray, pfa: float) -> float:
    if len(puntaje_libres) == 0:
        raise RuntimeError("Validación sin canales libres que decidan: no se puede fijar la Pfa")
    return float(np.quantile(puntaje_libres, 1 - pfa))


def _media(x: np.ndarray):
    return round(float(np.mean(x)), 4) if len(x) else None


def _auc(y: np.ndarray, p: np.ndarray):
    return round(float(roc_auc_score(y, p)), 4) if len(np.unique(y)) == 2 else None


def pd_por_snr(snr, puntaje, umbral, mascara, tramos=TRAMOS_SNR) -> list:
    """`umbral`: escalar o array del tamaño de `puntaje` (umbral por slot)."""
    u = np.broadcast_to(np.asarray(umbral, dtype=np.float64), puntaje.shape)
    out = []
    for lo, hi in tramos:
        m = mascara & (snr >= lo) & (snr < hi)
        out.append({"snr_db": f"[{lo},{hi})", "n": int(m.sum()),
                    "pd": float(np.mean(puntaje[m] >= u[m])) if m.any() else None})
    return out


def umbral_libre_slots(geo: np.ndarray, por_geometria: dict) -> np.ndarray:
    """Umbral de libre de cada slot según su geometría (desconocida -> el más conservador)."""
    u = np.full(geo.shape, min(UMBRAL_LIBRE_GEOMETRIA_DESCONOCIDA, *por_geometria.values()), np.float64)
    for g, v in por_geometria.items():
        u[geo == g] = v
    return u


def cota_cp_superior(k: int, n: int, confianza: float = 0.95):
    """Cota superior unilateral de Clopper-Pearson (la misma que recalibrar_umbral.py)."""
    if n <= 0:
        return None
    return 1.0 if k >= n else round(float(_beta.ppf(confianza, k + 1, n - k)), 4)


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
    ap.add_argument("--umbral_vs2", type=float, default=None,
                    help="umbral de libre para VS2 en el punto de campo (default: "
                         "nucleo.UMBRAL_LIBRE_POR_GEOMETRIA); solo para evaluar una propuesta")
    ap.add_argument("--umbral_vs1", type=float, default=None, help="idem para VS1")
    a = ap.parse_args()
    u_geo = dict(UMBRAL_LIBRE_POR_GEOMETRIA)
    if a.umbral_vs2 is not None:
        u_geo[GEOMETRIA_VS2] = a.umbral_vs2
    if a.umbral_vs1 is not None:
        u_geo[GEOMETRIA_VS1] = a.umbral_vs1
    os.makedirs(a.salida, exist_ok=True)

    modelo = cargar_modelo(a.checkpoint)   # modelo solo o ensamble de semillas

    ds_val, ds_test = (TVWSDataset(a.dataset, s, augmentar=False) for s in ("val", "test"))
    val, test = puntajes(ds_val, modelo), puntajes(ds_test, modelo)

    res = {"n_canales_test": int(len(test["y"])), "ocupados_test": int(test["y"].sum())}
    res["snr_fuente"] = ds_test.snr_fuente
    res["auc"] = {k: _auc(test["y"], test[k]) for k in DETECTORES}
    # Sin tipo de señal (dataset real) el Pd por SNR va sobre todos los ocupados
    con_tipo = bool(np.any(test["tipo"] >= 0))
    clave_pd = "pd_por_snr_isdb" if con_tipo else "pd_por_snr_todos"
    m_tipo = (test["tipo"] == TIPO_ISDB) if con_tipo else np.ones_like(test["y"], dtype=bool)
    tramos = (TRAMOS_SNR if res["snr_fuente"] == "real"
              else [TRAMO_ABIERTO_SNR] + TRAMOS_SNR + [TRAMO_ABIERTO_SUPERIOR_SNR])

    # Umbrales con Pfa fijada sobre los libres de VALIDACIÓN, aplicados a test
    res["por_pfa"] = {}
    for pfa in PFA_OBJETIVO:
        fila = {}
        for k in DETECTORES:
            u = umbral_para_pfa(val[k][val["y"] == 0], pfa)
            libres, ocup = test["y"] == 0, test["y"] == 1
            fila[k] = {
                "umbral": round(u, 4),
                "pfa_test": _media(test[k][libres] >= u),
                "pd_global": _media(test[k][ocup] >= u),
                clave_pd: pd_por_snr(test["snr"], test[k], u, ocup & m_tipo, tramos),
            }
            if np.any(test["tipo"] == TIPO_NTSC):
                fila[k]["pd_por_snr_ntsc"] = pd_por_snr(test["snr"], test[k], u,
                                                        ocup & (test["tipo"] == TIPO_NTSC), tramos)
        res["por_pfa"][f"{pfa:.2f}"] = fila

    # Punto de operación de campo: libre si p < umbral de libre de la geometría
    # del slot (nucleo.UMBRAL_LIBRE_POR_GEOMETRIA; hoy todos = UMBRAL_LIBRE)
    u_slot = umbral_libre_slots(test["geo"], u_geo)
    oc = test["cnn"] >= u_slot
    libres, ocup = test["y"] == 0, test["y"] == 1
    geos = ((GEOMETRIA_VS2, "VS2"), (GEOMETRIA_VS1, "VS1"))
    res["umbral_campo"] = {
        "umbral_libre": UMBRAL_LIBRE,
        "pfa": _media(oc[libres]),
        "pd_global": _media(oc[ocup]),
        clave_pd: pd_por_snr(test["snr"], test["cnn"], u_slot, ocup & m_tipo, tramos),
        "pfa_por_geometria": {g: _media(oc[libres & (test["geo"] == i)]) for i, g in geos},
        "umbral_libre_por_geometria": {g: u_geo[i] for i, g in geos},
        "pd_por_geometria": {g: _media(oc[ocup & (test["geo"] == i)]) for i, g in geos},
        "ocupados_libres_por_geometria": {},
    }
    for i, g in geos + ((None, "global"),):
        m = ocup if i is None else ocup & (test["geo"] == i)
        k, n = int(np.sum(~oc[m])), int(m.sum())
        res["umbral_campo"]["ocupados_libres_por_geometria"][g] = {
            "n_ocupados": n, "declarados_libres": k,
            "tasa": round(k / n, 4) if n else None, "cota_cp95_superior": cota_cp_superior(k, n)}
    if np.any(test["tipo"] == TIPO_NTSC):
        mn = ocup & (test["tipo"] == TIPO_NTSC)
        res["umbral_campo"]["ntsc"] = {
            "n_ocupados": int(mn.sum()), "declarados_libres": int(np.sum(~oc[mn])),
            "tasa_declarados_libres": _media(~oc[mn]),
            "por_geometria": {g: _media(~oc[mn & (test["geo"] == i)]) for i, g in geos}}

    # Margen: ¿sirve para ordenar canales libres?
    # (solo slots con margen medido: el dataset real etiquetado contra el RNF no lo tiene)
    mv = test["margen_valido"]
    ml = libres & mv
    if ml.sum() >= 2:
        rho = spearmanr(test["margen_pred"][ml], test["margen_real"][ml]).correlation
        res["margen"] = {
            "mae_db_todos": round(float(np.mean(np.abs(test["margen_pred"][mv] - test["margen_real"][mv]))), 3),
            "spearman_libres": round(float(rho), 4),
        }
    else:
        res["margen"] = {"mae_db_todos": None, "spearman_libres": None,
                         "nota": "sin margen medido en test (margen_valido = 0)"}
    if os.path.exists(a.onnx):
        res["latencia_onnx_cpu"] = benchmark_latencia(a.onnx)

    with open(os.path.join(a.salida, "evaluacion.json"), "w") as fh:
        json.dump(res, fh, indent=2)

    # Consola
    print(f"\nCanales de test que deciden: {res['n_canales_test']} ({res['ocupados_test']} ocupados)")
    def _f(x, fmt=".3f"):
        return "n/a" if x is None else format(x, fmt)
    print(f"SNR usado en Pd vs SNR: {res['snr_fuente']}"
          + (" (ESTIMADO desde la energía del canal)" if res["snr_fuente"] == "estimado" else ""))
    print("AUC  " + " | ".join(f"{NOMBRES[k]} {_f(res['auc'][k], '.4f')}" for k in DETECTORES))
    f5 = res["por_pfa"]["0.05"]
    print("Pfa objetivo 5 %: " + " | ".join(
        f"{k} Pd {_f(f5[k]['pd_global'])} (Pfa test {_f(f5[k]['pfa_test'])})" for k in DETECTORES))
    print(f"  Pd {'ISDB-Tb' if con_tipo else 'ocupados'} por SNR      CNN    E.calib  E.local")
    for c, e, l in zip(*(f5[k][clave_pd] for k in DETECTORES)):
        if c["pd"] is not None:
            print(f"  {c['snr_db']:>9} dB (n={c['n']:4d})  {c['pd']:.3f}  {e['pd']:.3f}    {l['pd']:.3f}")
    uc = res["umbral_campo"]
    ug = uc["umbral_libre_por_geometria"]
    print(f"Umbral de campo (VS2 p ≥ {ug['VS2']}, VS1 p ≥ {ug['VS1']}): Pd {_f(uc['pd_global'])}, "
          f"Pfa {_f(uc['pfa'])} (VS2 {_f(uc['pfa_por_geometria']['VS2'])}, "
          f"VS1 {_f(uc['pfa_por_geometria']['VS1'])})")
    for g, o in uc["ocupados_libres_por_geometria"].items():
        print(f"  ocupados declarados libres {g}: {o['declarados_libres']}/{o['n_ocupados']} "
              f"(tasa {_f(o['tasa'], '.4f')}, cota CP95 {_f(o['cota_cp95_superior'], '.4f')})")
    if "ntsc" in uc:
        print(f"  NTSC-M declarado libre: {uc['ntsc']['declarados_libres']}/{uc['ntsc']['n_ocupados']} "
              f"({_f(uc['ntsc']['tasa_declarados_libres'])})")
    print(f"Margen: MAE {res['margen']['mae_db_todos']} dB, Spearman en libres {res['margen']['spearman_libres']}")
    if "latencia_onnx_cpu" in res:
        print(f"Latencia ONNX CPU: {res['latencia_onnx_cpu']}")

    # Figura
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    # los tramos abiertos se dibujan 2 dB afuera de su borde finito
    x = [hi - 2 if not np.isfinite(lo) else lo + 2 if not np.isfinite(hi) else np.mean((lo, hi))
         for lo, hi in tramos]
    fig, ax = plt.subplots(figsize=(7, 4))
    for k, est in zip(DETECTORES, ("o-", "s--", "^:")):
        y = [np.nan if r["pd"] is None else r["pd"] for r in f5[k][clave_pd]]
        ax.plot(x, y, est, label=f"{NOMBRES[k]} (Pfa 5 %)")
    if res["snr_fuente"] == "estimado":
        ax.set_xlabel("SNR de canal ESTIMADO desde la energía (dB) — no es SNR medido")
    else:
        ax.set_xlabel("SNR de canal del primario ISDB-Tb (dB)")
    ax.set_ylabel("Probabilidad de detección")
    ax.set_ylim(0, 1.02)
    ax.grid(alpha=0.3)
    ax.legend()
    ax.set_title("Detección vs SNR — dataset sintético v3 (test)" if res["snr_fuente"] == "real"
                 else f"Detección vs SNR estimado — {os.path.basename(os.path.normpath(a.dataset))} (test)")
    plt.tight_layout()
    plt.savefig(os.path.join(a.salida, "pd_vs_snr.png"), dpi=120)
    print(f"Resultados en {a.salida}/")


if __name__ == "__main__":
    main()

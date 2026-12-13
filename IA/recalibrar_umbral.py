"""
recalibrar_umbral.py
====================
PROPONE un umbral de libre (canal libre si prob_ocupado < umbral) por
geometría a partir de la validación del dataset real (`construir_dataset.py`).
No toca `nucleo.py`: cambiar `nucleo.UMBRAL_LIBRE_POR_GEOMETRIA` (una entrada
por geometría, GEOMETRIA_VS2 / GEOMETRIA_VS1; la inferencia y
evaluar_modelo.py la usan) es una decisión humana, que además tiene que
revisar las métricas de `IA/README.md`. La salida dice qué entrada cambiar y
a qué valor; el umbral "actual" de cada geometría es el de esa tabla (el
global usa el de la geometría de cada slot).

Criterio (asimetría regulatoria: declarar libre un canal con un primario
activo es interferir a un radiodifusor con licencia):
  - Canales que deciden: fracción visible ≥ FRACCION_DECISION y etiqueta
    válida (0/1). Por geometría (VS2, VS1) y global.
  - k(t) = ocupados con p < t (declarados libres), n = ocupados.
  - Umbral propuesto = el MAYOR t tal que la cota superior UNILATERAL de
    Clopper-Pearson de k(t)/n, con confianza --confianza (default 95 %),
    quede ≤ --objetivo (default 1 %). Unilateral porque solo importa
    acotar la tasa por arriba; la cota es Beta(conf; k+1, n−k).
  - Si ni con k = 0 la cota baja del objetivo (n chico), NO se propone
    umbral: se informa el n mínimo de ocupados necesario
    (n ≥ ln(1−conf)/ln(1−objetivo), con 0 declarados libres; 299 para
    95 % / 1 %).
  - Se reporta la Pfa resultante (libres con p ≥ t) y el n efectivo.

n efectivo y correlación: el criterio supone slots independientes, pero un
mismo canal de una misma sesión aparece en varias capturas (repeticiones,
VS2 vecinas, VS1) con el mismo estado. Por eso, además del cálculo por slot
(default, `--unidad slot`), se reporta el mismo criterio por unidad
(sesion_id, canal): una unidad ocupada cuenta como declarada libre si
CUALQUIERA de sus slots tiene p < t (peor caso: en campo basta una lectura
para liberar el canal). Su n es mucho menor y es la lectura conservadora.
Con `--unidad canal_sesion` esa es la propuesta principal.

QA: por defecto se EXCLUYEN los slots con qa != ok (desacuerdo RNF/energía
o fuera de banda), salvo los que tienen etiqueta_revisada; el resultado
incluyéndolos se reporta también. Requiere el campo `qa` de los .npz
(construir_dataset.py desde el 09/12/2026); si falta, se avisa y hay un
único resultado. Si el dataset se construyó con --excluir_qa, esos slots ya
son −1 y "incluyendo qa" no los recupera (se avisa).

Probabilidades: con --onnx, el camino de campo (ChannelClassifier.classify +
agrupar_por_canal_np sobre mascara_tramos del offset de cada slot, como
classify_entrada); con --checkpoint, inferir_canales de entrenamiento.py
(el de evaluar_modelo.py). Con los dos se comparan y se usa ONNX; si
difieren en más de 1e-4 es un error.

Por defecto usa el split `val`; `--split test` solo con
`--permitir_test` (el test es para la evaluación final, no para elegir el
umbral).

Salida en --salida: recalibracion_umbral.json y recalibracion_umbral.txt.

Uso:
  python recalibrar_umbral.py --dataset ./dataset_real_v3 \
      --onnx ./modelos_ajustados/spectral_sense.onnx --salida ./recalibracion
"""

import argparse
import datetime as dt
import json
import math
import os
import sys

import numpy as np
from scipy.stats import beta

from nucleo import (UMBRAL_LIBRE, FRACCION_DECISION, escalar_entrada, mascara_tramos,
                    agrupar_por_canal_np, UMBRAL_LIBRE_POR_GEOMETRIA,
                    UMBRAL_LIBRE_GEOMETRIA_DESCONOCIDA, NOMBRES_GEOMETRIA)

GEOMETRIAS = (("global", None), ("VS2", 0), ("VS1", 1))
TOL_ONNX_TORCH = 1e-4
AVISO_HUMANO = ("PROPUESTA, NO APLICADA: cambiar nucleo.UMBRAL_LIBRE_POR_GEOMETRIA (hoy {u}) es "
                "una decisión humana; esta herramienta no modifica nucleo.py.")


def constante_geometria(g: int) -> str:
    """Nombre de la entrada de nucleo que fija el umbral de libre de la geometría g."""
    return f"nucleo.UMBRAL_LIBRE_POR_GEOMETRIA[GEOMETRIA_{NOMBRES_GEOMETRIA[g]}]"


def umbral_actual(g) -> float:
    """Umbral de libre vigente para la geometría g (None = el más conservador, para el global)."""
    return UMBRAL_LIBRE_POR_GEOMETRIA.get(g, UMBRAL_LIBRE_GEOMETRIA_DESCONOCIDA) if g is not None \
        else UMBRAL_LIBRE_GEOMETRIA_DESCONOCIDA


# ─────────────────────────────────────────────────────────────────────────────
# ESTADÍSTICA
# ─────────────────────────────────────────────────────────────────────────────

def cota_cp_superior(k: int, n: int, confianza: float) -> float:
    """Cota superior unilateral de Clopper-Pearson para k éxitos en n."""
    if n <= 0:
        return 1.0
    if k >= n:
        return 1.0
    return float(beta.ppf(confianza, k + 1, n - k))


def n_minimo(objetivo: float, confianza: float) -> int:
    """Menor n con cota_cp_superior(0, n) ≤ objetivo: 1 − (1−conf)^(1/n) ≤ objetivo."""
    n = int(math.ceil(math.log(1 - confianza) / math.log(1 - objetivo)))
    while cota_cp_superior(0, n, confianza) > objetivo:
        n += 1
    while n > 1 and cota_cp_superior(0, n - 1, confianza) <= objetivo:
        n -= 1
    return n


def k_maximo(n: int, objetivo: float, confianza: float) -> int:
    """Mayor k con cota ≤ objetivo; −1 si ni k = 0 cumple."""
    k = -1
    while k + 1 < n and cota_cp_superior(k + 1, n, confianza) <= objetivo:
        k += 1
    return k


def proponer(p_ocup: np.ndarray, p_libres: np.ndarray, objetivo: float, confianza: float,
             umbral_actual: float = UMBRAL_LIBRE) -> dict:
    """
    p_ocup: para cada unidad ocupada, la probabilidad que decide si se la
    declara libre (por slot: su p; por canal_sesion: el mínimo de sus slots).
    p_libres: para cada unidad libre, la que decide una falsa alarma (por
    slot: su p; por canal_sesion: el máximo de sus slots).
    """
    p_ocup = np.sort(np.asarray(p_ocup, dtype=np.float64))
    p_libres = np.asarray(p_libres, dtype=np.float64)
    n, n_l = int(p_ocup.size), int(p_libres.size)

    def en(t: float) -> dict:
        k = int(np.sum(p_ocup < t))
        return {"umbral": round(float(t), 6), "ocupados_declarados_libres": k,
                "tasa_ocupados_libres": round(k / n, 6) if n else None,
                "cota_cp_superior": round(cota_cp_superior(k, n, confianza), 6) if n else None,
                "cumple_objetivo": bool(n and cota_cp_superior(k, n, confianza) <= objetivo),
                "pfa": round(float(np.mean(p_libres >= t)), 6) if n_l else None}

    r = {"n_ocupados": n, "n_libres": n_l, "objetivo": objetivo, "confianza": confianza,
         "n_minimo_ocupados": n_minimo(objetivo, confianza),
         "con_umbral_actual": en(umbral_actual)}
    if n == 0:
        r.update(factible=False, umbral_propuesto=None,
                 motivo="sin canales ocupados que decidan: no se puede acotar la tasa de ocupados "
                        "declarados libres")
        return r
    kmax = k_maximo(n, objetivo, confianza)
    if kmax < 0:
        r.update(factible=False, umbral_propuesto=None,
                 motivo=(f"n = {n} ocupados no alcanza: aun con 0 declarados libres la cota de "
                         f"Clopper-Pearson ({confianza:.0%}) es {cota_cp_superior(0, n, confianza):.4f} "
                         f"> {objetivo}. Hacen falta >= {r['n_minimo_ocupados']} ocupados que "
                         "decidan (con 0 declarados libres)"))
        return r
    # Mayor t con k(t) <= kmax: t = (kmax+1)-ésimo menor p (p < t deja afuera solo a los kmax
    # menores). Se redondea hacia abajo a 1e-4 (conservador: nunca aumenta k).
    t = float(p_ocup[kmax]) if kmax < n else 1.0
    t = math.floor(t * 1e4) / 1e4
    r.update(factible=True, umbral_propuesto=t, k_maximo_permitido=kmax, en_umbral_propuesto=en(t))
    if t <= 0:
        r["nota"] = "umbral propuesto 0: algún ocupado tiene p ~ 0; revisar esas etiquetas antes de nada"
    return r


# ─────────────────────────────────────────────────────────────────────────────
# DATOS
# ─────────────────────────────────────────────────────────────────────────────

def cargar_slots(dataset: str, split: str) -> dict:
    """Lee los .npz del split en el mismo orden que TVWSDataset (para alinear probabilidades)."""
    d = os.path.join(dataset, split)
    archivos = sorted(f for f in os.listdir(d) if f.endswith(".npz"))
    cols = {k: [] for k in ("psd", "offsets", "etiquetas", "fraccion", "geometria", "qa",
                            "revisada", "canal", "sesion")}
    tiene_qa = True
    for i, a in enumerate(archivos):
        z = np.load(os.path.join(d, a))
        if "psd_rel_db" not in z.files:
            raise ValueError(f"{a}: formato v1/v2 (sin psd_rel_db)")
        cols["psd"].append(z["psd_rel_db"].astype(np.float32))
        cols["offsets"].append(z["offsets"].astype(np.float32))
        cols["etiquetas"].append(z["etiquetas"].astype(np.float32))
        cols["fraccion"].append(z["fraccion"].astype(np.float32))
        cols["geometria"].append(int(z["geometria"]) if "geometria" in z.files else -1)
        if "qa" in z.files:
            cols["qa"].append(z["qa"].astype("<U32"))
            cols["revisada"].append(z["revisada"].astype(bool) if "revisada" in z.files
                                    else np.zeros(4, bool))
        else:
            tiene_qa = False
            cols["qa"].append(np.full(4, "", "<U32"))
            cols["revisada"].append(np.zeros(4, bool))
        cols["canal"].append(z["canal"].astype(np.int32) if "canal" in z.files
                             else np.arange(4, dtype=np.int32) + 1000 * i)
        # Sin sesion_id (sintético) cada captura es su propia unidad
        cols["sesion"].append(str(z["sesion_id"]) if "sesion_id" in z.files else f"captura{i}")
    out = {k: (np.array(v) if k in ("geometria", "sesion") else np.stack(v)) for k, v in cols.items()}
    out["tiene_qa"] = tiene_qa
    out["archivos"] = archivos
    return out


def probs_onnx(ruta: str, s: dict) -> np.ndarray:
    """Mismo camino que ChannelClassifier.classify_entrada, con el offset de cada slot."""
    from inferencia import ChannelClassifier
    clf = ChannelClassifier(ruta)
    P = np.full(s["etiquetas"].shape, np.nan, np.float32)
    for i in range(len(s["psd"])):
        logits, margen, _ = clf.classify(escalar_entrada(s["psd"][i]))
        for j, off in enumerate(s["offsets"][i]):
            if not np.isfinite(off):
                continue
            lg, _ = agrupar_por_canal_np(logits, margen, clf._mascara(float(off)))
            if np.isfinite(lg):
                P[i, j] = 1.0 / (1.0 + np.exp(-lg))
    return P


def probs_torch(ruta: str, dataset: str, split: str) -> np.ndarray:
    """Mismo camino que evaluar_modelo.py (inferir_canales sobre TVWSDataset)."""
    import torch
    from torch.utils.data import DataLoader
    from entrenamiento import TVWSDataset, inferir_canales, cargar_modelo
    modelo = cargar_modelo(ruta)   # modelo solo o ensamble de semillas
    ds = TVWSDataset(dataset, split, augmentar=False)
    p, _ = inferir_canales(modelo, DataLoader(ds, batch_size=256, shuffle=False), torch.device("cpu"))
    return p


def por_unidad(p: np.ndarray, y: np.ndarray, sesion: np.ndarray, canal: np.ndarray):
    """(sesion, canal) -> p decisiva: mínimo en ocupados, máximo en libres."""
    ocup, libres = {}, {}
    for pi, yi, si, ci in zip(p, y, sesion, canal):
        if yi == 1:
            ocup[(si, ci)] = min(ocup.get((si, ci), 1.0), pi)
        else:
            libres[(si, ci)] = max(libres.get((si, ci), 0.0), pi)
    conflicto = sorted(set(ocup) & set(libres))
    return np.array(list(ocup.values())), np.array(list(libres.values())), len(conflicto)


def analizar(s: dict, P: np.ndarray, objetivo: float, confianza: float) -> dict:
    n_cap = len(s["psd"])
    geo = np.repeat(s["geometria"][:, None], 4, axis=1)
    ses = np.repeat(s["sesion"][:, None], 4, axis=1)
    base = (s["etiquetas"] >= 0) & (s["fraccion"] >= FRACCION_DECISION) & np.isfinite(P)
    qa_mal = ((s["qa"] != "ok") & ~s["revisada"]) if s["tiene_qa"] else np.zeros_like(base)
    modos = {"excluye_qa": base & ~qa_mal} if s["tiene_qa"] else {}
    modos["incluye_qa"] = base
    res = {}
    for modo, sel in modos.items():
        res[modo] = {}
        for nombre, g in GEOMETRIAS:
            m = sel if g is None else sel & (geo == g)
            y, p = s["etiquetas"][m].astype(int), P[m]
            uo, ul, confl = por_unidad(p, y, ses[m], s["canal"][m])
            u_act = umbral_actual(g)
            res[modo][nombre] = {
                "slot": proponer(p[y == 1], p[y == 0], objetivo, confianza, u_act),
                "canal_sesion": {**proponer(uo, ul, objetivo, confianza, u_act),
                                 "unidades_con_etiqueta_mixta": confl},
                "n_slots": int(m.sum()),
                "umbral_actual": u_act,
                "n_slots_qa_no_ok": (int((base & qa_mal & ((geo == g) if g is not None else True)).sum())
                                     if s["tiene_qa"] else None),
            }
            if g is None:
                # Global con el umbral vigente de la geometría de cada slot
                us = np.array([UMBRAL_LIBRE_POR_GEOMETRIA.get(int(x), UMBRAL_LIBRE_GEOMETRIA_DESCONOCIDA)
                               for x in geo[m]])
                k = int(np.sum((y == 1) & (p < us)))
                n = int(np.sum(y == 1))
                res[modo][nombre]["slot_con_umbrales_por_geometria"] = {
                    "ocupados_declarados_libres": k, "n_ocupados": n,
                    "cota_cp_superior": round(cota_cp_superior(k, n, confianza), 6) if n else None,
                    "pfa": round(float(np.mean(p[y == 0] >= us[y == 0])), 6) if np.any(y == 0) else None}
    return {"n_capturas": n_cap, "resultados": res}


# ─────────────────────────────────────────────────────────────────────────────
# TEXTO
# ─────────────────────────────────────────────────────────────────────────────

def _f(x, fmt=".4f"):
    return "n/a" if x is None else format(x, fmt)


def texto(out: dict) -> str:
    L = []
    c = out["config"]
    L.append(f"Recalibración de UMBRAL_LIBRE — {c['dataset']} [{c['split']}] — {c['fuente_probabilidades']}")
    L.append(f"Criterio: mayor t con cota CP unilateral {c['confianza']:.0%} de (ocupados con p < t)/n "
             f"<= {c['objetivo']:.2%}. Unidad principal: {c['unidad']}. Umbral actual por geometría: "
             f"{c['umbral_actual_por_geometria']} (global: el más conservador, "
             f"{c['umbral_actual']})")
    for a in out["avisos"]:
        L.append(f"AVISO: {a}")
    modo_p = out["modo_principal"]
    for modo, res in out["resultados"].items():
        L.append("")
        titulo = ("Slots con qa != ok EXCLUIDOS" if modo == "excluye_qa" else
                  "Incluyendo slots con qa != ok" if out["config"]["tiene_qa"] else "Sin campo qa en los .npz")
        L.append(f"== {titulo} ({'principal' if modo == modo_p else 'referencia'}) ==")
        for nombre, _ in GEOMETRIAS:
            r = res[nombre]
            for unidad in ("slot", "canal_sesion"):
                x = r[unidad]
                marca = "*" if unidad == c["unidad"] else " "
                a = x["con_umbral_actual"]
                base = (f"{marca}{nombre:6s} {unidad:12s} n_ocup={x['n_ocupados']:5d} n_libres={x['n_libres']:5d} | "
                        f"con {r['umbral_actual']}: {a['ocupados_declarados_libres']} libres-ocup "
                        f"(tasa {_f(a['tasa_ocupados_libres'])}, cota {_f(a['cota_cp_superior'])}, "
                        f"{'cumple' if a['cumple_objetivo'] else 'NO cumple'}), Pfa {_f(a['pfa'])}")
                L.append(base)
                if x["factible"]:
                    e = x["en_umbral_propuesto"]
                    L.append(f"{'':21s}-> PROPUESTO t = {x['umbral_propuesto']:.4f}: "
                             f"{e['ocupados_declarados_libres']} libres-ocup (cota {_f(e['cota_cp_superior'])}), "
                             f"Pfa {_f(e['pfa'])}")
                else:
                    L.append(f"{'':21s}-> SIN UMBRAL: {x['motivo']}")
            L.append(f"{'':21s}   ({r['n_slots']} slots que deciden"
                     + (f"; {r['n_slots_qa_no_ok']} con qa != ok sin revisar "
                        f"{'excluidos' if modo == 'excluye_qa' else 'incluidos'})"
                        if r["n_slots_qa_no_ok"] is not None else ")"))
    p = out["propuesta"]
    L.append("")
    L.append(f"CONSTANTES A CAMBIAR ({c['unidad']}, {modo_p}) — en IA/nucleo.py, a mano:")
    for cc in p["constantes"]:
        if cc["propuesto"] is None:
            L.append(f"  {cc['constante']}: SIN PROPUESTA (n insuficiente); dejar {cc['actual']}")
        elif cc["cambia"]:
            L.append(f"  {cc['constante']} = {cc['propuesto']:.4f}   (hoy {cc['actual']}; "
                     f"{'más conservador' if cc['propuesto'] < cc['actual'] else 'MENOS conservador'})")
        else:
            L.append(f"  {cc['constante']}: sin cambio ({cc['actual']})")
    if p["umbral_unico_conservador"] is not None:
        L.append(f"PROPUESTA ({c['unidad']}, {modo_p}): umbral único conservador = "
                 f"{p['umbral_unico_conservador']:.4f} (mínimo entre {', '.join(p['ambitos_factibles'])})"
                 + (f"; SIN umbral para {', '.join(p['ambitos_no_factibles'])}" if p["ambitos_no_factibles"] else ""))
    else:
        L.append(f"PROPUESTA ({c['unidad']}, {modo_p}): NINGUNA — ningún ámbito tiene n suficiente "
                 f"(mínimo {p['n_minimo_ocupados']} ocupados que decidan, con 0 declarados libres)")
    L.append(out["aviso_decision_humana"])
    return "\n".join(L)


# ─────────────────────────────────────────────────────────────────────────────
# CLI
# ─────────────────────────────────────────────────────────────────────────────

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dataset", required=True, help="salida de construir_dataset.py")
    ap.add_argument("--split", default="val", choices=("val", "test", "train"))
    ap.add_argument("--permitir_test", action="store_true",
                    help="permitir --split test (no recomendado: el test es para la evaluación final)")
    ap.add_argument("--onnx", default=None)
    ap.add_argument("--checkpoint", default=None)
    ap.add_argument("--objetivo", type=float, default=0.01,
                    help="tasa máxima de ocupados declarados libres (cota superior), default 0.01")
    ap.add_argument("--confianza", type=float, default=0.95)
    ap.add_argument("--unidad", choices=("slot", "canal_sesion"), default="slot",
                    help="unidad del criterio principal (canal_sesion = conservador ante correlación)")
    ap.add_argument("--salida", required=True)
    ap.add_argument("--estricto", action="store_true",
                    help="código de salida 3 si no hay umbral factible")
    a = ap.parse_args()

    if not (a.onnx or a.checkpoint):
        ap.error("hace falta --onnx y/o --checkpoint")
    if a.split == "test" and not a.permitir_test:
        ap.error("--split test requiere --permitir_test: el umbral se elige en validación")
    if not (0 < a.objetivo < 1 and 0 < a.confianza < 1):
        ap.error("--objetivo y --confianza tienen que estar en (0, 1)")

    try:
        s = cargar_slots(a.dataset, a.split)
    except (OSError, ValueError) as e:
        sys.exit(f"ERROR: {e}")
    avisos = []
    if a.split == "test":
        avisos.append("se usa el split TEST para elegir el umbral: la evaluación final en test queda sesgada")
    if a.split == "train":
        avisos.append("se usa el split TRAIN: el modelo ya vio estas capturas, el umbral sale optimista")
    meta_path = os.path.join(a.dataset, "metadata.json")
    meta = json.load(open(meta_path)) if os.path.isfile(meta_path) else {}
    if meta.get("hay_sesiones_simuladas"):
        avisos.append("el dataset contiene sesiones SIMULADAS: el umbral no vale para campo")
    if not s["tiene_qa"]:
        avisos.append("los .npz no tienen el campo qa (construidos antes del 09/12/2026): no se pueden "
                      "excluir los slots con qa != ok; hay un único resultado (incluye_qa)")
    if meta.get("excluir_qa"):
        avisos.append("dataset construido con --excluir_qa: los slots con qa != ok ya son -1, "
                      "'incluye_qa' no los recupera")
    if meta and meta.get("version") != "v3-real":
        avisos.append(f"metadata.json version={meta.get('version')!r}: no es un dataset real v3")

    P, fuente, dif = None, [], None
    if a.checkpoint:
        P_t = probs_torch(a.checkpoint, a.dataset, a.split)
        P, fuente = P_t, [f"checkpoint {a.checkpoint} (inferir_canales)"]
    if a.onnx:
        P_o = probs_onnx(a.onnx, s)
        if a.checkpoint:
            m = np.isfinite(P_o) & (s["etiquetas"] >= 0)
            dif = float(np.max(np.abs(P_o[m] - P_t[m]))) if m.any() else 0.0
            if dif > TOL_ONNX_TORCH:
                sys.exit(f"ERROR: ONNX y checkpoint difieren hasta {dif:.3g} (> {TOL_ONNX_TORCH}) en "
                         "prob_ocupado: no son el mismo modelo")
        P, fuente = P_o, [f"onnx {a.onnx} (ChannelClassifier.classify + agrupar_por_canal_np)"] + (
            [f"verificado contra checkpoint, max |dp| = {dif:.2g}"] if dif is not None else [])

    r = analizar(s, P, a.objetivo, a.confianza)
    modo_p = "excluye_qa" if s["tiene_qa"] else "incluye_qa"
    principal = r["resultados"][modo_p]
    fact = [g for g, _ in GEOMETRIAS if principal[g][a.unidad]["factible"]]
    nofact = [g for g, _ in GEOMETRIAS if not principal[g][a.unidad]["factible"]]
    u_unico = min(principal[g][a.unidad]["umbral_propuesto"] for g in fact) if fact else None
    out = {
        "herramienta": "recalibrar_umbral.py", "fecha": dt.datetime.now().isoformat(timespec="seconds"),
        "config": {"dataset": os.path.abspath(a.dataset), "split": a.split, "objetivo": a.objetivo,
                   "confianza": a.confianza, "cota": "Clopper-Pearson unilateral superior",
                   "unidad": a.unidad, "umbral_actual": umbral_actual(None),
                   "umbral_actual_por_geometria": {NOMBRES_GEOMETRIA[g]: v
                                                   for g, v in UMBRAL_LIBRE_POR_GEOMETRIA.items()},
                   "tiene_qa": s["tiene_qa"],
                   "fraccion_decision": FRACCION_DECISION,
                   "fuente_probabilidades": "; ".join(fuente),
                   "metadata_dataset": {k: meta.get(k) for k in ("version", "creado", "excluir_qa",
                                                                 "hay_sesiones_simuladas", "split_modo")}},
        "avisos": avisos, "modo_principal": modo_p, "n_capturas": r["n_capturas"],
        "resultados": r["resultados"],
        "propuesta": {"unidad": a.unidad, "modo_qa": modo_p,
                      "por_ambito": {g: principal[g][a.unidad]["umbral_propuesto"] for g, _ in GEOMETRIAS},
                      "umbral_unico_conservador": u_unico, "ambitos_factibles": fact,
                      "ambitos_no_factibles": nofact,
                      "n_minimo_ocupados": n_minimo(a.objetivo, a.confianza),
                      "umbral_actual": UMBRAL_LIBRE,
                      "constantes": [
                          {"geometria": NOMBRES_GEOMETRIA[g], "constante": constante_geometria(g),
                           "actual": UMBRAL_LIBRE_POR_GEOMETRIA[g],
                           "propuesto": principal[NOMBRES_GEOMETRIA[g]][a.unidad]["umbral_propuesto"],
                           "cambia": (principal[NOMBRES_GEOMETRIA[g]][a.unidad]["umbral_propuesto"] is not None
                                      and principal[NOMBRES_GEOMETRIA[g]][a.unidad]["umbral_propuesto"]
                                      != UMBRAL_LIBRE_POR_GEOMETRIA[g])}
                          for g in sorted(NOMBRES_GEOMETRIA)],
                      "umbral_actual_cumple_global": principal["global"][a.unidad]["con_umbral_actual"]["cumple_objetivo"]},
        "aviso_decision_humana": AVISO_HUMANO.format(
            u={NOMBRES_GEOMETRIA[g]: v for g, v in UMBRAL_LIBRE_POR_GEOMETRIA.items()}),
    }
    os.makedirs(a.salida, exist_ok=True)
    with open(os.path.join(a.salida, "recalibracion_umbral.json"), "w") as fh:
        json.dump(out, fh, indent=2, ensure_ascii=False)
    t = texto(out)
    with open(os.path.join(a.salida, "recalibracion_umbral.txt"), "w") as fh:
        fh.write(t + "\n")
    print(t)
    print(f"\nResultados en {a.salida}/recalibracion_umbral.{{json,txt}}")
    if a.estricto and u_unico is None:
        sys.exit(3)


if __name__ == "__main__":
    main()

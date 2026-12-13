"""
construir_dataset.py
====================
Sesiones reales del bladeRF (ya etiquetadas con `herramientas/etiquetar_rnf.py
--sesion-bladerf`) -> dataset v3 listo para `entrenamiento.TVWSDataset`:

    SALIDA/{train,val,test}/<sesion_id>__<n>.npz
    SALIDA/metadata.json

Cada .npz (una captura):
    psd_rel_db (384,) float32  nucleo.iq_a_psd_rel_db(I/Q, piso de la sesión)
    offsets    (4,)  float32   centro de cada slot respecto al LO (NaN sin slot)
    etiquetas  (4,)  float32   etiqueta_revisada si existe, si no etiqueta_rnf
    fraccion   (4,)  float32
    canal      (4,)  int16     canal de cada slot (-1 sin slot)
    snr_est_db (4,)  float32   SNR estimado desde la energía, solo en slots
                               ocupados (NaN en el resto). Es una ESTIMACIÓN:
                               evaluar_modelo.py lo marca con snr_fuente
    qa         (4,)  <U32      qa de etiquetas.csv por slot ("" sin slot). Se
                               guarda aunque no se use --excluir_qa, para que
                               recalibrar_umbral.py pueda excluir o incluir
                               los slots con qa != ok sin reconstruir
    revisada   (4,)  bool      el slot usa etiqueta_revisada (la revisión
                               manual resuelve el desacuerdo de QA)
    geometria  int8 (0 VS2, 1 VS1), f_lo_hz float64, sesion_id, archivo_iq
TVWSDataset ignora qa/revisada (no los lee); los .npz sin ellos (construidos
antes del 09/12/2026) siguen siendo válidos.
SIN margen_db: TVWSDataset pone margen_valido = 0 (el RNF no da margen).

Reglas:
  - El piso de cada sesión se verifica contra sesion.json (sha256, serie,
    ganancia, fs, ancho de banda RF); si no coincide, error.
  - Split POR SESIÓN (protocolo_dataset_real.md §3): ninguna sesión queda en
    dos splits. Greedy determinista (--semilla) hacia 70/15/15 por número de
    capturas. `--test_sesiones` fija el test; `--dejar_fuera_localidad ZONA`
    manda todas las sesiones de esa zona a test. El resto va a train/val.
  - `--excluir_qa`: los slots con qa != ok pasan a -1, salvo que tengan
    etiqueta_revisada (la revisión manual resuelve el desacuerdo).
  - etiqueta_rnf y etiqueta_revisada tienen que ser exactamente 1, 0 o -1
    (formato_bladerf.validar_etiqueta); cualquier otro valor es un error.
  - etiquetas_meta.json tiene que coincidir con el rnf.csv y el piso
    actuales (si se editó rnf.csv después de etiquetar, error).
  - metadata.json compara contra las metas de §4 del protocolo (las franjas
    se cuentan por ubicación: ≥3 franjas en ≥2 ubicaciones).

Uso:
  python construir_dataset.py sesiones_bladerf/ --salida ./dataset_real_v3
  python construir_dataset.py ses1 ses2 ses3 ... --salida ./ds --dejar_fuera_localidad Cieneguilla
"""

import argparse
import csv
import datetime as dt
import json
import os
import sys

import numpy as np

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "herramientas"))
from nucleo import (  # noqa: E402
    iq_a_psd_rel_db, slots_captura, franja_horaria, N_SLOTS, FRACCION_DECISION,
    METAS_DATASET_REAL, PSD_LENGTH,
)
import formato_bladerf as fb  # noqa: E402

SPLITS = ("train", "val", "test")


class ErrorDataset(ValueError):
    pass


# ─────────────────────────────────────────────────────────────────────────────
# SESIONES
# ─────────────────────────────────────────────────────────────────────────────

def descubrir_sesiones(rutas: list) -> list:
    """Cada ruta es una sesión (tiene sesion.json) o una carpeta padre de sesiones."""
    dirs = []
    for r in rutas:
        r = os.path.abspath(r)
        if os.path.isfile(os.path.join(r, "sesion.json")):
            dirs.append(r)
        elif os.path.isdir(r):
            hijos = sorted(os.path.join(r, h) for h in os.listdir(r)
                           if os.path.isfile(os.path.join(r, h, "sesion.json")))
            if not hijos:
                raise ErrorDataset(f"{r}: no es una sesión ni contiene sesiones (sin sesion.json)")
            dirs.extend(hijos)
        else:
            raise ErrorDataset(f"{r}: no existe")
    ids = [os.path.basename(d) for d in dirs]
    repetidos = sorted({i for i in ids if ids.count(i) > 1})
    if repetidos:
        raise ErrorDataset(f"sesion_id repetido (nombre de carpeta): {repetidos}")
    return dirs


def leer_etiquetas(dir_sesion: str) -> dict:
    ruta = os.path.join(dir_sesion, "etiquetas.csv")
    if not os.path.isfile(ruta):
        raise ErrorDataset(f"{dir_sesion}: falta etiquetas.csv; correr antes "
                           "herramientas/etiquetar_rnf.py --sesion-bladerf")
    out = {}
    with open(ruta, newline="") as fh:
        for f in csv.DictReader(fh):
            out[(f["archivo"], int(f["slot"]))] = f
    return out


def cargar_sesion_completa(dir_sesion: str, dir_pisos: str = None) -> dict:
    sesion = fb.cargar_sesion(dir_sesion)
    override = None
    if dir_pisos:
        override = os.path.join(dir_pisos, os.path.basename(sesion["piso"]["ruta"]))
    piso = fb.resolver_piso_sesion(dir_sesion, sesion, override)
    capturas = fb.cargar_capturas(dir_sesion, sesion)
    etiquetas = leer_etiquetas(dir_sesion)
    fb.verificar_meta_etiquetas(dir_sesion, piso)
    return {"dir": dir_sesion, "id": os.path.basename(dir_sesion), "sesion": sesion,
            "piso": piso, "capturas": capturas, "etiquetas": etiquetas,
            "franja": franja_horaria(sesion["hora"])}


def _validar(valor, donde: str, permitir_vacia: bool = False):
    try:
        return fb.validar_etiqueta(valor, donde, permitir_vacia)
    except fb.ErrorSesion as e:
        raise ErrorDataset(str(e)) from None


def etiqueta_final(fila: dict, excluir_qa: bool, donde: str = "etiquetas.csv") -> int:
    """etiqueta_revisada si existe, si no etiqueta_rnf (-1 con excluir_qa y qa != ok)."""
    rnf = _validar(fila.get("etiqueta_rnf"), f"{donde} etiqueta_rnf")
    rev = _validar(fila.get("etiqueta_revisada"), f"{donde} etiqueta_revisada", permitir_vacia=True)
    if rev is not None:
        return rev
    if excluir_qa and fila["qa"] != "ok":
        return -1
    return rnf


def muestra_de_captura(ses: dict, cap: dict, excluir_qa: bool) -> dict:
    """Una captura -> dict de arrays del .npz (y conteo de QA por slot)."""
    iq = fb.leer_captura(cap, ses["sesion"])
    psd_rel = iq_a_psd_rel_db(iq, ses["piso"]["piso_db"]).astype(np.float32)
    offsets = np.full(N_SLOTS, np.nan, np.float32)
    etiq = np.full(N_SLOTS, -1.0, np.float32)
    fracc = np.zeros(N_SLOTS, np.float32)
    canal = np.full(N_SLOTS, -1, np.int16)
    snr = np.full(N_SLOTS, np.nan, np.float32)
    qa_slot = np.full(N_SLOTS, "", dtype="<U32")
    revisada = np.zeros(N_SLOTS, dtype=bool)
    qa = []
    for s, sl in enumerate(slots_captura(cap["f_lo_hz"] / 1e6, cap["geometria"])):
        if not np.isfinite(sl["offset_mhz"]):
            continue
        fila = ses["etiquetas"].get((cap["archivo"], s))
        if fila is None:
            raise ErrorDataset(f"{ses['id']}: etiquetas.csv no tiene {cap['archivo']} slot {s}; "
                               "volver a correr etiquetar_rnf.py --sesion-bladerf")
        if int(fila["canal"]) != sl["canal"] or abs(float(fila["offset_mhz"]) - sl["offset_mhz"]) > 1e-3:
            raise ErrorDataset(f"{ses['id']}: etiquetas.csv no coincide con la geometría de "
                               f"{cap['archivo']} slot {s} (canal {fila['canal']} vs {sl['canal']})")
        offsets[s], fracc[s], canal[s] = sl["offset_mhz"], sl["fraccion"], sl["canal"]
        e = etiqueta_final(fila, excluir_qa, f"{ses['id']}/etiquetas.csv: {cap['archivo']} slot {s}")
        if e >= 0 and not sl["etiquetable"]:
            raise ErrorDataset(f"{ses['id']}: {cap['archivo']} slot {s} (canal {sl['canal']}, "
                               f"fracción {sl['fraccion']:.2f}) no es etiquetable y tiene etiqueta {e}")
        etiq[s] = e
        qa_slot[s] = fila["qa"]
        revisada[s] = (fila.get("etiqueta_revisada") or "").strip() != ""
        if e == 1 and fila["snr_est_db"] != "":
            snr[s] = float(fila["snr_est_db"])
        excluido = (excluir_qa and fila["qa"] != "ok" and int(fila["etiqueta_rnf"]) >= 0
                    and (fila.get("etiqueta_revisada") or "").strip() == "")
        qa.append((fila["qa"], excluido))
    return {"npz": {"psd_rel_db": psd_rel, "offsets": offsets, "etiquetas": etiq,
                    "fraccion": fracc, "canal": canal, "snr_est_db": snr,
                    "qa": qa_slot, "revisada": revisada,
                    "geometria": np.int8(cap["geometria"]), "f_lo_hz": np.float64(cap["f_lo_hz"]),
                    "sesion_id": np.str_(ses["id"]), "archivo_iq": np.str_(cap["archivo"])},
            "qa": qa}


# ─────────────────────────────────────────────────────────────────────────────
# SPLIT POR SESIÓN
# ─────────────────────────────────────────────────────────────────────────────

def partir_sesiones(n_por_sesion: dict, zona_por_sesion: dict, proporciones: dict,
                    semilla: int = 42, test_sesiones: list = None,
                    dejar_fuera_localidad: str = None) -> dict:
    """
    {sesion_id: n_capturas} -> {sesion_id: split}. Greedy determinista: las
    sesiones se ordenan por tamaño (desempate barajado con `semilla`) y cada
    una va al split con más déficit respecto de su objetivo; si quedan tantas
    sesiones como splits requeridos vacíos, se fuerzan a esos.
    """
    ids = sorted(n_por_sesion)
    requeridos = [s for s in SPLITS if proporciones[s] > 0]
    asign = {}
    if test_sesiones and dejar_fuera_localidad:
        raise ErrorDataset("--test_sesiones y --dejar_fuera_localidad son excluyentes")
    if test_sesiones:
        faltan = [t for t in test_sesiones if t not in n_por_sesion]
        if faltan:
            raise ErrorDataset(f"--test_sesiones: sesiones inexistentes {faltan}; hay {ids}")
        asign.update({t: "test" for t in test_sesiones})
    if dejar_fuera_localidad:
        fuera = [s for s in ids if zona_por_sesion[s] == dejar_fuera_localidad]
        if not fuera:
            raise ErrorDataset(f"--dejar_fuera_localidad {dejar_fuera_localidad!r}: ninguna sesión "
                               f"de esa zona; zonas presentes {sorted(set(zona_por_sesion.values()))}")
        asign.update({s: "test" for s in fuera})
    # Con test fijado, el resto se reparte solo entre train y val
    candidatos = [s for s in requeridos if not (asign and s == "test")]
    resto = [s for s in ids if s not in asign]
    vacios_req = [s for s in candidatos if s not in asign.values()]
    if len(resto) < len(vacios_req):
        raise ErrorDataset(
            f"Hay {len(resto)} sesiones para repartir y {len(vacios_req)} splits que no pueden "
            f"quedar vacíos ({vacios_req}); el split es por sesión, así que hacen falta al menos "
            f"{len(vacios_req)} sesiones fuera del test fijado ({len(ids)} en total)")

    total = sum(n_por_sesion.values())
    objetivo = {s: proporciones[s] * total for s in SPLITS}
    asignado = {s: 0 for s in SPLITS}
    cuenta = {s: 0 for s in SPLITS}
    for sid, sp in asign.items():
        asignado[sp] += n_por_sesion[sid]
        cuenta[sp] += 1
    rng = np.random.default_rng(semilla)
    orden = [resto[i] for i in rng.permutation(len(resto))]
    orden.sort(key=lambda s: -n_por_sesion[s])         # estable: el barajado desempata
    for i, sid in enumerate(orden):
        vacios = [s for s in candidatos if cuenta[s] == 0]
        opciones = vacios if len(orden) - i <= len(vacios) else candidatos
        sp = max(opciones, key=lambda s: objetivo[s] - asignado[s])
        asign[sid] = sp
        asignado[sp] += n_por_sesion[sid]
        cuenta[sp] += 1
    vacios = [s for s in requeridos if cuenta[s] == 0]
    if vacios:
        raise ErrorDataset(f"Splits vacíos tras repartir: {vacios}")
    return asign


# ─────────────────────────────────────────────────────────────────────────────
# CONSTRUCCIÓN
# ─────────────────────────────────────────────────────────────────────────────

def construir(rutas: list, salida: str, semilla: int = 42, proporciones: dict = None,
              test_sesiones: list = None, dejar_fuera_localidad: str = None,
              excluir_qa: bool = False, dir_pisos: str = None, sobrescribir: bool = False) -> dict:
    proporciones = proporciones or {"train": 0.70, "val": 0.15, "test": 0.15}
    sesiones = [cargar_sesion_completa(d, dir_pisos) for d in descubrir_sesiones(rutas)]
    por_id = {s["id"]: s for s in sesiones}
    asign = partir_sesiones({s["id"]: len(s["capturas"]) for s in sesiones},
                            {s["id"]: s["sesion"]["zona"] for s in sesiones},
                            proporciones, semilla, test_sesiones, dejar_fuera_localidad)

    for sp in SPLITS:
        d = os.path.join(salida, sp)
        os.makedirs(d, exist_ok=True)
        viejos = [f for f in os.listdir(d) if f.endswith(".npz")]
        if viejos and not sobrescribir:
            raise ErrorDataset(f"{d} ya tiene {len(viejos)} .npz; usar --sobrescribir")
        for f in viejos:
            os.remove(os.path.join(d, f))

    est = {sp: {"sesiones": [], "n_muestras": 0, "muestras_con_etiqueta": 0, "slots_validos": 0,
                "ocupados": 0, "slots_decision": 0} for sp in SPLITS}
    meta_ses, qa_total, excluidos, canales = {}, {}, 0, set()
    for sid in sorted(por_id):
        ses, sp = por_id[sid], asign[sid]
        qa_ses = {}
        for j, cap in enumerate(ses["capturas"]):
            m = muestra_de_captura(ses, cap, excluir_qa)
            np.savez_compressed(os.path.join(salida, sp, f"{sid}__{j:05d}.npz"), **m["npz"])
            e, fr = m["npz"]["etiquetas"], m["npz"]["fraccion"]
            v = e >= 0
            est[sp]["n_muestras"] += 1
            est[sp]["muestras_con_etiqueta"] += int(v.any())
            est[sp]["slots_validos"] += int(v.sum())
            est[sp]["ocupados"] += int((e == 1).sum())
            est[sp]["slots_decision"] += int((v & (fr >= FRACCION_DECISION)).sum())
            canales.update(int(c) for c in m["npz"]["canal"][v])
            for q, excl in m["qa"]:
                qa_ses[q] = qa_ses.get(q, 0) + 1
                qa_total[q] = qa_total.get(q, 0) + 1
                excluidos += int(excl)
        est[sp]["sesiones"].append(sid)
        s = ses["sesion"]
        meta_ses[sid] = {"split": sp, "zona": s["zona"], "distrito": s["distrito"],
                         "fecha": s["fecha"], "hora": s["hora"], "franja": ses["franja"],
                         "serie_bladerf": s["serie_bladerf"], "ganancia_db": s["ganancia_db"],
                         "bw_rf_hz": s["bw_rf_hz"], "piso_sha256": ses["piso"]["sha256"],
                         "n_capturas": len(ses["capturas"]), "qa": qa_ses,
                         "simulada": bool(s.get("simulada", False)),
                         "parcial": bool(s.get("parcial", False))}
    for sp in SPLITS:
        est[sp]["balance_ocupado"] = round(est[sp]["ocupados"] / max(est[sp]["slots_validos"], 1), 4)

    n_val = sum(est[sp]["muestras_con_etiqueta"] for sp in SPLITS)
    n_slots = sum(est[sp]["slots_validos"] for sp in SPLITS)
    n_ocup = sum(est[sp]["ocupados"] for sp in SPLITS)
    zonas = sorted({m["zona"] for m in meta_ses.values()})
    franjas = sorted({m["franja"] for m in meta_ses.values() if m["franja"] != "fuera_de_franja"})
    franjas_por_zona = {z: sorted({m["franja"] for m in meta_ses.values()
                                   if m["zona"] == z and m["franja"] != "fuera_de_franja"})
                        for z in zonas}
    valores = {"muestras_validas": n_val, "fraccion_ocupados": round(n_ocup / max(n_slots, 1), 4),
               "ubicaciones": len(zonas), "canales": len(canales)}
    metas = {k: {"valor": valores[k], "minimo": METAS_DATASET_REAL[k],
                 "cumple": valores[k] >= METAS_DATASET_REAL[k]}
             for k in METAS_DATASET_REAL if k != "franjas"}
    # Protocolo §1/§4: al menos N franjas en al menos M ubicaciones (no franjas en total)
    zonas_ok = [z for z, f in franjas_por_zona.items() if len(f) >= METAS_DATASET_REAL["franjas"]]
    metas["franjas"] = {"valor": len(zonas_ok), "franjas_minimas_por_ubicacion": METAS_DATASET_REAL["franjas"],
                        "minimo": METAS_DATASET_REAL["ubicaciones"],
                        "descripcion": "ubicaciones con al menos franjas_minimas_por_ubicacion franjas",
                        "ubicaciones_que_cumplen": zonas_ok,
                        "cumple": len(zonas_ok) >= METAS_DATASET_REAL["ubicaciones"]}

    meta = {
        "version": "v3-real", "creado": dt.datetime.now().isoformat(timespec="seconds"),
        "semilla": semilla, "proporciones": proporciones, "excluir_qa": excluir_qa,
        "split_modo": ("dejar_fuera_localidad" if dejar_fuera_localidad else
                       "test_fijo" if test_sesiones else "greedy"),
        "dejar_fuera_localidad": dejar_fuera_localidad, "test_sesiones": test_sesiones,
        "psd_length": PSD_LENGTH, "splits": est, "sesiones": meta_ses,
        "cobertura": {"canales": sorted(canales), "localidades": zonas, "franjas": franjas,
                      "franjas_por_localidad": franjas_por_zona},
        "metas_protocolo_s4": metas, "cumple_todas_las_metas": all(m["cumple"] for m in metas.values()),
        "qa_slots": qa_total, "slots_excluidos_por_qa": excluidos,
        "hay_sesiones_simuladas": any(m["simulada"] for m in meta_ses.values()),
        "sesiones_parciales": sorted(k for k, m in meta_ses.items() if m["parcial"]),
        "nota": ("psd_rel_db en dB sobre el piso calibrado de cada sesión; sin margen_db "
                 "(TVWSDataset pone margen_valido=0); snr_est_db es una estimación desde la "
                 "energía del canal, no un SNR medido"),
    }
    with open(os.path.join(salida, "metadata.json"), "w") as fh:
        json.dump(meta, fh, indent=2, ensure_ascii=False)

    for sp in SPLITS:
        e = est[sp]
        print(f"{sp:5s}: {len(e['sesiones'])} sesiones, {e['n_muestras']} capturas, "
              f"{e['slots_validos']} slots válidos, ocupado {e['balance_ocupado']:.1%}")
    parciales = sorted(k for k, m in meta_ses.items() if m["parcial"])
    if parciales:
        print(f"Sesiones PARCIALES (cortadas tras alguna repetición completa; se usan sus "
              f"capturas.csv): {parciales}")
    nombres_meta = {"franjas": f"ubicaciones con ≥{METAS_DATASET_REAL['franjas']} franjas"}
    print("Metas §4: " + ", ".join(f"{nombres_meta.get(k, k)} {m['valor']}/{m['minimo']}"
                                   f"{'' if m['cumple'] else ' (NO)'}"
                                   for k, m in metas.items()))
    print(f"QA: {qa_total} | excluidos por QA: {excluidos} | metadata: {salida}/metadata.json")
    return meta


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("sesiones", nargs="+", help="carpetas de sesión o carpeta padre de sesiones")
    ap.add_argument("--salida", required=True)
    ap.add_argument("--semilla", type=int, default=42)
    ap.add_argument("--proporciones", type=float, nargs=3, default=[0.70, 0.15, 0.15],
                    metavar=("TRAIN", "VAL", "TEST"))
    ap.add_argument("--test_sesiones", nargs="+", default=None, help="sesion_id fijos en test")
    ap.add_argument("--dejar_fuera_localidad", default=None, metavar="ZONA",
                    help="todas las sesiones de ZONA van a test")
    ap.add_argument("--excluir_qa", action="store_true",
                    help="slots con qa != ok -> -1 (salvo etiqueta_revisada)")
    ap.add_argument("--pisos_dir", default=None,
                    help="carpeta donde buscar los pisos si se movieron (sha256 igual al de sesion.json)")
    ap.add_argument("--sobrescribir", action="store_true")
    a = ap.parse_args()
    try:
        construir(a.sesiones, a.salida, a.semilla, dict(zip(SPLITS, a.proporciones)),
                  a.test_sesiones, a.dejar_fuera_localidad, a.excluir_qa, a.pisos_dir, a.sobrescribir)
    except (ValueError, OSError) as e:      # ErrorDataset y ErrorSesion son ValueError
        sys.exit(f"ERROR: {e}")


if __name__ == "__main__":
    main()

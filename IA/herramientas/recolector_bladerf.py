"""
recolector_bladerf.py
=====================
Lógica SIN GUI del recolector de campo para el bladeRF (dataset real v3).
`recolector_app.py` la usa desde la pestaña "Captura bladeRF", "Calibración"
e "Inventario"; acá no se importa tkinter, así que todo se puede probar
headless:

    ~/envs/IA/bin/python -c "import sys; sys.path.insert(0, 'IA/herramientas'); \\
        import recolector_bladerf as rb; print(rb.plan_barrido([27], 1)[:2])"

Qué hace (sin reimplementar el formato: todo pasa por `formato_bladerf.py`):
  - Arma la sesión (`fb.nueva_sesion` con el sha256 del piso), verifica el
    piso contra ella ANTES de capturar (`fb.verificar_piso_sesion`, más
    `lna`/`bias_tee` si el piso los trae), copia el RNF a rnf.csv, corre el
    barrido (19 posiciones VS2 + VS1 en los canales elegidos, N
    repeticiones) con un backend intercambiable, escribe capturas.csv
    después de cada repetición (una sesión cortada queda consistente) y
    llama a `etiquetar_rnf.etiquetar_sesion_bladerf` (importada, no por
    subprocess).
  - Backends:
      bladerf-cli  un script por repetición con
                   `fb.generar_script_bladerf` (SIN VERIFICAR EN HARDWARE)
                   ejecutado con `fb.ejecutar_script_bladerf`. El timestamp
                   de cada captura es el inicio del script de su repetición.
      simulado     escribe cada captura con los internos de
                   `simular_sesion_bladerf.py` (misma ocupación coherente
                   por zona y mismo "equipo" por serie que el simulador),
                   para probar la GUI y el flujo sin hardware.
  - Inventario de sesiones bladeRF contra nucleo.METAS_DATASET_REAL, con
    las mismas definiciones que `construir_dataset.py` (muestras válidas =
    capturas con al menos un slot etiquetado; etiqueta_revisada gana sobre
    etiqueta_rnf; franjas = ubicaciones con >= 3 franjas, meta >= 2).
  - Detección del bladeRF (`lsusb`, `bladeRF-cli -p`) y calibración del
    piso (envuelve `calibrar_piso.calibrar`).
"""

import csv
import datetime as dt
import glob
import os
import shutil
import subprocess
import sys

import numpy as np

HERRAMIENTAS_DIR = os.path.dirname(os.path.abspath(__file__))
IA_DIR = os.path.dirname(HERRAMIENTAS_DIR)
for _p in (HERRAMIENTAS_DIR, IA_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from nucleo import (  # noqa: E402
    POSICIONES_VS2, CANALES_TVWS_PE, MUESTRAS_VS1, MUESTRAS_VS2, GEOMETRIA_VS1,
    GEOMETRIA_VS2, BW_RF_RX2_HZ_DEFECTO, METAS_DATASET_REAL, centro_canal_mhz,
    franja_horaria, iq_a_psd_rel_db, frecuencias_bins_mhz,
)
import formato_bladerf as fb  # noqa: E402
from etiquetar_rnf import cargar_rnf, etiquetar_sesion_bladerf  # noqa: E402

# Raíz de datos del bladeRF: sesiones_bladerf/, pisos/ y cargas_50ohm/ bajo una
# misma carpeta, así las rutas relativas sesión -> piso de sesion.json no se
# rompen al mover la raíz entera. Fuera del repo por defecto (I/Q crudo).
DATOS_BLADERF_DIR = os.environ.get(
    "TVWS_DATOS_BLADERF_DIR",
    os.path.join(os.environ.get("TVWS_CAPTURAS_DIR", os.path.expanduser("~/tvws_capturas")), "bladerf"))
BACKENDS = ("bladerf-cli", "simulado")
USB_ID_BLADERF2 = "2cf0:5250"       # bladeRF 2.0 micro (Nuand)


def rutas_datos(raiz: str = None) -> dict:
    raiz = os.path.abspath(raiz or DATOS_BLADERF_DIR)
    return {"raiz": raiz, "sesiones": os.path.join(raiz, "sesiones_bladerf"),
            "pisos": os.path.join(raiz, "pisos"), "cargas": os.path.join(raiz, "cargas_50ohm")}


# ─────────────────────────────────────────────────────────────────────────────
# HARDWARE
# ─────────────────────────────────────────────────────────────────────────────

def bladerf_presente() -> bool:
    try:
        salida = subprocess.run(["lsusb"], capture_output=True, text=True, timeout=5).stdout
        return USB_ID_BLADERF2 in salida
    except Exception:
        return False


def probar_bladerf(timeout: float = 10.0) -> str:
    """Salida de `bladeRF-cli -p` (lista los equipos y sus números de serie)."""
    try:
        r = subprocess.run(["bladeRF-cli", "-p"], capture_output=True, text=True, timeout=timeout)
        return (r.stdout + r.stderr).strip() or f"(sin salida, código {r.returncode})"
    except subprocess.TimeoutExpired:
        return "bladeRF-cli -p no terminó dentro del timeout."
    except FileNotFoundError:
        return "bladeRF-cli no está instalado (paquete bladerf / libbladerf)."


# ─────────────────────────────────────────────────────────────────────────────
# PISOS
# ─────────────────────────────────────────────────────────────────────────────

def _opcional_bool(p: dict, k: str):
    return bool(p[k]) if k in p else None


def listar_pisos(dir_pisos: str) -> list:
    """Todos los pisos legibles de la carpeta (los ilegibles vuelven con 'error')."""
    out = []
    for ruta in sorted(glob.glob(os.path.join(dir_pisos, "piso_rx2_*.npz"))):
        try:
            p = fb.cargar_piso(ruta)
            out.append({"ruta": p["ruta"], "nombre": os.path.basename(ruta), "serie": p["serie"],
                        "ganancia_db": p["ganancia_db"], "bw_rf_hz": p["bw_rf_hz"],
                        "fs_hz": p["fs_hz"], "sha256": p["sha256"],
                        "lna": _opcional_bool(p, "lna"), "bias_tee": _opcional_bool(p, "bias_tee"),
                        "forzado": bool(p.get("forzado", False)),
                        "fecha": str(p.get("fecha", "")), "error": None})
        except Exception as e:      # noqa: BLE001 - se muestra en la GUI
            out.append({"ruta": os.path.abspath(ruta), "nombre": os.path.basename(ruta), "error": str(e)})
    return out


def pisos_compatibles(dir_pisos: str, serie: str, ganancia_db: float,
                      bw_rf_hz: float = BW_RF_RX2_HZ_DEFECTO, lna: bool = None,
                      bias_tee: bool = None, incluir_forzados: bool = False) -> list:
    """
    Pisos de `dir_pisos` que sirven para una sesión con esos parámetros. Un
    piso sin campo lna/bias_tee (p. ej. el provisorio de la Fase A) se
    acepta, con aviso en `aviso`. Los pisos escritos con
    `calibrar_piso.py --forzar` (forzado=True: saturación o deriva) se
    excluyen salvo incluir_forzados=True, y entonces vuelven marcados.
    """
    out = []
    for p in listar_pisos(dir_pisos):
        if not p["error"] and p["forzado"] and not incluir_forzados:
            continue
        if p["error"] or p["serie"] != serie or abs(p["ganancia_db"] - float(ganancia_db)) > 1e-6 \
                or abs(p["bw_rf_hz"] - float(bw_rf_hz)) > 0.5:
            continue
        if (lna is not None and p["lna"] is not None and p["lna"] != lna) or \
                (bias_tee is not None and p["bias_tee"] is not None and p["bias_tee"] != bias_tee):
            continue
        faltan = [k for k in ("lna", "bias_tee") if p[k] is None]
        p["aviso"] = (f"el piso no registra {'/'.join(faltan)}: confirmar que se midió con la misma "
                      f"cadena" if faltan else "")
        if p["forzado"]:
            p["aviso"] = ("FORZADO (calibración rechazada: saturación o deriva). " + p["aviso"]).strip()
        out.append(p)
    return out


def verificar_cadena_piso(piso: dict, sesion: dict) -> None:
    """lna/bias_tee del piso (si los trae) contra la sesión. Complementa fb.verificar_piso_sesion."""
    for k in ("lna", "bias_tee"):
        if k in piso and bool(piso[k]) != bool(sesion[k]):
            raise fb.ErrorSesion(f"el piso {piso['ruta']} se midió con {k}={bool(piso[k])} y la "
                                 f"sesión tiene {k}={sesion[k]}: el piso no corresponde a esta cadena")


# ─────────────────────────────────────────────────────────────────────────────
# PLAN Y BACKENDS
# ─────────────────────────────────────────────────────────────────────────────

def plan_barrido(canales_vs1: list, repeticiones: int = 1, incluir_vs2: bool = True) -> list:
    """Capturas de la sesión en orden: por repetición, las 19 VS2 y luego VS1 en cada canal."""
    malos = [c for c in canales_vs1 if c not in CANALES_TVWS_PE]
    if malos:
        raise ValueError(f"canales VS1 fuera de 14-51: {malos}")
    if repeticiones < 1:
        raise ValueError("repeticiones debe ser >= 1")
    base = []
    if incluir_vs2:
        base += [{"geometria": GEOMETRIA_VS2, "k": k, "canal": None, "n_muestras": MUESTRAS_VS2,
                  "f_lo_hz": POSICIONES_VS2[k]["centro_mhz"] * 1e6} for k in range(len(POSICIONES_VS2))]
    base += [{"geometria": GEOMETRIA_VS1, "k": None, "canal": int(c), "n_muestras": MUESTRAS_VS1,
              "f_lo_hz": centro_canal_mhz(int(c)) * 1e6} for c in canales_vs1]
    if not base:
        raise ValueError("plan vacío: sin VS2 ni canales VS1")
    plan, idx = [], 0
    for rep in range(repeticiones):
        for b in base:
            plan.append({**b, "repeticion": rep, "indice": idx,
                         "archivo": os.path.join("iq", fb.nombre_captura(idx, b["geometria"], k=b["k"],
                                                                         canal=b["canal"]))})
            idx += 1
    return plan


class BackendBladerfCli:
    """Captura real con bladeRF-cli (script de formato_bladerf, SIN VERIFICAR EN HARDWARE)."""
    nombre = "bladerf-cli"
    simulado = False

    def __init__(self, dry_run: bool = False):
        self.dry_run = dry_run

    def preparar(self, sesion: dict, dir_sesion: str) -> None:
        pass

    def capturar(self, dir_sesion: str, items: list, sesion: dict) -> list:
        caps = [{"ruta": os.path.abspath(os.path.join(dir_sesion, it["archivo"])),
                 "f_lo_hz": it["f_lo_hz"], "n_muestras": it["n_muestras"]} for it in items]
        script = fb.generar_script_bladerf(caps, sesion["ganancia_db"], bw_rf_hz=sesion["bw_rf_hz"],
                                           descarte=sesion["descarte_muestras"],
                                           bias_tee=sesion["bias_tee"])
        ts = dt.datetime.now().isoformat(timespec="milliseconds")
        rep = items[0]["repeticion"]
        rc = fb.ejecutar_script_bladerf(script, os.path.join(dir_sesion, f"captura_rep{rep:02d}.bladerf"),
                                        serie=sesion["serie_bladerf"], dry_run=self.dry_run)
        if self.dry_run:
            raise RuntimeError("dry-run: el script se imprimió pero no hay capturas")
        if rc != 0:
            raise RuntimeError(f"bladeRF-cli terminó con código {rc} (repetición {rep})")
        for c, it in zip(caps, items):
            esperado = 4 * (it["n_muestras"] + sesion["descarte_muestras"])
            if not os.path.isfile(c["ruta"]) or os.path.getsize(c["ruta"]) != esperado:
                raise RuntimeError(f"{c['ruta']}: falta o no tiene {esperado} bytes")
        return [ts] * len(items)


class BackendSimulado:
    """Capturas simuladas con los internos de simular_sesion_bladerf (mismo layout que las reales)."""
    nombre = "simulado"
    simulado = True

    def __init__(self, semilla: int = 0, ocupacion: float = 0.4, snr_min: float = 6.0,
                 snr_max: float = 35.0, prob_ntsc: float = 0.0, ambiente_max_db: float = 1.0):
        import simular_sesion_bladerf as sim
        self.sim = sim
        self.kw = dict(semilla=semilla, ocupacion=ocupacion, snr_min=snr_min, snr_max=snr_max,
                       prob_ntsc=prob_ntsc)
        self.ambiente_max_db = ambiente_max_db
        self._estado = None

    def ocupacion(self, zona: str) -> tuple:
        k = self.kw
        return self.sim.ocupacion_zona(zona, k["semilla"], k["ocupacion"], k["snr_min"],
                                       k["snr_max"], k["prob_ntsc"])

    def escribir_rnf_verdad(self, ruta: str, zona: str) -> str:
        """RNF (canal,estado) igual a la ocupación simulada de la zona; para pruebas sin RNF real."""
        estado, _, _ = self.ocupacion(zona)
        os.makedirs(os.path.dirname(os.path.abspath(ruta)), exist_ok=True)
        with open(ruta, "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["canal", "estado"])
            for c in CANALES_TVWS_PE:
                w.writerow([c, "autorizada vigente" if estado[c] else "disponible"])
        return ruta

    def preparar(self, sesion: dict, dir_sesion: str) -> None:
        sim, zona = self.sim, sesion["zona"]
        estado, snr, tipo = self.ocupacion(zona)
        rng = np.random.default_rng(sim._semilla_texto("recolector", zona, sesion["fecha"],
                                                       sesion["hora"], self.kw["semilla"]))
        self._estado = {"estado": estado, "snr": snr, "tipo": tipo, "rng": rng,
                        "equipo": sim.equipo_de_serie(sesion["serie_bladerf"]),
                        "formas": sim._semilla_texto("formas", zona, self.kw["semilla"]),
                        "ambiente_db": float(rng.uniform(0, self.ambiente_max_db))}

    def capturar(self, dir_sesion: str, items: list, sesion: dict) -> list:
        e, ts = self._estado, []
        if e is None:
            raise RuntimeError("BackendSimulado.capturar sin preparar()")
        for it in items:
            iq = self.sim._simular_iq(it["f_lo_hz"], it["n_muestras"], e["estado"], e["snr"], e["tipo"],
                                      e["equipo"], e["rng"], e["formas"], e["ambiente_db"],
                                      sesion["descarte_muestras"], self.sim.RUIDO_RMS_LSB)
            fb.escribir_sc16(os.path.join(dir_sesion, it["archivo"]), iq)
            ts.append(dt.datetime.now().isoformat(timespec="milliseconds"))
        return ts


def crear_backend(nombre: str, **kw):
    if nombre == "bladerf-cli":
        return BackendBladerfCli(**kw)
    if nombre == "simulado":
        return BackendSimulado(**kw)
    raise ValueError(f"backend desconocido {nombre!r}; opciones {BACKENDS}")


# ─────────────────────────────────────────────────────────────────────────────
# SESIÓN
# ─────────────────────────────────────────────────────────────────────────────

def armar_sesion(dir_sesiones: str, zona: str, distrito: str, fecha: str, hora: str, serie: str,
                 ganancia_db: float, ruta_piso: str, bw_rf_hz: float = BW_RF_RX2_HZ_DEFECTO,
                 lna: bool = True, bias_tee: bool = True, backend_nombre: str = "bladerf-cli") -> tuple:
    """
    (dir_sesion, sesion dict, piso dict), con el piso ya verificado. No
    escribe nada. Falla si la carpeta de sesión ya tiene sesion.json.
    """
    dir_sesion = os.path.join(os.path.abspath(dir_sesiones), fb.nombre_dir_sesion(fecha, zona, hora))
    if os.path.exists(dir_sesion):
        raise fb.ErrorSesion(f"{dir_sesion} ya existe (con o sin sesion.json); cambiar la hora o la "
                             "zona, o revisar/mover esa carpeta a mano (no se sobrescribe ni se mezcla)")
    piso = fb.cargar_piso(ruta_piso)
    ruta_rel = os.path.relpath(piso["ruta"], dir_sesion)
    s = fb.nueva_sesion(zona, distrito, fecha, hora, serie, ganancia_db, ruta_rel, piso["sha256"],
                        bw_rf_hz=bw_rf_hz, lna=lna, bias_tee=bias_tee,
                        backend=backend_nombre, simulada=backend_nombre == "simulado",
                        creada_por="recolector_app")
    fb.verificar_piso_sesion(piso, s, dir_sesion)
    verificar_cadena_piso(piso, s)
    return dir_sesion, s, piso


def correr_sesion_bladerf(dir_sesiones: str, zona: str, distrito: str, fecha: str, hora: str,
                          serie: str, ganancia_db: float, ruta_piso: str, ruta_rnf: str,
                          canales_vs1: list, repeticiones: int, backend,
                          bw_rf_hz: float = BW_RF_RX2_HZ_DEFECTO, lna: bool = True,
                          bias_tee: bool = True, incluir_vs2: bool = True, etiquetar: bool = True,
                          progreso=None) -> dict:
    """
    Sesión completa: verifica piso y RNF, captura, escribe el formato de
    formato_bladerf, etiqueta y devuelve el resumen de QA.
    `progreso(hechas, total, texto)` se llama desde este hilo.
    """
    def avisar(h, t, txt):
        if progreso:
            progreso(h, t, txt)

    dir_sesion, s, piso = armar_sesion(dir_sesiones, zona, distrito, fecha, hora, serie, ganancia_db,
                                       ruta_piso, bw_rf_hz, lna, bias_tee, backend.nombre)
    etiquetas_rnf = cargar_rnf(ruta_rnf)
    if not etiquetas_rnf:
        raise fb.ErrorSesion(f"{ruta_rnf}: el RNF no tiene ningún canal con estado reconocido")
    plan = plan_barrido(canales_vs1, repeticiones, incluir_vs2)

    os.makedirs(os.path.join(dir_sesion, "iq"))     # armar_sesion ya exigió que no exista
    shutil.copyfile(ruta_rnf, os.path.join(dir_sesion, "rnf.csv"))
    fb.escribir_sesion(dir_sesion, s)

    filas, total, error_corte = [], len(plan), None
    try:
        backend.preparar(s, dir_sesion)
        for rep in range(repeticiones):
            items = [p for p in plan if p["repeticion"] == rep]
            avisar(len(filas), total, f"repetición {rep + 1}/{repeticiones} ({len(items)} capturas)")
            ts = backend.capturar(dir_sesion, items, s)
            for it, t in zip(items, ts):
                filas.append({"archivo": it["archivo"], "geometria": fb.NOMBRE_GEOMETRIA[it["geometria"]],
                              "f_lo_hz": int(round(it["f_lo_hz"])), "n_muestras": it["n_muestras"],
                              "timestamp": t, "repeticion": rep})
            fb.escribir_capturas_csv(dir_sesion, filas)   # sesión consistente aunque se corte después
            avisar(len(filas), total, f"repetición {rep + 1}/{repeticiones} lista")
    except BaseException as e:
        # Sin ninguna repetición completa no queda una sesión válida: se borra la
        # carpeta entera (la creó esta corrida; armar_sesion exigió que no existiera).
        if not filas:
            shutil.rmtree(dir_sesion, ignore_errors=True)
            raise
        # Con >= 1 repetición completa capturas.csv es consistente: se borran los
        # .sc16 de la repetición cortada, se marca parcial y se etiqueta igual.
        listados = {os.path.normpath(f["archivo"]) for f in filas}
        for ruta in glob.glob(os.path.join(dir_sesion, "iq", "*")):
            if os.path.normpath(os.path.relpath(ruta, dir_sesion)) not in listados:
                os.remove(ruta)
        s = {**s, "parcial": True, "corte": f"{type(e).__name__}: {e}",
             "repeticiones_completas": int(max(f["repeticion"] for f in filas)) + 1,
             "repeticiones_planificadas": int(repeticiones)}
        fb.escribir_sesion(dir_sesion, s)
        error_corte = s["corte"]
        avisar(len(filas), total, f"CORTADA tras {s['repeticiones_completas']} repetición(es): {error_corte}")
        if not isinstance(e, Exception):
            # Ctrl-C / salida: capturas.csv ya es consistente, así que se etiqueta
            # igual (lee solo lo listado) y después se propaga la interrupción. Si
            # el etiquetado falla, la sesión queda parcial sin etiquetas.csv y se
            # puede etiquetar luego con etiquetar_rnf.py --sesion-bladerf.
            try:
                etiquetar_sesion_bladerf(dir_sesion)
            except Exception as e2:      # noqa: BLE001
                print(f"ADVERTENCIA: no se pudo etiquetar la sesión parcial {dir_sesion}: {e2}")
            raise

    fb.cargar_capturas(dir_sesion, s)                  # valida tamaños y geometrías de lo escrito
    resumen = {"dir_sesion": dir_sesion, "n_capturas": len(filas), "backend": backend.nombre,
               "piso": piso["ruta"], "piso_sha256": piso["sha256"], "qa": None,
               "parcial": error_corte is not None, "error_corte": error_corte}
    if etiquetar:
        avisar(total, total, "etiquetando contra el RNF")
        etiquetar_sesion_bladerf(dir_sesion)
        resumen.update(resumen_qa(dir_sesion))
    return resumen


def leer_etiquetas_csv(dir_sesion: str) -> list:
    ruta = os.path.join(dir_sesion, "etiquetas.csv")
    if not os.path.isfile(ruta):
        return []
    with open(ruta, newline="") as fh:
        return list(csv.DictReader(fh))


def _etiqueta_final(fila: dict) -> int:
    rev = (fila.get("etiqueta_revisada") or "").strip()
    return int(rev) if rev != "" else int(fila["etiqueta_rnf"])


def resumen_qa(dir_sesion: str) -> dict:
    """Conteo de QA de etiquetas.csv y canales en desacuerdo RNF vs energía."""
    filas = leer_etiquetas_csv(dir_sesion)
    qa, desacuerdos = {}, {}
    for f in filas:
        qa[f["qa"]] = qa.get(f["qa"], 0) + 1
        if f["qa"] in ("autorizado_sin_energia", "energia_sin_autorizacion"):
            desacuerdos.setdefault(int(f["canal"]), set()).add(f["qa"])
    return {"qa": qa, "n_filas": len(filas),
            "desacuerdos": {c: sorted(v) for c, v in sorted(desacuerdos.items())}}


def texto_resumen_qa(r: dict) -> str:
    lineas = [f"Sesión {r['dir_sesion']}", f"  {r['n_capturas']} capturas ({r['backend']}), "
              f"piso {os.path.basename(r['piso'])} sha256 {r['piso_sha256'][:12]}…"]
    if r.get("parcial"):
        lineas.append(f"  SESIÓN PARCIAL (marcada en sesion.json): se cortó con {r['error_corte']}; "
                      "se etiquetaron las repeticiones completas")
    if r.get("qa") is not None:
        lineas.append(f"  QA por slot: {r['qa']}")
        for c, v in r["desacuerdos"].items():
            lineas.append(f"  REVISAR canal {c}: {', '.join(v)} (la etiqueta RNF se mantiene)")
        if not r["desacuerdos"]:
            lineas.append("  Sin desacuerdos RNF vs energía.")
    return "\n".join(lineas)


def psd_captura(dir_sesion: str, indice: int = -1) -> dict:
    """PSD sobre el piso (iq_a_psd_rel_db) de una captura de la sesión (por defecto la última)."""
    s = fb.cargar_sesion(dir_sesion)
    piso = fb.resolver_piso_sesion(dir_sesion, s)
    caps = fb.cargar_capturas(dir_sesion, s)
    c = caps[indice]
    psd = iq_a_psd_rel_db(fb.leer_captura(c, s), piso["piso_db"])
    f_off = frecuencias_bins_mhz()
    return {"f_mhz": c["f_lo_hz"] / 1e6 + f_off, "f_offset_mhz": f_off, "psd_rel_db": psd,
            "archivo": c["archivo"], "geometria": c["geometria_nombre"], "f_lo_mhz": c["f_lo_hz"] / 1e6}


# ─────────────────────────────────────────────────────────────────────────────
# INVENTARIO
# ─────────────────────────────────────────────────────────────────────────────

def inventario_bladerf(dir_sesiones: str) -> dict:
    """
    {filas: [...por sesión], valores: {...}, metas: {...}} con las métricas
    de nucleo.METAS_DATASET_REAL (mismas definiciones que construir_dataset).
    """
    filas = []
    tot = {"muestras_validas": 0, "slots": 0, "ocupados": 0}
    zonas, canales, franjas_por_zona = set(), set(), {}
    dirs = sorted(d for d in glob.glob(os.path.join(dir_sesiones, "*"))
                  if os.path.isfile(os.path.join(d, "sesion.json")))
    for d in dirs:
        fila = {"carpeta": os.path.basename(d), "error": ""}
        try:
            s = fb.cargar_sesion(d)
        except Exception as e:      # noqa: BLE001
            fila["error"] = str(e)
            filas.append(fila)
            continue
        et = leer_etiquetas_csv(d)
        validas, slots, ocup, can = set(), 0, 0, set()
        for f in et:
            e = _etiqueta_final(f)
            if e >= 0:
                validas.add(f["archivo"])
                slots += 1
                ocup += int(e == 1)
                can.add(int(f["canal"]))
        n_cap = 0
        if os.path.isfile(os.path.join(d, "capturas.csv")):
            with open(os.path.join(d, "capturas.csv"), newline="") as fh:
                n_cap = sum(1 for _ in csv.DictReader(fh))
        fr = franja_horaria(s["hora"])
        fila.update({"zona": s["zona"], "fecha": s["fecha"], "hora": s["hora"], "franja": fr,
                     "serie": s["serie_bladerf"], "ganancia_db": s["ganancia_db"],
                     "simulada": bool(s.get("simulada", False)), "parcial": bool(s.get("parcial", False)),
                     "n_capturas": n_cap,
                     "muestras_validas": len(validas), "slots": slots, "ocupados": ocup,
                     "etiquetada": bool(et)})
        filas.append(fila)
        tot["muestras_validas"] += len(validas)
        tot["slots"] += slots
        tot["ocupados"] += ocup
        if et:
            zonas.add(s["zona"])
            franjas_por_zona.setdefault(s["zona"], set())
            if fr != "fuera_de_franja":
                franjas_por_zona[s["zona"]].add(fr)
            canales |= can
    valores = {"muestras_validas": tot["muestras_validas"],
               "fraccion_ocupados": round(tot["ocupados"] / max(tot["slots"], 1), 4),
               "ubicaciones": len(zonas), "canales": len(canales)}
    metas = {k: {"valor": valores[k], "minimo": METAS_DATASET_REAL[k],
                 "cumple": valores[k] >= METAS_DATASET_REAL[k]}
             for k in METAS_DATASET_REAL if k != "franjas"}
    # Igual que construir_dataset.py: >= N franjas en >= M ubicaciones (no franjas en total)
    zonas_ok = sorted(z for z, f in franjas_por_zona.items() if len(f) >= METAS_DATASET_REAL["franjas"])
    metas["franjas"] = {"valor": len(zonas_ok), "minimo": METAS_DATASET_REAL["ubicaciones"],
                        "franjas_minimas_por_ubicacion": METAS_DATASET_REAL["franjas"],
                        "ubicaciones_que_cumplen": zonas_ok,
                        "cumple": len(zonas_ok) >= METAS_DATASET_REAL["ubicaciones"]}
    valores["franjas"] = len(zonas_ok)
    return {"filas": filas, "valores": valores, "metas": metas,
            "franjas_por_ubicacion": {z: sorted(f) for z, f in sorted(franjas_por_zona.items())},
            "hay_simuladas": any(f.get("simulada") for f in filas),
            "parciales": [f["carpeta"] for f in filas if f.get("parcial")]}


# ─────────────────────────────────────────────────────────────────────────────
# CALIBRACIÓN
# ─────────────────────────────────────────────────────────────────────────────

def calibrar_pisos(raiz: str, serie: str, ganancias: list, backend_nombre: str,
                   bw_rf_hz: float = BW_RF_RX2_HZ_DEFECTO, lna: bool = True, bias_tee: bool = True,
                   n_por_lo: int = None, lo_mhz=None, sobrescribir: bool = False,
                   forzar: bool = False, progreso=None) -> tuple:
    """calibrar_piso capturar + procesar para cada ganancia. Devuelve (resúmenes, texto)."""
    import calibrar_piso as cp
    r = rutas_datos(raiz)
    kw = {"bw_rf_hz": bw_rf_hz, "lna": lna, "bias_tee": bias_tee, "forzar": forzar}
    if n_por_lo:
        kw["n_por_lo"] = int(n_por_lo)
    if lo_mhz:
        kw["lo_mhz"] = list(lo_mhz)
    res = cp.calibrar(r["cargas"], r["pisos"], serie, list(ganancias), backend=backend_nombre,
                      sobrescribir=sobrescribir, progreso=progreso, **kw)
    return res, "\n\n".join(cp.texto_resumen(x) for x in res)

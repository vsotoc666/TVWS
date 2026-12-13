"""
formato_bladerf.py
==================
Formato en disco de las sesiones de captura reales con el bladeRF (dataset
real v3) y utilidades compartidas por `simular_sesion_bladerf.py`,
`etiquetar_rnf.py --sesion-bladerf` y `construir_dataset.py`.

Estructura de una sesión:

    sesiones_bladerf/<fecha>_<zona>_<HHMM>/
      sesion.json    metadatos fijos de la sesión (ver validar_sesion)
      rnf.csv        copia del RNF de ese día (canal,estado; etiquetar_rnf.py)
      capturas.csv   archivo,geometria,f_lo_hz,n_muestras,timestamp,repeticion
      iq/cap_000123_VS2_k07.sc16 ...
      etiquetas.csv  lo escribe etiquetar_rnf.py --sesion-bladerf

Muestras: SC16 Q11 crudo, el formato que escribe `bladeRF-cli rx config
format=bin` con un solo canal: int16 little-endian intercalado I,Q, sin
cabecera, 2048 = escala completa (nucleo.ESCALA_SC16). Cada archivo lleva
`descarte_muestras` (sesion.json) muestras iniciales de transitorio, que se
recortan al leer, seguidas de exactamente `n_muestras` útiles.

Archivo de piso: `pisos/piso_rx2_<serie>_g<G>.npz` con al menos piso_db
(384,), ganancia_db, fs_hz, bw_rf_hz y serie. El lector tolera campos extra
(la Fase B, `calibrar_piso.py`, agregará más).

Ninguna función de este módulo necesita hardware, salvo
`ejecutar_script_bladerf(..., dry_run=False)`.
"""

import csv
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

import numpy as np

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from nucleo import (  # noqa: E402
    ESCALA_SC16, CANAL_RX_SENSADO, BW_RF_RX2_HZ_DEFECTO, DESCARTE_INICIAL_MUESTRAS,
    TOLERANCIA_LO_HZ, FS_SENSADO_HZ, PSD_LENGTH, MUESTRAS_VS1, MUESTRAS_VS2,
    GEOMETRIA_VS1, GEOMETRIA_VS2, POSICIONES_VS2, NOMBRES_GEOMETRIA, geometria_de_lo,
)

VERSION_SESION = "v3-bladerf-1"
NOMBRE_GEOMETRIA = NOMBRES_GEOMETRIA
GEOMETRIA_POR_NOMBRE = {v: k for k, v in NOMBRE_GEOMETRIA.items()}
COLUMNAS_CAPTURAS = ["archivo", "geometria", "f_lo_hz", "n_muestras", "timestamp", "repeticion"]
CAMPOS_SESION = {
    "zona": str, "distrito": str, "fecha": str, "hora": str, "serie_bladerf": str,
    "canal_rx": int, "ganancia_db": (int, float), "agc": bool, "fs_hz": (int, float),
    "bw_rf_hz": (int, float), "lna": bool, "bias_tee": bool, "descarte_muestras": int,
    "piso": dict,
}
CAMPOS_PISO = ("piso_db", "ganancia_db", "fs_hz", "bw_rf_hz", "serie")


class ErrorSesion(ValueError):
    """Sesión, captura o piso que no cumple el formato v3 del bladeRF."""


ETIQUETAS_VALIDAS = {"1": 1, "0": 0, "-1": -1}


def validar_etiqueta(valor, donde: str, permitir_vacia: bool = False):
    """
    Valida una etiqueta de etiquetas.csv (etiqueta_rnf o etiqueta_revisada):
    tras strip tiene que ser exactamente "1", "0" o "-1". Vacía -> None si
    `permitir_vacia`, si no error. Cualquier otra cosa ("2", "x", "1.0")
    levanta ErrorSesion con `donde` (archivo/slot/columna) y el valor.
    Único validador: lo usan etiquetar_rnf.py y construir_dataset.py.
    """
    v = "" if valor is None else str(valor).strip()
    if v == "" and permitir_vacia:
        return None
    if v not in ETIQUETAS_VALIDAS:
        raise ErrorSesion(f"{donde}: etiqueta inválida {valor!r} (se admite 1, 0 o -1"
                          f"{' o vacío' if permitir_vacia else ''})")
    return ETIQUETAS_VALIDAS[v]


# ─────────────────────────────────────────────────────────────────────────────
# SC16 Q11
# ─────────────────────────────────────────────────────────────────────────────

def cuantizar_sc16(iq: np.ndarray) -> tuple:
    """
    Complejo en unidades de escala completa (1.0 = 2048 LSB) -> int16
    intercalado (2N,), redondeado y saturado a -2048..2047 como el ADC de 12
    bits. Returns: (int16 (2N,), n_muestras_saturadas).
    """
    iq = np.asarray(iq)
    x = np.empty(2 * len(iq), dtype=np.float64)
    x[0::2] = np.real(iq) * ESCALA_SC16
    x[1::2] = np.imag(iq) * ESCALA_SC16
    x = np.rint(x)
    sat = (x > ESCALA_SC16 - 1) | (x < -ESCALA_SC16)
    n_sat = int(np.count_nonzero(sat[0::2] | sat[1::2]))
    np.clip(x, -ESCALA_SC16, ESCALA_SC16 - 1, out=x)
    return x.astype("<i2"), n_sat


def escribir_sc16(ruta: str, iq: np.ndarray) -> int:
    """Escribe un .sc16 (sin cabecera). `iq` complejo a escala completa 1.0. Devuelve las muestras saturadas."""
    crudo, n_sat = cuantizar_sc16(iq)
    os.makedirs(os.path.dirname(os.path.abspath(ruta)), exist_ok=True)
    crudo.tofile(ruta)
    return n_sat


def leer_sc16(ruta: str, descarte: int = 0, n_esperado: int = None) -> np.ndarray:
    """
    Lee un .sc16 -> complejo (complex128) a escala completa 1.0, sin las
    `descarte` muestras iniciales. Si `n_esperado` se da, exige que queden
    exactamente esas muestras útiles.
    """
    tam = os.path.getsize(ruta)
    if tam % 4 != 0:
        raise ErrorSesion(f"{ruta}: {tam} bytes no es múltiplo de 4 (SC16 = 2×int16 por muestra)")
    crudo = np.fromfile(ruta, dtype="<i2")
    n_total = len(crudo) // 2
    if descarte < 0 or descarte >= n_total:
        raise ErrorSesion(f"{ruta}: descarte {descarte} inválido para {n_total} muestras")
    n_util = n_total - descarte
    if n_esperado is not None and n_util != n_esperado:
        raise ErrorSesion(f"{ruta}: {n_util} muestras útiles tras descartar {descarte}, "
                          f"se esperaban {n_esperado} (archivo de {n_total} muestras)")
    c = crudo[2 * descarte:].astype(np.float64) / ESCALA_SC16
    return c[0::2] + 1j * c[1::2]


# ─────────────────────────────────────────────────────────────────────────────
# GEOMETRÍA DE UNA CAPTURA
# ─────────────────────────────────────────────────────────────────────────────

def clasificar_geometria(f_lo_hz: float, n_muestras: int) -> dict:
    """
    Reconoce la geometría del modelo a partir del LO y la longitud.

    VS2: LO en una de las 19 POSICIONES_VS2 y n == MUESTRAS_VS2.
    VS1: LO en el centro de un canal 14-51 y n == MUESTRAS_VS1.
    Tolerancia del LO: nucleo.TOLERANCIA_LO_HZ. Cualquier otra combinación
    se rechaza con ErrorSesion (el modelo no conoce otras geometrías).

    Returns: {geometria, nombre ("VS2"|"VS1"), k (posición VS2 o None), canal (VS1 o None)}
    """
    f_lo_hz = float(f_lo_hz)
    try:
        g = geometria_de_lo(f_lo_hz / 1e6, TOLERANCIA_LO_HZ)
    except ValueError as e:
        raise ErrorSesion(str(e)) from None
    if g["geometria"] == GEOMETRIA_VS2 and int(n_muestras) != MUESTRAS_VS2:
        raise ErrorSesion(
            f"LO {f_lo_hz / 1e6:.6f} MHz es la posición VS2 k={g['k']}, pero la captura tiene "
            f"{n_muestras} muestras útiles (VS2 requiere {MUESTRAS_VS2})")
    if g["geometria"] == GEOMETRIA_VS1 and int(n_muestras) != MUESTRAS_VS1:
        raise ErrorSesion(
            f"LO {f_lo_hz / 1e6:.6f} MHz es el centro del canal {g['canal']} (VS1), pero la "
            f"captura tiene {n_muestras} muestras útiles (VS1 requiere {MUESTRAS_VS1})")
    return g


def nombre_captura(indice: int, geometria: int, k: int = None, canal: int = None) -> str:
    """cap_000123_VS2_k07.sc16 / cap_000124_VS1_c27.sc16"""
    if geometria == GEOMETRIA_VS2:
        return f"cap_{indice:06d}_VS2_k{k:02d}.sc16"
    return f"cap_{indice:06d}_VS1_c{canal:02d}.sc16"


# ─────────────────────────────────────────────────────────────────────────────
# SESIÓN Y CAPTURAS
# ─────────────────────────────────────────────────────────────────────────────

def validar_sesion(s: dict, origen: str = "sesion.json") -> dict:
    """Valida los campos de sesion.json; levanta ErrorSesion con el problema concreto."""
    faltan = [k for k in CAMPOS_SESION if k not in s]
    if faltan:
        raise ErrorSesion(f"{origen}: faltan campos {faltan}")
    for k, tipo in CAMPOS_SESION.items():
        v = s[k]
        if tipo is not bool and isinstance(v, bool):
            raise ErrorSesion(f"{origen}: '{k}' debe ser {tipo}, no bool")
        if not isinstance(v, tipo):
            raise ErrorSesion(f"{origen}: '{k}' debe ser {tipo}, es {type(v).__name__}")
    if not re.fullmatch(r"\d{2}:\d{2}", s["hora"]) or not (
            0 <= int(s["hora"][:2]) <= 23 and 0 <= int(s["hora"][3:]) <= 59):
        raise ErrorSesion(f"{origen}: 'hora' debe ser \"HH:MM\" (00:00-23:59), es {s['hora']!r}")
    try:
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", s["fecha"]):
            raise ValueError
        dt.date.fromisoformat(s["fecha"])
    except ValueError:
        raise ErrorSesion(f"{origen}: 'fecha' debe ser una fecha \"AAAA-MM-DD\" válida, "
                          f"es {s['fecha']!r}") from None
    if s["canal_rx"] != CANAL_RX_SENSADO:
        raise ErrorSesion(f"{origen}: canal_rx={s['canal_rx']}, el sensado usa RX{CANAL_RX_SENSADO}")
    if s["agc"]:
        raise ErrorSesion(f"{origen}: agc=true; el piso calibrado exige ganancia fija (AGC apagado)")
    if abs(float(s["fs_hz"]) - FS_SENSADO_HZ) > 0.5:
        raise ErrorSesion(f"{origen}: fs_hz={s['fs_hz']}, el modelo v3 requiere {FS_SENSADO_HZ:.0f}")
    if s["descarte_muestras"] < 0:
        raise ErrorSesion(f"{origen}: descarte_muestras negativo")
    if not {"ruta", "sha256"} <= set(s["piso"]):
        raise ErrorSesion(f"{origen}: 'piso' debe tener 'ruta' y 'sha256'")
    return s


def cargar_sesion(dir_sesion: str) -> dict:
    ruta = os.path.join(dir_sesion, "sesion.json")
    if not os.path.isfile(ruta):
        raise ErrorSesion(f"{dir_sesion}: no tiene sesion.json")
    try:
        with open(ruta) as fh:
            s = json.load(fh)
    except json.JSONDecodeError as e:
        raise ErrorSesion(f"{ruta}: JSON inválido ({e})") from None
    if not isinstance(s, dict):
        raise ErrorSesion(f"{ruta}: se esperaba un objeto JSON")
    return validar_sesion(s, ruta)


def escribir_sesion(dir_sesion: str, s: dict) -> None:
    validar_sesion(s, os.path.join(dir_sesion, "sesion.json"))
    os.makedirs(dir_sesion, exist_ok=True)
    with open(os.path.join(dir_sesion, "sesion.json"), "w") as fh:
        json.dump(s, fh, indent=2, ensure_ascii=False)


def nueva_sesion(zona: str, distrito: str, fecha: str, hora: str, serie: str,
                 ganancia_db: float, ruta_piso_rel: str, sha256_piso: str,
                 bw_rf_hz: float = BW_RF_RX2_HZ_DEFECTO, lna: bool = True,
                 bias_tee: bool = True, descarte: int = DESCARTE_INICIAL_MUESTRAS,
                 **extra) -> dict:
    """Arma un sesion.json válido (los campos extra se conservan)."""
    s = {"version": VERSION_SESION, "zona": zona, "distrito": distrito, "fecha": fecha,
         "hora": hora, "serie_bladerf": serie, "canal_rx": CANAL_RX_SENSADO,
         "ganancia_db": float(ganancia_db), "agc": False, "fs_hz": int(FS_SENSADO_HZ),
         "bw_rf_hz": int(bw_rf_hz), "lna": bool(lna), "bias_tee": bool(bias_tee),
         "descarte_muestras": int(descarte),
         "piso": {"ruta": ruta_piso_rel, "sha256": sha256_piso}}
    s.update(extra)
    return validar_sesion(s, "nueva_sesion")


def nombre_dir_sesion(fecha: str, zona: str, hora: str) -> str:
    """<fecha>_<zona>_<HHMM>, con la zona sin espacios."""
    return f"{fecha}_{re.sub(r'[^A-Za-z0-9-]+', '-', zona).strip('-')}_{hora.replace(':', '')}"


def escribir_capturas_csv(dir_sesion: str, filas: list) -> None:
    with open(os.path.join(dir_sesion, "capturas.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNAS_CAPTURAS)
        w.writeheader()
        for f in filas:
            w.writerow({k: f[k] for k in COLUMNAS_CAPTURAS})


def cargar_capturas(dir_sesion: str, sesion: dict = None, verificar_archivos: bool = True) -> list:
    """
    Lee y valida capturas.csv. Cada fila vuelve como dict con `geometria`
    (int), `geometria_nombre`, `f_lo_hz` (float), `n_muestras` (int),
    `repeticion` (int), `ruta` absoluta y la info de clasificar_geometria.
    Una geometría declarada que no coincida con la deducida del LO/longitud,
    o un archivo de tamaño incorrecto, es un error (no se omite en silencio).
    """
    if sesion is None:
        sesion = cargar_sesion(dir_sesion)
    ruta_csv = os.path.join(dir_sesion, "capturas.csv")
    if not os.path.isfile(ruta_csv):
        raise ErrorSesion(f"{dir_sesion}: no tiene capturas.csv")
    filas = []
    with open(ruta_csv, newline="") as fh:
        lector = csv.DictReader(fh)
        faltan = [c for c in COLUMNAS_CAPTURAS if c not in (lector.fieldnames or [])]
        if faltan:
            raise ErrorSesion(f"{ruta_csv}: faltan columnas {faltan}")
        for i, f in enumerate(lector, start=2):
            donde = f"{ruta_csv}:{i} ({f['archivo']})"
            try:
                f_lo = float(f["f_lo_hz"])
                n = int(f["n_muestras"])
            except ValueError as e:
                raise ErrorSesion(f"{donde}: f_lo_hz/n_muestras no numéricos ({e})")
            try:
                g = clasificar_geometria(f_lo, n)
            except ErrorSesion as e:
                raise ErrorSesion(f"{donde}: {e}") from None
            declarada = f["geometria"].strip().upper()
            if declarada != g["nombre"]:
                raise ErrorSesion(f"{donde}: geometría declarada {declarada} pero el LO/longitud "
                                  f"corresponden a {g['nombre']}")
            ruta = os.path.join(dir_sesion, f["archivo"])
            if verificar_archivos:
                if not os.path.isfile(ruta):
                    raise ErrorSesion(f"{donde}: no existe {ruta}")
                esperado = 4 * (n + sesion["descarte_muestras"])
                if os.path.getsize(ruta) != esperado:
                    raise ErrorSesion(
                        f"{donde}: {os.path.getsize(ruta)} bytes, se esperaban {esperado} "
                        f"({sesion['descarte_muestras']} de descarte + {n} útiles, 4 bytes c/u)")
            filas.append({**f, "f_lo_hz": f_lo, "n_muestras": n,
                          "repeticion": int(f["repeticion"]) if f["repeticion"] else 0,
                          "geometria": g["geometria"], "geometria_nombre": g["nombre"],
                          "k": g["k"], "canal_vs1": g["canal"], "ruta": ruta})
    if not filas:
        raise ErrorSesion(f"{ruta_csv}: sin capturas")
    return filas


def leer_captura(fila: dict, sesion: dict) -> np.ndarray:
    """I/Q útil (sin descarte) de una fila de cargar_capturas."""
    return leer_sc16(fila["ruta"], sesion["descarte_muestras"], fila["n_muestras"])


# ─────────────────────────────────────────────────────────────────────────────
# PISO
# ─────────────────────────────────────────────────────────────────────────────

def sha256_archivo(ruta: str) -> str:
    h = hashlib.sha256()
    with open(ruta, "rb") as fh:
        for bloque in iter(lambda: fh.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


def nombre_archivo_piso(serie: str, ganancia_db: float, lna: bool = True, fecha: str = None) -> str:
    """
    piso_rx2_<serie>_g<G>[_sinlna][_<fecha>].npz. Con LNA y sin fecha da el
    nombre de siempre (compatible con los pisos ya escritos); el sufijo
    _sinlna evita que el piso de la cadena sin LNA pise al de con LNA.
    """
    sufijo = ("" if lna else "_sinlna") + (f"_{fecha}" if fecha else "")
    return f"piso_rx2_{serie}_g{float(ganancia_db):g}{sufijo}.npz"


def escribir_piso(ruta: str, piso_db: np.ndarray, ganancia_db: float, serie: str,
                  bw_rf_hz: float = BW_RF_RX2_HZ_DEFECTO, fs_hz: float = FS_SENSADO_HZ,
                  **extra) -> str:
    """Escribe el archivo de piso y devuelve su sha256."""
    piso_db = np.asarray(piso_db, dtype=np.float64)
    if piso_db.shape != (PSD_LENGTH,):
        raise ErrorSesion(f"piso_db debe tener forma ({PSD_LENGTH},), tiene {piso_db.shape}")
    os.makedirs(os.path.dirname(os.path.abspath(ruta)), exist_ok=True)
    np.savez(ruta, piso_db=piso_db, ganancia_db=np.float64(ganancia_db),
             fs_hz=np.float64(fs_hz), bw_rf_hz=np.float64(bw_rf_hz), serie=np.str_(serie),
             canal_rx=np.int64(CANAL_RX_SENSADO), **extra)
    return sha256_archivo(ruta)


def cargar_piso(ruta: str) -> dict:
    """
    Lee un archivo de piso. Exige CAMPOS_PISO y piso_db (384,) finito;
    conserva cualquier campo extra (Fase B).
    """
    if not os.path.isfile(ruta):
        raise ErrorSesion(f"No existe el archivo de piso {ruta}")
    with np.load(ruta, allow_pickle=False) as d:
        datos = {k: d[k] for k in d.files}
    faltan = [k for k in CAMPOS_PISO if k not in datos]
    if faltan:
        raise ErrorSesion(f"{ruta}: archivo de piso sin campos {faltan}")
    p = dict(datos)
    p["piso_db"] = np.asarray(datos["piso_db"], dtype=np.float64)
    if p["piso_db"].shape != (PSD_LENGTH,) or not np.all(np.isfinite(p["piso_db"])):
        raise ErrorSesion(f"{ruta}: piso_db debe ser ({PSD_LENGTH},) finito, es {p['piso_db'].shape}")
    for k in ("ganancia_db", "fs_hz", "bw_rf_hz"):
        p[k] = float(datos[k])
    p["serie"] = str(datos["serie"])
    p["ruta"] = os.path.abspath(ruta)
    p["sha256"] = sha256_archivo(ruta)
    return p


def verificar_piso_sesion(piso: dict, sesion: dict, origen: str = "") -> None:
    """Exige que el piso corresponda a la sesión (sha256, serie, ganancia, fs, bw RF)."""
    errores = []
    if piso["sha256"] != sesion["piso"]["sha256"]:
        errores.append(f"sha256 {piso['sha256'][:12]}… ≠ sesion.json {sesion['piso']['sha256'][:12]}…")
    if piso["serie"] != sesion["serie_bladerf"]:
        errores.append(f"serie {piso['serie']} ≠ {sesion['serie_bladerf']}")
    if abs(piso["ganancia_db"] - float(sesion["ganancia_db"])) > 1e-6:
        errores.append(f"ganancia {piso['ganancia_db']} dB ≠ {sesion['ganancia_db']} dB")
    if abs(piso["fs_hz"] - float(sesion["fs_hz"])) > 0.5:
        errores.append(f"fs {piso['fs_hz']:.0f} ≠ {float(sesion['fs_hz']):.0f}")
    if abs(piso["bw_rf_hz"] - float(sesion["bw_rf_hz"])) > 0.5:
        errores.append(f"bw RF {piso['bw_rf_hz']:.0f} ≠ {float(sesion['bw_rf_hz']):.0f}")
    if "canal_rx" in piso and int(piso["canal_rx"]) != int(sesion["canal_rx"]):
        errores.append(f"canal_rx {int(piso['canal_rx'])} ≠ {sesion['canal_rx']}")
    # El piso de campo depende de la cadena delante de RX2 (LNA alimentado por
    # el bias-tee o carga directa): solo se compara si el piso lo registra.
    for k in ("lna", "bias_tee"):
        if k in piso and bool(piso[k]) != bool(sesion[k]):
            errores.append(f"{k} del piso {bool(piso[k])} ≠ sesión {bool(sesion[k])}")
    if errores:
        raise ErrorSesion(f"{origen}: el piso {piso['ruta']} no corresponde a la sesión: "
                          + "; ".join(errores))


def resolver_piso_sesion(dir_sesion: str, sesion: dict, ruta_override: str = None) -> dict:
    """
    Carga y verifica el piso de una sesión. `ruta_override` solo sirve para
    un archivo movido: su sha256 tiene que coincidir con el de sesion.json.
    """
    if ruta_override:
        ruta = ruta_override
    else:
        ruta = sesion["piso"]["ruta"]
        if not os.path.isabs(ruta):
            ruta = os.path.normpath(os.path.join(dir_sesion, ruta))
    piso = cargar_piso(ruta)
    verificar_piso_sesion(piso, sesion, dir_sesion)
    return piso


# ─────────────────────────────────────────────────────────────────────────────
# METADATOS DEL ETIQUETADO (etiquetas_meta.json)
# ─────────────────────────────────────────────────────────────────────────────

COLUMNA_EDITABLE_ETIQUETAS = "etiqueta_revisada"


def sha256_etiquetas_no_editables(ruta_csv: str) -> str:
    """
    sha256 de etiquetas.csv sin la columna editable a mano
    (etiqueta_revisada): cabecera y filas en orden, campos unidos con 0x1F.
    Detecta una edición manual de etiqueta_rnf, qa, energía, etc.
    """
    if not os.path.isfile(ruta_csv):
        raise ErrorSesion(f"No existe {ruta_csv}")
    h = hashlib.sha256()
    with open(ruta_csv, newline="") as fh:
        lector = csv.reader(fh)
        cab = next(lector, [])
        idx = [i for i, c in enumerate(cab) if c != COLUMNA_EDITABLE_ETIQUETAS]
        for fila in [cab] + list(lector):
            h.update(("\x1f".join(fila[i] if i < len(fila) else "" for i in idx) + "\n").encode())
    return h.hexdigest()


def escribir_meta_etiquetas(dir_sesion: str, piso: dict, umbral_energia_db: float) -> dict:
    """
    Escribe etiquetas_meta.json junto a etiquetas.csv: sha256 del rnf.csv y
    del piso con que se etiquetó, y de las columnas no editables de
    etiquetas.csv, para que construir_dataset.py detecte un rnf.csv editado
    después de etiquetar o una edición manual de algo que no sea
    etiqueta_revisada.
    """
    meta = {"rnf_sha256": sha256_archivo(os.path.join(dir_sesion, "rnf.csv")),
            "etiquetas_no_editables_sha256": sha256_etiquetas_no_editables(
                os.path.join(dir_sesion, "etiquetas.csv")),
            "piso_sha256": piso["sha256"], "umbral_energia_db": float(umbral_energia_db),
            "etiquetado_en": dt.datetime.now().isoformat(timespec="seconds")}
    with open(os.path.join(dir_sesion, "etiquetas_meta.json"), "w") as fh:
        json.dump(meta, fh, indent=2)
    return meta


def verificar_meta_etiquetas(dir_sesion: str, piso: dict) -> dict:
    """Exige que rnf.csv y el piso actuales sean los mismos con que se escribió etiquetas.csv."""
    ruta = os.path.join(dir_sesion, "etiquetas_meta.json")
    if not os.path.isfile(ruta):
        raise ErrorSesion(f"{dir_sesion}: falta etiquetas_meta.json; volver a correr "
                          "etiquetar_rnf.py --sesion-bladerf")
    try:
        with open(ruta) as fh:
            meta = json.load(fh)
    except json.JSONDecodeError as e:
        raise ErrorSesion(f"{ruta}: JSON inválido ({e})") from None
    ruta_rnf = os.path.join(dir_sesion, "rnf.csv")
    if not os.path.isfile(ruta_rnf):
        raise ErrorSesion(f"{dir_sesion}: falta {ruta_rnf} (copia del RNF con que se etiquetó)")
    rnf_ahora = sha256_archivo(ruta_rnf)
    if meta.get("rnf_sha256") != rnf_ahora:
        raise ErrorSesion(f"{dir_sesion}: rnf.csv cambió después de etiquetar (sha256 "
                          f"{rnf_ahora[:12]}… ≠ {str(meta.get('rnf_sha256'))[:12]}… de "
                          "etiquetas_meta.json); volver a correr etiquetar_rnf.py --sesion-bladerf")
    et_ahora = sha256_etiquetas_no_editables(os.path.join(dir_sesion, "etiquetas.csv"))
    if meta.get("etiquetas_no_editables_sha256") != et_ahora:
        raise ErrorSesion(f"{dir_sesion}: etiquetas.csv cambió fuera de la columna "
                          f"{COLUMNA_EDITABLE_ETIQUETAS} después de etiquetar (o etiquetas_meta.json "
                          "es anterior a este control); solo etiqueta_revisada se edita a mano. "
                          "Volver a correr etiquetar_rnf.py --sesion-bladerf (conserva las revisadas)")
    if meta.get("piso_sha256") != piso["sha256"]:
        raise ErrorSesion(f"{dir_sesion}: etiquetas.csv se hizo con otro piso (sha256 "
                          f"{str(meta.get('piso_sha256'))[:12]}… ≠ {piso['sha256'][:12]}…)")
    return meta


# ─────────────────────────────────────────────────────────────────────────────
# SCRIPT DE bladeRF-cli
# ─────────────────────────────────────────────────────────────────────────────

def generar_script_bladerf(capturas: list, ganancia_db: float,
                           bw_rf_hz: float = BW_RF_RX2_HZ_DEFECTO,
                           descarte: int = DESCARTE_INICIAL_MUESTRAS,
                           bias_tee: bool = True) -> str:
    """
    Script para `bladeRF-cli -s <script>` que hace las capturas de una sesión
    por RX2 con ganancia fija.

    **SIN VERIFICAR EN HARDWARE.** La sintaxis de los `set` por canal
    (`set frequency rx2`, `set samplerate rx2`, `set bandwidth rx2`,
    `set agc rx2`, `set gain rx2`, `set biastee rx2`) y de `rx wait` está
    escrita según la ayuda de bladeRF-cli 1.8 / libbladeRF 2021.10 sin haber
    corrido contra un bladeRF 2.0 micro. Antes de la primera sesión real,
    correr el script contra el equipo y comparar con `print` de cada
    parámetro (y `help set` en la consola interactiva). Todo lo que depende
    de esa sintaxis está concentrado en esta función.

    Args:
        capturas: lista de dicts {ruta (absoluta o relativa al cwd de
                  bladeRF-cli), f_lo_hz, n_muestras}
        descarte: muestras extra al inicio de cada archivo (transitorio tras
                  `rx start`); el lector las recorta.
    """
    ch = f"rx{CANAL_RX_SENSADO}"
    lineas = [
        "# Generado por formato_bladerf.generar_script_bladerf",
        "# SIN VERIFICAR EN HARDWARE: revisar la sintaxis de 'set ... rx2' y 'rx wait'",
        f"set samplerate {ch} {int(FS_SENSADO_HZ)}",
        f"set bandwidth {ch} {int(bw_rf_hz)}",
        f"set agc {ch} off",
        f"set gain {ch} {ganancia_db:g}",
        f"set biastee {ch} {'on' if bias_tee else 'off'}",
    ]
    for c in capturas:
        lineas += [
            f"set frequency {ch} {int(round(c['f_lo_hz']))}",
            f"rx config file={c['ruta']} format=bin n={int(c['n_muestras']) + int(descarte)} "
            f"channel={CANAL_RX_SENSADO}",
            "rx start",
            "rx wait",
        ]
    return "\n".join(lineas) + "\n"


def ejecutar_script_bladerf(script: str, ruta_script: str, serie: str = None,
                            dry_run: bool = True) -> int:
    """
    Escribe el script y lo ejecuta con bladeRF-cli. En dry-run (por defecto)
    solo lo imprime junto con el comando que se correría.
    """
    with open(ruta_script, "w") as fh:
        fh.write(script)
    cmd = ["bladeRF-cli"] + (["-d", f"*:serial={serie}"] if serie else []) + ["-s", ruta_script]
    if dry_run:
        print(f"[dry-run] {' '.join(cmd)}\n{script}")
        return 0
    if shutil.which("bladeRF-cli") is None:
        raise RuntimeError("bladeRF-cli no está en el PATH")
    return subprocess.run(cmd, check=False).returncode

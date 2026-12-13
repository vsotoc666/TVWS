"""
simular_sesion_bladerf.py
=========================
Escribe sesiones de captura del bladeRF SIMULADAS, con exactamente la misma
estructura en disco que una sesión real (`formato_bladerf.py`), para probar
de punta a punta `etiquetar_rnf.py --sesion-bladerf` y `construir_dataset.py`
sin hardware. No reemplaza al dataset real: la señal sale del mismo modelo
que el generador sintético (`generar_dataset_sintetico.py`).

Qué simula:
  - Ocupación coherente por sesión: estado y SNR de cada canal 14-51 fijos
    en toda la sesión (un canal visto en dos capturas tiene el mismo estado
    y la misma forma espectral: multitrayecto y hombros con RNG propio por
    canal). La ocupación base es por zona; en cada sesión cada canal cambia
    de estado con probabilidad --prob_cambio (default 0.1: estaciones que
    apagan o encienden según la franja) y el SNR varía ±1.5 dB, para que un
    split por sesión no deje un test casi duplicado de train.
  - Un "equipo" por número de serie: filtro del AD9361, imagen I/Q y fuga
    DC fijos (derivados del hash de la serie), igual en las capturas con
    antena y en las de carga de 50 Ω.
  - Cuantización real a SC16 Q11 (int16, 2048 = escala completa). Escala
    elegida: el ruido térmico queda en RUIDO_RMS_LSB = 6 LSB rms complejos
    (4.2 LSB por componente). Así el redondeo (1/12 LSB² por componente)
    queda ~23 dB bajo el térmico dentro de la banda y por debajo del piso de
    cuantización modelado (−25 dB) más allá de ±8.6 MHz, y un primario de
    +35 dB de SNR de canal llega a ~1/8 de la escala completa, con margen
    para el factor de cresta de OFDM. Las muestras saturadas se cuentan en
    verdad.json.
  - `descarte_muestras` iniciales de transitorio (ruido fuerte) en cada
    archivo: si el lector no las recorta, la PSD sale visiblemente mal.
  - Barrido por repetición: las 19 posiciones VS2 + VS1 en canales elegidos.
  - rnf.csv = verdad + discrepancias inyectadas (autorizado sin energía:
    canal libre listado como autorizado; energía sin autorización: canal
    ocupado listado como disponible; zona gris: listado como reservado).
  - verdad.json con todo lo anterior, para las pruebas.

Subcomandos:
  carga   capturas con carga de 50 Ω (sin señal, mismo equipo)
  piso    deriva pisos/piso_rx2_<serie>_g<G>.npz de una carpeta de carga
          (mínimo para la Fase A; la Fase B lo reemplaza por calibrar_piso.py)
  sesion  una sesión con antena
  lote    carga + piso + zonas × horas en un solo paso

Ejemplo:
  python herramientas/simular_sesion_bladerf.py lote --salida /tmp/e2e \\
      --zonas UNI-Rimac Cieneguilla --horas 07:30 13:00 20:30
"""

import argparse
import csv
import datetime as dt
import hashlib
import json
import os
import re
import sys

import numpy as np

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
sys.path.append(os.path.abspath(os.path.dirname(__file__)))
from nucleo import (  # noqa: E402
    FS_SENSADO_HZ, MUESTRAS_VS1, MUESTRAS_VS2, GEOMETRIA_VS1, GEOMETRIA_VS2,
    POSICIONES_VS2, CANALES_TVWS_PE, CANAL_MIN, CANAL_MAX, BW_RF_RX2_HZ_DEFECTO,
    DESCARTE_INICIAL_MUESTRAS, centro_canal_mhz, canal_en_frecuencia, franja_horaria,
)
from generar_dataset_sintetico import (  # noqa: E402
    OFFSETS_SIMULADOS, TIPO_ISDB, TIPO_NTSC, TIPO_LIBRE, Q_CUANTIZACION_DB,
    parametros_ad9361, senal_primarios, receptor_ad9361,
)
import formato_bladerf as fb  # noqa: E402

FS_MHZ = FS_SENSADO_HZ / 1e6
RUIDO_RMS_LSB = 6.0     # rms complejo del ruido térmico en LSB (ver docstring)


def _semilla_texto(*partes) -> int:
    h = hashlib.sha256("|".join(str(p) for p in partes).encode()).digest()
    return int.from_bytes(h[:8], "little")


def equipo_de_serie(serie: str) -> dict:
    """Parámetros fijos del receptor de un bladeRF simulado (deterministas por serie)."""
    rng = np.random.default_rng(_semilla_texto("equipo", serie))
    return {"ad9361": parametros_ad9361(rng),
            "eps_iq": float(10 ** (-rng.uniform(50, 65) / 20)),
            "dc_db": float(rng.uniform(0, 15)),
            "dc_fase": float(rng.uniform(0, 2 * np.pi)),
            "q_db": Q_CUANTIZACION_DB}


def _simular_iq(f_lo_hz: float, n: int, estado: dict, snr: dict, tipo: dict, equipo: dict,
                rng: np.random.Generator, semilla_formas: int, ambiente_db: float,
                descarte: int, ruido_rms_lsb: float) -> np.ndarray:
    """I/Q a escala completa 1.0 (antes de cuantizar), con el transitorio de descarte delante."""
    f = np.fft.fftfreq(n, d=1.0 / FS_MHZ)
    f_lo_mhz = f_lo_hz / 1e6
    geometria = GEOMETRIA_VS2 if n == MUESTRAS_VS2 else GEOMETRIA_VS1
    offsets = OFFSETS_SIMULADOS[geometria]
    est, tip, sn, formas = {}, {}, {}, {}
    for off in offsets:
        c = canal_en_frecuencia(f_lo_mhz + off)
        dentro = CANAL_MIN <= c <= CANAL_MAX
        est[off] = int(estado.get(c, 0)) if dentro else 0
        tip[off] = tipo.get(c, TIPO_LIBRE) if est[off] else TIPO_LIBRE
        sn[off] = snr.get(c, np.nan) if est[off] else np.nan
        # Misma forma del primario en todas las capturas de la sesión
        formas[off] = np.random.default_rng([semilla_formas, c + 1000])
    sig, _, _ = senal_primarios(f, offsets, est, tip, sn, rng, rngs_forma=formas)
    rx, _ = receptor_ad9361(sig, f, rng, equipo=equipo, ambiente_db=ambiente_db)
    rx *= ruido_rms_lsb / fb.ESCALA_SC16
    # ~0.1 de escala completa: 30 dB sobre el ruido, sin saturar (no ensucia el conteo)
    transitorio = 0.1 * (rng.standard_normal(descarte) + 1j * rng.standard_normal(descarte))
    return np.concatenate([transitorio, rx])


# ─────────────────────────────────────────────────────────────────────────────
# CARGA DE 50 Ω Y PISO
# ─────────────────────────────────────────────────────────────────────────────

def equipo_con_override(serie: str, override: dict = None) -> dict:
    """equipo_de_serie(serie) con claves reemplazadas; `ad9361` se mezcla clave a clave."""
    eq = equipo_de_serie(serie)
    for k, v in (override or {}).items():
        eq[k] = {**eq[k], **v} if k == "ad9361" else v
    return eq


def simular_carga(salida: str, serie: str, ganancia_db: float, n_capturas: int = 32,
                  semilla: int = 0, bw_rf_hz: float = BW_RF_RX2_HZ_DEFECTO,
                  descarte: int = DESCARTE_INICIAL_MUESTRAS,
                  ruido_rms_lsb: float = RUIDO_RMS_LSB, equipo_override: dict = None,
                  lo_mhz: list = None) -> str:
    """
    Capturas VS2 sin señal (carga de 50 Ω) con el equipo de `serie`.

    equipo_override: reemplaza parámetros del equipo, p. ej.
        {"ad9361": {"inicio_caida_mhz": 8.9}, "dc_ancho_khz": 150} (borde de
        banda o ancho de fuga DC conocidos, para validar calibrar_piso.py).
    lo_mhz: LO de las capturas (en ciclo); por defecto las 19 posiciones VS2.
    La verdad (equipo completo, ruido, LO) queda en carga.json["verdad"].
    """
    os.makedirs(os.path.join(salida, "iq"), exist_ok=True)
    equipo = equipo_con_override(serie, equipo_override)
    rng = np.random.default_rng(_semilla_texto("carga", serie, ganancia_db, semilla))
    filas, n_sat = [], 0
    for i in range(n_capturas):
        if lo_mhz:
            f_lo = float(lo_mhz[i % len(lo_mhz)]) * 1e6
            nombre, geo = os.path.join("iq", f"carga_{i:04d}_lo{f_lo / 1e6:g}.sc16"), "carga"
        else:
            k = i % len(POSICIONES_VS2)
            f_lo = POSICIONES_VS2[k]["centro_mhz"] * 1e6
            nombre, geo = os.path.join("iq", fb.nombre_captura(i, GEOMETRIA_VS2, k=k)), "VS2"
        iq = _simular_iq(f_lo, MUESTRAS_VS2, {}, {}, {}, equipo, rng, 0, 0.0, descarte,
                         ruido_rms_lsb)
        n_sat += fb.escribir_sc16(os.path.join(salida, nombre), iq)
        filas.append({"archivo": nombre, "geometria": geo, "f_lo_hz": int(round(f_lo)),
                      "n_muestras": MUESTRAS_VS2, "timestamp": "", "repeticion": 0})
    fb.escribir_capturas_csv(salida, filas)
    with open(os.path.join(salida, "carga.json"), "w") as fh:
        json.dump({"tipo": "carga_50ohm_simulada", "serie_bladerf": serie,
                   "ganancia_db": float(ganancia_db), "fs_hz": int(FS_SENSADO_HZ),
                   "bw_rf_hz": int(bw_rf_hz), "canal_rx": fb.CANAL_RX_SENSADO,
                   "descarte_muestras": int(descarte), "saturadas": n_sat,
                   "verdad": {"equipo": equipo, "ruido_rms_lsb": ruido_rms_lsb,
                              "equipo_override": equipo_override or {},
                              "lo_mhz": sorted({f["f_lo_hz"] / 1e6 for f in filas})}},
                  fh, indent=2)
    return salida


def derivar_piso_desde_carga(dir_carga: str) -> np.ndarray:
    """
    Piso en dB (384,) de una carpeta de carga, con el mismo método que
    calibrar_piso.py (media LINEAL de iq_a_psd_rel_db(iq, 0); misma
    convención que el piso del generador sintético). Delega en él.
    """
    import calibrar_piso as cp
    return cp.analizar_carga(dir_carga)["piso_db"]


def escribir_piso_desde_carga(dir_carga: str, dir_pisos: str, sobrescribir: bool = False) -> tuple:
    """Piso + diagnóstico vía calibrar_piso.procesar_carga. Devuelve (ruta, sha256)."""
    import calibrar_piso as cp
    r = cp.procesar_carga(dir_carga, dir_pisos, sobrescribir=sobrescribir, graficar=False)
    return r["archivo_piso"], r["sha256"]


# ─────────────────────────────────────────────────────────────────────────────
# SESIÓN CON ANTENA
# ─────────────────────────────────────────────────────────────────────────────

def validar_fecha_hora(fecha: str, hora: str) -> None:
    """ValueError si fecha no es AAAA-MM-DD válida u hora no es HH:MM válida (antes de escribir nada)."""
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", fecha or ""):
        raise ValueError(f"fecha {fecha!r}: se espera AAAA-MM-DD")
    dt.date.fromisoformat(fecha)
    if not re.fullmatch(r"\d{2}:\d{2}", hora or ""):
        raise ValueError(f"hora {hora!r}: se espera HH:MM")
    franja_horaria(hora)     # valida rangos 00-23 / 00-59


def ocupacion_zona(zona: str, semilla: int, ocupacion: float, snr_min: float,
                   snr_max: float, prob_ntsc: float = 0.0) -> tuple:
    """Ocupación base de una zona: {canal: 0/1}, {canal: snr}, {canal: tipo}."""
    rng = np.random.default_rng(_semilla_texto("zona", zona, semilla))
    estado, snr, tipo = {}, {}, {}
    for c in CANALES_TVWS_PE:
        estado[c] = int(rng.random() < ocupacion)
        snr[c] = float(rng.uniform(snr_min, snr_max)) if estado[c] else float("nan")
        tipo[c] = (TIPO_NTSC if rng.random() < prob_ntsc else TIPO_ISDB) if estado[c] else TIPO_LIBRE
    return estado, snr, tipo


def simular_sesion(dir_padre: str, zona: str, distrito: str, fecha: str, hora: str,
                   serie: str, ganancia_db: float, ruta_piso: str, repeticiones: int = 2,
                   canales_vs1: list = None, n_vs1: int = 4, ocupacion: float = 0.4,
                   snr_min: float = 6.0, snr_max: float = 35.0, prob_ntsc: float = 0.0,
                   ambiente_max_db: float = 1.0, prob_cambio: float = 0.1,
                   n_autorizado_sin_energia: int = 1,
                   n_energia_sin_autorizacion: int = 1, n_zona_gris: int = 1,
                   semilla: int = 0, bw_rf_hz: float = BW_RF_RX2_HZ_DEFECTO,
                   descarte: int = DESCARTE_INICIAL_MUESTRAS, lna: bool = True,
                   bias_tee: bool = True, ruido_rms_lsb: float = RUIDO_RMS_LSB) -> str:
    """
    Escribe una sesión completa. Devuelve su carpeta. El piso tiene que
    existir (su sha256 va a sesion.json) y corresponder a serie/ganancia/bw.
    """
    validar_fecha_hora(fecha, hora)
    dir_sesion = os.path.join(dir_padre, fb.nombre_dir_sesion(fecha, zona, hora))
    os.makedirs(os.path.join(dir_sesion, "iq"), exist_ok=True)
    rng = np.random.default_rng(_semilla_texto("sesion", zona, fecha, hora, semilla))
    semilla_formas = _semilla_texto("formas", zona, semilla)

    # Verdad: ocupación base de la zona + variación de SNR de la sesión
    estado_zona, snr_base, tipo = ocupacion_zona(zona, semilla, ocupacion, snr_min, snr_max, prob_ntsc)
    estado, snr, cambiados = {}, {}, []
    for c in CANALES_TVWS_PE:
        cambia = rng.random() < prob_cambio
        estado[c] = 1 - estado_zona[c] if cambia else estado_zona[c]
        if cambia:
            cambiados.append(c)
        if not estado[c]:
            snr[c] = float("nan")
        elif estado_zona[c]:
            snr[c] = float(np.clip(snr_base[c] + rng.normal(0, 1.5), snr_min, snr_max))
        else:                                   # se encendió en esta sesión
            snr[c] = float(rng.uniform(snr_min, snr_max))
            tipo[c] = TIPO_NTSC if rng.random() < prob_ntsc else TIPO_ISDB
    for c in CANALES_TVWS_PE:
        if not estado[c]:
            tipo[c] = TIPO_LIBRE
    ambiente_db = float(rng.uniform(0, ambiente_max_db))
    equipo = equipo_de_serie(serie)

    # RNF = verdad + discrepancias inyectadas
    libres = [c for c in CANALES_TVWS_PE if not estado[c]]
    ocupados = [c for c in CANALES_TVWS_PE if estado[c]]
    asin = sorted(int(c) for c in rng.choice(libres, n_autorizado_sin_energia, replace=False))
    esin = sorted(int(c) for c in rng.choice(ocupados, n_energia_sin_autorizacion, replace=False))
    resto = [c for c in CANALES_TVWS_PE if c not in asin and c not in esin]
    gris = sorted(int(c) for c in rng.choice(resto, n_zona_gris, replace=False))
    with open(os.path.join(dir_sesion, "rnf.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["canal", "estado"])
        for c in CANALES_TVWS_PE:
            if c in gris:
                e = "reservada"
            elif c in asin:
                e = "autorizada vigente"
            elif c in esin:
                e = "disponible"
            else:
                e = "autorizada vigente" if estado[c] else "disponible"
            w.writerow([c, e])

    # Capturas
    if canales_vs1 is None:
        canales_vs1 = sorted(int(c) for c in rng.choice(CANALES_TVWS_PE, n_vs1, replace=False))
    plan = [(GEOMETRIA_VS2, k, POSICIONES_VS2[k]["centro_mhz"] * 1e6) for k in range(len(POSICIONES_VS2))]
    plan += [(GEOMETRIA_VS1, c, centro_canal_mhz(c) * 1e6) for c in canales_vs1]
    t0 = dt.datetime.fromisoformat(f"{fecha}T{hora}:00")
    filas, n_sat, idx = [], 0, 0
    for rep in range(repeticiones):
        for j, (geo, kc, f_lo) in enumerate(plan):
            n = MUESTRAS_VS2 if geo == GEOMETRIA_VS2 else MUESTRAS_VS1
            iq = _simular_iq(f_lo, n, estado, snr, tipo, equipo, rng, semilla_formas,
                             ambiente_db, descarte, ruido_rms_lsb)
            nombre = os.path.join("iq", fb.nombre_captura(
                idx, geo, k=kc if geo == GEOMETRIA_VS2 else None,
                canal=kc if geo == GEOMETRIA_VS1 else None))
            n_sat += fb.escribir_sc16(os.path.join(dir_sesion, nombre), iq)
            ts = t0 + dt.timedelta(seconds=30 * rep, milliseconds=150 * j)
            filas.append({"archivo": nombre, "geometria": fb.NOMBRE_GEOMETRIA[geo],
                          "f_lo_hz": int(round(f_lo)), "n_muestras": n,
                          "timestamp": ts.isoformat(timespec="milliseconds"), "repeticion": rep})
            idx += 1
    fb.escribir_capturas_csv(dir_sesion, filas)

    ruta_rel = os.path.relpath(os.path.abspath(ruta_piso), os.path.abspath(dir_sesion))
    s = fb.nueva_sesion(zona, distrito, fecha, hora, serie, ganancia_db, ruta_rel,
                        fb.sha256_archivo(ruta_piso), bw_rf_hz=bw_rf_hz, lna=lna,
                        bias_tee=bias_tee, descarte=descarte, simulada=True)
    fb.escribir_sesion(dir_sesion, s)

    verdad = {
        "estado": {str(c): estado[c] for c in CANALES_TVWS_PE},
        "snr_db": {str(c): (None if np.isnan(snr[c]) else round(snr[c], 3)) for c in CANALES_TVWS_PE},
        "tipo": {str(c): int(tipo[c]) for c in CANALES_TVWS_PE},
        "rnf_inyectado": {"autorizado_sin_energia": asin, "energia_sin_autorizacion": esin,
                          "zona_gris": gris},
        "canales_vs1": canales_vs1, "repeticiones": repeticiones,
        "ambiente_db": ambiente_db, "equipo": equipo, "ruido_rms_lsb": ruido_rms_lsb,
        "muestras_saturadas": n_sat, "semilla": semilla,
        "prob_cambio": prob_cambio, "cambiados_vs_zona": cambiados,
    }
    with open(os.path.join(dir_sesion, "verdad.json"), "w") as fh:
        json.dump(verdad, fh, indent=2)
    return dir_sesion


# ─────────────────────────────────────────────────────────────────────────────
# CLI
# ─────────────────────────────────────────────────────────────────────────────

def _args_sesion(p):
    p.add_argument("--repeticiones", type=int, default=2)
    p.add_argument("--canales_vs1", type=int, nargs="*", default=None)
    p.add_argument("--n_vs1", type=int, default=4, help="canales VS1 al azar si no se dan")
    p.add_argument("--ocupacion", type=float, default=0.4)
    p.add_argument("--snr_min", type=float, default=6.0)
    p.add_argument("--snr_max", type=float, default=35.0)
    p.add_argument("--prob_ntsc", type=float, default=0.0)
    p.add_argument("--ambiente_max_db", type=float, default=1.0)
    p.add_argument("--prob_cambio", type=float, default=0.1,
                   help="probabilidad de que un canal cambie de estado respecto de la zona en cada sesión")
    p.add_argument("--n_autorizado_sin_energia", type=int, default=1)
    p.add_argument("--n_energia_sin_autorizacion", type=int, default=1)
    p.add_argument("--n_zona_gris", type=int, default=1)
    p.add_argument("--semilla", type=int, default=0)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    pc = sub.add_parser("carga", help="capturas con carga de 50 Ω")
    pc.add_argument("--salida", required=True)
    pc.add_argument("--serie", default="SIM0001")
    pc.add_argument("--ganancia", type=float, default=40.0)
    pc.add_argument("--n", type=int, default=32)
    pc.add_argument("--semilla", type=int, default=0)
    pc.add_argument("--lo_mhz", type=float, nargs="+", default=None,
                    help="LO de las capturas (default: las 19 posiciones VS2)")
    pc.add_argument("--inicio_caida_mhz", type=float, default=None,
                    help="fija el inicio de la caída del filtro (borde de banda conocido)")
    pc.add_argument("--fondo_db", type=float, default=None, help="fija la caída en fs/2")
    pc.add_argument("--dc_ancho_khz", type=float, default=None,
                    help="fuga DC de ancho conocido (ruido de espectro rectangular)")
    pc.add_argument("--dc_db", type=float, default=None, help="potencia de la fuga DC sobre el ruido de un bin")

    pp = sub.add_parser("piso", help="piso desde una carpeta de carga")
    pp.add_argument("--carga", required=True)
    pp.add_argument("--pisos", required=True)
    pp.add_argument("--sobrescribir", action="store_true", help="reemplazar un piso existente")

    ps = sub.add_parser("sesion", help="una sesión con antena")
    ps.add_argument("--salida", required=True, help="carpeta padre (sesiones_bladerf/)")
    ps.add_argument("--zona", required=True)
    ps.add_argument("--distrito", default="")
    ps.add_argument("--fecha", required=True)
    ps.add_argument("--hora", required=True)
    ps.add_argument("--serie", default="SIM0001")
    ps.add_argument("--ganancia", type=float, default=40.0)
    ps.add_argument("--piso", required=True)
    _args_sesion(ps)

    pl = sub.add_parser("lote", help="carga + piso + zonas × horas")
    pl.add_argument("--salida", required=True)
    pl.add_argument("--zonas", nargs="+", default=["UNI-Rimac", "Cieneguilla"])
    pl.add_argument("--horas", nargs="+", default=["07:30", "13:00", "20:30"])
    pl.add_argument("--fecha", default="2027-01-15")
    pl.add_argument("--serie", default="SIM0001")
    pl.add_argument("--ganancia", type=float, default=40.0)
    pl.add_argument("--sobrescribir", action="store_true", help="reemplazar el piso si ya existe")
    _args_sesion(pl)

    a = ap.parse_args()
    try:
        if a.cmd == "sesion":
            validar_fecha_hora(a.fecha, a.hora)
        elif a.cmd == "lote":
            for h in a.horas:
                validar_fecha_hora(a.fecha, h)
    except ValueError as e:
        sys.exit(f"ERROR: {e}")
    kw = {}
    if a.cmd in ("sesion", "lote"):
        kw = dict(repeticiones=a.repeticiones, canales_vs1=a.canales_vs1, n_vs1=a.n_vs1,
                  ocupacion=a.ocupacion, snr_min=a.snr_min, snr_max=a.snr_max,
                  prob_ntsc=a.prob_ntsc, ambiente_max_db=a.ambiente_max_db,
                  prob_cambio=a.prob_cambio,
                  n_autorizado_sin_energia=a.n_autorizado_sin_energia,
                  n_energia_sin_autorizacion=a.n_energia_sin_autorizacion,
                  n_zona_gris=a.n_zona_gris, semilla=a.semilla)

    if a.cmd == "carga":
        ov = {}
        ad = {k: v for k, v in (("inicio_caida_mhz", a.inicio_caida_mhz), ("fondo_db", a.fondo_db))
              if v is not None}
        if ad:
            ov["ad9361"] = ad
        for k in ("dc_ancho_khz", "dc_db"):
            if getattr(a, k) is not None:
                ov[k] = getattr(a, k)
        print(simular_carga(a.salida, a.serie, a.ganancia, a.n, a.semilla,
                            equipo_override=ov or None, lo_mhz=a.lo_mhz))
    elif a.cmd == "piso":
        try:
            ruta, sha = escribir_piso_desde_carga(a.carga, a.pisos, a.sobrescribir)
        except (ValueError, fb.ErrorSesion) as e:     # ErrorCalibracion es ValueError
            sys.exit(f"ERROR: {e}")
        print(f"{ruta}  sha256={sha}")
    elif a.cmd == "sesion":
        print(simular_sesion(a.salida, a.zona, a.distrito, a.fecha, a.hora, a.serie,
                             a.ganancia, a.piso, **kw))
    else:
        dir_carga = os.path.join(a.salida, f"carga_{a.serie}_g{a.ganancia:g}")
        ruta_p = os.path.join(a.salida, "pisos", fb.nombre_archivo_piso(a.serie, a.ganancia))
        if os.path.exists(ruta_p) and not a.sobrescribir:       # antes de simular nada
            sys.exit(f"ERROR: {ruta_p} ya existe; usar --sobrescribir o una --salida limpia")
        simular_carga(dir_carga, a.serie, a.ganancia, semilla=a.semilla)
        try:
            ruta, sha = escribir_piso_desde_carga(dir_carga, os.path.join(a.salida, "pisos"), a.sobrescribir)
        except (ValueError, fb.ErrorSesion) as e:
            sys.exit(f"ERROR: {e}")
        print(f"Piso: {ruta}  sha256={sha[:16]}…")
        padre = os.path.join(a.salida, "sesiones_bladerf")
        for zona in a.zonas:
            for hora in a.horas:
                d = simular_sesion(padre, zona, zona, a.fecha, hora, a.serie, a.ganancia, ruta, **kw)
                with open(os.path.join(d, "verdad.json")) as fh:
                    v = json.load(fh)
                print(f"Sesión: {d}  (ocupados {sum(v['estado'].values())}/38, "
                      f"saturadas {v['muestras_saturadas']}, inyectado {v['rnf_inyectado']})")


if __name__ == "__main__":
    main()

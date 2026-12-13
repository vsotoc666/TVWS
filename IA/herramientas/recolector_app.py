"""
recolector_app.py
==================
Interfaz de escritorio (tkinter, sin dependencias extra sobre lo que ya
pide IA/requirements.txt + requests) para recolectar el dataset real de
sensado TVWS en múltiples zonas, horas del día y sesiones, pensada para
repetirse sesión tras sesión en campo sin tener que recordar comandos de
escanear_tvws.sh / etiquetar_rnf.py cada vez.

No reimplementa el acceso al hardware: envuelve escanear_tvws.sh (mismos
parámetros ya justificados -- rango de banda, bin, ganancia, recorte de
bordes) vía subprocess, y reutiliza directamente las funciones de
analizar_barrido.py, etiquetar_rnf.py, rnf_web.py y nucleo.py -- un solo
lugar dueño de cada pieza de lógica, nada duplicado en un segundo idioma.

Las operaciones largas (barrido rtl_power, consulta RNF por red, captura
de hasta 39 canales) corren en un hilo de fondo y reportan a la UI por una
Queue -- tkinter no es thread-safe, nunca se toca un widget desde otro
hilo que no sea el principal.

Dos equipos, elegidos en la barra de sesión:
  - "RTL-SDR (QA v2)": el flujo original (barrido rtl_power, captura .iq
    por canal, .npz v2 para QA contra el RNF). Sin cambios funcionales.
  - "bladeRF (dataset v3)": sesiones con el formato de
    formato_bladerf.py (19 posiciones VS2 + VS1, ganancia fija, piso
    calibrado con carga de 50 Ω), etiquetadas con
    etiquetar_rnf.etiquetar_sesion_bladerf al terminar; calibración del
    piso (calibrar_piso.py) e inventario contra las metas del protocolo.
    Toda la lógica sin GUI vive en recolector_bladerf.py (probable
    headless); acá solo hay widgets y el despacho a hilos de fondo.
    Backend de captura: `--backend bladerf-cli` (default; script de
    bladeRF-cli SIN VERIFICAR EN HARDWARE) o `--backend simulado` (sin
    hardware, para probar la GUI y el flujo).

Ejecutar con:
    ~/envs/IA/bin/python3 IA/herramientas/recolector_app.py [--backend simulado]
        [--equipo bladerf|rtl] [--dir-bladerf RAIZ]

Datos del bladeRF: RAIZ/{sesiones_bladerf,pisos,cargas_50ohm}/, con RAIZ
= $TVWS_DATOS_BLADERF_DIR o ~/tvws_capturas/bladerf (fuera del repo).

Requiere tkinter (viene con CPython; en Debian/Ubuntu puede necesitar el
paquete de sistema `python3-tk` si no está) + lo ya listado en
IA/herramientas/requirements.txt (sólo `requests`, para rnf_web.py) +
matplotlib (ya en IA/requirements.txt) para el gráfico embebido del
espectro.
"""

import argparse
import datetime
import glob
import json
import os
import queue
import subprocess
import sys
import threading
import tkinter as tk
import unicodedata
from tkinter import messagebox, ttk

import matplotlib

matplotlib.use("TkAgg", force=True)
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg  # noqa: E402
from matplotlib.figure import Figure  # noqa: E402

import numpy as np  # noqa: E402

HERRAMIENTAS_DIR = os.path.dirname(os.path.abspath(__file__))
IA_DIR = os.path.dirname(HERRAMIENTAS_DIR)
sys.path.insert(0, HERRAMIENTAS_DIR)
sys.path.insert(0, IA_DIR)

import rnf_web  # noqa: E402
from analizar_barrido import construir_tabla_canales, leer_rtl_power_csv  # noqa: E402
from etiquetar_rnf import _canal_a_posicion, cargar_rnf, leer_iq_uint8  # noqa: E402
from nucleo import N_CANALES_MAX_V2, PSD_LENGTH_V2, iq_a_psd_normalizado  # noqa: E402
from nucleo import (  # noqa: E402
    CANALES_TVWS_PE, BW_RF_RX2_HZ_DEFECTO, UMBRAL_ENERGIA_QA_DB, POSICIONES_VS2,
)
import recolector_bladerf as rb  # noqa: E402
from calibrar_piso import LO_DEFECTO_MHZ, N_POR_LO_DEFECTO  # noqa: E402

EQUIPO_BLADERF = "bladeRF (dataset v3)"
EQUIPO_RTL = "RTL-SDR (QA v2)"

DATASET_REAL_DIR = os.path.join(IA_DIR, "dataset_real")
CAPTURAS_DIR = os.environ.get("TVWS_CAPTURAS_DIR", os.path.expanduser("~/tvws_capturas"))
SCRIPT_ESCANEAR = os.path.join(HERRAMIENTAS_DIR, "escanear_tvws.sh")
CANAL_MIN, CANAL_MAX = 14, 52

# Objetivos mínimos de calidad de protocolo_dataset_real.md -- se usan sólo
# para las barras de progreso del inventario, no bloquean nada.
META_LOCALIDADES = 2
META_SESIONES_HORARIO = 3
META_MUESTRAS = 30_000


def slugify(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    texto = texto.strip().lower().replace(" ", "_")
    return "".join(c for c in texto if c.isalnum() or c == "_")


# ─────────────────────────────────────────────────────────────────────────────
# Hardware
# ─────────────────────────────────────────────────────────────────────────────

def dispositivo_presente() -> bool:
    try:
        salida = subprocess.run(["lsusb"], capture_output=True, text=True, timeout=5).stdout
        return "0bda:2838" in salida
    except Exception:
        return False


def ejecutar_rtl_test(timeout: float = 8.0) -> str:
    try:
        r = subprocess.run(["rtl_test", "-t"], capture_output=True, text=True, timeout=timeout)
        return (r.stdout + r.stderr).strip()
    except subprocess.TimeoutExpired:
        return "(rtl_test no terminó dentro del timeout -- normal, se lo corta a propósito)"
    except FileNotFoundError:
        return "rtl_test no está instalado (paquete rtl-sdr)."


def ejecutar_scan(gain: float, integ: int, crop: int, out_prefix: str) -> None:
    os.makedirs(os.path.dirname(out_prefix), exist_ok=True)
    r = subprocess.run(
        ["bash", SCRIPT_ESCANEAR, "scan", "-g", str(gain), "-i", str(integ),
         "-c", f"{crop}%", "-o", out_prefix, "-A"],
        capture_output=True, text=True, timeout=120,
    )
    if r.returncode != 0:
        raise RuntimeError(f"escanear_tvws.sh scan falló:\n{r.stdout}\n{r.stderr}")


def ejecutar_captura_iq(canal: int, gain: float, duracion: float, out_path: str) -> None:
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    r = subprocess.run(
        ["bash", SCRIPT_ESCANEAR, "iq", "-c", str(canal), "-g", str(gain),
         "-d", str(duracion), "-o", out_path],
        capture_output=True, text=True, timeout=30,
    )
    if r.returncode != 0:
        raise RuntimeError(f"escanear_tvws.sh iq (canal {canal}) falló:\n{r.stdout}\n{r.stderr}")


# ─────────────────────────────────────────────────────────────────────────────
# RNF
# ─────────────────────────────────────────────────────────────────────────────

def rnf_csvs_existentes() -> list:
    return sorted(glob.glob(os.path.join(DATASET_REAL_DIR, "rnf_*.csv")))


# ─────────────────────────────────────────────────────────────────────────────
# Inventario
# ─────────────────────────────────────────────────────────────────────────────

def listar_sesiones() -> list:
    filas = []
    for carpeta in sorted(glob.glob(os.path.join(DATASET_REAL_DIR, "etiquetado_*"))):
        meta_path = os.path.join(carpeta, "_sesion.json")
        npz_files = glob.glob(os.path.join(carpeta, "*.npz"))
        if os.path.exists(meta_path):
            with open(meta_path) as f:
                meta = json.load(f)
        else:
            meta = {"zona": os.path.basename(carpeta), "fecha": "?"}
        ocupados = libres = 0
        for npz_path in npz_files:
            try:
                et = np.load(npz_path)["etiquetas"]
                v = et[et >= 0]
                if len(v) == 1:
                    ocupados += int(v[0] == 1)
                    libres += int(v[0] == 0)
            except Exception:
                continue
        filas.append({
            "carpeta": os.path.basename(carpeta),
            "zona": meta.get("zona", "?"),
            "distrito": meta.get("distrito", "?"),
            # "hora_captura" es el campo nuevo (HH:MM exacto); las sesiones
            # viejas sólo tienen "sesion_horario" (categoría mañana/tarde/...).
            "hora": meta.get("hora_captura", meta.get("sesion_horario", "?")),
            "fecha": meta.get("fecha", "?"),
            "ganancia_db": meta.get("ganancia_db", "?"),
            "lna": meta.get("lna", "?"),
            "n_muestras": len(npz_files),
            "ocupados": ocupados,
            "libres": libres,
        })
    return filas


# ─────────────────────────────────────────────────────────────────────────────
# UI
# ─────────────────────────────────────────────────────────────────────────────

class RecolectorApp(tk.Tk):
    def __init__(self, backend: str = "bladerf-cli", equipo: str = EQUIPO_BLADERF,
                 dir_bladerf: str = None):
        super().__init__()
        self.title("Recolector de dataset real TVWS")
        self.geometry("1120x760")

        self._cola = queue.Queue()
        self._ultimo_barrido = None  # {"tabla": [...], "piso_ruido": float}
        self._rnf_filas = None       # último resultado de consulta en vivo
        self.distritos = rnf_web.obtener_distritos_lima()  # {codigo: nombre}
        self.backend_nombre = backend
        self.rutas_bladerf = rb.rutas_datos(dir_bladerf)
        self._pisos_compatibles = []  # dicts de rb.pisos_compatibles
        self._ocupado_bl = False      # hay una captura/calibración bladeRF en curso
        self.presente = False
        self.presente_bladerf = False

        self._construir_barra_sesion()
        self.var_equipo.set(equipo)
        self._construir_tabs()
        self._aplicar_modo()
        self._refrescar_estado_dispositivo()
        self.after(150, self._procesar_cola)

    def modo_bladerf(self) -> bool:
        return self.var_equipo.get() == EQUIPO_BLADERF

    # ── Barra de sesión (arriba, siempre visible) ──────────────────────────
    def _construir_barra_sesion(self):
        barra = ttk.LabelFrame(self, text="Sesión actual")
        barra.pack(side="top", fill="x", padx=8, pady=6)

        nombres = sorted(self.distritos.values())
        self.var_distrito = tk.StringVar(value="LOS OLIVOS" if "LOS OLIVOS" in nombres else (nombres[0] if nombres else ""))
        ttk.Label(barra, text="Distrito:").grid(row=0, column=0, sticky="w", padx=4, pady=3)
        self.combo_distrito = ttk.Combobox(barra, textvariable=self.var_distrito, values=nombres, state="readonly", width=22)
        self.combo_distrito.grid(row=0, column=1, padx=4, pady=3)

        ttk.Label(barra, text="Zona (opcional):").grid(row=0, column=2, sticky="w", padx=4, pady=3)
        self.var_zona = tk.StringVar()
        ttk.Entry(barra, textvariable=self.var_zona, width=22).grid(row=0, column=3, padx=4, pady=3)

        ttk.Label(barra, text="Hora de la sesión:").grid(row=0, column=4, sticky="w", padx=4, pady=3)
        ahora = datetime.datetime.now()
        frame_hora = ttk.Frame(barra)
        self.var_hora = tk.StringVar(value=f"{ahora.hour:02d}")
        self.var_minuto = tk.StringVar(value=f"{ahora.minute:02d}")
        ttk.Spinbox(frame_hora, from_=0, to=23, width=3, textvariable=self.var_hora,
                    format="%02.0f", wrap=True, justify="center").pack(side="left")
        ttk.Label(frame_hora, text=":").pack(side="left")
        ttk.Spinbox(frame_hora, from_=0, to=59, width=3, textvariable=self.var_minuto,
                    format="%02.0f", wrap=True, justify="center").pack(side="left")
        frame_hora.grid(row=0, column=5, padx=4, pady=3)

        ttk.Label(barra, text="Equipo:").grid(row=0, column=6, sticky="w", padx=4, pady=3)
        self.var_equipo = tk.StringVar(value=EQUIPO_BLADERF)
        combo_equipo = ttk.Combobox(barra, textvariable=self.var_equipo, state="readonly", width=20,
                                    values=[EQUIPO_BLADERF, EQUIPO_RTL])
        combo_equipo.grid(row=0, column=7, padx=4, pady=3)
        combo_equipo.bind("<<ComboboxSelected>>", lambda e: self._aplicar_modo())

        # Fila 1, modo RTL-SDR (sin cambios respecto de la versión v2)
        self.frame_rtl = ttk.Frame(barra)
        self.frame_rtl.grid(row=1, column=0, columnspan=4, sticky="w")
        self.var_lna = tk.BooleanVar(value=True)
        ttk.Checkbutton(self.frame_rtl, text="LNA conectado", variable=self.var_lna,
                        command=self._al_cambiar_lna).grid(row=0, column=0, columnspan=2, sticky="w", padx=4)
        ttk.Label(self.frame_rtl, text="Ganancia tuner (dB):").grid(row=0, column=2, sticky="w", padx=4)
        self.var_ganancia = tk.DoubleVar(value=20.7)
        ttk.Spinbox(self.frame_rtl, from_=0.0, to=49.6, increment=0.1, width=6,
                    textvariable=self.var_ganancia).grid(row=0, column=3, sticky="w", padx=4)

        # Fila 1, modo bladeRF: ganancia FIJA de RX2 (AGC apagado) y su piso
        self.frame_bl = ttk.Frame(barra)
        self.frame_bl.grid(row=1, column=0, columnspan=4, sticky="w")
        ttk.Label(self.frame_bl, text="Serie:").grid(row=0, column=0, sticky="w", padx=4)
        self.var_serie = tk.StringVar(value="SIM0001" if self.backend_nombre == "simulado" else "")
        ttk.Entry(self.frame_bl, textvariable=self.var_serie, width=14).grid(row=0, column=1, padx=2)
        ttk.Label(self.frame_bl, text="Ganancia RX2 fija (dB):").grid(row=0, column=2, sticky="w", padx=4)
        self.var_ganancia_bl = tk.StringVar(value="40")
        ttk.Spinbox(self.frame_bl, from_=-15, to=60, increment=1, width=5,
                    textvariable=self.var_ganancia_bl).grid(row=0, column=3, padx=2)
        ttk.Label(self.frame_bl, text="BW RF (MHz):").grid(row=0, column=4, sticky="w", padx=4)
        self.var_bw_bl = tk.StringVar(value=f"{BW_RF_RX2_HZ_DEFECTO / 1e6:g}")
        ttk.Entry(self.frame_bl, textvariable=self.var_bw_bl, width=5).grid(row=0, column=5, padx=2)
        self.var_lna_bl = tk.BooleanVar(value=True)
        ttk.Checkbutton(self.frame_bl, text="LNA", variable=self.var_lna_bl,
                        command=self._refrescar_pisos).grid(row=0, column=6, padx=4)
        self.var_bias_bl = tk.BooleanVar(value=True)
        ttk.Checkbutton(self.frame_bl, text="Bias-tee", variable=self.var_bias_bl,
                        command=self._refrescar_pisos).grid(row=0, column=7, padx=4)
        ttk.Label(self.frame_bl, text="Piso:").grid(row=1, column=0, sticky="w", padx=4)
        self.var_piso = tk.StringVar()
        self.combo_piso = ttk.Combobox(self.frame_bl, textvariable=self.var_piso, state="readonly", width=40)
        self.combo_piso.grid(row=1, column=1, columnspan=4, sticky="w", padx=2)
        self.combo_piso.bind("<<ComboboxSelected>>", lambda e: self._actualizar_estado_captura())
        self.lbl_piso = ttk.Label(self.frame_bl, text="", foreground="#b00020")
        self.lbl_piso.grid(row=1, column=5, columnspan=3, sticky="w", padx=4)
        for v in (self.var_serie, self.var_ganancia_bl, self.var_bw_bl):
            v.trace_add("write", lambda *a: self._refrescar_pisos())

        self.var_antena_ext = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            barra, text="Confirmo que la antena está en EXTERIOR ahora mismo",
            variable=self.var_antena_ext, command=self._actualizar_estado_captura,
        ).grid(row=1, column=4, columnspan=4, sticky="w", padx=4)

        self.lbl_dispositivo = ttk.Label(barra, text="?")
        self.lbl_dispositivo.grid(row=2, column=0, columnspan=3, sticky="w", padx=4, pady=(3, 4))
        ttk.Button(barra, text="Actualizar estado", command=self._refrescar_estado_dispositivo).grid(
            row=2, column=3, sticky="w", padx=4, pady=(3, 4))

    def _al_cambiar_lna(self):
        self.var_ganancia.set(20.7 if self.var_lna.get() else 40.0)

    def _aplicar_modo(self):
        bl = self.modo_bladerf()
        (self.frame_rtl.grid_remove if bl else self.frame_rtl.grid)()
        (self.frame_bl.grid if bl else self.frame_bl.grid_remove)()
        if hasattr(self, "notebook"):
            for frame in (self.tab_espectro, self.tab_captura):
                self.notebook.tab(frame, state="hidden" if bl else "normal")
            for frame in (self.tab_captura_bl, self.tab_calibracion):
                self.notebook.tab(frame, state="normal" if bl else "hidden")
            self.notebook.select(self.tab_captura_bl if bl else self.tab_espectro)
        self._refrescar_pisos()
        self._refrescar_estado_dispositivo()

    def _refrescar_estado_dispositivo(self):
        self.presente = dispositivo_presente()
        self.presente_bladerf = rb.bladerf_presente()
        if self.modo_bladerf() and self.backend_nombre == "simulado":
            texto, color = "Backend SIMULADO: capturas sintéticas, sin hardware", "#a06000"
        elif self.modo_bladerf():
            texto = ("🟢 bladeRF 2.0 detectado (lsusb)" if self.presente_bladerf
                     else "🔴 bladeRF 2.0 NO detectado (lsusb)")
            color = "green" if self.presente_bladerf else "red"
        else:
            texto = ("🟢 Dispositivo RTL-SDR detectado" if self.presente else "🔴 Dispositivo RTL-SDR NO detectado")
            color = "green" if self.presente else "red"
        self.lbl_dispositivo.config(text=texto, foreground=color)
        self._actualizar_estado_captura()

    # ── Parámetros bladeRF de la barra ──────────────────────────────────
    def params_bladerf(self) -> dict:
        """Lee la barra en modo bladeRF; levanta ValueError con un texto para el usuario."""
        serie = self.var_serie.get().strip()
        if not serie:
            raise ValueError("Falta el número de serie del bladeRF (bladeRF-cli -p lo muestra).")
        try:
            g = float(self.var_ganancia_bl.get())
            bw = float(self.var_bw_bl.get()) * 1e6
        except ValueError:
            raise ValueError("Ganancia y BW RF deben ser números.") from None
        return {"serie": serie, "ganancia_db": g, "bw_rf_hz": bw,
                "lna": bool(self.var_lna_bl.get()), "bias_tee": bool(self.var_bias_bl.get())}

    def _refrescar_pisos(self):
        if not hasattr(self, "combo_piso"):
            return
        try:
            p = self.params_bladerf()
            self._pisos_compatibles = rb.pisos_compatibles(
                self.rutas_bladerf["pisos"], p["serie"], p["ganancia_db"], p["bw_rf_hz"],
                p["lna"], p["bias_tee"])
            msg = "" if self._pisos_compatibles else (
                f"Sin piso para {p['serie']} g{p['ganancia_db']:g} dB, BW {p['bw_rf_hz'] / 1e6:g} MHz, "
                f"LNA {'sí' if p['lna'] else 'no'} (los pisos forzados no se ofrecen): correr la "
                f"pestaña Calibración")
        except ValueError as e:
            self._pisos_compatibles, msg = [], str(e)
        nombres = [x["nombre"] for x in self._pisos_compatibles]
        self.combo_piso["values"] = nombres
        if self.var_piso.get() not in nombres:
            self.var_piso.set(nombres[-1] if nombres else "")
        aviso = next((x["aviso"] for x in self._pisos_compatibles
                      if x["nombre"] == self.var_piso.get() and x.get("aviso")), "")
        self.lbl_piso.config(text=msg or aviso, foreground="#b00020" if msg else "#a06000")
        self._actualizar_estado_captura()

    def piso_seleccionado(self):
        return next((x for x in self._pisos_compatibles if x["nombre"] == self.var_piso.get()), None)

    # ── Helpers de sesión derivados de la barra ─────────────────────────────
    def distrito_actual(self) -> str:
        return self.var_distrito.get()

    def distrito_slug(self) -> str:
        return slugify(self.distrito_actual())

    def hora_str(self) -> str:
        return f"{int(self.var_hora.get()):02d}:{int(self.var_minuto.get()):02d}"

    def sesion_slug(self) -> str:
        zona = self.var_zona.get().strip()
        zona_slug = slugify(zona) if zona else self.distrito_slug()
        fecha = datetime.date.today().isoformat()
        return f"{zona_slug}_{fecha}_{self.hora_str().replace(':', 'h')}m"

    # ── Tabs ─────────────────────────────────────────────────────────────
    def _construir_tabs(self):
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        self.tab_espectro = ttk.Frame(self.notebook)
        self.tab_rnf = ttk.Frame(self.notebook)
        self.tab_captura = ttk.Frame(self.notebook)
        self.tab_captura_bl = ttk.Frame(self.notebook)
        self.tab_calibracion = ttk.Frame(self.notebook)
        self.tab_inventario = ttk.Frame(self.notebook)
        self.tab_hw = ttk.Frame(self.notebook)
        for frame, nombre in [
            (self.tab_espectro, "Espectro"), (self.tab_rnf, "RNF"),
            (self.tab_captura, "Captura + etiquetado"),
            (self.tab_captura_bl, "Captura bladeRF"), (self.tab_calibracion, "Calibración"),
            (self.tab_inventario, "Inventario"), (self.tab_hw, "Hardware"),
        ]:
            self.notebook.add(frame, text=nombre)

        self._construir_tab_espectro()
        self._construir_tab_rnf()
        self._construir_tab_captura()
        self._construir_tab_captura_bl()
        self._construir_tab_calibracion()
        self._construir_tab_inventario()
        self._construir_tab_hw()

    # ── Tab: Espectro ────────────────────────────────────────────────────
    def _construir_tab_espectro(self):
        f = self.tab_espectro
        top = ttk.Frame(f)
        top.pack(fill="x", padx=6, pady=6)
        self.btn_scan = ttk.Button(top, text="Ejecutar barrido ahora", command=self._on_scan)
        self.btn_scan.pack(side="left")
        self.lbl_scan_estado = ttk.Label(top, text="")
        self.lbl_scan_estado.pack(side="left", padx=10)
        ttk.Label(
            f, text="Distribución de energía en toda la banda (470-704 MHz). "
                    "Picos achatados en vez de redondeados con roll-off => ganancia demasiado alta.",
            wraplength=950,
        ).pack(fill="x", padx=6)

        self.fig_espectro = Figure(figsize=(9, 3.2), dpi=100)
        self.ax_espectro = self.fig_espectro.add_subplot(111)
        self.ax_espectro.set_xlabel("Frecuencia (MHz)")
        self.ax_espectro.set_ylabel("Potencia (dB, relativo)")
        self.canvas_espectro = FigureCanvasTkAgg(self.fig_espectro, master=f)
        self.canvas_espectro.get_tk_widget().pack(fill="x", padx=6, pady=4)

        cols = ("canal", "centro_mhz", "media_db", "margen_db", "dispersion_db", "candidato_ocupado")
        self.tree_espectro = ttk.Treeview(f, columns=cols, show="headings", height=10)
        for c, w in zip(cols, (60, 100, 90, 90, 100, 130)):
            self.tree_espectro.heading(c, text=c)
            self.tree_espectro.column(c, width=w, anchor="center")
        self.tree_espectro.pack(fill="both", expand=True, padx=6, pady=(0, 6))

    def _on_scan(self):
        if not self.presente:
            messagebox.showerror("Dispositivo no detectado", "No se encontró el RTL-SDR (lsusb).")
            return
        self.btn_scan.config(state="disabled")
        self.lbl_scan_estado.config(text="Barriendo 470-704MHz... (hasta ~2 min)")
        gain = self.var_ganancia.get()
        out_prefix = os.path.join(CAPTURAS_DIR, f"{self.sesion_slug()}_scan")

        def trabajo():
            try:
                ejecutar_scan(gain, integ=12, crop=20, out_prefix=out_prefix)
                frecuencias, potencia_db = leer_rtl_power_csv(out_prefix + ".csv")
                tabla, piso_ruido = construir_tabla_canales(frecuencias, potencia_db, umbral_db=7.0)
                self._cola.put(("scan_ok", frecuencias, potencia_db, tabla, piso_ruido))
            except Exception as e:
                self._cola.put(("scan_error", str(e)))

        threading.Thread(target=trabajo, daemon=True).start()

    def _mostrar_resultado_scan(self, frecuencias, potencia_db, tabla, piso_ruido):
        self._ultimo_barrido = {"tabla": tabla, "piso_ruido": piso_ruido}
        self.ax_espectro.clear()
        self.ax_espectro.plot(frecuencias / 1e6, potencia_db, linewidth=0.5, color="steelblue")
        self.ax_espectro.axhline(piso_ruido, color="gray", linestyle="--", linewidth=1)
        self.ax_espectro.set_xlabel("Frecuencia (MHz)")
        self.ax_espectro.set_ylabel("Potencia (dB, relativo)")
        self.fig_espectro.tight_layout()
        self.canvas_espectro.draw()

        self.tree_espectro.delete(*self.tree_espectro.get_children())
        for fila in tabla:
            self.tree_espectro.insert("", "end", values=(
                fila["canal"], fila["centro_mhz"], fila["media_db"],
                fila["margen_db"], fila["dispersion_db"], fila["candidato_ocupado"],
            ))

        n_ocupados = sum(f["candidato_ocupado"] for f in tabla)
        self.lbl_scan_estado.config(
            text=f"{n_ocupados}/{len(tabla)} canales candidato-ocupado (piso de ruido: {piso_ruido:.2f} dB)")
        self.btn_scan.config(state="normal")
        self._actualizar_estado_captura()

    # ── Tab: RNF ─────────────────────────────────────────────────────────
    def _construir_tab_rnf(self):
        f = self.tab_rnf
        top = ttk.Frame(f)
        top.pack(fill="x", padx=6, pady=6)
        self.btn_rnf = ttk.Button(top, text="Consultar RNF en vivo (rnf.mtc.gob.pe)", command=self._on_consultar_rnf)
        self.btn_rnf.pack(side="left")
        self.btn_rnf_guardar = ttk.Button(top, text="Guardar CSV", command=self._on_guardar_rnf, state="disabled")
        self.btn_rnf_guardar.pack(side="left", padx=6)
        self.lbl_rnf_estado = ttk.Label(top, text="")
        self.lbl_rnf_estado.pack(side="left", padx=10)

        self.lbl_rnf_existentes = ttk.Label(f, text="", wraplength=950, foreground="#555")
        self.lbl_rnf_existentes.pack(fill="x", padx=6)

        cols = ("canal", "estado_raw", "razon_social")
        self.tree_rnf = ttk.Treeview(f, columns=cols, show="headings", height=12)
        for c, w in zip(cols, (60, 110, 500)):
            self.tree_rnf.heading(c, text=c)
            self.tree_rnf.column(c, width=w, anchor="w" if c == "razon_social" else "center")
        self.tree_rnf.pack(fill="both", expand=True, padx=6, pady=6)

        bottom = ttk.Frame(f)
        bottom.pack(fill="x", padx=6, pady=(0, 6))
        ttk.Label(bottom, text="CSV a usar para el etiquetado de esta sesión:").pack(side="left")
        self.var_rnf_activo = tk.StringVar()
        self.combo_rnf_activo = ttk.Combobox(bottom, textvariable=self.var_rnf_activo, state="readonly", width=60)
        self.combo_rnf_activo.pack(side="left", padx=6)
        self.combo_rnf_activo.bind("<<ComboboxSelected>>", lambda e: self._actualizar_estado_captura())
        ttk.Button(bottom, text="Refrescar lista", command=self._refrescar_rnf_existentes).pack(side="left")

        self.notebook.bind("<<NotebookTabChanged>>", lambda e: self._on_tab_changed())
        self._refrescar_rnf_existentes()

    def _on_tab_changed(self):
        actual = self.notebook.tab(self.notebook.select(), "text")
        if actual == "RNF":
            self.lbl_rnf_existentes.config(
                text=f"RNF para Lima / Lima / {self.distrito_actual()}. "
                     f"CSV ya guardados para este distrito: " +
                     (", ".join(n for n in (os.path.basename(p) for p in rnf_csvs_existentes())
                                if self.distrito_slug() in n) or "ninguno"))

    def _refrescar_rnf_existentes(self):
        existentes = rnf_csvs_existentes()
        self.combo_rnf_activo["values"] = existentes
        if existentes and not self.var_rnf_activo.get():
            self.var_rnf_activo.set(existentes[-1])
        self._actualizar_estado_captura()

    def _on_consultar_rnf(self):
        self.btn_rnf.config(state="disabled")
        self.lbl_rnf_estado.config(text="Consultando...")
        codigo_distrito = next((k for k, v in self.distritos.items() if v == self.distrito_actual()), None)

        def trabajo():
            try:
                filas = rnf_web.consultar_canales(codigo_distrito)
                self._cola.put(("rnf_ok", filas))
            except Exception as e:
                self._cola.put(("rnf_error", str(e)))

        threading.Thread(target=trabajo, daemon=True).start()

    def _mostrar_resultado_rnf(self, filas):
        self._rnf_filas = filas
        self.tree_rnf.delete(*self.tree_rnf.get_children())
        for fila in filas:
            self.tree_rnf.insert("", "end", values=(fila["canal"], fila["estado_raw"], fila["razon_social"]))
        ocupados = sum(1 for f in filas if f["estado_raw"] == "AUTORIZADO")
        self.lbl_rnf_estado.config(text=f"{len(filas)} canales recibidos, {ocupados} autorizados")
        self.btn_rnf.config(state="normal")
        self.btn_rnf_guardar.config(state="normal")

    def _on_guardar_rnf(self):
        if not self._rnf_filas:
            return
        fecha = datetime.date.today().isoformat()
        ruta = os.path.join(DATASET_REAL_DIR, f"rnf_{self.distrito_slug()}_{fecha}.csv")
        rnf_web.guardar_csv_rnf(self._rnf_filas, ruta)
        self.lbl_rnf_estado.config(text=f"Guardado: {os.path.basename(ruta)}")
        self._refrescar_rnf_existentes()
        self.var_rnf_activo.set(ruta)
        self._actualizar_estado_captura()

    # ── Tab: Captura + etiquetado ────────────────────────────────────────
    def _construir_tab_captura(self):
        f = self.tab_captura
        izq = ttk.Frame(f)
        izq.pack(side="left", fill="y", padx=6, pady=6)
        ttk.Label(izq, text="Canales a capturar (14-52):").pack(anchor="w")
        self.lista_canales = tk.Listbox(izq, selectmode="extended", height=20, exportselection=False)
        for c in range(CANAL_MIN, CANAL_MAX + 1):
            self.lista_canales.insert("end", str(c))
        self.lista_canales.selection_set(0, "end")
        self.lista_canales.pack(fill="y")
        btns = ttk.Frame(izq)
        btns.pack(fill="x", pady=4)
        ttk.Button(btns, text="Todos", command=lambda: self.lista_canales.selection_set(0, "end")).pack(side="left")
        ttk.Button(btns, text="Ninguno", command=lambda: self.lista_canales.selection_clear(0, "end")).pack(side="left", padx=4)

        der = ttk.Frame(f)
        der.pack(side="left", fill="both", expand=True, padx=6, pady=6)

        self.lbl_captura_requisitos = ttk.Label(der, text="", foreground="#b00020", wraplength=650, justify="left")
        self.lbl_captura_requisitos.pack(fill="x", anchor="w")

        self.btn_capturar = ttk.Button(der, text="Capturar y etiquetar", command=self._on_capturar, state="disabled")
        self.btn_capturar.pack(anchor="w", pady=6)

        self.barra_progreso = ttk.Progressbar(der, orient="horizontal", mode="determinate", length=500)
        self.barra_progreso.pack(fill="x", pady=4)
        self.lbl_captura_estado = ttk.Label(der, text="")
        self.lbl_captura_estado.pack(anchor="w")

        ttk.Label(der, text="Avisos / QA:").pack(anchor="w", pady=(10, 0))
        self.txt_avisos = tk.Text(der, height=18, state="disabled", wrap="word")
        self.txt_avisos.pack(fill="both", expand=True)

        self._actualizar_estado_captura()

    def _actualizar_estado_captura(self):
        if not hasattr(self, "lbl_captura_requisitos"):
            return
        faltantes = []
        if not getattr(self, "presente", False):
            faltantes.append("- Dispositivo RTL-SDR no detectado.")
        if not self.var_antena_ext.get():
            faltantes.append("- Falta confirmar que la antena está en EXTERIOR (barra de sesión).")
        if not self.var_rnf_activo.get():
            faltantes.append("- Falta elegir/guardar un CSV de RNF en la pestaña RNF.")
        self.lbl_captura_requisitos.config(text="\n".join(faltantes))
        self.btn_capturar.config(state=("disabled" if faltantes else "normal"))
        self._actualizar_estado_captura_bl()

    def _log_aviso(self, texto):
        self.txt_avisos.config(state="normal")
        self.txt_avisos.insert("end", texto + "\n")
        self.txt_avisos.see("end")
        self.txt_avisos.config(state="disabled")

    def _on_capturar(self):
        canales = [int(self.lista_canales.get(i)) for i in self.lista_canales.curselection()]
        if not canales:
            messagebox.showwarning("Sin canales", "Elegí al menos un canal.")
            return

        self.txt_avisos.config(state="normal")
        self.txt_avisos.delete("1.0", "end")
        self.txt_avisos.config(state="disabled")
        self.barra_progreso.config(value=0, maximum=len(canales))
        self.btn_capturar.config(state="disabled")

        rnf_activo = self.var_rnf_activo.get()
        gain = self.var_ganancia.get()
        lna = self.var_lna.get()
        distrito = self.distrito_actual()
        zona = self.var_zona.get().strip() or distrito
        hora = self.hora_str()
        fecha = datetime.date.today().isoformat()
        sesion_slug = self.sesion_slug()
        barrido_qa = {f["canal"]: f["candidato_ocupado"] for f in (self._ultimo_barrido or {}).get("tabla", [])}

        def trabajo():
            try:
                etiquetas_rnf = cargar_rnf(rnf_activo)
            except Exception as e:
                self._cola.put(("captura_error", f"No se pudo leer el CSV de RNF: {e}"))
                return
            canal_a_posicion = _canal_a_posicion()
            iq_dir = os.path.join(CAPTURAS_DIR, f"{sesion_slug}_iq")
            salida_dir = os.path.join(DATASET_REAL_DIR, f"etiquetado_{sesion_slug}")
            os.makedirs(salida_dir, exist_ok=True)

            n_escritos = n_gris = 0
            for i, canal in enumerate(canales):
                self._cola.put(("captura_progreso", i, len(canales), canal))
                iq_path = os.path.join(iq_dir, f"iq_ch{canal}.iq")
                try:
                    ejecutar_captura_iq(canal, gain, duracion=1.0, out_path=iq_path)
                except Exception as e:
                    self._cola.put(("captura_aviso", f"Canal {canal}: fallo de captura -- {e}"))
                    continue

                label = etiquetas_rnf.get(canal, -1)
                if label == -1:
                    n_gris += 1
                    self._cola.put(("captura_aviso", f"Canal {canal}: zona gris / sin dato RNF -- omitido"))
                    continue

                if canal in barrido_qa:
                    ocupado_detectado = barrido_qa[canal]
                    if label == 1 and not ocupado_detectado:
                        self._cola.put(("captura_aviso", f"QA canal {canal}: autorizado por RNF pero sin energía en el barrido (¿estación apagada?)"))
                    elif label == 0 and ocupado_detectado:
                        self._cola.put(("captura_aviso", f"QA canal {canal}: disponible por RNF pero con energía detectada (¿interferencia?)"))

                posicion_idx, indice_local = canal_a_posicion[canal]
                etiquetas = np.full(N_CANALES_MAX_V2, -1, dtype=np.float32)
                etiquetas[indice_local] = float(label)

                iq = leer_iq_uint8(iq_path)
                psd = iq_a_psd_normalizado(iq, n_fft=PSD_LENGTH_V2)

                nombre_salida = f"muestra_real_c{canal:02d}_{n_escritos:04d}.npz"
                np.savez(
                    os.path.join(salida_dir, nombre_salida),
                    psd=psd.astype(np.float32), etiquetas=etiquetas,
                    posicion=np.array(posicion_idx, dtype=np.int64),
                )
                n_escritos += 1

            with open(os.path.join(salida_dir, "_sesion.json"), "w") as fjson:
                json.dump({
                    "zona": zona,
                    "distrito": distrito,
                    "hora_captura": hora,
                    "fecha": fecha,
                    "fecha_hora_iso": datetime.datetime.now().isoformat(),
                    "ganancia_db": gain,
                    "lna": lna,
                    "rnf_csv": os.path.basename(rnf_activo),
                    "n_muestras": n_escritos,
                    "n_zona_gris_omitidas": n_gris,
                }, fjson, indent=2, ensure_ascii=False)

            self._cola.put(("captura_ok", n_escritos, n_gris, salida_dir))

        threading.Thread(target=trabajo, daemon=True).start()

    # ── Tab: Captura bladeRF (dataset v3) ────────────────────────────────
    def _construir_tab_captura_bl(self):
        f = self.tab_captura_bl
        izq = ttk.Frame(f)
        izq.pack(side="left", fill="y", padx=6, pady=6)
        self.var_incluir_vs2 = tk.BooleanVar(value=True)
        ttk.Checkbutton(izq, text=f"Barrido VS2 ({len(POSICIONES_VS2)} posiciones)",
                        variable=self.var_incluir_vs2,
                        command=self._actualizar_estado_captura).pack(anchor="w")
        ttk.Label(izq, text="VS1 en canales (14-51):").pack(anchor="w", pady=(6, 0))
        self.lista_canales_bl = tk.Listbox(izq, selectmode="extended", height=16, exportselection=False)
        for c in CANALES_TVWS_PE:
            self.lista_canales_bl.insert("end", str(c))
        self.lista_canales_bl.pack(fill="y")
        self.lista_canales_bl.bind("<<ListboxSelect>>", lambda e: self._actualizar_estado_captura())
        btns = ttk.Frame(izq)
        btns.pack(fill="x", pady=4)
        ttk.Button(btns, text="Ninguno", command=lambda: (self.lista_canales_bl.selection_clear(0, "end"),
                                                          self._actualizar_estado_captura())).pack(side="left")
        fr = ttk.Frame(izq)
        fr.pack(fill="x", pady=4)
        ttk.Label(fr, text="Repeticiones:").pack(side="left")
        self.var_reps_bl = tk.StringVar(value="2")
        ttk.Spinbox(fr, from_=1, to=200, width=5, textvariable=self.var_reps_bl).pack(side="left", padx=4)

        der = ttk.Frame(f)
        der.pack(side="left", fill="both", expand=True, padx=6, pady=6)
        self.lbl_bl_requisitos = ttk.Label(der, text="", foreground="#b00020", wraplength=700, justify="left")
        self.lbl_bl_requisitos.pack(fill="x", anchor="w")
        self.btn_capturar_bl = ttk.Button(der, text="Capturar sesión y etiquetar",
                                          command=self._on_capturar_bl, state="disabled")
        self.btn_capturar_bl.pack(anchor="w", pady=4)
        self.barra_bl = ttk.Progressbar(der, orient="horizontal", mode="determinate", length=500)
        self.barra_bl.pack(fill="x", pady=2)
        self.lbl_bl_estado = ttk.Label(der, text="")
        self.lbl_bl_estado.pack(anchor="w")

        self.fig_bl = Figure(figsize=(8, 2.6), dpi=100)
        self.ax_bl = self.fig_bl.add_subplot(111)
        self.canvas_bl = FigureCanvasTkAgg(self.fig_bl, master=der)
        self.canvas_bl.get_tk_widget().pack(fill="x", pady=4)

        ttk.Label(der, text="Resumen de QA (RNF vs energía):").pack(anchor="w")
        self.txt_bl = tk.Text(der, height=9, state="disabled", wrap="word")
        self.txt_bl.pack(fill="both", expand=True)

    def _actualizar_estado_captura_bl(self):
        if not hasattr(self, "lbl_bl_requisitos"):
            return
        faltantes = []
        real = self.backend_nombre != "simulado"
        if real and not self.presente_bladerf:
            faltantes.append("- bladeRF no detectado (lsusb). Ver pestaña Hardware.")
        if real and not self.var_antena_ext.get():
            faltantes.append("- Falta confirmar que la antena está en EXTERIOR (barra de sesión).")
        if self.piso_seleccionado() is None:
            faltantes.append("- No hay piso compatible con serie/ganancia/BW/LNA: correr la pestaña "
                             "Calibración (o elegir otra ganancia).")
        if not self.var_rnf_activo.get():
            faltantes.append("- Falta elegir/guardar un CSV de RNF en la pestaña RNF.")
        if not self.var_incluir_vs2.get() and not self.lista_canales_bl.curselection():
            faltantes.append("- El plan está vacío: activar VS2 o elegir canales VS1.")
        if self._ocupado_bl:
            faltantes.append("- Hay una captura o calibración en curso.")
        self.lbl_bl_requisitos.config(text="\n".join(faltantes))
        self.btn_capturar_bl.config(state="disabled" if faltantes else "normal")
        if hasattr(self, "btn_calibrar"):
            self.btn_calibrar.config(state="disabled" if self._ocupado_bl else "normal")

    def _texto_bl(self, widget, texto, limpiar=False):
        widget.config(state="normal")
        if limpiar:
            widget.delete("1.0", "end")
        widget.insert("end", texto + "\n")
        widget.see("end")
        widget.config(state="disabled")

    def _on_capturar_bl(self):
        try:
            p = self.params_bladerf()
            hora = self.hora_str()
            reps = int(self.var_reps_bl.get())
        except ValueError as e:
            messagebox.showerror("Parámetros inválidos", str(e))
            return
        piso = self.piso_seleccionado()
        canales = [int(self.lista_canales_bl.get(i)) for i in self.lista_canales_bl.curselection()]
        distrito = self.distrito_actual()
        zona = self.var_zona.get().strip() or distrito
        fecha = datetime.date.today().isoformat()
        ruta_rnf = self.var_rnf_activo.get()
        incluir_vs2 = self.var_incluir_vs2.get()
        dir_sesiones = self.rutas_bladerf["sesiones"]
        backend_nombre = self.backend_nombre

        self._ocupado_bl = True
        self._actualizar_estado_captura()
        self._texto_bl(self.txt_bl, f"Sesión {zona} {fecha} {hora}, backend {backend_nombre}...", limpiar=True)
        self.barra_bl.config(value=0, maximum=1)

        def trabajo():
            try:
                backend = rb.crear_backend(backend_nombre)
                r = rb.correr_sesion_bladerf(
                    dir_sesiones, zona, distrito, fecha, hora, p["serie"], p["ganancia_db"], piso["ruta"],
                    ruta_rnf, canales, reps, backend, bw_rf_hz=p["bw_rf_hz"], lna=p["lna"],
                    bias_tee=p["bias_tee"], incluir_vs2=incluir_vs2,
                    progreso=lambda h, t, x: self._cola.put(("bl_progreso", h, t, x)))
                psd = rb.psd_captura(r["dir_sesion"])
                self._cola.put(("bl_ok", r, psd))
            except Exception as e:      # noqa: BLE001 - se muestra al usuario
                self._cola.put(("bl_error", f"{type(e).__name__}: {e}"))

        threading.Thread(target=trabajo, daemon=True).start()

    def _mostrar_resultado_bl(self, r, psd):
        self._ocupado_bl = False
        self.barra_bl.config(value=self.barra_bl["maximum"])
        self.lbl_bl_estado.config(text=f"{r['n_capturas']} capturas en {r['dir_sesion']}")
        self._texto_bl(self.txt_bl, rb.texto_resumen_qa(r), limpiar=True)
        ax = self.ax_bl
        ax.clear()
        ax.plot(psd["f_mhz"], psd["psd_rel_db"], lw=0.7, color="steelblue")
        ax.axhline(0, color="gray", lw=0.8)
        ax.axhline(UMBRAL_ENERGIA_QA_DB, color="C3", ls=":", lw=0.8)
        ax.set_xlabel("Frecuencia (MHz)")
        ax.set_ylabel("dB sobre el piso")
        ax.set_title(f"Última captura: {os.path.basename(psd['archivo'])} ({psd['geometria']}, "
                     f"LO {psd['f_lo_mhz']:.0f} MHz)", fontsize=9)
        self.fig_bl.tight_layout()
        self.canvas_bl.draw()
        self._actualizar_estado_captura()
        self._refrescar_inventario()

    # ── Tab: Calibración del piso (carga de 50 Ω) ───────────────────────
    def _construir_tab_calibracion(self):
        f = self.tab_calibracion
        ttk.Label(
            f, wraplength=1000, justify="left",
            text="Piso de RX2 por ganancia fija: reemplazar la antena por una carga de 50 Ω. Si la "
                 "sesión usa LNA, la carga va en la ENTRADA del LNA con el bias-tee encendido; sin LNA, "
                 "directo en RX2 y con el bias-tee APAGADO. Serie, BW RF, LNA y bias-tee salen de la "
                 "barra de sesión. Resultado: pisos/piso_rx2_<serie>_g<G>.npz + .json/.png "
                 "(calibrar_piso.py). Nunca cambia nucleo.py: si la banda útil o la fuga DC medidas "
                 "difieren de lo supuesto, lo avisa abajo.",
        ).pack(fill="x", padx=6, pady=6)
        fr = ttk.Frame(f)
        fr.pack(fill="x", padx=6)
        ttk.Label(fr, text="Ganancias (dB):").grid(row=0, column=0, sticky="w")
        self.var_cal_ganancias = tk.StringVar(value="30 40")
        ttk.Entry(fr, textvariable=self.var_cal_ganancias, width=20).grid(row=0, column=1, padx=4)
        ttk.Label(fr, text="LO (MHz):").grid(row=0, column=2, sticky="w", padx=(10, 0))
        self.var_cal_lo = tk.StringVar(value=" ".join(f"{x:g}" for x in LO_DEFECTO_MHZ))
        ttk.Entry(fr, textvariable=self.var_cal_lo, width=18).grid(row=0, column=3, padx=4)
        ttk.Label(fr, text="Capturas por LO:").grid(row=0, column=4, sticky="w", padx=(10, 0))
        self.var_cal_n = tk.StringVar(value=str(N_POR_LO_DEFECTO))
        ttk.Spinbox(fr, from_=2, to=200, width=5, textvariable=self.var_cal_n).grid(row=0, column=5, padx=4)
        self.var_cal_carga = tk.BooleanVar(value=False)
        ttk.Checkbutton(fr, text="Confirmo: carga de 50 Ω conectada en lugar de la antena",
                        variable=self.var_cal_carga).grid(row=1, column=0, columnspan=4, sticky="w", pady=4)
        self.var_cal_sobrescribir = tk.BooleanVar(value=False)
        ttk.Checkbutton(fr, text="Sobrescribir pisos existentes (rompe sesiones que los usan)",
                        variable=self.var_cal_sobrescribir).grid(row=1, column=4, columnspan=3, sticky="w")
        self.btn_calibrar = ttk.Button(f, text="Calibrar (capturar + procesar)", command=self._on_calibrar)
        self.btn_calibrar.pack(anchor="w", padx=6, pady=4)
        self.lbl_cal_estado = ttk.Label(f, text="")
        self.lbl_cal_estado.pack(anchor="w", padx=6)
        self.txt_cal = tk.Text(f, height=20, state="disabled", wrap="word")
        self.txt_cal.pack(fill="both", expand=True, padx=6, pady=6)

    def _on_calibrar(self):
        try:
            p = self.params_bladerf()
            ganancias = [float(x) for x in self.var_cal_ganancias.get().split()]
            lo = [float(x) for x in self.var_cal_lo.get().split()]
            n = int(self.var_cal_n.get())
            if not ganancias or not lo:
                raise ValueError("Faltan ganancias o LO.")
        except ValueError as e:
            messagebox.showerror("Parámetros inválidos", str(e))
            return
        real = self.backend_nombre != "simulado"
        if real and not self.var_cal_carga.get():
            messagebox.showerror("Falta confirmar", "Confirmar que la carga de 50 Ω está conectada.")
            return
        if real and not self.presente_bladerf:
            messagebox.showerror("bladeRF no detectado", "No se encontró el bladeRF (lsusb).")
            return
        self._ocupado_bl = True
        self._actualizar_estado_captura()
        self._texto_bl(self.txt_cal, f"Calibrando {p['serie']} en {ganancias} dB ({self.backend_nombre})...",
                       limpiar=True)
        raiz, backend_nombre, sobrescribir = self.rutas_bladerf["raiz"], self.backend_nombre, \
            self.var_cal_sobrescribir.get()

        def trabajo():
            try:
                _, texto = rb.calibrar_pisos(
                    raiz, p["serie"], ganancias, backend_nombre, bw_rf_hz=p["bw_rf_hz"], lna=p["lna"],
                    bias_tee=p["bias_tee"], n_por_lo=n, lo_mhz=lo, sobrescribir=sobrescribir,
                    progreso=lambda i, t, x: self._cola.put(("cal_progreso", f"[{i + 1}/{t}] {x}")))
                self._cola.put(("cal_ok", texto))
            except Exception as e:      # noqa: BLE001
                self._cola.put(("cal_error", f"{type(e).__name__}: {e}"))

        threading.Thread(target=trabajo, daemon=True).start()

    # ── Tab: Inventario ──────────────────────────────────────────────────
    def _construir_tab_inventario(self):
        f = self.tab_inventario
        top = ttk.Frame(f)
        top.pack(fill="x", padx=6, pady=6)
        ttk.Button(top, text="Refrescar", command=self._refrescar_inventario).pack(side="left")
        self.lbl_inv_resumen = ttk.Label(top, text="")
        self.lbl_inv_resumen.pack(side="left", padx=10)

        self.inv_progresos = {}
        marco_metas = ttk.Frame(f)
        marco_metas.pack(fill="x", padx=6)
        for clave, etiqueta in (("muestras", "Muestras"), ("localidades", "Localidades"), ("horas", "Sesiones de horario distintas")):
            fila = ttk.Frame(marco_metas)
            fila.pack(fill="x", pady=2)
            ttk.Label(fila, text=etiqueta, width=28).pack(side="left")
            barra = ttk.Progressbar(fila, orient="horizontal", mode="determinate", length=300, maximum=100)
            barra.pack(side="left", padx=6)
            lbl = ttk.Label(fila, text="")
            lbl.pack(side="left")
            self.inv_progresos[clave] = (barra, lbl)

        cols = ("carpeta", "zona", "distrito", "hora", "fecha", "ganancia_db", "lna", "n_muestras", "ocupados", "libres")
        self.tree_inventario = ttk.Treeview(f, columns=cols, show="headings", height=6)
        for c, w in zip(cols, (210, 110, 110, 60, 90, 70, 50, 80, 70, 60)):
            self.tree_inventario.heading(c, text=c)
            self.tree_inventario.column(c, width=w, anchor="center")
        self.tree_inventario.pack(fill="both", expand=True, padx=6, pady=6)

        # Sesiones bladeRF (dataset v3) contra nucleo.METAS_DATASET_REAL
        marco_bl = ttk.LabelFrame(f, text="Dataset v3 (bladeRF): metas de protocolo_dataset_real.md §4")
        marco_bl.pack(fill="both", expand=True, padx=6, pady=(0, 6))
        self.lbl_inv_bl = ttk.Label(marco_bl, text="", wraplength=1000)
        self.lbl_inv_bl.pack(fill="x", padx=4)
        self.inv_bl_progresos = {}
        for clave, etiqueta in (("muestras_validas", "Muestras válidas"),
                                ("fraccion_ocupados", "Fracción de slots ocupados"),
                                ("ubicaciones", "Ubicaciones"),
                                ("franjas", "Ubicaciones con ≥3 franjas"),
                                ("canales", "Canales representados")):
            fila = ttk.Frame(marco_bl)
            fila.pack(fill="x", pady=1)
            ttk.Label(fila, text=etiqueta, width=28).pack(side="left")
            barra = ttk.Progressbar(fila, orient="horizontal", mode="determinate", length=300, maximum=100)
            barra.pack(side="left", padx=6)
            lbl = ttk.Label(fila, text="")
            lbl.pack(side="left")
            self.inv_bl_progresos[clave] = (barra, lbl)
        cols_bl = ("carpeta", "zona", "fecha", "hora", "franja", "serie", "ganancia_db", "n_capturas",
                   "muestras_validas", "ocupados", "simulada", "parcial", "error")
        self.tree_inv_bl = ttk.Treeview(marco_bl, columns=cols_bl, show="headings", height=6)
        for c, w in zip(cols_bl, (190, 95, 85, 50, 70, 80, 70, 70, 95, 65, 60, 55, 140)):
            self.tree_inv_bl.heading(c, text=c)
            self.tree_inv_bl.column(c, width=w, anchor="center")
        self.tree_inv_bl.pack(fill="both", expand=True, padx=4, pady=4)

        self._refrescar_inventario()

    def _refrescar_inventario_bl(self):
        if not hasattr(self, "tree_inv_bl"):
            return
        inv = rb.inventario_bladerf(self.rutas_bladerf["sesiones"])
        self.tree_inv_bl.delete(*self.tree_inv_bl.get_children())
        for fila in inv["filas"]:
            self.tree_inv_bl.insert("", "end", values=tuple(fila.get(c, "") for c in self.tree_inv_bl["columns"]))
        for clave, m in inv["metas"].items():
            barra, lbl = self.inv_bl_progresos[clave]
            barra.config(value=min(100, 100 * m["valor"] / m["minimo"]) if m["minimo"] else 100)
            lbl.config(text=f"{m['valor']}/{m['minimo']}" + ("" if m["cumple"] else "  (no cumple)"))
        self.lbl_inv_bl.config(
            text=f"{len(inv['filas'])} sesiones en {self.rutas_bladerf['sesiones']}"
                 + ("  — HAY SESIONES SIMULADAS (no cuentan como dataset real)" if inv["hay_simuladas"] else "")
                 + (f"  — parciales: {inv['parciales']}" if inv["parciales"] else "")
                 + f"  | franjas por ubicación: {inv['franjas_por_ubicacion']}")

    def _refrescar_inventario(self):
        self._refrescar_inventario_bl()
        filas = listar_sesiones()
        self.tree_inventario.delete(*self.tree_inventario.get_children())
        if not filas:
            self.lbl_inv_resumen.config(text="Todavía no hay ninguna sesión etiquetada en IA/dataset_real/.")
            for barra, lbl in self.inv_progresos.values():
                barra.config(value=0)
                lbl.config(text="0")
            return

        for fila in filas:
            self.tree_inventario.insert("", "end", values=tuple(fila[c] for c in (
                "carpeta", "zona", "distrito", "hora", "fecha", "ganancia_db", "lna", "n_muestras", "ocupados", "libres")))

        total = sum(f["n_muestras"] for f in filas)
        n_localidades = len({f["distrito"] for f in filas})
        n_horas = len({f["hora"] for f in filas})
        self.lbl_inv_resumen.config(
            text=f"{total} muestras totales, {n_localidades} localidades distintas, {n_horas} sesiones de horario distintas")

        for clave, valor, meta in (
            ("muestras", total, META_MUESTRAS),
            ("localidades", n_localidades, META_LOCALIDADES),
            ("horas", n_horas, META_SESIONES_HORARIO),
        ):
            barra, lbl = self.inv_progresos[clave]
            barra.config(value=min(100, 100 * valor / meta))
            lbl.config(text=f"{valor}/{meta}")

    # ── Tab: Hardware ────────────────────────────────────────────────────
    def _construir_tab_hw(self):
        f = self.tab_hw
        top = ttk.Frame(f)
        top.pack(fill="x", padx=6, pady=6)
        self.lbl_hw_estado = ttk.Label(top, text="")
        self.lbl_hw_estado.pack(side="left")
        ttk.Button(top, text="Correr rtl_test -t (unos segundos)", command=self._on_rtl_test).pack(side="left", padx=10)
        ttk.Button(top, text="Detectar bladeRF (bladeRF-cli -p)", command=self._on_bladerf_probe).pack(side="left")

        self.txt_hw_salida = tk.Text(f, height=20, state="disabled", wrap="word")
        self.txt_hw_salida.pack(fill="both", expand=True, padx=6, pady=6)

        ttk.Label(
            f, text="El mensaje '[R82XX] PLL not locked!' es cosmético en este equipo "
                    "(verificado contra captura real), no indica una falla. Ver CLAUDE.md.",
            wraplength=950,
        ).pack(fill="x", padx=6, pady=(0, 6))

    def _on_rtl_test(self):
        self.txt_hw_salida.config(state="normal")
        self.txt_hw_salida.delete("1.0", "end")
        self.txt_hw_salida.insert("end", "Corriendo rtl_test...\n")
        self.txt_hw_salida.config(state="disabled")

        def trabajo():
            salida = ejecutar_rtl_test()
            self._cola.put(("rtl_test_ok", salida))

        threading.Thread(target=trabajo, daemon=True).start()

    def _on_bladerf_probe(self):
        self._texto_bl(self.txt_hw_salida, "Corriendo bladeRF-cli -p...", limpiar=True)

        def trabajo():
            presente = rb.bladerf_presente()
            salida = rb.probar_bladerf()
            self._cola.put(("rtl_test_ok", f"lsusb {rb.USB_ID_BLADERF2}: "
                                           f"{'presente' if presente else 'ausente'}\n\n{salida}"))

        threading.Thread(target=trabajo, daemon=True).start()

    # ── Cola de resultados de hilos de fondo ────────────────────────────
    def _procesar_cola(self):
        try:
            while True:
                mensaje = self._cola.get_nowait()
                tipo = mensaje[0]
                if tipo == "scan_ok":
                    self._mostrar_resultado_scan(*mensaje[1:])
                elif tipo == "scan_error":
                    self.btn_scan.config(state="normal")
                    self.lbl_scan_estado.config(text="")
                    messagebox.showerror("Error en el barrido", mensaje[1])
                elif tipo == "rnf_ok":
                    self._mostrar_resultado_rnf(mensaje[1])
                elif tipo == "rnf_error":
                    self.btn_rnf.config(state="normal")
                    self.lbl_rnf_estado.config(text="")
                    messagebox.showerror(
                        "No se pudo consultar el RNF",
                        f"{mensaje[1]}\n\nSe puede seguir con un CSV manual "
                        "(ver IA/herramientas/etiquetar_rnf.py --generar-plantilla-rnf).",
                    )
                elif tipo == "captura_progreso":
                    i, total, canal = mensaje[1], mensaje[2], mensaje[3]
                    self.barra_progreso.config(value=i + 1)
                    self.lbl_captura_estado.config(text=f"Canal {canal} ({i + 1}/{total})...")
                elif tipo == "captura_aviso":
                    self._log_aviso(mensaje[1])
                elif tipo == "captura_error":
                    self.btn_capturar.config(state="normal")
                    messagebox.showerror("Error de captura", mensaje[1])
                elif tipo == "captura_ok":
                    n_escritos, n_gris, salida_dir = mensaje[1], mensaje[2], mensaje[3]
                    self.lbl_captura_estado.config(text=f"{n_escritos} muestras escritas en {salida_dir} ({n_gris} omitidas por zona gris)")
                    self._actualizar_estado_captura()
                    self._refrescar_inventario()
                elif tipo == "rtl_test_ok":
                    self.txt_hw_salida.config(state="normal")
                    self.txt_hw_salida.delete("1.0", "end")
                    self.txt_hw_salida.insert("end", mensaje[1])
                    self.txt_hw_salida.config(state="disabled")
                elif tipo == "bl_progreso":
                    hechas, total, texto = mensaje[1], mensaje[2], mensaje[3]
                    self.barra_bl.config(maximum=max(total, 1), value=hechas)
                    self.lbl_bl_estado.config(text=f"{hechas}/{total} capturas — {texto}")
                elif tipo == "bl_ok":
                    self._mostrar_resultado_bl(mensaje[1], mensaje[2])
                elif tipo == "bl_error":
                    self._ocupado_bl = False
                    self._texto_bl(self.txt_bl, f"ERROR: {mensaje[1]}")
                    self._actualizar_estado_captura()
                    self._refrescar_inventario()
                    messagebox.showerror("Error en la sesión bladeRF", mensaje[1])
                elif tipo == "cal_progreso":
                    self.lbl_cal_estado.config(text=mensaje[1])
                elif tipo in ("cal_ok", "cal_error"):
                    self._ocupado_bl = False
                    self.lbl_cal_estado.config(text="Listo." if tipo == "cal_ok" else "Error.")
                    self._texto_bl(self.txt_cal, mensaje[1] if tipo == "cal_ok" else f"ERROR: {mensaje[1]}")
                    self._refrescar_pisos()
                    if tipo == "cal_error":
                        messagebox.showerror("Error en la calibración", mensaje[1])
        except queue.Empty:
            pass
        self.after(150, self._procesar_cola)


def main():
    ap = argparse.ArgumentParser(description="Recolector de dataset real TVWS (RTL-SDR v2 / bladeRF v3)")
    ap.add_argument("--backend", choices=rb.BACKENDS, default="bladerf-cli",
                    help="captura bladeRF: bladerf-cli (hardware) o simulado (sin hardware)")
    ap.add_argument("--equipo", choices=("bladerf", "rtl"), default="bladerf",
                    help="equipo seleccionado al abrir")
    ap.add_argument("--dir-bladerf", default=None,
                    help=f"raíz de datos del bladeRF (default {rb.DATOS_BLADERF_DIR})")
    a = ap.parse_args()
    app = RecolectorApp(backend=a.backend, equipo=EQUIPO_BLADERF if a.equipo == "bladerf" else EQUIPO_RTL,
                        dir_bladerf=a.dir_bladerf)
    app.mainloop()


if __name__ == "__main__":
    main()

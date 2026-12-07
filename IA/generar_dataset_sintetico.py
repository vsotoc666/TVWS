"""
generar_dataset_sintetico.py
============================
Generador de dataset sintético v3 (07/12/2026): capturas I/Q de 18.432 MHz.

Por qué cambió (reformulación del 09/11/2026, `IA/README.md`):
  - El bladeRF ya no puede capturar 56 MHz en campo (LO compartido RX1/RX2,
    tasa de interfaz fija de 18.432 MSPS). Cada captura ve 2-3 canales.
  - El generador v2 dibujaba el espectro directamente en dB, con un solo
    periodograma de ruido (otra estadística que la de calcular_psd), fuga al
    vecino invertida y SNR de ocupados entre 10 y 35 dB: el AUC de 1.0 del
    modelo v2 medía una tarea demasiado fácil.

Qué hace v3:
  - Simula MUESTRAS I/Q y las pasa por el mismo `calcular_psd` que la
    inferencia, así que la estadística del ruido es la real.
  - Geometrías VS2 (LO en el borde entre dos canales, 1 ms) y VS1 (LO en el
    centro del canal activo, ~4.17 ms).
  - ISDB-Tb: meseta de 5.572 MHz desplazada +1/7 MHz del centro del canal
    (`claudedocs/espectro_tv_digital_peru.md` §3.1), multitrayecto y hombros
    de intermodulación que decaen al alejarse del canal.
  - NTSC-M opcional (--prob_ntsc): portadoras de video, color y audio.
  - Receptor: filtro del AD9361 (ondulación + caída en los bordes), piso de
    cuantización, fuga DC del LO e imagen I/Q.
  - El piso calibrado que ve el modelo tiene error de calibración (±0.25 dB)
    y no incluye el ruido ambiente (0-3 dB en la mitad de las capturas), que
    en campo sube el piso real por encima de la calibración con carga de 50 Ω.
  - SNR de ocupados de -8 a +50 dB (SNR de canal: potencia del primario sobre
    el ruido en 5.572 MHz), con 40 % de los casos bajo +6 dB.

Etiquetas por captura (N_SLOTS=4 slots; ver nucleo.offsets_geometria):
  etiquetas (4,)  1 ocupado, 0 libre, -1 sin etiqueta (slot vacío o canal
                  visible en menos del 30 %)
  margen_db (4,)  -10·log10(1 + potencia media sobre el piso en la ventana
                  del canal): 0 = limpio, negativo = hay potencia (del primario
                  si está ocupado, residual de vecinos/imagen si está libre)
  snr_db (4,)     SNR de canal del primario (NaN si libre)
  fraccion (4,)   fracción visible de la ventana del canal
  tipo_senal (4,) -1 sin slot, 0 libre, 1 ISDB-Tb, 2 NTSC-M

Uso:
  python generar_dataset_sintetico.py --n_muestras 12000 --salida ./dataset_v3
  python generar_dataset_sintetico.py --n_muestras 12000 --prob_ntsc 0.15 --salida ./dataset_v3_ntsc
"""

import os
import json
import argparse
import numpy as np
from tqdm import tqdm

from nucleo import (
    FS_SENSADO_HZ, PSD_LENGTH, MUESTRAS_VS1, MUESTRAS_VS2, N_SLOTS,
    GEOMETRIA_VS1, GEOMETRIA_VS2, MEDIA_VENTANA_CANAL_MHZ, MEDIA_ZONA_DC_MHZ,
    MEDIA_BANDA_UTIL_MHZ,
    FRACCION_MIN_ETIQUETA, offsets_geometria, fraccion_visible,
    calcular_psd, corregir_dc_offset, psd_sobre_piso, frecuencias_bins_mhz,
)

FS_MHZ = FS_SENSADO_HZ / 1e6

# ISDB-Tb (ABNT NBR 15601): meseta de 5.572 MHz, centro desplazado +1/7 MHz
ANCHO_ISDB_MHZ = 5.572
OFFSET_ISDB_MHZ = 1.0 / 7.0

# NTSC-M respecto al centro del canal (borde inferior + 1.25 / 4.83 / 5.75)
F_VIDEO_NTSC = 1.25 - 3.0
F_COLOR_NTSC = 4.83 - 3.0
F_AUDIO_NTSC = 5.75 - 3.0

TIPO_SIN_SLOT, TIPO_LIBRE, TIPO_ISDB, TIPO_NTSC = -1, 0, 1, 2

# Canales simulados por geometría (offset del centro respecto al LO, MHz).
# Incluyen canales sin etiqueta cuyos hombros llegan a la banda capturada.
OFFSETS_SIMULADOS = {
    GEOMETRIA_VS2: [-15.0, -9.0, -3.0, 3.0, 9.0, 15.0],
    GEOMETRIA_VS1: [-12.0, -6.0, 0.0, 6.0, 12.0],
}


# ─────────────────────────────────────────────────────────────────────────────
# COMPONENTES ESPECTRALES (densidad relativa al ruido térmico, lineal)
# ─────────────────────────────────────────────────────────────────────────────

def densidad_isdb(f: np.ndarray, offset: float, snr_db: float,
                  rng: np.random.Generator) -> np.ndarray:
    """
    Densidad de un ISDB-Tb centrado en `offset` (centro del canal). Dentro de
    la meseta vale 10^(snr/10) en promedio, de modo que la potencia sobre
    5.572 MHz es la SNR de canal pedida.
    """
    fc = offset + OFFSET_ISDB_MHZ
    d = np.abs(f - fc)
    media = ANCHO_ISDB_MHZ / 2
    nivel = 10 ** (snr_db / 10)

    # Meseta con bordes de ~30 kHz (filtro de máscara del transmisor)
    borde = 0.03
    meseta = 0.5 * (1.0 - np.tanh((d - media) / (borde / 2)))   # logística sin overflow

    # Multitrayecto: 1-2 ecos con retardo 0.3-5 µs -> ondulación en frecuencia
    h = np.ones_like(f, dtype=complex)
    for _ in range(int(rng.integers(0, 3))):
        a = rng.uniform(0.05, 0.5)
        tau_us = rng.uniform(0.3, 5.0)
        h += a * np.exp(-2j * np.pi * (f - fc) * tau_us + 1j * rng.uniform(0, 2 * np.pi))
    rizo = np.abs(h) ** 2
    rizo /= np.mean(rizo[d <= media]) if np.any(d <= media) else 1.0

    # Hombros de intermodulación del transmisor: arrancan 38-55 dB bajo la
    # meseta en el borde del canal y caen ~6-10 dB/MHz al alejarse
    arranque = rng.uniform(38, 55)
    caida = rng.uniform(6, 10)
    fuera = np.clip(d - media, 0, None)
    hombro = 10 ** (-(arranque + caida * fuera) / 10) * (d > media)

    return nivel * (meseta * rizo + hombro)


def densidad_ntsc_continua(f: np.ndarray, offset: float, p_total: float,
                           rng: np.random.Generator) -> np.ndarray:
    """
    Parte continua de un NTSC-M (bandas laterales de luminancia y audio FM),
    como densidad relativa al ruido. Las portadoras van aparte como tonos.
    p_total: potencia total del canal relativa a N0·1 MHz.
    """
    fv = offset + F_VIDEO_NTSC
    fa = offset + F_AUDIO_NTSC
    dist = f - fv
    caida_inf = rng.uniform(20, 30)    # dB/MHz (banda lateral vestigial)
    caida_sup = rng.uniform(4, 9)      # dB/MHz
    forma = np.where(dist < 0, 10 ** (caida_inf * dist / 10), 10 ** (-caida_sup * dist / 10))
    forma[(dist > 4.2) | (dist < -1.25)] = 0.0
    lum = forma / (np.sum(forma) * (f[1] - f[0]) + 1e-12)          # integra a 1 (por MHz)
    audio = np.exp(-0.5 * ((f - fa) / 0.025) ** 2)
    audio /= np.sum(audio) * (f[1] - f[0]) + 1e-12
    rel_audio = 10 ** (-rng.uniform(7, 15) / 10)
    return p_total * (0.35 * lum + 0.5 * rel_audio * audio)


def respuesta_ad9361(f: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """|H(f)|² del filtro de recepción: ondulación suave y caída en los bordes."""
    ripple = rng.uniform(0.1, 0.4) * np.sin(2 * np.pi * rng.uniform(0.05, 0.15) * f
                                             + rng.uniform(0, 2 * np.pi))
    inicio = rng.uniform(7.6, 8.0)
    fondo = rng.uniform(20, 30)
    caida = -fondo * np.clip((np.abs(f) - inicio) / (FS_MHZ / 2 - inicio), 0, None) ** 2
    return 10 ** ((ripple + caida) / 10)


# ─────────────────────────────────────────────────────────────────────────────
# UNA CAPTURA
# ─────────────────────────────────────────────────────────────────────────────

def _snr_aleatoria(rng: np.random.Generator) -> float:
    return rng.uniform(-8, 6) if rng.random() < 0.4 else rng.uniform(6, 50)


def generar_captura(geometria: int, ocupacion_media: float,
                    rng: np.random.Generator, prob_ntsc: float = 0.0) -> dict:
    n = MUESTRAS_VS2 if geometria == GEOMETRIA_VS2 else MUESTRAS_VS1
    f = np.fft.fftfreq(n, d=1.0 / FS_MHZ)          # MHz, orden FFT
    df = FS_MHZ / n

    # Ocupación de la sesión (Beta centrada en ocupacion_media)
    a, b = ocupacion_media * 6, (1 - ocupacion_media) * 6
    p_sesion = rng.beta(max(a, 0.5), max(b, 0.5))

    offsets = OFFSETS_SIMULADOS[geometria]
    estado, tipo, snr = {}, {}, {}
    for off in offsets:
        ocupado = rng.random() < p_sesion
        estado[off] = int(ocupado)
        if ocupado:
            tipo[off] = TIPO_NTSC if (prob_ntsc > 0 and rng.random() < prob_ntsc) else TIPO_ISDB
            snr[off] = _snr_aleatoria(rng)
        else:
            tipo[off] = TIPO_LIBRE
            snr[off] = np.nan

    # Densidad de los primarios (relativa al ruido térmico) y tonos NTSC
    dens = np.zeros(n)
    tonos = []   # (f_mhz, potencia relativa a la varianza del ruido)
    b_ref = ANCHO_ISDB_MHZ / FS_MHZ      # fracción de la banda que ocupa B_ref
    for off in offsets:
        if not estado[off]:
            continue
        if tipo[off] == TIPO_ISDB:
            dens += densidad_isdb(f, off, snr[off], rng)
        else:
            p_tot = 10 ** (snr[off] / 10) * ANCHO_ISDB_MHZ      # en unidades N0·MHz
            dens += densidad_ntsc_continua(f, off, p_tot, rng)
            p_var = 10 ** (snr[off] / 10) * b_ref               # en unidades de varianza
            tonos.append((off + F_VIDEO_NTSC, 0.5 * p_var))
            tonos.append((off + F_COLOR_NTSC, 0.5 * p_var * 10 ** (-rng.uniform(15, 25) / 10)))

    # Señal en el tiempo: ruido gaussiano coloreado por la densidad
    x_f = (rng.standard_normal(n) + 1j * rng.standard_normal(n)) / np.sqrt(2)
    sig = np.sqrt(n) * np.fft.ifft(np.sqrt(dens) * x_f)
    t = np.arange(n) / FS_MHZ    # µs
    for f_t, p_t in tonos:
        if abs(f_t) < FS_MHZ / 2:
            sig += np.sqrt(p_t) * np.exp(2j * np.pi * f_t * t + 1j * rng.uniform(0, 2 * np.pi))

    # Imagen I/Q (rechazo 50-65 dB tras la calibración de seguimiento)
    eps = 10 ** (-rng.uniform(50, 65) / 20)
    sig = sig + eps * np.conj(sig)

    # Ruido térmico + ambiente (este último no lo incluye la calibración)
    ambiente_db = rng.uniform(0, 3) if rng.random() < 0.5 else 0.0
    ruido = (rng.standard_normal(n) + 1j * rng.standard_normal(n)) / np.sqrt(2)
    ruido *= np.sqrt(10 ** (ambiente_db / 10))

    # Filtro del receptor sobre señal + ruido, luego cuantización y fuga DC
    h2 = respuesta_ad9361(f, rng)
    rx = np.fft.ifft(np.sqrt(h2) * np.fft.fft(sig + ruido))
    q = 10 ** (-25 / 10)
    rx += np.sqrt(q) * (rng.standard_normal(n) + 1j * rng.standard_normal(n)) / np.sqrt(2)
    dc_db = rng.uniform(0, 15)     # sobre el ruido de un bin de 48 kHz
    rx += np.sqrt(10 ** (dc_db / 10) / PSD_LENGTH) * np.exp(1j * rng.uniform(0, 2 * np.pi))

    # PSD por el mismo camino que la inferencia
    psd_db = corregir_dc_offset(calcular_psd(rx))

    # Piso calibrado (carga de 50 Ω: térmico + filtro + cuantización), con
    # error de calibración; no ve el ruido ambiente
    fb = frecuencias_bins_mhz()
    h2_b = np.interp(fb, np.fft.fftshift(f), np.fft.fftshift(h2))
    piso_cal = 10 * np.log10(h2_b + q) + rng.normal(0, 0.25)
    psd_rel = psd_sobre_piso(psd_db, piso_cal)

    # Etiquetas por slot
    dens_img = dens + eps ** 2 * dens[(-np.arange(n)) % n]      # imagen en -f
    etiquetas = np.full(N_SLOTS, -1.0, np.float32)
    margen = np.zeros(N_SLOTS, np.float32)
    snr_out = np.full(N_SLOTS, np.nan, np.float32)
    fraccion = np.zeros(N_SLOTS, np.float32)
    tipo_out = np.full(N_SLOTS, TIPO_SIN_SLOT, np.int8)
    offs_out = np.full(N_SLOTS, np.nan, np.float32)
    for s, off in enumerate(offsets_geometria(geometria)):
        fr = fraccion_visible(off)
        offs_out[s] = off
        fraccion[s] = fr
        if fr < FRACCION_MIN_ETIQUETA:
            continue
        etiquetas[s] = estado[off]
        snr_out[s] = snr[off]
        tipo_out[s] = tipo[off]
        # Misma ventana que nucleo.mascara_bins: banda útil y sin zona DC
        ventana = (np.abs(f - off) <= MEDIA_VENTANA_CANAL_MHZ) & (np.abs(f) >= MEDIA_ZONA_DC_MHZ) \
            & (np.abs(f) <= MEDIA_BANDA_UTIL_MHZ)
        exceso = np.mean(dens_img[ventana])
        # Un tono de varianza p_t equivale a densidad media p_t·n/W en la ventana
        for f_t, p_t in tonos:
            if (abs(f_t - off) <= MEDIA_VENTANA_CANAL_MHZ and MEDIA_ZONA_DC_MHZ <= abs(f_t)
                    <= MEDIA_BANDA_UTIL_MHZ):
                exceso += p_t * n / max(int(np.sum(ventana)), 1)
        margen[s] = -10 * np.log10(1 + exceso)

    return {
        "psd_rel_db": psd_rel.astype(np.float32),
        "geometria":  np.int8(geometria),
        "offsets":    offs_out,
        "etiquetas":  etiquetas,
        "margen_db":  margen,
        "snr_db":     snr_out,
        "fraccion":   fraccion,
        "tipo_senal": tipo_out,
        "ambiente_db": np.float32(ambiente_db),
    }


# ─────────────────────────────────────────────────────────────────────────────
# CONSTRUCCIÓN DEL DATASET
# ─────────────────────────────────────────────────────────────────────────────

def construir_dataset(n_muestras: int = 12000, ocupacion_media: float = 0.4,
                      salida: str = "./dataset_v3", semilla: int = 42,
                      prob_ntsc: float = 0.0) -> dict:
    rng = np.random.default_rng(semilla)
    splits = {"train": 0.70, "val": 0.15, "test": 0.15}
    for split in splits:
        os.makedirs(os.path.join(salida, split), exist_ok=True)

    n_train = int(n_muestras * splits["train"])
    n_val = int(n_muestras * splits["val"])
    plan = ["train"] * n_train + ["val"] * n_val + ["test"] * (n_muestras - n_train - n_val)
    rng.shuffle(plan)
    contadores = {s: 0 for s in splits}

    n_valid = n_ocup = n_ntsc = n_debil = 0
    print(f"\nGenerando {n_muestras} capturas sintéticas v3 (18.432 MHz, VS1/VS2)...")
    print(f"  Ocupación media: {ocupacion_media:.0%} | NTSC-M: {prob_ntsc:.0%}")
    for split in tqdm(plan, desc="Generando"):
        geometria = GEOMETRIA_VS2 if rng.random() < 0.5 else GEOMETRIA_VS1
        m = generar_captura(geometria, ocupacion_media, rng, prob_ntsc)
        ruta = os.path.join(salida, split, f"muestra_{contadores[split]:06d}.npz")
        np.savez_compressed(ruta, **m)
        contadores[split] += 1
        val = m["etiquetas"] >= 0
        n_valid += int(val.sum())
        n_ocup += int((m["etiquetas"] == 1).sum())
        n_ntsc += int((m["tipo_senal"] == TIPO_NTSC).sum())
        n_debil += int(np.sum((m["etiquetas"] == 1) & (m["snr_db"] < 6)))

    meta = {
        "version": "v3",
        "n_muestras": n_muestras, "splits": contadores, "semilla": semilla,
        "ocupacion_media": ocupacion_media, "prob_ntsc": prob_ntsc,
        "fs_hz": FS_SENSADO_HZ, "psd_length": PSD_LENGTH,
        "muestras_vs2": MUESTRAS_VS2, "muestras_vs1": MUESTRAS_VS1,
        "etiquetas_validas": n_valid, "balance_ocupado": round(n_ocup / max(n_valid, 1), 3),
        "ocupados_ntsc": n_ntsc, "ocupados_snr_bajo_6db": n_debil,
        "nota": "psd_rel_db en dB sobre el piso calibrado; entrada = nucleo.escalar_entrada(psd_rel_db)",
    }
    with open(os.path.join(salida, "metadata.json"), "w") as fh:
        json.dump(meta, fh, indent=2)
    print(f"\nListo: {contadores} | balance ocupado {meta['balance_ocupado']:.1%} | "
          f"ocupados con SNR < 6 dB: {n_debil} | NTSC: {n_ntsc}")
    return meta


def visualizar(salida: str, n: int = 6):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from nucleo import frecuencias_bins_mhz
    d = os.path.join(salida, "train")
    archivos = sorted(os.listdir(d))[:n]
    fig, ejes = plt.subplots(n, 1, figsize=(10, 2.2 * n), sharex=True)
    fb = frecuencias_bins_mhz()
    for ax, a in zip(ejes, archivos):
        m = np.load(os.path.join(d, a))
        ax.plot(fb, m["psd_rel_db"], lw=0.7)
        txt = " | ".join(
            f"{o:+.0f}MHz:{'O' if e == 1 else 'L'}{'' if np.isnan(s) else f'({s:.0f}dB)'}"
            for o, e, s in zip(m["offsets"], m["etiquetas"], m["snr_db"]) if e >= 0)
        ax.set_title(f"{'VS1' if m['geometria'] else 'VS2'}  {txt}", fontsize=8)
        ax.set_ylabel("dB/piso")
    ejes[-1].set_xlabel("MHz respecto al LO")
    plt.tight_layout()
    ruta = os.path.join(salida, "verificacion_visual_v3.png")
    plt.savefig(ruta, dpi=110)
    print(f"Figura: {ruta}")


def main():
    p = argparse.ArgumentParser(description="Dataset sintético v3 (capturas I/Q de 18.432 MHz)")
    p.add_argument("--n_muestras", type=int, default=12000)
    p.add_argument("--ocupacion_media", type=float, default=0.4)
    p.add_argument("--salida", default="./dataset_v3")
    p.add_argument("--semilla", type=int, default=42)
    p.add_argument("--prob_ntsc", type=float, default=0.0,
                   help="probabilidad de que un canal ocupado sea NTSC-M (default 0)")
    p.add_argument("--visualizar", action="store_true")
    a = p.parse_args()
    construir_dataset(a.n_muestras, a.ocupacion_media, a.salida, a.semilla, a.prob_ntsc)
    if a.visualizar:
        visualizar(a.salida)


if __name__ == "__main__":
    main()

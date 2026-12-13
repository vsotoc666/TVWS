"""
Escenas sintéticas PAREADAS VS2 + VS1 (09/12/2026), para medir la regla de
confirmación con VS1. Reusa las funciones de generar_dataset_sintetico.py y
el preprocesamiento de nucleo (iq_a_psd_rel_db); no lo copia.

Una escena = 6 canales absolutos c-2..c+3 alrededor de la posición VS2 k
(c = 14 + 2k), con la misma ocupación, tipo, SNR y forma (multitrayecto,
hombros) en las tres capturas, el mismo equipo (filtro AD9361, imagen I/Q,
fuga DC), el mismo ruido ambiente y el mismo error de calibración del piso:
  - VS2 con LO en el borde c|c+1 (1 ms)
  - VS1 centrada en c      (4.17 ms)
  - VS1 centrada en c+1    (4.17 ms)
El ruido térmico es independiente entre capturas (son ventanas distintas).
Mezclas: "v3" (sin NTSC ni refuerzo) y "v3b" (NTSC 25 % con emisión fuera de
canal, refuerzo de vecinos VS2 0.3 sobre c o c+1), como dataset_v3/_v3b.

Uso (desde IA/): python graficas_eval_v3c/conf_vs1/generar_pares.py --mezcla v3 \
    --n_escenas 2000 --semilla 101 --salida <dir>/val_v3.npz
"""
import argparse, os, sys
from multiprocessing import Pool
import numpy as np

IA = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, IA)
from nucleo import (GEOMETRIA_VS2, GEOMETRIA_VS1, MUESTRAS_VS1, MUESTRAS_VS2,
                    ERROR_CALIBRACION_PISO_DB, POSICIONES_VS2, centro_canal_mhz,
                    frecuencias_bins_mhz, iq_a_psd_rel_db)
import generar_dataset_sintetico as g

MEZCLAS = {"v3": dict(prob_ntsc=0.0, ntsc_fuera_canal=False, refuerzo=0.0),
           "v3b": dict(prob_ntsc=0.25, ntsc_fuera_canal=True, refuerzo=0.3)}
OFF_VS2 = g.OFFSETS_SIMULADOS[GEOMETRIA_VS2]          # [-15..15]


def captura(esc, geometria, shift, rng):
    """shift: offset VS2 del canal en el que se centra la VS1 (0 para VS2)."""
    n = MUESTRAS_VS2 if geometria == GEOMETRIA_VS2 else MUESTRAS_VS1
    f = np.fft.fftfreq(n, d=1.0 / g.FS_MHZ)
    offs = g.OFFSETS_SIMULADOS[geometria]
    est = {o: esc["estado"][o + shift] for o in offs}
    tip = {o: esc["tipo"][o + shift] for o in offs}
    snr = {o: esc["snr"][o + shift] for o in offs}
    formas = {o: np.random.default_rng(esc["semilla_forma"][o + shift]) for o in offs}
    sig, _, _ = g.senal_primarios(f, offs, est, tip, snr, rng, rngs_forma=formas,
                                  ntsc_fuera_canal=esc["ntsc_fuera_canal"])
    rx, info = g.receptor_ad9361(sig, f, rng, equipo=esc["equipo"], ambiente_db=esc["ambiente_db"])
    fb = frecuencias_bins_mhz()
    h2_b = np.interp(fb, np.fft.fftshift(f), np.fft.fftshift(info["h2"]))
    piso_cal = 10 * np.log10(h2_b + info["q"]) + esc["err_cal"]
    return iq_a_psd_rel_db(rx, piso_cal).astype(np.float32)


def escena(args):
    semilla, mezcla = args
    cfg = MEZCLAS[mezcla]
    rng = np.random.default_rng(semilla)
    k = int(rng.integers(len(POSICIONES_VS2)))
    a, b = 0.4 * 6, 0.6 * 6
    p_sesion = rng.beta(a, b)
    estado, tipo, snr = g.sortear_ocupacion(OFF_VS2, p_sesion, rng, cfg["prob_ntsc"])
    refuerzo = bool(cfg["refuerzo"] > 0 and rng.random() < cfg["refuerzo"])
    obj = np.nan
    if refuerzo:
        obj = g.aplicar_refuerzo_vecinos(GEOMETRIA_VS2, estado, tipo, snr, rng, cfg["prob_ntsc"])
    eq = {"ad9361": g.parametros_ad9361(rng), "eps_iq": 10 ** (-rng.uniform(50, 65) / 20),
          "dc_db": rng.uniform(0, 15), "dc_fase": rng.uniform(0, 2 * np.pi)}
    esc = {"estado": estado, "tipo": tipo, "snr": snr, "equipo": eq,
           "ambiente_db": rng.uniform(0, 3) if rng.random() < 0.5 else 0.0,
           "err_cal": rng.normal(0, ERROR_CALIBRACION_PISO_DB),
           "semilla_forma": {o: int(rng.integers(2**62)) for o in OFF_VS2},
           "ntsc_fuera_canal": cfg["ntsc_fuera_canal"]}
    psd2 = captura(esc, GEOMETRIA_VS2, 0.0, rng)
    psd1a = captura(esc, GEOMETRIA_VS1, -3.0, rng)
    psd1b = captura(esc, GEOMETRIA_VS1, 3.0, rng)
    return dict(k=k, psd2=psd2, psd1a=psd1a, psd1b=psd1b,
                estado=np.array([estado[o] for o in OFF_VS2], np.int8),
                tipo=np.array([tipo[o] for o in OFF_VS2], np.int8),
                snr=np.array([snr[o] for o in OFF_VS2], np.float32),
                ambiente_db=np.float32(esc["ambiente_db"]), refuerzo=refuerzo,
                obj=np.float32(obj))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mezcla", choices=list(MEZCLAS), required=True)
    ap.add_argument("--n_escenas", type=int, default=2000)
    ap.add_argument("--semilla", type=int, required=True)
    ap.add_argument("--salida", required=True)
    ap.add_argument("--procesos", type=int, default=8)
    a = ap.parse_args()
    semillas = [int(s.generate_state(1)[0]) for s in np.random.SeedSequence(a.semilla).spawn(a.n_escenas)]
    with Pool(a.procesos) as pool:
        res = pool.map(escena, [(s, a.mezcla) for s in semillas], chunksize=16)
    out = {key: np.stack([r[key] for r in res]) for key in res[0]}
    out["offsets_vs2"] = np.array(OFF_VS2, np.float32)
    out["mezcla"] = np.array(a.mezcla); out["semilla"] = np.int64(a.semilla)
    os.makedirs(os.path.dirname(os.path.abspath(a.salida)), exist_ok=True)
    np.savez_compressed(a.salida, **out)
    print(f"{a.salida}: {a.n_escenas} escenas, ocupados c/c+1: "
          f"{out['estado'][:, 2].mean():.2f}/{out['estado'][:, 3].mean():.2f}, refuerzo {out['refuerzo'].mean():.2f}")


if __name__ == "__main__":
    main()

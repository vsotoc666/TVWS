"""
Costo de la revocación por VS2 (09/12/2026). La regla del mapa revoca una
confirmación VS1 con cualquier lectura completa "ocupado"; en régimen, un canal
confirmado se vuelve a leer en cada VS2 de nivel 2 (~1-2 s), así que sus falsas
alarmas VS2 lo devuelven a la cola. generar_pares.py da una sola VS2 por escena;
aquí se generan N_REP VS2 adicionales de la MISMA escena (ruido térmico
independiente, misma ocupación/forma/equipo/ambiente/error de calibración) y una
VS1 centrada en c, y se mide, por t2:
  - libres confirmados (p_VS1 < t1): P(revocación) por lectura VS2 y
    P(≥1 revocación en N_REP lecturas);
  - ocupados que escaparon a la confirmación (p_VS1 < t1): P(alguna VS2
    posterior lo revoca) — el beneficio de seguridad de la revocación.
Semillas 301/302, distintas de val (101/102) y test (201/202). No calibra nada.

Uso (desde IA/): python graficas_eval_v3c/conf_vs1/revocacion_vs2.py --salida <dir>
"""
import argparse, os, sys, json
from multiprocessing import Pool
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
IA = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, IA); sys.path.insert(0, AQUI)
from nucleo import (GEOMETRIA_VS2, GEOMETRIA_VS1, ERROR_CALIBRACION_PISO_DB, POSICIONES_VS2,
                    CANAL_MIN, centro_canal_mhz, escalar_entrada)
import generar_dataset_sintetico as g
import generar_pares as gp

N_REP = 5
MODELOS = {"s6": ("modelos_v3b_s6/spectral_sense.onnx", 0.0179),
           "ens": ("modelos_v3b_ens/spectral_sense.onnx", 0.0412)}
GRILLA_T2 = [0.0153, 0.02, 0.05, 0.10, 0.20, 0.35, 0.50, 0.65]


def escena(args):
    semilla, mezcla = args
    cfg = gp.MEZCLAS[mezcla]
    rng = np.random.default_rng(semilla)
    k = int(rng.integers(len(POSICIONES_VS2)))
    p_sesion = rng.beta(0.4 * 6, 0.6 * 6)
    estado, tipo, snr = g.sortear_ocupacion(gp.OFF_VS2, p_sesion, rng, cfg["prob_ntsc"])
    if cfg["refuerzo"] > 0 and rng.random() < cfg["refuerzo"]:
        g.aplicar_refuerzo_vecinos(GEOMETRIA_VS2, estado, tipo, snr, rng, cfg["prob_ntsc"])
    eq = {"ad9361": g.parametros_ad9361(rng), "eps_iq": 10 ** (-rng.uniform(50, 65) / 20),
          "dc_db": rng.uniform(0, 15), "dc_fase": rng.uniform(0, 2 * np.pi)}
    esc = {"estado": estado, "tipo": tipo, "snr": snr, "equipo": eq,
           "ambiente_db": rng.uniform(0, 3) if rng.random() < 0.5 else 0.0,
           "err_cal": rng.normal(0, ERROR_CALIBRACION_PISO_DB),
           "semilla_forma": {o: int(rng.integers(2**62)) for o in gp.OFF_VS2},
           "ntsc_fuera_canal": cfg["ntsc_fuera_canal"]}
    psd2 = np.stack([gp.captura(esc, GEOMETRIA_VS2, 0.0, rng) for _ in range(N_REP)])
    psd1 = gp.captura(esc, GEOMETRIA_VS1, -3.0, rng)
    return dict(k=k, psd2=psd2, psd1=psd1, y=int(estado[-3.0]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n_escenas", type=int, default=1500)
    ap.add_argument("--salida", required=True)
    a = ap.parse_args()
    from inferencia import ChannelClassifier
    clfs = {m: ChannelClassifier(os.path.join(IA, r)) for m, (r, _) in MODELOS.items()}
    R, lineas = {}, []
    P = lambda s: (print(s), lineas.append(s))
    for mezcla, sem in (("v3", 301), ("v3b", 302)):
        semillas = [int(s.generate_state(1)[0]) for s in np.random.SeedSequence(sem).spawn(a.n_escenas)]
        with Pool(min(16, os.cpu_count())) as pool:
            res = pool.map(escena, [(s, mezcla) for s in semillas], chunksize=8)
        y = np.array([r["y"] for r in res])
        P(f"\n{mezcla} (semilla {sem}): {len(y)} escenas, canal c ocupado {int(y.sum())}, {N_REP} VS2 por escena")
        for m, clf in clfs.items():
            t1 = MODELOS[m][1]
            p2 = np.zeros((len(res), N_REP)); p1 = np.zeros(len(res))
            for i, r in enumerate(res):
                c = CANAL_MIN + 2 * r["k"]
                lo2 = POSICIONES_VS2[r["k"]]["centro_mhz"]
                for j in range(N_REP):
                    p2[i, j] = clf.classify_entrada(escalar_entrada(r["psd2"][j]), lo2)["canales"][c]["prob_ocupado"]
                p1[i] = clf.classify_entrada(escalar_entrada(r["psd1"]), centro_canal_mhz(c))["canales"][c]["prob_ocupado"]
            conf_lib = (y == 0) & (p1 < t1)
            esc_oc = (y == 1) & (p1 < t1)
            R[f"{mezcla}_{m}"] = filas = {}
            P(f"  {m} (t1 {t1}): libres confirmados {int(conf_lib.sum())}, ocupados que escapan a VS1 {int(esc_oc.sum())}")
            for t2 in GRILLA_T2:
                rev = p2 >= t2
                # Por lectura: entre escenas libres confirmadas
                r_lect = float(rev[conf_lib].mean())
                r_alguna = float(rev[conf_lib].any(axis=1).mean())
                # Concentración: fracción de escenas con 0, 1-4 y 5/5 revocaciones
                cnt = rev[conf_lib].sum(axis=1)
                dist = [float(np.mean(cnt == 0)), float(np.mean((cnt > 0) & (cnt < N_REP))), float(np.mean(cnt == N_REP))]
                atrapa = float(rev[esc_oc].any(axis=1).mean()) if esc_oc.any() else None
                filas[str(t2)] = dict(rev_por_lectura=r_lect, rev_alguna_en_N=r_alguna,
                                      dist_0_parcial_todas=dist, escapes_revocados=atrapa,
                                      n_escapes=int(esc_oc.sum()))
                P(f"    t2={t2:<7} revoca por lectura {r_lect:.3f} | ≥1 en {N_REP} {r_alguna:.3f} | "
                  f"escenas 0/{N_REP} {dist[0]:.3f} parcial {dist[1]:.3f} {N_REP}/{N_REP} {dist[2]:.3f} | "
                  f"escapes VS1 revocados luego: " + (f"{atrapa:.2f} de {int(esc_oc.sum())}" if atrapa is not None else "-"))
    os.makedirs(a.salida, exist_ok=True)
    with open(os.path.join(a.salida, "revocacion.json"), "w") as fh:
        json.dump(R, fh, indent=1)
    with open(os.path.join(a.salida, "revocacion.txt"), "w") as fh:
        fh.write("\n".join(lineas) + "\n")


if __name__ == "__main__":
    main()

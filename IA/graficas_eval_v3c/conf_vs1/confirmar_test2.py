"""
Confirmación en un test pareado NUEVO (semillas 401/402) de la propuesta
elegida DESPUÉS de leer la grilla de evaluar_conf_vs1.py (09/12/2026):
VS2 queda en 0.20 (valor actual de nucleo) y solo cambia el umbral VS1 al
calibrado del modelo (s6 0.0179, ensamble 0.0412). Como la grilla de test
201/202 ya se había leído, ese test deja de ser "una sola vez" para esta
celda; este archivo la evalúa una vez sobre datos no vistos. Se reportan
también, sin elegir nada, VS2 sola (umbral calibrado) y VS1 sola.

Uso (desde IA/): python graficas_eval_v3c/conf_vs1/confirmar_test2.py --datos <dir con test2_v3*.npz>
"""
import argparse, json, os, sys, warnings
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
IA = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, IA); sys.path.insert(0, AQUI)
from inferencia import ChannelClassifier
import evaluar_conf_vs1 as ev

PROPUESTAS = {"s6": dict(t2=0.20, t1=0.0179), "ens": dict(t2=0.20, t1=0.0412)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--datos", required=True)
    a = ap.parse_args()
    clfs = {m: ChannelClassifier(os.path.join(IA, ev.MODELOS[m][0])) for m in PROPUESTAS}
    R, lineas = {}, []
    P = lambda s: (print(s), lineas.append(s))
    for mz in ("v3", "v3b"):
        D = ev.puntajes(os.path.join(a.datos, f"test2_{mz}.npz"), clfs)
        P(f"test2 {mz}: {len(D['y'])} canales, {int(D['y'].sum())} ocupados")
        todos = np.ones_like(D["y"], bool)
        for m, pr in PROPUESTAS.items():
            u2cal = ev.MODELOS[m][1]
            filas = {
                f"PROPUESTA VS2<{pr['t2']} y VS1<{pr['t1']}": ev.combinada(D, m, pr["t2"], pr["t1"]),
                f"VS2 sola {u2cal}": ev.met_regla(D["y"], D[m]["p2"] < u2cal, todos),
                f"VS2 sola 0.20": ev.met_regla(D["y"], D[m]["p2"] < 0.20, todos),
                f"VS1 sola {pr['t1']}": ev.met_regla(D["y"], D[m]["p1c"] < pr["t1"], todos),
                "combinada nucleo actual 0.20/0.20": ev.combinada(D, m, 0.20, 0.20),
            }
            R[f"{m}_{mz}"] = filas
            for k, r in filas.items():
                P(f"  {m:<4} {k:<38} {r['ocup_libres']:>3}/{r['n_ocup']:<5} cp {r['cp95']:.4f}  "
                  f"Pfa_ef {r['pfa_ef']:.3f}  VS1/lib {r['vs1_por_liberado']}")
    with open(os.path.join(AQUI, "confirmacion_test2.json"), "w") as fh:
        json.dump(R, fh, indent=1, default=float)
    with open(os.path.join(AQUI, "confirmacion_test2.txt"), "w") as fh:
        fh.write(__doc__ + "\n" + "\n".join(lineas) + "\n")


if __name__ == "__main__":
    warnings.simplefilter("ignore")
    main()

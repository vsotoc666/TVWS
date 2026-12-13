"""
verificar_mapa_vs1.py
=====================
Autoverificación de la máquina de estados de confirmación con VS1 de
`inferencia.SpectralOccupancyMap` (09/12/2026). No usa el modelo ni ONNX:
alimenta el mapa con resultados por canal armados a mano, con la misma forma
que devuelve `ChannelClassifier.classify_entrada`.

Casos:
  1. VS2 libre -> pendiente_vs1 (no libre, en la cola).
  2. VS1 completa libre -> libre (confirmado).
  3. VS2 libre posterior a una confirmación vigente -> sigue libre.
  4. VS2 ocupado revoca; un VS2 libre posterior vuelve a pendiente.
  5. VS1 ocupado revoca.
  6. La confirmación vence a los EDAD_MAX_CONFIRMACION_VS1_S -> pendiente
     con motivo "confirmacion_vencida".
  7. Una VS1 parcial (fracción < FRACCION_DECISION) no confirma ni revoca.
  8. Flujo solo VS1 igual que antes; sospechoso/emergencia sin cambios.
  9. Fuente desconocida libre -> pendiente (no confirma).
 10. Cola ordenada por margen (mayor primero).
 11. requerir_confirmacion_vs1=False reproduce el comportamiento anterior.

Uso (desde IA/):  python herramientas/verificar_mapa_vs1.py
Sale con código 1 si falla algún caso.
"""

import os
import sys

HERRAMIENTAS = os.path.dirname(os.path.abspath(__file__))
IA = os.path.dirname(HERRAMIENTAS)
if IA not in sys.path:
    sys.path.insert(0, IA)

from nucleo import (GEOMETRIA_VS2, FRACCION_DECISION, EDAD_MAX_CONFIRMACION_VS1_S, ESTADO_PENDIENTE_VS1,
                    umbral_libre)
from inferencia import SpectralOccupancyMap

U_VS1, U_VS2 = umbral_libre("VS1"), umbral_libre("VS2")
FALLOS = []


def res(**canales):
    """res(c20=(p, margen, fraccion), ...) -> dict con la forma de classify_entrada."""
    out = {}
    for k, (p, m, fr) in canales.items():
        out[int(k[1:])] = {"prob_ocupado": p, "margen_db": m, "fraccion": fr,
                           "decide": fr >= FRACCION_DECISION, "estado": None}
    return {"canales": out, "inference_ms": 0.0}


def chequear(nombre, cond):
    print(f"  [{'OK ' if cond else 'FALLA'}] {nombre}")
    if not cond:
        FALLOS.append(nombre)


def main():
    libre2, libre1 = U_VS2 * 0.25, U_VS1 * 0.25
    t = 1000.0

    print("Con confirmación VS1 (default)")
    m = SpectralOccupancyMap()
    chequear("default requerir_confirmacion_vs1=True", m.requerir_confirmacion_vs1)

    # 1
    m.actualizar(res(c20=(libre2, -0.1, 1.0), c21=(0.9, -20.0, 1.0)), t, "VS2")
    a = m.mapa_actual(t + 0.1)
    chequear("1. VS2 libre -> pendiente_vs1", a["canales"][20]["estado"] == ESTADO_PENDIENTE_VS1
             and not a["canales"][20]["libre"])
    chequear("1. no aparece en libres_por_indice", 20 not in a["libres_por_indice"])
    chequear("1. aparece en pendientes_vs1", a["pendientes_vs1"] == [20])
    cola = m.cola_confirmacion_vs1(t + 0.1)
    chequear("1. cola = [20] con motivo candidato_vs2",
             [d["canal"] for d in cola] == [20] and cola[0]["motivo"] == "candidato_vs2")
    chequear("1. ocupado VS2 sigue ocupado/sospechoso",
             a["canales"][21]["estado"] == "sospechoso" and not a["canales"][21]["libre"])

    # 2
    m.actualizar(res(c20=(libre1, -0.1, 1.0)), t + 1, "VS1")
    a = m.mapa_actual(t + 1.1)
    chequear("2. VS1 libre completa -> libre", a["canales"][20]["libre"]
             and a["canales"][20]["estado"] == "libre" and a["canales"][20]["confirmado_vs1"])
    chequear("2. sale de la cola", m.cola_confirmacion_vs1(t + 1.1) == [])

    # 3
    m.actualizar(res(c20=(libre2, -0.1, 1.0)), t + 2, "VS2")
    a = m.mapa_actual(t + 2.1)
    chequear("3. VS2 libre con confirmación vigente -> sigue libre", a["canales"][20]["libre"])

    # 4
    m.actualizar(res(c20=(0.5, -3.0, 1.0)), t + 3, "VS2")
    a = m.mapa_actual(t + 3.1)
    chequear("4. VS2 ocupado revoca", not a["canales"][20]["libre"]
             and a["canales"][20]["estado"] == "ocupado")
    m.actualizar(res(c20=(libre2, -0.1, 1.0)), t + 4, "VS2")
    a = m.mapa_actual(t + 4.1)
    chequear("4. VS2 libre tras revocar -> pendiente (la confirmación no revive)",
             a["canales"][20]["estado"] == ESTADO_PENDIENTE_VS1)

    # 5
    m.actualizar(res(c20=(libre1, -0.1, 1.0)), t + 5, "VS1")
    m.actualizar(res(c20=(U_VS1, -2.0, 1.0)), t + 6, "VS1")   # justo en el umbral = ocupado
    a = m.mapa_actual(t + 6.1)
    chequear("5. VS1 ocupado (p = umbral) revoca", not a["canales"][20]["libre"])
    m.actualizar(res(c20=(libre2, -0.1, 1.0)), t + 7, "VS2")
    chequear("5. y el VS2 libre siguiente queda pendiente",
             m.mapa_actual(t + 7.1)["canales"][20]["estado"] == ESTADO_PENDIENTE_VS1)

    # 6
    m.actualizar(res(c20=(libre1, -0.1, 1.0)), t + 8, "VS1")
    edad = EDAD_MAX_CONFIRMACION_VS1_S
    chequear("6. libre justo antes de vencer", m.mapa_actual(t + 8 + edad - 0.01)["canales"][20]["libre"])
    a = m.mapa_actual(t + 8 + edad + 0.01)
    chequear("6. vencida -> pendiente", a["canales"][20]["estado"] == ESTADO_PENDIENTE_VS1
             and not a["canales"][20]["libre"])
    cola = m.cola_confirmacion_vs1(t + 8 + edad + 0.01)
    chequear("6. motivo confirmacion_vencida",
             len(cola) == 1 and cola[0]["motivo"] == "confirmacion_vencida")

    # 7
    m2 = SpectralOccupancyMap()
    m2.actualizar(res(c30=(libre2, -0.1, 1.0)), t, "VS2")
    m2.actualizar(res(c30=(libre1, -0.1, FRACCION_DECISION - 0.05)), t + 1, "VS1")
    a = m2.mapa_actual(t + 1.1)
    chequear("7. VS1 parcial no confirma", a["canales"][30]["estado"] == ESTADO_PENDIENTE_VS1
             and 30 in a["evidencia_parcial"])
    m2.actualizar(res(c30=(libre1, -0.1, 1.0)), t + 2, "VS1")
    m2.actualizar(res(c30=(0.99, -20.0, 0.5)), t + 3, "VS1")
    chequear("7. parcial ocupada no revoca (comportamiento previo de las parciales)",
             m2.mapa_actual(t + 3.1)["canales"][30]["libre"])

    # 8
    m3 = SpectralOccupancyMap()
    m3.actualizar(res(c25=(libre1, -0.1, 1.0), c24=(0.7, -5.0, 0.964), c26=(0.97, -25.0, 0.964)),
                  t, "VS1")
    a = m3.mapa_actual(t + 0.15)
    chequear("8. solo VS1: libre sin VS2 previa", a["canales"][25]["libre"])
    chequear("8. vecino VS1 completo (fracción 0.964) con p 0.7 -> sospechoso",
             a["canales"][24]["estado"] == "sospechoso")
    chequear("8. p 0.97 -> emergencia", a["canales"][26]["estado"] == "emergencia")
    chequear("8. geometria='VS1' manda sobre fuente",
             (lambda mm: (mm.actualizar(res(c40=(libre1, 0.0, 1.0)), t, "x", geometria="VS1"),
                          mm.mapa_actual(t)["canales"][40]["libre"])[1])(SpectralOccupancyMap()))

    # 9
    m4 = SpectralOccupancyMap()
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        m4.actualizar(res(c33=(0.001, 0.0, 1.0)), t, "desconocida")
    chequear("9. fuente desconocida libre -> pendiente",
             m4.mapa_actual(t)["canales"][33]["estado"] == ESTADO_PENDIENTE_VS1)

    # 10
    m5 = SpectralOccupancyMap()
    m5.actualizar(res(c14=(libre2, -1.5, 1.0), c15=(libre2, -0.05, 1.0)), t, "VS2")
    m5.actualizar(res(c40=(libre2 * 2, -0.05, 1.0), c41=(libre2, -0.6, 1.0)), t + 1, "VS2")
    orden = [d["canal"] for d in m5.cola_confirmacion_vs1(t + 2)]
    chequear(f"10. cola por margen desc, luego p asc: {orden}", orden == [15, 40, 41, 14])

    print("Sin confirmación VS1 (requerir_confirmacion_vs1=False)")
    v = SpectralOccupancyMap(requerir_confirmacion_vs1=False)
    v.actualizar(res(c20=(libre2, -0.1, 1.0), c21=(0.3, -3.0, 1.0)), t, "VS2")
    a = v.mapa_actual(t + 0.1)
    chequear("11. VS2 libre -> libre (comportamiento anterior)",
             a["canales"][20]["libre"] and a["canales"][20]["estado"] == "libre")
    chequear("11. libres_por_indice = [20], sin pendientes",
             a["libres_por_indice"] == [20] and a["pendientes_vs1"] == [])
    chequear("11. cola vacía", v.cola_confirmacion_vs1(t) == [])
    chequear("11. sin vencimiento", v.mapa_actual(t + 10 * EDAD_MAX_CONFIRMACION_VS1_S)
             ["canales"][20]["libre"])

    print("Casos borde (geometría del LO, lecturas viejas, reloj)")
    import warnings as _w
    m = SpectralOccupancyMap()
    r = res(c20=(libre1, -0.1, 1.0)); r["geometria"] = GEOMETRIA_VS2
    with _w.catch_warnings():
        _w.simplefilter("ignore")
        m.actualizar(r, t, "VS1")
    chequear("12. captura con LO VS2 marcada VS1 no confirma",
             m.mapa_actual(t + 0.1)["canales"][20]["estado"] == ESTADO_PENDIENTE_VS1)
    m = SpectralOccupancyMap()
    m.actualizar(res(c20=(libre1, -0.1, 1.0)), t, "VS1")     # dict sin "geometria"
    chequear("13. dict sin 'geometria': VS1 libre confirma", m.mapa_actual(t + 0.1)["canales"][20]["libre"])
    m = SpectralOccupancyMap()
    m.actualizar(res(c20=(0.9, -20.0, 1.0)), t + 10, "VS2")
    m.actualizar(res(c20=(libre1, -0.1, 1.0)), t + 5, "VS1")  # llega tarde, más vieja
    a = m.mapa_actual(t + 11)["canales"][20]
    chequear("14. VS1 libre vieja tras VS2 ocupada nueva: se ignora", not a["libre"]
             and not a["confirmado_vs1"] and a["prob_ocupado"] == 0.9)
    m = SpectralOccupancyMap()
    m.actualizar(res(c20=(libre1, -0.1, 1.0)), t, "VS1")
    a = m.mapa_actual(t - 1)["canales"][20]
    chequear("15. ahora < confirmación: pendiente y confirmado_vs1 False",
             a["estado"] == ESTADO_PENDIENTE_VS1 and not a["libre"] and not a["confirmado_vs1"])
    cola = m.cola_confirmacion_vs1(t - 1)
    chequear("15. cola con motivo reloj_inconsistente",
             len(cola) == 1 and cola[0]["motivo"] == "reloj_inconsistente")

    print(f"\n{'TODO OK' if not FALLOS else f'{len(FALLOS)} FALLOS: {FALLOS}'}")
    return 1 if FALLOS else 0


if __name__ == "__main__":
    sys.exit(main())

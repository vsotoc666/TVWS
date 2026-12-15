#!/usr/bin/env python3
"""T06 — LNA BT-200 en un RX: ¿el bias-tee lo enciende y da ganancia?

El BT-200 de Nuand es un LNA que se alimenta por el bias-tee del bladeRF y **solo va en
puertos RX**. Con el bias-tee apagado queda en bypass (≈ 4 dB de pérdida); encendido da
≈ +20 dB a 200 MHz y ≈ +16 dB a 2.4 GHz (`SPECS EQUIPOS/ACCESORIOS_BLADERF.md`). Su MMIC
está especificado desde 0.5 GHz: 470-500 MHz queda fuera, así que aquí no se prueba ahí.

Conexión:

    antena tribanda ── BT-200 ── RX1 (o RX2)        TX1/TX2 sin nada; el otro RX en 50 Ω o sin nada

Alimentación externa de 5 V en el bladeRF recomendada (Nuand la recomienda con BT-xxx).

Qué comprueba, en cada frecuencia: captura con bias-tee apagado y encendido, misma
ganancia RX, y compara:
- El pico de señal más fuerte sube ≥ 10 dB al encender (esperado ≈ ganancia + 4 dB de bypass).
- El bias-tee se lee encendido/apagado como se pidió.
- Sin saturación con el LNA encendido (si satura, bajar --ganancia).

Ejemplo:
    ~/envs/SDR/bin/python t06_bt200_lna.py --serial <s> --etiqueta A --rx rx1
"""

from __future__ import annotations

import numpy as np

import comun as K

FRECUENCIAS_MHZ = [587, 770, 881.5, 1960]
N = 1 << 19


def main():
    ap = K.argumentos_comunes(__doc__)
    ap.add_argument("--rx", choices=["rx1", "rx2"], default="rx1")
    ap.add_argument("--ganancia", type=float, default=10, help="ganancia RX fija, baja a propósito")
    ap.add_argument("--frecuencias_mhz", type=float, nargs="+", default=FRECUENCIAS_MHZ)
    args = ap.parse_args()
    rx = args.rx

    plt = K.figura()
    criterios, filas = [], []
    fig, ejes = plt.subplots(1, len(args.frecuencias_mhz), figsize=(4 * len(args.frecuencias_mhz), 3.8), sharey=True)
    ejes = np.atleast_1d(ejes)
    with K.abrir(args.serial, args.simular) as t:
        info = t.info()
        etiqueta = args.etiqueta or info["serial"]
        for p in K.PUERTOS:
            t.biastee(p, False)
        K.confirmar(f"BT-200 enroscado en {rx.upper()}, antena tribanda en el BT-200. "
                    "TX1/TX2 SIN nada. El BT-200 nunca en un TX.", args.simular)
        if args.simular:
            K.BancoSimulado.antena = {(t.serial(), rx): True}
            K.BancoSimulado.accesorio = {(t.serial(), rx): "bt200"}
        lecturas_bias = []
        try:
            for ax, fm in zip(ejes, args.frecuencias_mhz):
                t.configurar(rx, fm * 1e6, args.ganancia)
                res = {}
                for estado in (False, True):
                    lecturas_bias.append(t.biastee(rx, estado) == estado)
                    iq, est = t.rx(rx, N)
                    f, p = K.psd_dbfs(iq)
                    mask = np.abs(f) > 100e3
                    res[estado] = {"pico_dbfs": float(p[mask].max()), "piso_dbfs": K.piso_dbfs(p),
                                   "recorte": K.recorte(iq), **est}
                    ax.plot((f + fm * 1e6) / 1e6, p, lw=0.6, label="bias ON" if estado else "bias OFF")
                fila = {"f_centro_mhz": fm, "apagado": res[False], "encendido": res[True],
                        "delta_pico_db": round(res[True]["pico_dbfs"] - res[False]["pico_dbfs"], 1),
                        "delta_piso_db": round(res[True]["piso_dbfs"] - res[False]["piso_dbfs"], 1)}
                filas.append(fila)
                print(f"  {fm:>7} MHz: pico {fila['delta_pico_db']:+.1f} dB, piso {fila['delta_piso_db']:+.1f} dB, "
                      f"recorte ON {res[True]['recorte']:.1e}")
                ax.set_title(f"{fm} MHz")
                ax.set_xlabel("MHz")
                ax.grid(alpha=0.3)
        finally:
            t.biastee(rx, False)
    ejes[0].set_ylabel("dBFS por bin")
    ejes[0].legend(fontsize=7)
    fig.suptitle(f"T06 — {etiqueta}: BT-200 en {rx.upper()}, g={args.ganancia:g} dB")

    deltas = [r["delta_pico_db"] for r in filas]
    criterios.append(K.veredicto("Bias-tee releído como se pidió", all(lecturas_bias)))
    criterios.append(K.veredicto("Pico sube ≥ 10 dB al encender el BT-200 en ≥ 1 frecuencia",
                                 max(deltas) >= 10, f"deltas {deltas} dB"))
    criterios.append(K.veredicto("Sin saturación con el LNA encendido",
                                 max(r["encendido"]["recorte"] for r in filas) < 1e-3,
                                 "si falla: bajar --ganancia"))

    ruta = K.guardar(f"t06_bt200_{rx}", etiqueta, {"info": info, "rx": rx, "ganancia_rx_db": args.ganancia,
                                                   "mediciones": filas, "criterios": criterios}, args, fig)
    K.resumen(criterios)
    print(f"Bitácora: {ruta}")


if __name__ == "__main__":
    main()

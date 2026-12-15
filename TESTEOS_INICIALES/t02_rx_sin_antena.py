#!/usr/bin/env python3
"""T02 — Recepción sin antena: ¿los dos RX entregan muestras sanas y sin pérdidas?

Qué comprueba, en RX1 y RX2, en los canales 14 / 33 / 51 y a varias ganancias:
- Streaming continuo de 2 s a 18.432 MSPS sin muestras perdidas ni overruns
  (continuidad por timestamp). Es la versión de 1 RX de MT-04, no la sustituye.
- Sin saturación del ADC (nada conectado → no debería recortar nunca).
- El piso de ruido sube con la ganancia RX (la cadena analógica responde).
- RX1 y RX2 dan pisos parecidos a la misma ganancia (ningún puerto muerto).
- Pico DC visible: se anota su altura (diagnóstico; el ancho lo mide MT-09).

Conexión: RX1 y RX2 con carga de 50 Ω (si no hay, sin nada y anotarlo en --puertos).
TX1/TX2 sin nada. Sin antenas: así el piso no depende de lo que haya en el aire.

Ejemplo:
    ~/envs/SDR/bin/python t02_rx_sin_antena.py --serial <serial> --etiqueta A \\
        --puertos "rx1=50ohm,rx2=50ohm,tx1=abierto,tx2=abierto"
"""

from __future__ import annotations

import numpy as np

import comun as K

GANANCIAS = [0, 20, 40, 60]
N_CORTA = 1 << 18            # ~14 ms por punto para el espectro
N_LARGA = 2 * K.FS_HZ        # 2 s para la prueba de continuidad


def main():
    ap = K.argumentos_comunes(__doc__)
    ap.add_argument("--ganancias", type=float, nargs="+", default=GANANCIAS)
    args = ap.parse_args()

    criterios, filas = [], []
    plt = K.figura()
    fig, ejes = plt.subplots(2, 3, figsize=(15, 7), sharey=True)

    with K.abrir(args.serial, args.simular) as t:
        info = t.info()
        etiqueta = args.etiqueta or info["serial"]
        for p in K.PUERTOS:
            t.biastee(p, False)
        print(f"Placa {etiqueta} ({info['serial']}), {info['temperatura_rfic_c']} °C")

        for i, puerto in enumerate(["rx1", "rx2"]):
            for j, (canal, f0) in enumerate(K.CANALES_PRUEBA_HZ.items()):
                for g in args.ganancias:
                    t.configurar(puerto, f0, g)
                    iq, est = t.rx(puerto, N_CORTA)
                    f, p = K.psd_dbfs(iq)
                    fila = {"puerto": puerto, "canal": canal, "ganancia_db": g,
                            "piso_dbfs_por_bin": round(K.piso_dbfs(p), 2),
                            "rms_dbfs": round(K.rms_dbfs(iq), 2),
                            "recorte": K.recorte(iq),
                            "pico_dc_db": round(K.pico_dc_db(f, p), 1), **est}
                    filas.append(fila)
                    print(f"  {puerto} c{canal} g={g:>4}: piso {fila['piso_dbfs_por_bin']:7.2f} dBFS/bin, "
                          f"rms {fila['rms_dbfs']:7.2f} dBFS, DC +{fila['pico_dc_db']} dB, "
                          f"recorte {fila['recorte']:.1e}")
                    ejes[i, j].plot(f / 1e6, p, lw=0.6, label=f"g={g:g} dB")
                ejes[i, j].set_title(f"{puerto.upper()} — canal {canal} ({f0/1e6:.0f} MHz)")
                ejes[i, j].grid(alpha=0.3)

        # continuidad de 2 s en cada RX, a la ganancia intermedia y canal 33
        cont = []
        for puerto in ["rx1", "rx2"]:
            t.configurar(puerto, K.CANALES_PRUEBA_HZ[33], 30)
            _, est = t.rx(puerto, N_LARGA)
            cont.append({"puerto": puerto, **est})
            print(f"  {puerto} 2 s continuos: {est}")
        temp_final = round(t.temperatura(), 1)

    for ax in ejes[1]:
        ax.set_xlabel("Frecuencia relativa al LO (MHz)")
    for ax in ejes[:, 0]:
        ax.set_ylabel("dBFS por bin (Welch, 4096)")
    ejes[0, 0].legend(fontsize=7)
    fig.suptitle(f"T02 — {etiqueta}: RX sin antena")

    # --- criterios ---
    criterios.append(K.veredicto(
        "2 s continuos sin pérdidas ni overruns en RX1 y RX2",
        all(c["perdidas_por_timestamp"] == 0 and c["overruns"] == 0 for c in cont),
        "; ".join(f"{c['puerto']}: perdidas {c['perdidas_por_timestamp']}, overruns {c['overruns']}" for c in cont)))
    criterios.append(K.veredicto("Sin saturación del ADC con la entrada en 50 Ω",
                                 max(r["recorte"] for r in filas) < 1e-4,
                                 f"máx {max(r['recorte'] for r in filas):.1e}"))
    gmin, gmax = min(args.ganancias), max(args.ganancias)
    subidas, difs = [], []
    for puerto in ["rx1", "rx2"]:
        for canal in K.CANALES_PRUEBA_HZ:
            sel = {r["ganancia_db"]: r["piso_dbfs_por_bin"] for r in filas
                   if r["puerto"] == puerto and r["canal"] == canal}
            subidas.append(sel[gmax] - sel[gmin])
    for canal in K.CANALES_PRUEBA_HZ:
        a = [r["piso_dbfs_por_bin"] for r in filas if r["puerto"] == "rx1" and r["canal"] == canal and r["ganancia_db"] == gmax][0]
        b = [r["piso_dbfs_por_bin"] for r in filas if r["puerto"] == "rx2" and r["canal"] == canal and r["ganancia_db"] == gmax][0]
        difs.append(a - b)
    criterios.append(K.veredicto(f"El piso sube ≥ 10 dB entre g={gmin:g} y g={gmax:g} dB (cadena viva)",
                                 min(subidas) >= 10, f"subidas {np.round(subidas, 1).tolist()} dB"))
    criterios.append(K.veredicto("RX1 y RX2 a ≤ 3 dB entre sí a ganancia máxima",
                                 max(abs(d) for d in difs) <= 3, f"RX1−RX2 {np.round(difs, 1).tolist()} dB"))
    criterios.append(K.veredicto("Temperatura tras el test < 75 °C", temp_final < 75, f"{temp_final} °C"))

    ruta = K.guardar("t02", etiqueta, {"info": info, "mediciones": filas, "continuidad": cont,
                                       "temperatura_final_c": temp_final, "criterios": criterios}, args, fig)
    K.resumen(criterios)
    print(f"Bitácora: {ruta}")


if __name__ == "__main__":
    main()

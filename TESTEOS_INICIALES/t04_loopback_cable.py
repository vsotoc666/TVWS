#!/usr/bin/env python3
"""T04 — Loopback en una placa: ¿cada TX transmite y el RX lo recibe donde debe?

Dos modos:

``--interno`` (sin cables, primer paso seguro): activa el loopback ``rfic_bist`` del
AD9361 (TX digital → RX digital dentro del chip). Prueba la FPGA, el USB en ambos
sentidos y el camino de datos, pero **no** el RF. Nada sale por los SMA.

Por cable (configuración C1 de `claudedocs/protocolo_mediciones.md` §1.3):

    TX1 ──[cable]──[atenuador ≥ 30 dB]──[cable]──▶ RX1      (TX2/RX2 en 50 Ω o sin nada)

y después lo mismo con TX2 → RX2 (``--par tx2-rx2``). Bias-tee apagado en los 4 puertos
(el script lo fuerza). Armar la cascada de atenuadores **antes** de tocar el RX.

Qué comprueba: se transmite un tono a LO + 1 MHz (amplitud 0.5 FS) y se sube la ganancia
TX desde el mínimo en pasos:
- El tono aparece a +1 MHz (± 5 kHz) con SNR ≥ 30 dB en algún paso.
- Su nivel sube ~1 dB por dB de ganancia TX (pendiente 0.7-1.3) en el tramo lineal.
- Se anotan la imagen IQ (tono a −1 MHz) y el residuo de portadora en DC.
- El RX no satura. La rampa se corta sola si aparece recorte.

Seguridad: la potencia estimada en el RX (``+6 dBm − (66 − g_TX) − atenuación``) nunca supera
−20 dBm: el script limita la ganancia TX con la atenuación declarada y se niega a correr con
menos de 30 dB. **Declarar la atenuación real** (suma de pads, sin contar cables).

Ejemplo:
    ~/envs/SDR/bin/python t04_loopback_cable.py --serial <s> --etiqueta A --interno
    ~/envs/SDR/bin/python t04_loopback_cable.py --serial <s> --etiqueta A --atenuacion_db 30 --par tx1-rx1
"""

from __future__ import annotations

import numpy as np

import comun as K

OFFSET_HZ = 1_000_000
N = 1 << 18


def rampa(t, tx, rx, f0, g_rx, ganancias_tx, sim_cable=None):
    filas = []
    for g in ganancias_tx:
        t.configurar(tx, f0, g)
        t.configurar(rx, f0, g_rx)
        t.tx_tono(tx, OFFSET_HZ)
        try:
            iq, est = t.rx(rx, N)
        finally:
            t.tx_parar(tx)
        f, p = K.psd_dbfs(iq)
        ton = K.tono(iq, OFFSET_HZ, busqueda_hz=5e3 + 2e3)
        img = K.tono(iq, -OFFSET_HZ, busqueda_hz=5e3 + 2e3)
        fila = {"ganancia_tx_db": g, "ganancia_rx_db": g_rx, **{f"tono_{k}": v for k, v in ton.items()},
                "imagen_dbc": round(img["potencia_dbfs"] - ton["potencia_dbfs"], 1),
                "dc_sobre_piso_db": round(K.pico_dc_db(f, p), 1), "recorte": K.recorte(iq), **est}
        filas.append(fila)
        print(f"  g_TX {g:>6.2f}: tono {ton['potencia_dbfs']:7.2f} dBFS @ {ton['f_pico_hz']/1e3:8.1f} kHz, "
              f"SNR {ton['snr_db']:5.1f} dB, imagen {fila['imagen_dbc']} dBc, recorte {fila['recorte']:.1e}")
        if fila["recorte"] > 1e-4:
            print("  recorte en el RX: se corta la rampa")
            break
    return filas


def main():
    ap = K.argumentos_comunes(__doc__)
    ap.add_argument("--interno", action="store_true", help="loopback rfic_bist dentro del AD9361, sin cables")
    ap.add_argument("--par", choices=["tx1-rx1", "tx2-rx2", "tx1-rx2", "tx2-rx1"], default="tx1-rx1")
    ap.add_argument("--atenuacion_db", type=float, default=None,
                    help="atenuación total de los pads entre TX y RX (obligatoria por cable, ≥ 30)")
    ap.add_argument("--canal", type=int, choices=list(K.CANALES_PRUEBA_HZ), default=33)
    ap.add_argument("--ganancia_rx", type=float, default=10)
    ap.add_argument("--paso_tx", type=float, default=10)
    args = ap.parse_args()

    tx, rx = args.par.split("-")
    f0 = K.CANALES_PRUEBA_HZ[args.canal]
    if not args.interno:
        if args.atenuacion_db is None or args.atenuacion_db < K.ATENUACION_MINIMA_DB:
            ap.error(f"por cable hace falta --atenuacion_db ≥ {K.ATENUACION_MINIMA_DB:g} (protocolo §1.1)")

    plt = K.figura()
    criterios = []
    with K.abrir(args.serial, args.simular) as t:
        info = t.info()
        etiqueta = args.etiqueta or info["serial"]
        for p in K.PUERTOS:
            t.biastee(p, False)
        g_min, g_max, _ = t.rango_ganancia(tx)

        if args.interno:
            modo = "rfic_bist"
            t.loopback(modo)
            # camino digital dentro del AD9361: la ganancia TX analógica no debería influir,
            # así que basta un punto (al mínimo, por si el modo deja escapar algo por el SMA)
            ganancias = [g_min]
            cota = None
        else:
            modo = "cable"
            # cota de seguridad: P_RX estimada ≤ −20 dBm
            cota = min(g_max, K.G_TX_MAX_DB - K.P_TX_MAX_DBM + K.P_RX_MAX_SEGURO_DBM + args.atenuacion_db)
            ganancias = list(np.arange(g_min, cota + 1e-9, args.paso_tx))
            print(f"Atenuación declarada {args.atenuacion_db:g} dB → ganancia TX limitada a {cota:.1f} dB "
                  f"(P_RX estimada ≤ {K.P_RX_MAX_SEGURO_DBM:g} dBm)")
            K.confirmar(f"{tx.upper()} → atenuadores ({args.atenuacion_db:g} dB) → {rx.upper()}. "
                        "Cascada armada ANTES de conectar el RX. Demás puertos en 50 Ω o sin nada.", args.simular)
            if args.simular:
                K.BancoSimulado.cables = {(t.serial(), tx): (t.serial(), rx, args.atenuacion_db)}
        if args.simular and args.interno:
            K.BancoSimulado.cables = {(t.serial(), tx): (t.serial(), rx, -60.0)}   # camino digital, sin pérdida

        try:
            filas = rampa(t, tx, rx, f0, args.ganancia_rx, ganancias)
        finally:
            if args.interno:
                t.loopback("none")
        temp_final = round(t.temperatura(), 1)

    g = np.array([r["ganancia_tx_db"] for r in filas])
    lvl = np.array([r["tono_potencia_dbfs"] for r in filas])
    snr = np.array([r["tono_snr_db"] for r in filas])
    fpk = np.array([r["tono_f_pico_hz"] for r in filas])

    fig, ax = plt.subplots(1, 2, figsize=(11, 4))
    ax[0].plot(g, lvl, "o-", label="tono")
    ax[0].plot(g, lvl + np.array([r["imagen_dbc"] for r in filas]), "s--", label="imagen IQ")
    ax[0].set_xlabel("Ganancia TX (dB)")
    ax[0].set_ylabel("dBFS")
    ax[0].grid(alpha=0.3)
    ax[0].legend()
    ax[1].plot(g, snr, "o-")
    ax[1].set_xlabel("Ganancia TX (dB)")
    ax[1].set_ylabel("SNR del tono (dB)")
    ax[1].grid(alpha=0.3)
    fig.suptitle(f"T04 — {etiqueta}: {args.par} ({modo}), canal {args.canal}")

    # --- criterios ---
    visibles = snr >= 30
    criterios.append(K.veredicto("Tono visible con SNR ≥ 30 dB en algún paso", bool(visibles.any()),
                                 f"SNR máx {snr.max():.1f} dB"))
    if visibles.any():
        err = np.abs(fpk[visibles] - OFFSET_HZ)
        criterios.append(K.veredicto("Tono a +1 MHz ± 5 kHz", bool(err.max() <= 5e3),
                                     f"error máx {err.max():.0f} Hz (resolución ~4.5 kHz)"))
    lineal = visibles & (np.array([r["recorte"] for r in filas]) < 1e-4)
    if args.interno:
        pend = None
    elif lineal.sum() >= 3:
        pend = float(np.polyfit(g[lineal], lvl[lineal], 1)[0])
        criterios.append(K.veredicto("Nivel sube ~1 dB/dB con la ganancia TX (0.7-1.3)", 0.7 <= pend <= 1.3,
                                     f"pendiente {pend:.2f} dB/dB"))
    else:
        pend = None
        print("  (menos de 3 pasos lineales: no se evalúa la pendiente; bajar --paso_tx)")
    criterios.append(K.veredicto("Temperatura tras el test < 75 °C", temp_final < 75, f"{temp_final} °C"))

    ruta = K.guardar(f"t04_{modo}_{args.par}", etiqueta,
                     {"info": info, "modo": modo, "par": args.par, "canal": args.canal, "f0_hz": f0,
                      "atenuacion_db": args.atenuacion_db, "cota_ganancia_tx_db": cota,
                      "pendiente_db_por_db": pend, "pasos": filas, "temperatura_final_c": temp_final,
                      "criterios": criterios}, args, fig)
    K.resumen(criterios)
    print(f"Bitácora: {ruta}")


if __name__ == "__main__":
    main()

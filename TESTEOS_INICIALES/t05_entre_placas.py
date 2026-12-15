#!/usr/bin/env python3
"""T05 — Placa a placa por cable: A transmite, B recibe (y al revés).

Conexión (las dos placas en el mismo host, cada una en su USB 3, sin hub):

    A.TX1 ──[cable]──[atenuador ≥ 30 dB]──[cable]──▶ B.RX1      (resto de puertos en 50 Ω o sin nada)

Es la primera vez que las dos placas se "hablan": la base de la configuración C3 y de la
Prueba 4a-3, pero con un tono, no con OFDM.

Qué comprueba:
- El tono de A (LO + 1 MHz) llega a B con SNR ≥ 30 dB.
- **Error de frecuencia relativo entre los osciladores** (VCTCXO de ±1 ppm cada uno,
  `SPECS EQUIPOS/SDR_ENLACE`): se mide la frecuencia del tono con ~1 Hz de resolución.
  Criterio: |error| ≤ 2 ppm (peor caso de dos placas de ±1 ppm). Es un vistazo, no MT-16
  (que mide CFO/SFO y su deriva con método y duración propios).
- Con ``--ida_y_vuelta``, después se invierten los papeles (B.TX1 → A.RX1): el error debe
  salir con el signo opuesto y magnitud parecida (±0.1 ppm).

Seguridad: igual que T04 (ganancia TX limitada por la atenuación declarada, bias-tee apagado).

Ejemplo:
    ~/envs/SDR/bin/python t05_entre_placas.py --serial_a <sA> --serial_b <sB> --atenuacion_db 30 --ida_y_vuelta
"""

from __future__ import annotations

import argparse

import numpy as np

import comun as K

OFFSET_HZ = 1_000_000
N_FINO = 1 << 21          # ~114 ms → resolución ~9 Hz, ~1 Hz con interpolación


def medir(tx_t, rx_t, f0, g_tx, g_rx):
    tx_t.configurar("tx1", f0, g_tx)
    rx_t.configurar("rx1", f0, g_rx)
    tx_t.tx_tono("tx1", OFFSET_HZ)
    try:
        iq, est = rx_t.rx("rx1", N_FINO)
    finally:
        tx_t.tx_parar("tx1")
    ton = K.tono(iq, OFFSET_HZ, busqueda_hz=50e3)
    f_fina = K.frecuencia_fina(iq, ton["f_pico_hz"])
    err_hz = f_fina - OFFSET_HZ
    return {"tx": tx_t.serial(), "rx": rx_t.serial(), "ganancia_tx_db": g_tx, "ganancia_rx_db": g_rx,
            **{f"tono_{k}": v for k, v in ton.items()}, "f_fina_hz": f_fina,
            "error_hz": err_hz, "error_ppm": err_hz / f0 * 1e6, "recorte": K.recorte(iq), **est}, iq


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--serial_a", required=True)
    ap.add_argument("--serial_b", required=True)
    ap.add_argument("--atenuacion_db", type=float, required=True)
    ap.add_argument("--canal", type=int, choices=list(K.CANALES_PRUEBA_HZ), default=33)
    ap.add_argument("--ganancia_tx", type=float, default=None,
                    help="por defecto: 30 dB por debajo de la cota de seguridad")
    ap.add_argument("--ganancia_rx", type=float, default=10)
    ap.add_argument("--ida_y_vuelta", action="store_true")
    ap.add_argument("--puertos", default="")
    ap.add_argument("--nota", default="")
    ap.add_argument("--simular", action="store_true")
    args = ap.parse_args()
    if args.atenuacion_db < K.ATENUACION_MINIMA_DB:
        ap.error(f"--atenuacion_db ≥ {K.ATENUACION_MINIMA_DB:g}")
    f0 = K.CANALES_PRUEBA_HZ[args.canal]
    cota = K.G_TX_MAX_DB - K.P_TX_MAX_DBM + K.P_RX_MAX_SEGURO_DBM + args.atenuacion_db
    g_tx = args.ganancia_tx if args.ganancia_tx is not None else cota - 30
    if g_tx > cota:
        ap.error(f"--ganancia_tx {g_tx:g} supera la cota {cota:.1f} dB para {args.atenuacion_db:g} dB")

    plt = K.figura()
    criterios, filas, espectros = [], [], []
    with K.abrir(args.serial_a, args.simular) as A, K.abrir(args.serial_b, args.simular) as B:
        for t in (A, B):
            for p in K.PUERTOS:
                t.biastee(p, False)
        g_tx = max(g_tx, A.rango_ganancia("tx1")[0])
        sentidos = [(A, B, "A→B")] + ([(B, A, "B→A")] if args.ida_y_vuelta else [])
        for tx_t, rx_t, nombre in sentidos:
            K.confirmar(f"{nombre}: TX1 de {tx_t.serial()} → {args.atenuacion_db:g} dB → RX1 de {rx_t.serial()}.",
                        args.simular)
            if args.simular:
                K.BancoSimulado.cables = {(tx_t.serial(), "tx1"): (rx_t.serial(), "rx1", args.atenuacion_db)}
            fila, iq = medir(tx_t, rx_t, f0, g_tx, args.ganancia_rx)
            fila["sentido"] = nombre
            filas.append(fila)
            espectros.append((nombre, *K.psd_dbfs(iq, nfft=16384)))
            print(f"  {nombre}: tono {fila['tono_potencia_dbfs']:.1f} dBFS, SNR {fila['tono_snr_db']:.1f} dB, "
                  f"error {fila['error_hz']:+.1f} Hz = {fila['error_ppm']:+.3f} ppm")

    fig, ax = plt.subplots(figsize=(9, 4))
    for nombre, f, p in espectros:
        ax.plot(f / 1e6, p, lw=0.6, label=nombre)
    ax.set_xlabel("Frecuencia relativa al LO del RX (MHz)")
    ax.set_ylabel("dBFS por bin")
    ax.grid(alpha=0.3)
    ax.legend()
    fig.suptitle(f"T05 — tono placa a placa, canal {args.canal}, {args.atenuacion_db:g} dB")

    for fila in filas:
        criterios.append(K.veredicto(f"{fila['sentido']}: SNR ≥ 30 dB", fila["tono_snr_db"] >= 30,
                                     f"{fila['tono_snr_db']:.1f} dB"))
        criterios.append(K.veredicto(f"{fila['sentido']}: |error de reloj| ≤ 2 ppm", abs(fila["error_ppm"]) <= 2,
                                     f"{fila['error_ppm']:+.3f} ppm"))
    if len(filas) == 2:
        suma = filas[0]["error_ppm"] + filas[1]["error_ppm"]
        criterios.append(K.veredicto("Ida y vuelta: errores opuestos (suma ≤ 0.1 ppm)", abs(suma) <= 0.1,
                                     f"suma {suma:+.3f} ppm"))

    class _A:  # adaptador para guardar()
        simular, puertos, nota = args.simular, args.puertos, args.nota
    ruta = K.guardar("t05", "A-B", {"serial_a": args.serial_a, "serial_b": args.serial_b,
                                    "canal": args.canal, "atenuacion_db": args.atenuacion_db,
                                    "cota_ganancia_tx_db": cota, "mediciones": filas,
                                    "criterios": criterios}, _A, fig)
    K.resumen(criterios)
    print(f"Bitácora: {ruta}")


if __name__ == "__main__":
    main()

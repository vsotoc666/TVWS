#!/usr/bin/env python3
"""T07 — Amplificador BT-100 en un TX: ¿el bias-tee lo enciende y da ganancia?

El BT-100 de Nuand es un amplificador de TX alimentado por el bias-tee y **solo va en
puertos TX**. Ganancia típica +15.6 dB a 200 MHz y +10.7 dB a 2.4 GHz; Nuand no publica
P1dB ni potencia máxima (`SPECS EQUIPOS/ACCESORIOS_BLADERF.md`). No es el PA del enlace
(ese es otro, `SPECS EQUIPOS/PA.md`); esta prueba solo confirma que el accesorio funciona.

**Solo por cable, nunca a una antena**: radiar con un amplificador en la banda de TV o en
bandas celulares no está permitido. Conexión (una sola placa):

    TX1 ── BT-100 ──[cable]──[atenuador ≥ 40 dB]──[cable]──▶ RX1      (TX2/RX2 en 50 Ω o sin nada)

o hacia el RX1 de la otra placa (``--serial_rx``). Bias-tee de RX siempre apagado.

Seguridad: la ganancia TX se limita para que la potencia estimada en el RX
(``+6 dBm − (66 − g_TX) + 20 dB − atenuación``, con 20 dB como cota de la ganancia del
BT-100) no pase de −20 dBm. Se exigen ≥ 40 dB de atenuación. El kit Nooelec soporta 2 W
por pad; el BT-100 queda muy por debajo.

Qué comprueba: tono a LO + 1 MHz con bias-tee apagado y encendido, misma ganancia TX/RX:
- El tono sube ≥ 8 dB al encender el BT-100 (esperado ≈ ganancia; en apagado no se sabe
  si deja pasar la señal, Nuand no lo dice: se anota cuánto pasa).
- El bias-tee se lee como se pidió y el RX no satura.

Ejemplo:
    ~/envs/SDR/bin/python t07_bt100_pa.py --serial <s> --etiqueta A --atenuacion_db 42
"""

from __future__ import annotations

import comun as K

OFFSET_HZ = 1_000_000
N = 1 << 18
G_BT100_COTA_DB = 20.0
ATENUACION_MIN_BT100_DB = 40.0


def main():
    ap = K.argumentos_comunes(__doc__)
    ap.add_argument("--serial_rx", default=None, help="serial de la placa que recibe (por defecto, la misma)")
    ap.add_argument("--tx", choices=["tx1", "tx2"], default="tx1")
    ap.add_argument("--atenuacion_db", type=float, required=True)
    ap.add_argument("--canal", type=int, choices=list(K.CANALES_PRUEBA_HZ), default=33)
    ap.add_argument("--ganancia_rx", type=float, default=10)
    args = ap.parse_args()
    if args.atenuacion_db < ATENUACION_MIN_BT100_DB:
        ap.error(f"con el BT-100 hacen falta ≥ {ATENUACION_MIN_BT100_DB:g} dB de atenuación")
    tx, rx = args.tx, "rx1"
    f0 = K.CANALES_PRUEBA_HZ[args.canal]
    cota = K.G_TX_MAX_DB - K.P_TX_MAX_DBM - G_BT100_COTA_DB + K.P_RX_MAX_SEGURO_DBM + args.atenuacion_db
    g_tx_objetivo = cota - 20          # 20 dB bajo la cota: el tono sobra para medir

    criterios = []
    tt = K.abrir(args.serial, args.simular)
    tr = K.abrir(args.serial_rx, args.simular) if args.serial_rx else tt
    try:
        info = tt.info()
        etiqueta = args.etiqueta or info["serial"]
        for t in {id(tt): tt, id(tr): tr}.values():
            for p in K.PUERTOS:
                t.biastee(p, False)
        g_tx = max(min(g_tx_objetivo, tt.rango_ganancia(tx)[1]), tt.rango_ganancia(tx)[0])
        print(f"Atenuación {args.atenuacion_db:g} dB → cota de ganancia TX {cota:.1f} dB; se usa {g_tx:.1f} dB")
        K.confirmar(f"{tx.upper()} → BT-100 → {args.atenuacion_db:g} dB → RX1 de {tr.serial()}. "
                    "Nada de antenas. El BT-100 nunca en un RX.", args.simular)
        if args.simular:
            K.BancoSimulado.cables = {(tt.serial(), tx): (tr.serial(), rx, args.atenuacion_db)}
            K.BancoSimulado.accesorio = {(tt.serial(), tx): "bt100"}

        tt.configurar(tx, f0, g_tx)
        tr.configurar(rx, f0, args.ganancia_rx)
        res, lecturas = {}, []
        try:
            for estado in (False, True):
                lecturas.append(tt.biastee(tx, estado) == estado)
                tt.tx_tono(tx, OFFSET_HZ)
                try:
                    iq, est = tr.rx(rx, N)
                finally:
                    tt.tx_parar(tx)
                ton = K.tono(iq, OFFSET_HZ, busqueda_hz=7e3)
                res["encendido" if estado else "apagado"] = {**ton, "recorte": K.recorte(iq), **est}
                print(f"  bias {'ON ' if estado else 'OFF'}: tono {ton['potencia_dbfs']:.1f} dBFS, "
                      f"SNR {ton['snr_db']:.1f} dB")
        finally:
            tt.biastee(tx, False)
    finally:
        tt.cerrar()
        if tr is not tt:
            tr.cerrar()

    delta = res["encendido"]["potencia_dbfs"] - res["apagado"]["potencia_dbfs"]
    criterios.append(K.veredicto("Bias-tee releído como se pidió", all(lecturas)))
    criterios.append(K.veredicto("Tono sube ≥ 8 dB con el BT-100 encendido", delta >= 8, f"{delta:+.1f} dB"))
    criterios.append(K.veredicto("Tono visible con el BT-100 encendido (SNR ≥ 30 dB)",
                                 res["encendido"]["snr_db"] >= 30, f"{res['encendido']['snr_db']:.1f} dB"))
    criterios.append(K.veredicto("RX sin saturación", res["encendido"]["recorte"] < 1e-4))

    ruta = K.guardar(f"t07_bt100_{tx}", etiqueta,
                     {"info": info, "tx": tx, "serial_rx": args.serial_rx, "canal": args.canal,
                      "atenuacion_db": args.atenuacion_db, "cota_ganancia_tx_db": cota, "ganancia_tx_db": g_tx,
                      "ganancia_rx_db": args.ganancia_rx, "mediciones": res, "delta_db": delta,
                      "criterios": criterios}, args)
    K.resumen(criterios)
    print(f"Bitácora: {ruta}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""T01 — Identificación y salud básica de una placa (sin RF conectado).

Qué comprueba:
- Abre la placa por libbladeRF (también prueba el envoltorio ``comun.py``).
- Enlace USB 3 (SuperSpeed), FPGA cargada y su tamaño (xA4 = 49 kLE).
- Versiones de libbladeRF, firmware FX3 y FPGA (se anotan; MT-01).
- Temperatura del AD9361 en reposo.
- Rangos de ganancia RX/TX en los 4 puertos.
- Sintonía: pide 473 / 587 / 695 MHz (canales 14 / 33 / 51) a 18.432 MSPS y BW 18 MHz
  en cada puerto y relee frecuencia, tasa y ganancia.
- Bias-tee: lo enciende y apaga en cada puerto **solo si se pasa --probar_biastee** y con
  todos los puertos SIN nada conectado (pone 3.3 V DC en el SMA).

Conexión: placa por USB 3 directo al host. Ningún cable RF. Puertos sin conectar.

Ejemplo:
    ~/envs/SDR/bin/python t01_identificar.py --serial <serial> --etiqueta A
"""

from __future__ import annotations

import comun as K


def main():
    ap = K.argumentos_comunes(__doc__)
    ap.add_argument("--probar_biastee", action="store_true",
                    help="enciende y apaga el bias-tee de cada puerto (todos los puertos al aire, sin nada)")
    args = ap.parse_args()

    if args.probar_biastee and not args.simular:
        K.confirmar("Bias-tee: los 4 SMA deben estar SIN nada conectado (ni antena, ni cable, ni BT-xxx).",
                    False)

    criterios, datos = [], {}
    with K.abrir(args.serial, args.simular) as t:
        info = t.info()
        etiqueta = args.etiqueta or info["serial"]
        datos["info"] = info
        print(f"Placa {etiqueta}: serial {info['serial']}")
        for k, v in info.items():
            print(f"  {k:>20}: {v}")

        criterios.append(K.veredicto("USB 3 (SuperSpeed)", "SuperSpeed" in info["usb"], info["usb"]))
        criterios.append(K.veredicto("FPGA cargada", info["fpga_cargada"],
                                     "" if info["fpga_cargada"] else "instalar hostedxA4.rbf (README §2)"))
        criterios.append(K.veredicto("FPGA de 49 kLE (xA4)", info["fpga_tamano_kle"] == 49,
                                     f"{info['fpga_tamano_kle']} kLE"))
        if not info["fpga_cargada"]:
            K.guardar("t01", etiqueta, {**datos, "criterios": criterios}, args)
            K.resumen(criterios)
            return

        temp = info["temperatura_rfic_c"]
        criterios.append(K.veredicto("Temperatura AD9361 en reposo < 70 °C", temp < 70, f"{temp} °C"))

        rangos = {p: t.rango_ganancia(p) for p in K.PUERTOS}
        datos["rangos_ganancia_db"] = rangos
        print("\nRangos de ganancia (min, max, paso) dB:")
        for p, r in rangos.items():
            print(f"  {p}: {r}")

        print("\nSintonía (pedida → leída):")
        sint = []
        for p in K.PUERTOS:
            g = 10 if K.PUERTOS[p][1] == "rx" else rangos[p][0]   # TX al mínimo
            for canal, f in K.CANALES_PRUEBA_HZ.items():
                c = t.configurar(p, f, g)
                err = c["freq_leida_hz"] - f
                sint.append({**c, "canal": canal, "error_hz": err})
                print(f"  {p} canal {canal}: {f/1e6:.3f} → {c['freq_leida_hz']/1e6:.6f} MHz "
                      f"(error {err:+.0f} Hz), fs {c['fs_hz']}, bw {c['bw_hz']}")
        datos["sintonia"] = sint
        criterios.append(K.veredicto("Frecuencia releída a < 1 kHz de la pedida",
                                     all(abs(s["error_hz"]) < 1000 for s in sint),
                                     f"error máx {max(abs(s['error_hz']) for s in sint):.0f} Hz"))
        # la placa relee 18431999: 1 Hz de redondeo (0.05 ppm), muy por debajo del ±1 ppm del VCTCXO
        criterios.append(K.veredicto("Tasa releída = 18.432 MSPS (± 2 Hz)",
                                     all(abs(s["fs_hz"] - K.FS_HZ) <= 2 for s in sint),
                                     f"{sorted({s['fs_hz'] for s in sint})}"))
        criterios.append(K.veredicto("BW releído ≥ 18 MHz", all(s["bw_hz"] >= K.BW_HZ for s in sint),
                                     f"{sorted({s['bw_hz'] for s in sint})}"))

        if args.probar_biastee:
            res = {}
            for p in K.PUERTOS:
                on = t.biastee(p, True)
                off = t.biastee(p, False)
                res[p] = {"encendido_leido": on, "apagado_leido": off}
            datos["biastee"] = res
            criterios.append(K.veredicto("Bias-tee conmuta en los 4 puertos",
                                         all(r["encendido_leido"] and not r["apagado_leido"] for r in res.values()),
                                         str(res)))
        else:
            # dejarlo apagado de forma explícita, por seguridad
            for p in K.PUERTOS:
                t.biastee(p, False)

        datos["temperatura_final_c"] = round(t.temperatura(), 1)

    ruta = K.guardar("t01", etiqueta, {**datos, "criterios": criterios}, args)
    K.resumen(criterios)
    print(f"Bitácora: {ruta}")


if __name__ == "__main__":
    main()

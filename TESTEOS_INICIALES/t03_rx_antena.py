#!/usr/bin/env python3
"""T03 — Recepción con la antena tribanda: ¿cada RX "escucha" el aire?

La antena tribanda de Nuand cubre 700-2600 MHz (`SPECS EQUIPOS/ACCESORIOS_BLADERF.md`):
**no es una antena TVWS** y no sirve para el dataset ni para medir la banda 470-698 MHz.
Aquí solo se usa para ver señales reales y fuertes y confirmar que cada RX recibe.

Para cada frecuencia de la lista se captura con antena y se compara contra el piso
de esa misma placa con la entrada en 50 Ω (o sin nada), medido al inicio:
- Se cuentan las "señales": tramos de la PSD ≥ 10 dB sobre el piso de referencia.
- Se registra el nivel del pico más fuerte.
- Con --comparar_puertos se mide lo mismo en RX1 y RX2 moviendo la antena de puerto:
  los niveles deberían parecerse (±3 dB, con la antena en el mismo lugar).

Frecuencias por defecto (centros; la captura ve ±9 MHz): radio FM 98 MHz (fuera del rango
de la antena, pero las emisoras locales son tan fuertes que se ven igual), TV UHF canal 33
(587 MHz, también fuera de rango), y tres bandas celulares de bajada dentro del rango de la
antena: ~770 MHz (700 MHz/B28), ~881 MHz (850 MHz/B5) y ~1960 MHz (1900 MHz/B2). Qué
operador hay en cada una no importa: se busca cualquier señal.

Conexión: antena tribanda en el RX indicado; el otro RX en 50 Ω (o sin nada); TX sin nada.
**Nunca** antena en un TX en este test (no se transmite).

Ejemplo:
    ~/envs/SDR/bin/python t03_rx_antena.py --serial <serial> --etiqueta A --comparar_puertos
"""

from __future__ import annotations

import numpy as np

import comun as K

FRECUENCIAS_MHZ = [98, 587, 770, 881.5, 1960]
N = 1 << 19


def senales(f, p, piso_ref, umbral_db=10.0, min_bins=3):
    """Agrupa bins contiguos ≥ umbral sobre el piso de referencia (excluye ±100 kHz de DC)."""
    sobre = (p - piso_ref >= umbral_db) & (np.abs(f) > 100e3)
    grupos, i = [], 0
    while i < len(sobre):
        if sobre[i]:
            j = i
            while j < len(sobre) and sobre[j]:
                j += 1
            if j - i >= min_bins:
                k = i + int(np.argmax(p[i:j]))
                grupos.append({"f_rel_mhz": round(f[k] / 1e6, 3), "ancho_khz": round((f[j - 1] - f[i]) / 1e3, 1),
                               "pico_sobre_piso_db": round(float(p[k] - piso_ref), 1)})
            i = j
        else:
            i += 1
    return grupos


def medir(t, puerto, frecuencias_mhz, g, piso_ref):
    filas, curvas = [], {}
    for fm in frecuencias_mhz:
        t.configurar(puerto, fm * 1e6, g)
        iq, est = t.rx(puerto, N)
        f, p = K.psd_dbfs(iq)
        s = senales(f, p, piso_ref)
        fila = {"puerto": puerto, "f_centro_mhz": fm, "ganancia_db": g, "n_senales": len(s),
                "pico_max_sobre_piso_db": max([x["pico_sobre_piso_db"] for x in s], default=0.0),
                "recorte": K.recorte(iq), "senales": s[:20], **est}
        filas.append(fila)
        curvas[fm] = (f, p)
        print(f"  {puerto} {fm:>7} MHz: {len(s):>2} señales, pico +{fila['pico_max_sobre_piso_db']} dB, "
              f"recorte {fila['recorte']:.1e}")
    return filas, curvas


def main():
    ap = K.argumentos_comunes(__doc__)
    ap.add_argument("--rx", choices=["rx1", "rx2"], default="rx1")
    ap.add_argument("--ganancia", type=float, default=30,
                    help="ganancia RX fija (dB). Bajarla si aparece recorte")
    ap.add_argument("--frecuencias_mhz", type=float, nargs="+", default=FRECUENCIAS_MHZ)
    ap.add_argument("--comparar_puertos", action="store_true",
                    help="después de --rx, pide mover la antena al otro RX y repite")
    args = ap.parse_args()
    sim = args.simular

    plt = K.figura()
    criterios, todas = [], []
    with K.abrir(args.serial, sim) as t:
        info = t.info()
        etiqueta = args.etiqueta or info["serial"]
        for p in K.PUERTOS:
            t.biastee(p, False)
        puertos = [args.rx] + ([{"rx1": "rx2", "rx2": "rx1"}[args.rx]] if args.comparar_puertos else [])

        # piso de referencia sin antena, en el primer puerto
        K.confirmar(f"Referencia: {args.rx.upper()} con carga de 50 Ω (o sin nada). Sin antenas.", sim)
        t.configurar(args.rx, K.CANALES_PRUEBA_HZ[33], args.ganancia)
        iq, _ = t.rx(args.rx, N)
        piso_ref = K.piso_dbfs(K.psd_dbfs(iq)[1])
        print(f"  piso de referencia {piso_ref:.2f} dBFS/bin a g={args.ganancia:g} dB")

        curvas_por_puerto = {}
        for puerto in puertos:
            if sim:
                K.BancoSimulado.antena = {(t.serial(), puerto): True}
            K.confirmar(f"Antena tribanda en {puerto.upper()}. El otro RX en 50 Ω o sin nada. TX sin nada.", sim)
            filas, curvas = medir(t, puerto, args.frecuencias_mhz, args.ganancia, piso_ref)
            todas += filas
            curvas_por_puerto[puerto] = curvas

    fig, ejes = plt.subplots(1, len(args.frecuencias_mhz), figsize=(4 * len(args.frecuencias_mhz), 3.8), sharey=True)
    ejes = np.atleast_1d(ejes)
    for ax, fm in zip(ejes, args.frecuencias_mhz):
        for puerto, curvas in curvas_por_puerto.items():
            f, p = curvas[fm]
            ax.plot((f + fm * 1e6) / 1e6, p, lw=0.6, label=puerto.upper())
        ax.axhline(piso_ref + 10, color="k", ls=":", lw=0.8)
        ax.set_title(f"{fm} MHz")
        ax.set_xlabel("MHz")
        ax.grid(alpha=0.3)
    ejes[0].set_ylabel("dBFS por bin")
    ejes[0].legend(fontsize=7)
    fig.suptitle(f"T03 — {etiqueta}: antena tribanda, g={args.ganancia:g} dB (línea: piso ref + 10 dB)")

    # --- criterios ---
    for puerto in curvas_por_puerto:
        sel = [r for r in todas if r["puerto"] == puerto]
        con = [r["f_centro_mhz"] for r in sel if r["n_senales"] > 0]
        criterios.append(K.veredicto(f"{puerto.upper()} ve señales en ≥ 2 de {len(sel)} frecuencias",
                                     len(con) >= 2, f"con señal: {con}"))
        criterios.append(K.veredicto(f"{puerto.upper()} sin saturación",
                                     max(r["recorte"] for r in sel) < 1e-3,
                                     f"máx {max(r['recorte'] for r in sel):.1e} (si falla: bajar --ganancia)"))
    if len(curvas_por_puerto) == 2:
        difs = []
        for fm in args.frecuencias_mhz:
            a = [r["pico_max_sobre_piso_db"] for r in todas if r["puerto"] == "rx1" and r["f_centro_mhz"] == fm][0]
            b = [r["pico_max_sobre_piso_db"] for r in todas if r["puerto"] == "rx2" and r["f_centro_mhz"] == fm][0]
            if a > 0 and b > 0:
                difs.append(round(a - b, 1))
        criterios.append(K.veredicto("Pico más fuerte RX1 vs RX2 a ≤ 3 dB (misma antena y lugar)",
                                     bool(difs) and max(abs(d) for d in difs) <= 3, f"RX1−RX2 {difs} dB"))

    ruta = K.guardar("t03", etiqueta, {"info": info, "piso_ref_dbfs_por_bin": piso_ref,
                                       "mediciones": todas, "criterios": criterios}, args, fig)
    K.resumen(criterios)
    print(f"Bitácora: {ruta}")


if __name__ == "__main__":
    main()

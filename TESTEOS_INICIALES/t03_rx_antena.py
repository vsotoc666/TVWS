#!/usr/bin/env python3
"""T03 — Recepción con la antena tribanda: ¿cada RX "escucha" el aire?

La antena tribanda de Nuand cubre 700-2600 MHz (`SPECS EQUIPOS/ACCESORIOS_BLADERF.md`):
**no es una antena TVWS** y no sirve para el dataset ni para medir la banda 470-698 MHz.
Aquí solo se usa para ver señales reales y fuertes y confirmar que cada RX recibe.

Para cada frecuencia de la lista se captura con antena y se compara, bin por bin, contra
la PSD de ese mismo puerto y frecuencia con la entrada en 50 Ω, medida al inicio. Un piso
único no sirve: el ruido propio sube en los bordes y la placa tiene tonos internos, así que
daba "señales" sin antena (comprobado el 14/12/2026 en la placa A).
- Se cuentan las "señales": tramos de la PSD ≥ 10 dB sobre esa referencia.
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


def senales(f, p, ref, umbral_db=10.0, min_bins=3):
    """Agrupa bins contiguos ≥ umbral sobre la PSD de referencia ``ref`` (excluye ±100 kHz de DC)."""
    exceso = p - ref
    sobre = (exceso >= umbral_db) & (np.abs(f) > 100e3)
    grupos, i = [], 0
    while i < len(sobre):
        if sobre[i]:
            j = i
            while j < len(sobre) and sobre[j]:
                j += 1
            if j - i >= min_bins:
                k = i + int(np.argmax(exceso[i:j]))
                grupos.append({"f_rel_mhz": round(f[k] / 1e6, 3), "ancho_khz": round((f[j - 1] - f[i]) / 1e3, 1),
                               "pico_sobre_piso_db": round(float(exceso[k]), 1)})
            i = j
        else:
            i += 1
    return grupos


def referencia(t, puerto, frecuencias_mhz, g):
    """PSD sin antena de cada frecuencia en ese puerto."""
    refs = {}
    for fm in frecuencias_mhz:
        t.configurar(puerto, fm * 1e6, g)
        refs[fm] = K.psd_dbfs(t.rx(puerto, N)[0])[1]
    return refs


def medir(t, puerto, frecuencias_mhz, g, refs):
    filas, curvas = [], {}
    for fm in frecuencias_mhz:
        t.configurar(puerto, fm * 1e6, g)
        iq, est = t.rx(puerto, N)
        f, p = K.psd_dbfs(iq)
        s = senales(f, p, refs[fm])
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

        # referencia sin antena, por puerto y por frecuencia
        K.confirmar(f"Referencia: {' y '.join(p.upper() for p in puertos)} con carga de 50 Ω. Sin antenas.", sim)
        refs = {p: referencia(t, p, args.frecuencias_mhz, args.ganancia) for p in puertos}
        pisos = {p: {fm: round(K.piso_dbfs(v), 2) for fm, v in r.items()} for p, r in refs.items()}
        falsas = {p: sum(r["n_senales"] for r in medir(t, p, args.frecuencias_mhz, args.ganancia, refs[p])[0])
                  for p in puertos}
        criterios.append(K.veredicto("Control: sin antena no aparece ninguna señal",
                                     not any(falsas.values()), str(falsas)))

        curvas_por_puerto = {}
        for puerto in puertos:
            if sim:
                K.BancoSimulado.antena = {(t.serial(), puerto): True}
            K.confirmar(f"Antena tribanda en {puerto.upper()}. El otro RX en 50 Ω o sin nada. TX sin nada.", sim)
            filas, curvas = medir(t, puerto, args.frecuencias_mhz, args.ganancia, refs[puerto])
            todas += filas
            curvas_por_puerto[puerto] = curvas

    fig, ejes = plt.subplots(1, len(args.frecuencias_mhz), figsize=(4 * len(args.frecuencias_mhz), 3.8), sharey=True)
    ejes = np.atleast_1d(ejes)
    for ax, fm in zip(ejes, args.frecuencias_mhz):
        for puerto, curvas in curvas_por_puerto.items():
            f, p = curvas[fm]
            linea, = ax.plot((f + fm * 1e6) / 1e6, p, lw=0.6, label=puerto.upper())
            ax.plot((f + fm * 1e6) / 1e6, refs[puerto][fm], lw=0.5, ls=":", alpha=0.7,
                    color=linea.get_color(), label=f"{puerto.upper()} sin antena")
        ax.set_title(f"{fm} MHz")
        ax.set_xlabel("MHz")
        ax.grid(alpha=0.3)
    ejes[0].set_ylabel("dBFS por bin")
    ejes[0].legend(fontsize=7)
    fig.suptitle(f"T03 — {etiqueta}: antena tribanda, g={args.ganancia:g} dB (punteado: sin antena)")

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

    ruta = K.guardar("t03", etiqueta, {"info": info, "piso_ref_dbfs_por_bin": pisos,
                                       "mediciones": todas, "criterios": criterios}, args, fig)
    K.resumen(criterios)
    print(f"Bitácora: {ruta}")


if __name__ == "__main__":
    main()

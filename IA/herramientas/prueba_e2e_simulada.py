"""
prueba_e2e_simulada.py
======================
Prueba de punta a punta, reproducible y sin hardware, de todo el flujo del
dataset real v3 (Fases A-C), con sesiones del bladeRF SIMULADAS:

  1. Cargas de 50 Ω simuladas + piso con `calibrar_piso.py capturar
     --backend simulado --procesar`.
  2. Sesiones: zonas × franjas con `simular_sesion_bladerf.py sesion`, y una
     más con `recolector_bladerf.correr_sesion_bladerf` + backend simulado
     (el camino de la GUI de campo, sin tkinter).
  3. Etiquetado contra el RNF (`etiquetar_rnf.py --sesion-bladerf`).
  4. `construir_dataset.py` (split por sesión) y una segunda construcción
     con `--dejar_fuera_localidad`; comprueba que ninguna sesión quede en
     dos splits, que la zona dejada fuera esté solo en test y que los .npz
     traigan `qa`.
  5. `entrenamiento.py --modo ajustar` desde el modelo base con mezcla
     sintética (y, sin --rapido o con --desde_cero, `--modo entrenar` desde
     cero unas pocas épocas). `analizar_entrenamiento.py` sobre el
     historial del ajuste (compatibilidad).
  6. `evaluar_modelo.py` sobre el test real simulado con el modelo base y el
     ajustado (Pd vs SNR ESTIMADO a Pfa fija contra el detector de energía).
  7. `recalibrar_umbral.py` sobre la validación, con ambos modelos.

Todos los pasos se corren como el usuario los correría (subprocess de los
mismos scripts, salvo el recolector, que no tiene CLI fuera de la GUI). Se
corta en el primer paso que falla y el código de salida es != 0.

Por qué vive en herramientas/: orquesta las herramientas de captura
(herramientas/) y los scripts de entrenamiento/evaluación (IA/), no es parte
de la división nucleo/inferencia/entrenamiento ni del código de campo.

Interpretación: las sesiones salen del MISMO modelo de señal que el
generador sintético con que se entrenó el modelo base, así que NO se espera
que el ajuste mejore nada; lo que se prueba es que el flujo funciona y que
cada artefacto es consumible por el paso siguiente.

Uso (salida FUERA del repo; I/Q crudo de varios cientos de MB en modo completo):
  ~/envs/IA/bin/python IA/herramientas/prueba_e2e_simulada.py --salida /tmp/e2e --rapido
  ~/envs/IA/bin/python IA/herramientas/prueba_e2e_simulada.py --salida /tmp/e2e_full --limpiar
"""

import argparse
import glob
import json
import os
import shutil
import subprocess
import sys
import time

import numpy as np

HERRAMIENTAS = os.path.dirname(os.path.abspath(__file__))
IA = os.path.dirname(HERRAMIENTAS)
REPO = os.path.dirname(IA)
for _p in (HERRAMIENTAS, IA):
    if _p not in sys.path:
        sys.path.insert(0, _p)

MARCA = ".prueba_e2e_simulada"
SERIE = "SIME2E01"
GANANCIA = 40.0
FECHA = "2027-01-15"


class FallaPaso(RuntimeError):
    pass


class Corrida:
    def __init__(self, salida: str):
        self.salida = salida
        self.pasos = []
        self.env = dict(os.environ, MPLBACKEND="Agg")

    def paso(self, nombre: str, fn):
        print(f"\n{'=' * 78}\n== {nombre}\n{'=' * 78}", flush=True)
        t0 = time.time()
        try:
            info = fn() or {}
        except Exception as e:      # noqa: BLE001 — cualquier excepción es falla del paso
            dt_s = time.time() - t0
            self.pasos.append({"paso": nombre, "ok": False, "segundos": round(dt_s, 1),
                               "error": f"{type(e).__name__}: {e}"})
            print(f"\nFALLA en '{nombre}' ({dt_s:.1f} s): {type(e).__name__}: {e}", flush=True)
            raise FallaPaso(nombre) from e
        dt_s = time.time() - t0
        self.pasos.append({"paso": nombre, "ok": True, "segundos": round(dt_s, 1), **info})
        print(f"-- OK '{nombre}' en {dt_s:.1f} s", flush=True)
        return info

    def cmd(self, args: list, log: str = None) -> str:
        """Corre un script del repo con el mismo intérprete; falla si rc != 0."""
        print("$ " + " ".join(os.path.relpath(a, REPO) if a.startswith(REPO) else a for a in args), flush=True)
        r = subprocess.run([sys.executable] + args, capture_output=True, text=True, env=self.env)
        salida = r.stdout + r.stderr
        if log:
            with open(os.path.join(self.salida, "logs", log), "w") as fh:
                fh.write(salida)
        if r.returncode != 0:
            print(salida[-4000:])
            raise RuntimeError(f"{os.path.basename(args[0])} terminó con código {r.returncode}")
        return salida


def _ultimas(texto: str, n: int) -> str:
    return "\n".join(texto.strip().splitlines()[-n:])


def preparar_salida(salida: str, limpiar: bool) -> str:
    salida = os.path.realpath(salida)
    if salida == REPO or salida.startswith(REPO + os.sep):
        raise SystemExit(f"ERROR: --salida {salida} está dentro del repo; usar una carpeta fuera "
                         "(scratch o /tmp): la prueba escribe I/Q crudo y modelos")
    if os.path.exists(salida) and os.listdir(salida):
        if not limpiar:
            raise SystemExit(f"ERROR: {salida} no está vacía; usar otra carpeta o --limpiar")
        if not os.path.isfile(os.path.join(salida, MARCA)):
            raise SystemExit(f"ERROR: {salida} no está vacía y no la creó esta prueba (falta {MARCA}); "
                             "no se borra")
        shutil.rmtree(salida)
    os.makedirs(os.path.join(salida, "logs"), exist_ok=True)
    open(os.path.join(salida, MARCA), "w").write("carpeta creada por prueba_e2e_simulada.py\n")
    return salida


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--salida", required=True, help="carpeta de trabajo FUERA del repo")
    ap.add_argument("--rapido", action="store_true",
                    help="2 zonas × 3 franjas + 1 del recolector, 1 repetición, 2 épocas (~30 s en CPU)")
    ap.add_argument("--limpiar", action="store_true", help="borrar --salida si la creó una corrida anterior")
    ap.add_argument("--checkpoint", default=os.path.join(IA, "modelos_v3", "mejor_modelo.pt"))
    ap.add_argument("--onnx_base", default=os.path.join(IA, "modelos_v3", "spectral_sense.onnx"))
    ap.add_argument("--sintetico", default=os.path.join(IA, "dataset_v3"),
                    help="dataset sintético v3 para --mezcla_sintetico")
    ap.add_argument("--frac_sintetico", type=float, default=0.5)
    ap.add_argument("--epocas", type=int, default=None, help="épocas del ajuste (default 2 rápido / 10)")
    ap.add_argument("--desde_cero", action="store_true", help="también --modo entrenar desde cero (siempre sin --rapido)")
    ap.add_argument("--semilla", type=int, default=0, help="semilla de la ocupación simulada")
    a = ap.parse_args()

    for r in (a.checkpoint, a.onnx_base, os.path.join(a.sintetico, "metadata.json")):
        if not os.path.exists(r):
            sys.exit(f"ERROR: falta {r} (modelo base o dataset sintético; ver IA/README.md §Uso rápido)")

    OUT = preparar_salida(a.salida, a.limpiar)
    DATOS = os.path.join(OUT, "datos")
    SES = os.path.join(DATOS, "sesiones_bladerf")
    PISOS = os.path.join(DATOS, "pisos")
    if a.rapido:
        zonas, horas, rep, n_vs1, n_por_lo = ["UNI-Rimac", "Cieneguilla"], ["07:30", "13:00", "20:30"], 1, 3, 4
        epocas = a.epocas if a.epocas is not None else 2
        desde_cero = a.desde_cero
    else:
        zonas, horas, rep, n_vs1, n_por_lo = (["UNI-Rimac", "Cieneguilla", "Pachacamac"],
                                              ["07:30", "13:00", "20:30"], 3, 6, 10)
        epocas = a.epocas if a.epocas is not None else 10
        desde_cero = True
    zona_fuera = zonas[1]
    snr = ["--snr_min", "-6", "--snr_max", "35"]
    run = Corrida(OUT)
    t_total = time.time()
    estado = {}

    def p1_piso():
        run.cmd([os.path.join(HERRAMIENTAS, "calibrar_piso.py"), "capturar", "--serie", SERIE,
                 "--ganancias", f"{GANANCIA:g}", "--salida", os.path.join(DATOS, "cargas_50ohm"),
                 "--backend", "simulado", "--n_por_lo", str(n_por_lo), "--procesar", "--pisos", PISOS,
                 "--sin_png"], "1_calibrar_piso.log")
        pisos = sorted(glob.glob(os.path.join(PISOS, "*.npz")))
        if len(pisos) != 1:
            raise RuntimeError(f"se esperaba 1 piso en {PISOS}, hay {pisos}")
        estado["piso"] = pisos[0]
        return {"piso": pisos[0]}

    def p2_sesiones():
        for zona in zonas:
            for hora in horas:
                run.cmd([os.path.join(HERRAMIENTAS, "simular_sesion_bladerf.py"), "sesion",
                         "--salida", SES, "--zona", zona, "--fecha", FECHA, "--hora", hora,
                         "--serie", SERIE, "--ganancia", f"{GANANCIA:g}", "--piso", estado["piso"],
                         "--repeticiones", str(rep), "--n_vs1", str(n_vs1), "--semilla", str(a.semilla)] + snr,
                        f"2_sesion_{zona}_{hora.replace(':', '')}.log")
        # Una sesión por el camino del recolector (backend simulado), en la franja "noche"
        import recolector_bladerf as rb
        back = rb.crear_backend("simulado", semilla=a.semilla, snr_min=-6.0, snr_max=35.0)
        ruta_rnf = back.escribir_rnf_verdad(os.path.join(DATOS, "rnf_recolector.csv"), zonas[0])
        canales_vs1 = [20, 27, 41][:n_vs1]
        r = rb.correr_sesion_bladerf(SES, zonas[0], zonas[0], FECHA, "23:30", SERIE, GANANCIA,
                                     estado["piso"], ruta_rnf, canales_vs1, rep, back)
        if r.get("parcial"):
            raise RuntimeError(f"la sesión del recolector quedó parcial: {r.get('error_corte')}")
        dirs = sorted(glob.glob(os.path.join(SES, "*")))
        return {"n_sesiones": len(dirs), "sesion_recolector": os.path.basename(r["dir_sesion"]),
                "capturas_recolector": r["n_capturas"]}

    def p3_etiquetar():
        dirs = sorted(glob.glob(os.path.join(SES, "*")))
        run.cmd([os.path.join(HERRAMIENTAS, "etiquetar_rnf.py"), "--sesion-bladerf"] + dirs,
                "3_etiquetar.log")
        faltan = [d for d in dirs if not os.path.isfile(os.path.join(d, "etiquetas.csv"))]
        if faltan:
            raise RuntimeError(f"sesiones sin etiquetas.csv: {faltan}")
        return {"sesiones_etiquetadas": len(dirs)}

    def _splits(ds: str) -> dict:
        por = {}
        for sp in ("train", "val", "test"):
            por[sp] = {str(np.load(f)["sesion_id"]) for f in glob.glob(os.path.join(ds, sp, "*.npz"))}
        return por

    def p4_dataset():
        DS = os.path.join(OUT, "dataset")
        out = run.cmd([os.path.join(IA, "construir_dataset.py"), SES, "--salida", DS], "4_construir.log")
        print(_ultimas(out, 6))
        por = _splits(DS)
        inter = [(x, y) for x in por for y in por if x < y and por[x] & por[y]]
        if inter or not all(por.values()):
            raise RuntimeError(f"split por sesión roto: {por}")
        z = np.load(sorted(glob.glob(os.path.join(DS, "val", "*.npz")))[0])
        if "qa" not in z.files or z["qa"].shape != (4,):
            raise RuntimeError(f"los .npz no traen qa (4,): {z.files}")
        DSF = os.path.join(OUT, "dataset_fuera_" + zona_fuera)
        run.cmd([os.path.join(IA, "construir_dataset.py"), SES, "--salida", DSF,
                 "--dejar_fuera_localidad", zona_fuera], "4_construir_fuera.log")
        porf = _splits(DSF)
        mal = [s for sp in ("train", "val") for s in porf[sp] if zona_fuera in s]
        if mal or not porf["test"] or not all(zona_fuera in s for s in porf["test"]):
            raise RuntimeError(f"--dejar_fuera_localidad {zona_fuera} no dejó la zona solo en test: {porf}")
        meta = json.load(open(os.path.join(DS, "metadata.json")))
        estado["ds"] = DS
        return {"splits": {k: sorted(v) for k, v in por.items()},
                "split_fuera_test": sorted(porf["test"]),
                "capturas": {sp: meta["splits"][sp]["n_muestras"] for sp in por},
                "slots_decision": {sp: meta["splits"][sp]["slots_decision"] for sp in por},
                "qa_slots": meta["qa_slots"]}

    def p5_entrenar():
        AJ = os.path.join(OUT, "modelo_ajustado")
        out = run.cmd([os.path.join(IA, "entrenamiento.py"), "--modo", "ajustar",
                       "--checkpoint", a.checkpoint, "--dataset_real", estado["ds"],
                       "--mezcla_sintetico", a.sintetico, "--frac_sintetico", str(a.frac_sintetico),
                       "--salida", AJ, "--epocas", str(epocas)], "5_ajustar.log")
        print("\n".join(l for l in out.splitlines()
                        if l.startswith(("Época", "Ajuste", "NINGUNA", "ADVERTENCIA", "Train real", "Selección"))))
        for f in ("mejor_modelo.pt", "spectral_sense.onnx", "historial.json", "ajuste_origen.json"):
            if not os.path.isfile(os.path.join(AJ, f)):
                raise RuntimeError(f"falta {AJ}/{f}")
        org = json.load(open(os.path.join(AJ, "ajuste_origen.json")))
        import hashlib
        sha = hashlib.sha256(open(os.path.join(estado["ds"], "metadata.json"), "rb").read()).hexdigest()
        if org["dataset_real_metadata_sha256"] != sha:
            raise RuntimeError("ajuste_origen.json no coincide con el sha256 del metadata del dataset")
        run.cmd([os.path.join(IA, "analizar_entrenamiento.py"), "--historial",
                 os.path.join(AJ, "historial.json"), "--salida", os.path.join(OUT, "graficas_ajuste")],
                "5_analizar_historial.log")
        estado["aj"] = AJ
        info = {"mejor_epoca": org["mejor_epoca"], "mejora_sobre_base": org["mejora_sobre_base"],
                "pfa_a_fnr_base": org["linea_base_epoca0"]["pfa_a_fnr"],
                "pfa_a_fnr_mejor": org["mejor_metricas"]["pfa_a_fnr"],
                "n_sinteticas_por_epoca": org["n_sinteticas_por_epoca"]}
        if desde_cero:
            DC = os.path.join(OUT, "modelo_desde_cero")
            out = run.cmd([os.path.join(IA, "entrenamiento.py"), "--modo", "entrenar", "--dataset",
                           estado["ds"], "--salida", DC, "--epocas", "3"], "5_desde_cero.log")
            print("\n".join(l for l in out.splitlines() if l.startswith(("Época", "Entrenamiento", "Train"))))
            info["desde_cero"] = DC
        return info

    def _eval(nombre, ckpt, onnx):
        d = os.path.join(OUT, "eval_" + nombre)
        run.cmd([os.path.join(IA, "evaluar_modelo.py"), "--dataset", estado["ds"], "--checkpoint", ckpt,
                 "--onnx", onnx, "--salida", d], f"6_evaluar_{nombre}.log")
        return json.load(open(os.path.join(d, "evaluacion.json")))

    def p6_evaluar():
        eb = _eval("base", a.checkpoint, a.onnx_base)
        ea = _eval("ajustado", os.path.join(estado["aj"], "mejor_modelo.pt"),
                   os.path.join(estado["aj"], "spectral_sense.onnx"))
        if eb["snr_fuente"] != "estimado":
            raise RuntimeError(f"snr_fuente {eb['snr_fuente']} (se esperaba 'estimado')")
        k = "pd_por_snr_todos"
        print(f"\nTest real simulado: {eb['n_canales_test']} canales que deciden, {eb['ocupados_test']} "
              f"ocupados. Pd vs SNR ESTIMADO, Pfa 5 % fijada en val:")
        print(f"  {'SNR est. (dB)':>14} {'n':>5}  {'CNN base':>8} {'CNN ajust':>9} {'E.calib':>8} {'E.local':>8}")
        fb_, fa_ = eb["por_pfa"]["0.05"], ea["por_pfa"]["0.05"]
        for i, t in enumerate(fb_["cnn"][k]):
            if t["n"] == 0:
                continue
            vals = [fb_["cnn"][k][i]["pd"], fa_["cnn"][k][i]["pd"], fb_["energia"][k][i]["pd"],
                    fb_["energia_local"][k][i]["pd"]]
            print(f"  {t['snr_db']:>14} {t['n']:5d}  " + " ".join(f"{v:8.3f}" for v in vals))
        for nom, e in (("base", eb), ("ajustado", ea)):
            u = e["umbral_campo"]
            print(f"  Umbral de campo p >= {u['umbral_libre']} ({nom}): Pd {u['pd_global']}, Pfa {u['pfa']}; "
                  f"Pd global Pfa 5 %: CNN {e['por_pfa']['0.05']['cnn']['pd_global']} "
                  f"(Pfa test {e['por_pfa']['0.05']['cnn']['pfa_test']}), energía calibrada "
                  f"{e['por_pfa']['0.05']['energia']['pd_global']} (Pfa test "
                  f"{e['por_pfa']['0.05']['energia']['pfa_test']}), energía local "
                  f"{e['por_pfa']['0.05']['energia_local']['pd_global']} (Pfa test "
                  f"{e['por_pfa']['0.05']['energia_local']['pfa_test']})")
        print("  (el Pd vs SNR incluye los slots con qa != ok: los tramos < -4 dB suelen ser canales "
              "que el RNF lista como autorizados sin energía visible; mirar la Pfa de test de cada "
              "detector antes de comparar Pd)")
        return {"base": {"umbral_campo": eb["umbral_campo"], "pfa5": eb["por_pfa"]["0.05"]},
                "ajustado": {"umbral_campo": ea["umbral_campo"], "pfa5": ea["por_pfa"]["0.05"]},
                "n_canales_test": eb["n_canales_test"], "ocupados_test": eb["ocupados_test"]}

    def p7_umbral():
        res = {}
        for nombre, ckpt, onnx in (("base", a.checkpoint, a.onnx_base),
                                   ("ajustado", os.path.join(estado["aj"], "mejor_modelo.pt"),
                                    os.path.join(estado["aj"], "spectral_sense.onnx"))):
            d = os.path.join(OUT, "recalibracion_" + nombre)
            out = run.cmd([os.path.join(IA, "recalibrar_umbral.py"), "--dataset", estado["ds"],
                           "--onnx", onnx, "--checkpoint", ckpt, "--salida", d], f"7_recalibrar_{nombre}.log")
            print(f"--- modelo {nombre}\n" + out.strip())
            j = json.load(open(os.path.join(d, "recalibracion_umbral.json")))
            res[nombre] = j["propuesta"]
        return res

    try:
        run.paso("1. Piso (cargas de 50 Ω simuladas, calibrar_piso.py)", p1_piso)
        run.paso("2. Sesiones simuladas (simulador + recolector backend simulado)", p2_sesiones)
        run.paso("3. Etiquetado contra el RNF", p3_etiquetar)
        run.paso("4. construir_dataset (split por sesión y --dejar_fuera_localidad)", p4_dataset)
        run.paso("5. Entrenamiento: --modo ajustar (+ desde cero)", p5_entrenar)
        run.paso("6. evaluar_modelo sobre el test real simulado: base vs ajustado", p6_evaluar)
        run.paso("7. recalibrar_umbral sobre la validación", p7_umbral)
        ok = True
    except FallaPaso:
        ok = False
    total = time.time() - t_total
    resumen = {"ok": ok, "rapido": a.rapido, "segundos_total": round(total, 1), "salida": OUT,
               "python": sys.executable, "pasos": run.pasos}
    with open(os.path.join(OUT, "resumen_e2e.json"), "w") as fh:
        json.dump(resumen, fh, indent=2, ensure_ascii=False, default=str)
    print(f"\n{'=' * 78}")
    for p in run.pasos:
        print(f"  {'OK   ' if p['ok'] else 'FALLA'} {p['segundos']:7.1f} s  {p['paso']}")
    print(f"  Total {total:.1f} s. {'TODO OK' if ok else 'HUBO FALLAS'}. Resumen: {OUT}/resumen_e2e.json")
    print("  Nota: sesiones simuladas con el mismo modelo de señal que el entrenamiento: no se espera "
          "que el ajuste mejore; se prueba el flujo.")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()

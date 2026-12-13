"""
Evalúa la regla "VS2 libre -> confirmar con VS1" sobre escenas pareadas
(generar_pares.py). Inferencia por el camino de campo: ChannelClassifier
(ONNX) .classify_entrada(escalar_entrada(psd_rel_db), LO real).

Pre-registro (escrito antes de mirar la val):
  - Regla combinada: libre <=> p_VS2 < t2 Y p_VS1 < t1 (VS1 centrada en el canal).
  - t1 fijo = umbral VS1 ya calibrado del modelo (s6 0.0179, ensamble 0.0412)
    y también 0.20 (nucleo actual). Barrido de t2.
  - Propuesta A: con t1 calibrado, el MAYOR t2 de la grilla cuya cota CP95 de
    ocupados declarados libres sea ≤ 1 % en las DOS val (v3, v3b).
  - Propuesta B: para cada t2, el mayor t1 con CP95 ≤ 1 % en las dos val;
    se elige el t2 de menor peor-Pfa efectiva en val.
  - Test (semillas 201/202) una sola vez con A y B; la grilla completa de
    test se reporta como información, no para elegir.
  - Pd vs SNR (ISDB) a Pfa efectiva 5 %: regla OR "ocupado si VS2 o VS1
    superan su umbral", cada geometría a la misma Pfa individual q, con q
    ajustado en val para que la Pfa OR sea 5 %; igual para la CNN y los dos
    detectores de energía.

Uso (desde IA/): python graficas_eval_v3c/conf_vs1/evaluar_conf_vs1.py --datos <dir pares>
"""
import argparse, json, os, sys, warnings
import numpy as np
from scipy.stats import spearmanr

IA = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, IA)
from nucleo import (POSICIONES_VS2, CANAL_MIN, centro_canal_mhz, escalar_entrada,
                    energia_canal_db, frecuencias_bins_mhz, MEDIA_BANDA_UTIL_MHZ)
from inferencia import ChannelClassifier
from evaluar_modelo import cota_cp_superior, TRAMOS_SNR, pd_por_snr

SALIDA = os.path.dirname(os.path.abspath(__file__))
MODELOS = {"s6": ("modelos_v3b_s6/spectral_sense.onnx", 0.0153, 0.0179),
           "ens": ("modelos_v3b_ens/spectral_sense.onnx", 0.0163, 0.0412),
           # referencia (nucleo 0.20/0.20): VS2 sola ~0.02 según IA/README.md §Métricas,
           # VS1 0.20 (cumplía en la val de dataset_v3). Agregado después de ver s6/ens.
           "v3": ("modelos_v3/spectral_sense.onnx", 0.02, 0.20)}
GRILLA_T2 = [0.0153, 0.02, 0.03, 0.05, 0.10, 0.20, 0.35, 0.50, 0.65, 1.01]
OBJ, CONF = 0.01, 0.95
UTIL = np.abs(frecuencias_bins_mhz()) <= MEDIA_BANDA_UTIL_MHZ


def puntajes(ruta, clfs):
    with np.load(ruta) as z:
        d = {key: z[key] for key in z.files}
    n = len(d["k"])
    filas = {key: [] for key in ("y", "tipo", "snr", "ref", "vec_fuerte", "amb")}
    sc = {m: {"p2": [], "p1c": [], "p1n": []} for m in clfs}
    for key in ("e2", "e1c", "e1n", "l2", "l1c", "l1n"):
        sc.setdefault("energia", {}); sc["energia"][key] = []
    for i in range(n):
        k = int(d["k"][i]); c = CANAL_MIN + 2 * k
        lo2 = POSICIONES_VS2[k]["centro_mhz"]
        lo1 = [centro_canal_mhz(c), centro_canal_mhz(c + 1)]
        psd = {"2": d["psd2"][i], "1a": d["psd1a"][i], "1b": d["psd1b"][i]}
        pl = {kk: np.percentile(v[UTIL], 10) for kk, v in psd.items()}
        res = {}
        for m, clf in clfs.items():
            res[m] = {"2": clf.classify_entrada(escalar_entrada(psd["2"]), lo2)["canales"],
                      "1a": clf.classify_entrada(escalar_entrada(psd["1a"]), lo1[0])["canales"],
                      "1b": clf.classify_entrada(escalar_entrada(psd["1b"]), lo1[1])["canales"]}
        for t in (0, 1):
            ch = c + t
            cen, vec = ("1a", "1b") if t == 0 else ("1b", "1a")
            lo_c, lo_n = (lo1[0], lo1[1]) if t == 0 else (lo1[1], lo1[0])
            j = 2 + t
            filas["y"].append(int(d["estado"][i, j])); filas["tipo"].append(int(d["tipo"][i, j]))
            filas["snr"].append(float(d["snr"][i, j])); filas["ref"].append(bool(d["refuerzo"][i]))
            adj = [j - 1, j + 1]
            filas["vec_fuerte"].append(bool(any(d["estado"][i, a] and d["snr"][i, a] >= 20 for a in adj)))
            filas["amb"].append(float(d["ambiente_db"][i]))
            for m in clfs:
                r = res[m]
                assert r["2"][ch]["decide"] and r[cen][ch]["decide"] and r[vec][ch]["decide"]
                sc[m]["p2"].append(r["2"][ch]["prob_ocupado"])
                sc[m]["p1c"].append(r[cen][ch]["prob_ocupado"])
                sc[m]["p1n"].append(r[vec][ch]["prob_ocupado"])
            off2, offc, offn = centro_canal_mhz(ch) - lo2, centro_canal_mhz(ch) - lo_c, centro_canal_mhz(ch) - lo_n
            E = sc["energia"]
            E["e2"].append(energia_canal_db(psd["2"], off2)); E["l2"].append(energia_canal_db(psd["2"] - pl["2"], off2))
            E["e1c"].append(energia_canal_db(psd[cen], offc)); E["l1c"].append(energia_canal_db(psd[cen] - pl[cen], offc))
            E["e1n"].append(energia_canal_db(psd[vec], offn)); E["l1n"].append(energia_canal_db(psd[vec] - pl[vec], offn))
    out = {k: np.array(v) for k, v in filas.items()}
    for m in sc:
        out[m] = {k: np.array(v) for k, v in sc[m].items()}
    return out


def met_regla(y, libre, cand):
    oc, fr = y == 1, y == 0
    k, n = int(np.sum(libre & oc)), int(oc.sum())
    lib = int(libre.sum())
    return {"ocup_libres": k, "n_ocup": n, "cp95": cota_cp_superior(k, n, CONF),
            "pfa_ef": round(float(np.mean(~libre[fr])), 4), "n_libres": int(fr.sum()),
            "vs1_por_liberado": round(float(cand.sum()) / lib, 3) if lib else None,
            "frac_candidatos": round(float(np.mean(cand)), 4)}


def combinada(D, m, t2, t1, vs1="p1c"):
    cand = D[m]["p2"] < t2
    return met_regla(D["y"], cand & (D[m][vs1] < t1), cand)


def t1_max(D, m, t2, vs1="p1c"):
    """Mayor t1 con CP95 ≤ OBJ (los ocupados que pasan VS2 y tienen p1 < t1 escapan)."""
    oc = D["y"] == 1; n = int(oc.sum())
    vals = np.sort(D[m][vs1][oc & (D[m]["p2"] < t2)])
    kmax = -1
    while kmax + 1 <= len(vals) and cota_cp_superior(kmax + 1, n, CONF) <= OBJ:
        kmax += 1
    if kmax < 0:
        return 0.0
    return float(vals[kmax]) if kmax < len(vals) else 1.01


def correlacion(D, m, t2, t1):
    y = D["y"]; oc, fr = y == 1, y == 0
    p2, p1 = D[m]["p2"], D[m]["p1c"]
    lg = lambda p: np.log(np.clip(p, 1e-7, 1 - 1e-7) / (1 - np.clip(p, 1e-7, 1 - 1e-7)))
    out = {"spearman_logit_ocupados": round(float(spearmanr(lg(p2[oc]), lg(p1[oc]))[0]), 3),
           "spearman_logit_libres": round(float(spearmanr(lg(p2[fr]), lg(p1[fr]))[0]), 3)}
    a, b = p2[oc] < t2, p1[oc] < t1
    out["ocupados"] = {"P_vs2_libre": round(float(a.mean()), 4), "P_vs1_libre": round(float(b.mean()), 4),
                       "P_vs1_libre_dado_vs2_libre": round(float(b[a].mean()), 4) if a.any() else None,
                       "ambos_observado": int(np.sum(a & b)),
                       "ambos_si_independientes": round(float(a.mean() * b.mean() * oc.sum()), 2)}
    a, b = p2[fr] >= t2, p1[fr] >= t1
    out["libres"] = {"P_vs2_ocupado": round(float(a.mean()), 4), "P_vs1_ocupado": round(float(b.mean()), 4),
                     "P_vs1_ocupado_dado_vs2_ocupado": round(float(b[a].mean()), 4) if a.any() else None,
                     "P_vs1_ocupado_dado_vs2_libre": round(float(b[~a].mean()), 4) if (~a).any() else None}
    # Cola baja de los ocupados (5 % inferior de cada geometría), más estable que los escapes
    q2, q1 = np.quantile(p2[oc], 0.05), np.quantile(p1[oc], 0.05)
    both = np.mean((p2[oc] <= q2) & (p1[oc] <= q1))
    out["lift_cola5pct_ocupados"] = round(float(both / 0.0025), 2)
    return out


def umbral_pfa(s_libres, q):
    return float(np.quantile(s_libres, 1 - q))


def pd_or(Dv, Dt, s2, s1, pfa=0.05):
    """Regla OR con la misma Pfa individual q en VS2 y VS1, q tal que la Pfa OR val = pfa."""
    fv = Dv["y"] == 0
    lo, hi = 1e-4, pfa
    for _ in range(50):
        q = 0.5 * (lo + hi)
        u2, u1 = umbral_pfa(s2(Dv)[fv], q), umbral_pfa(s1(Dv)[fv], q)
        p = np.mean((s2(Dv)[fv] >= u2) | (s1(Dv)[fv] >= u1))
        lo, hi = (q, hi) if p < pfa else (lo, q)
    occ_t = (s2(Dt) >= u2) | (s1(Dt) >= u1)
    sc = occ_t.astype(float)
    m = (Dt["y"] == 1) & (Dt["tipo"] == 1)
    return {"q_individual": round(q, 4), "pfa_test": round(float(np.mean(occ_t[Dt["y"] == 0])), 4),
            "pd_global": round(float(np.mean(occ_t[Dt["y"] == 1])), 4),
            "pd_por_snr_isdb": pd_por_snr(Dt["snr"], sc, 0.5, m, TRAMOS_SNR)}


def pd_solo(Dv, Dt, s, pfa=0.05):
    u = umbral_pfa(s(Dv)[Dv["y"] == 0], pfa)
    oc = s(Dt) >= u
    m = (Dt["y"] == 1) & (Dt["tipo"] == 1)
    return {"pfa_test": round(float(np.mean(oc[Dt["y"] == 0])), 4),
            "pd_global": round(float(np.mean(oc[Dt["y"] == 1])), 4),
            "pd_por_snr_isdb": pd_por_snr(Dt["snr"], oc.astype(float), 0.5, m, TRAMOS_SNR)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--datos", required=True)
    a = ap.parse_args()
    clfs = {m: ChannelClassifier(os.path.join(IA, r)) for m, (r, _, _) in MODELOS.items()}
    D = {(s, mz): puntajes(os.path.join(a.datos, f"{s}_{mz}.npz"), clfs)
         for s in ("val", "test") for mz in ("v3", "v3b")}
    R = {"pre_registro": __doc__, "modelos": {m: {"onnx": r, "t2_cal_vs2_sola": u2, "t1_cal": u1}
                                             for m, (r, u2, u1) in MODELOS.items()}, "por_modelo": {}}
    lineas = []
    P = lambda s: (print(s), lineas.append(s))
    for s in ("val", "test"):
        for mz in ("v3", "v3b"):
            d = D[(s, mz)]
            P(f"{s} {mz}: {len(d['y'])} canales, {int(d['y'].sum())} ocupados")
    for m, (_, u2cal, u1cal) in MODELOS.items():
        Rm = R["por_modelo"][m] = {}
        P(f"\n===== {m} =====")
        # Línea base: cada geometría sola
        base = {}
        for s in ("val", "test"):
            for mz in ("v3", "v3b"):
                d = D[(s, mz)]; todos = np.ones_like(d["y"], bool)
                base[f"{s}_{mz}"] = {
                    f"VS2 sola {u2cal}": met_regla(d["y"], d[m]["p2"] < u2cal, todos),
                    "VS2 sola 0.20 (regla anterior, nucleo)": met_regla(d["y"], d[m]["p2"] < 0.20, todos),
                    f"VS1 sola {u1cal}": met_regla(d["y"], d[m]["p1c"] < u1cal, todos),
                    "VS1 sola 0.20": met_regla(d["y"], d[m]["p1c"] < 0.20, todos)}
        Rm["lineas_base"] = base
        for t1, nom in ((u1cal, "t1_cal"), (0.20, "t1_0.20")):
            Rm[nom] = {}
            for s in ("val", "test"):
                for mz in ("v3", "v3b"):
                    Rm[nom][f"{s}_{mz}"] = {str(t2): combinada(D[(s, mz)], m, t2, t1) for t2 in GRILLA_T2}
                    Rm[nom][f"{s}_{mz}_vs1_vecina"] = {str(t2): combinada(D[(s, mz)], m, t2, t1, "p1n")
                                                       for t2 in GRILLA_T2}
        # Propuesta A
        okA = [t2 for t2 in GRILLA_T2 if all(Rm["t1_cal"][f"val_{mz}"][str(t2)]["cp95"] <= OBJ
                                              for mz in ("v3", "v3b"))]
        t2A = max(okA) if okA else None
        # Propuesta B
        calB = {}
        for t2 in GRILLA_T2:
            t1b = min(t1_max(D[("val", mz)], m, t2) for mz in ("v3", "v3b"))
            calB[str(t2)] = {"t1": round(t1b, 4), **{mz: combinada(D[("val", mz)], m, t2, t1b) for mz in ("v3", "v3b")}}
        t2B = min(GRILLA_T2, key=lambda t2: max(calB[str(t2)][mz]["pfa_ef"] for mz in ("v3", "v3b")))
        t1B = calB[str(t2B)]["t1"]
        Rm["calibracion_B_val"] = calB
        Rm["propuestas"] = {"A": {"t2": t2A, "t1": u1cal}, "B": {"t2": t2B, "t1": t1B}}
        Rm["test_propuestas"] = {nombre: {mz: combinada(D[("test", mz)], m, pr["t2"], pr["t1"])
                                          for mz in ("v3", "v3b")}
                                 for nombre, pr in Rm["propuestas"].items() if pr["t2"] is not None}
        Rm["correlacion"] = {f"{s}_{mz}": correlacion(D[(s, mz)], m, 0.20, u1cal)
                             for s in ("val", "test") for mz in ("v3", "v3b")}
        Rm["correlacion_t2A"] = ({f"{s}_{mz}": correlacion(D[(s, mz)], m, t2A, u1cal)
                                  for s in ("val", "test") for mz in ("v3", "v3b")} if t2A else None)
        # Pd vs SNR a Pfa efectiva 5 %
        Rm["pd_pfa5"] = {}
        for mz in ("v3", "v3b"):
            Dv, Dt = D[("val", mz)], D[("test", mz)]
            Rm["pd_pfa5"][mz] = {
                "CNN VS2+VS1 (OR)": pd_or(Dv, Dt, lambda d: d[m]["p2"], lambda d: d[m]["p1c"]),
                "Energía calibrada VS2+VS1 (OR)": pd_or(Dv, Dt, lambda d: d["energia"]["e2"], lambda d: d["energia"]["e1c"]),
                "Energía piso local VS2+VS1 (OR)": pd_or(Dv, Dt, lambda d: d["energia"]["l2"], lambda d: d["energia"]["l1c"]),
                "CNN VS2 sola": pd_solo(Dv, Dt, lambda d: d[m]["p2"]),
                "CNN VS1 sola": pd_solo(Dv, Dt, lambda d: d[m]["p1c"]),
                "Energía calibrada VS1 sola": pd_solo(Dv, Dt, lambda d: d["energia"]["e1c"]),
            }
        # Tablas de texto
        def fila(r):
            return (f"{r['ocup_libres']:>3}/{r['n_ocup']:<5} cp {r['cp95']:.4f}  Pfa_ef {r['pfa_ef']:.3f}  "
                    f"VS1/lib {r['vs1_por_liberado'] if r['vs1_por_liberado'] is not None else '-':>6}  cand {r['frac_candidatos']:.3f}")
        for s in ("val", "test"):
            for mz in ("v3", "v3b"):
                P(f"\n-- {m} {s} {mz}: líneas base")
                for k, r in base[f"{s}_{mz}"].items():
                    P(f"   {k:<40} {fila(r)}")
                for nom, t1 in (("t1_cal", u1cal), ("t1_0.20", 0.20)):
                    P(f"-- {m} {s} {mz}: combinada VS2<t2 Y VS1(centrada)<{t1}")
                    for t2 in GRILLA_T2:
                        P(f"   t2={t2:<7} {fila(Rm[nom][f'{s}_{mz}'][str(t2)])}")
        P(f"\n-- {m} calibración B en val (t1 máx. con CP95 ≤ 1 % en ambas val)")
        for t2 in GRILLA_T2:
            c = calB[str(t2)]
            P(f"   t2={t2:<7} t1={c['t1']:<7} v3: {fila(c['v3'])} | v3b: {fila(c['v3b'])}")
        P(f"\n-- {m} propuestas: {Rm['propuestas']}")
        for nombre, rr in Rm["test_propuestas"].items():
            for mz, r in rr.items():
                P(f"   TEST {nombre} {mz}: {fila(r)}")
        P(f"\n-- {m} correlación (t2 0.20, t1 {u1cal}): " + json.dumps(Rm["correlacion"], ensure_ascii=False))
        if t2A:
            P(f"-- {m} correlación (t2 {t2A}, t1 {u1cal}): " + json.dumps(Rm["correlacion_t2A"], ensure_ascii=False))
        for mz in ("v3", "v3b"):
            P(f"\n-- {m} Pd ISDB vs SNR a Pfa 5 % (test {mz})")
            for k, r in Rm["pd_pfa5"][mz].items():
                pds = " ".join(f"{x['pd']:.3f}" if x["pd"] is not None else "  -  " for x in r["pd_por_snr_isdb"])
                P(f"   {k:<34} Pfa {r['pfa_test']:.3f} Pd {r['pd_global']:.3f} | {pds}")
        P("   tramos: " + " ".join(f"[{lo},{hi})" for lo, hi in TRAMOS_SNR))
        # Escapes de la propuesta A en test, para diagnóstico
        if t2A:
            for mz in ("v3", "v3b"):
                d = D[("test", mz)]
                esc = (d["y"] == 1) & (d[m]["p2"] < t2A) & (d[m]["p1c"] < u1cal)
                P(f"   escapes test {mz} (A): " + "; ".join(
                    f"snr {d['snr'][i]:.1f} tipo {d['tipo'][i]} vec_fuerte {d['vec_fuerte'][i]} amb {d['amb'][i]:.1f} "
                    f"p2 {d[m]['p2'][i]:.4f} p1 {d[m]['p1c'][i]:.4f}" for i in np.where(esc)[0]))
    with open(os.path.join(SALIDA, "resultados.json"), "w") as fh:
        json.dump(R, fh, indent=1, ensure_ascii=False, default=float)
    with open(os.path.join(SALIDA, "resultados.txt"), "w") as fh:
        fh.write("\n".join(lineas) + "\n")
    # Gráfica: Pfa efectiva y cota CP vs t2 (val y test), s6 y ensamble
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(11, 4))
    for m, (_, _, u1) in MODELOS.items():
        for s, ls in (("val", "-"), ("test", "--")):
            for mz, mk in (("v3", "o"), ("v3b", "s")):
                r = R["por_modelo"][m]["t1_cal"][f"{s}_{mz}"]
                x = [min(t, 1.0) for t in GRILLA_T2]
                ax[0].plot(x, [r[str(t)]["cp95"] for t in GRILLA_T2], ls, marker=mk, label=f"{m} {s} {mz}")
                ax[1].plot(x, [r[str(t)]["pfa_ef"] for t in GRILLA_T2], ls, marker=mk, label=f"{m} {s} {mz}")
    ax[0].axhline(OBJ, color="k", lw=0.8); ax[0].set_ylabel("cota CP95 ocupados declarados libres")
    ax[1].set_ylabel("Pfa efectiva")
    for x in ax:
        x.set_xscale("log"); x.set_xlabel("umbral VS2 t2 (1.0 = VS1 sola)"); x.grid(alpha=0.3)
    ax[1].legend(fontsize=7)
    fig.suptitle("Regla combinada VS2 < t2 y VS1 < t1 calibrado (s6 0.0179, ens 0.0412)")
    fig.tight_layout(); fig.savefig(os.path.join(SALIDA, "combinada_vs_t2.png"), dpi=120)


if __name__ == "__main__":
    warnings.simplefilter("ignore")
    main()

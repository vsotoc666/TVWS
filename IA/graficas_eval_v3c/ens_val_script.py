"""Val del ensamble de semillas. Uso: cd IA && ~/envs/IA/bin/python <este> > salida.
Pre-registro (antes de mirar resultados): ensamble primario = s1..s6 (sin
seleccionar subconjunto); reglas comparadas: media de logits por tramo vs media
de probabilidades por tramo (ambas antes de agrupar_por_canal); elección por la
peor Pfa_cp de las 4 celdas val (v3/v3b x VS2/VS1), desempate libres@0.20,
empate -> logits. Informativo: media de probs DESPUÉS de agrupar. Secundario:
búsqueda greedy de subconjunto (seleccionada en val)."""
import sys, json
import numpy as np, torch
from torch.utils.data import DataLoader
sys.path.insert(0, ".")
from entrenamiento import TVWSDataset, cargar_modelo, metricas_seguridad_geometria
from nucleo import agrupar_por_canal, EnsambleSpectralSense

torch.set_num_threads(4)
SEM = [1, 2, 3, 4, 5, 6]
DATASETS = {"v3": "./dataset_v3", "v3b": "./dataset_v3b"}

cache = {}
for dn, dd in DATASETS.items():
    ds = TVWSDataset(dd, "val", augmentar=False)
    loader = DataLoader(ds, batch_size=512, shuffle=False)
    X = torch.cat([b[0] for b in loader]); M = torch.cat([b[4] for b in loader])
    Z, MG = {}, {}
    with torch.no_grad():
        for s in SEM:
            z, mg = cargar_modelo(f"./modelos_v3b_s{s}/mejor_modelo.pt")(X)
            Z[s], MG[s] = z, mg
    cache[dn] = (ds, M, Z, MG)
    # chequeo: la combinación del script = nucleo.EnsambleSpectralSense
    with torch.no_grad():
        miembros = [cargar_modelo(f"./modelos_v3b_s{s}/mejor_modelo.pt") for s in SEM]
        for regla in ("logits", "probs"):
            ze, _ = EnsambleSpectralSense(miembros, regla).eval()(X)
            z = torch.stack([Z[s] for s in SEM]); ln = float(np.log(len(SEM)))
            zr = z.mean(0) if regla == "logits" else (
                torch.logsumexp(torch.nn.functional.logsigmoid(z), 0)
                - torch.logsumexp(torch.nn.functional.logsigmoid(-z), 0))
            assert torch.allclose(ze, zr, atol=1e-4), regla


def probs_canal(dn, subset, regla):
    ds, M, Z, MG = cache[dn]
    z = torch.stack([Z[s] for s in subset]); mg = torch.stack([MG[s] for s in subset]).mean(0)
    if regla == "logits":
        zc = z.mean(0)
    elif regla == "probs":
        ln = float(np.log(len(subset)))
        zc = (torch.logsumexp(torch.nn.functional.logsigmoid(z), 0) - ln
              - torch.logsumexp(torch.nn.functional.logsigmoid(-z), 0) + ln)
    elif regla == "probs_post":   # media de prob por canal (después de agrupar)
        ps = [torch.sigmoid(agrupar_por_canal(Z[s], MG[s], M)[0]) for s in subset]
        return torch.stack(ps).mean(0).numpy()
    lc, _ = agrupar_por_canal(zc, mg, M)
    return torch.sigmoid(lc).numpy()


def fila(subset, regla):
    celdas, k = {}, 0
    for dn in DATASETS:
        ds = cache[dn][0]
        m = metricas_seguridad_geometria(ds, probs_canal(dn, subset, regla))
        for g, v in m["seguridad_por_geometria"].items():
            celdas[f"{dn}_{g}"] = v
        k += m["ocupados_libres_umbral_geometria"]
    peor = max((v["pfa_umbral_cp"] if v["pfa_umbral_cp"] is not None else np.inf)
               for v in celdas.values())
    return {"peor": peor, "libres020": k, "celdas": celdas}


def fmt(nombre, r):
    c = r["celdas"]
    cel = " | ".join(f"{c[k]['umbral_cp']} / {c[k]['pfa_umbral_cp']:.3f} / "
                     f"{c[k]['ocupados_libres_umbral_actual']}/{c[k]['n_ocupados']}"
                     for k in ("v3b_VS2", "v3b_VS1", "v3_VS2", "v3_VS1"))
    return f"| {nombre} | {cel} | {r['peor']:.3f} |"


print("| modelo | v3b VS2 t_cp / Pfa / libres@0.20 | v3b VS1 | v3 VS2 | v3 VS1 | peor Pfa_cp conjunta |")
print("|---|---|---|---|---|---|")
res = {}
for s in SEM:
    res[f"s{s}"] = fila([s], "logits"); print(fmt(f"s{s}", res[f"s{s}"]))
for regla in ("logits", "probs", "probs_post"):
    res[f"ens6_{regla}"] = fila(SEM, regla); print(fmt(f"ens6 {regla}", res[f"ens6_{regla}"]))

prim = {r: res[f"ens6_{r}"] for r in ("logits", "probs")}
elegida = min(prim, key=lambda r: (prim[r]["peor"], prim[r]["libres020"], r != "logits"))
print(f"\nREGLA ELEGIDA (pre-registro, ens6, logits vs probs): {elegida}")
th = {g: min(res[f"ens6_{elegida}"]["celdas"][f"{d}_{g}"]["umbral_cp"] for d in DATASETS)
      for g in ("VS2", "VS1")}
print(f"Umbrales propuestos (min de las dos propuestas val): {th}")

# Secundario: greedy (selección en val, con la regla elegida)
print("\nSECUNDARIO greedy hacia adelante (seleccionado en val; regla elegida):")
sel, rest = [], list(SEM)
while rest:
    mejor = min(rest, key=lambda s: (fila(sel + [s], elegida)["peor"],
                                     fila(sel + [s], elegida)["libres020"]))
    sel.append(mejor); rest.remove(mejor)
    r = fila(sel, elegida); res["greedy_" + "".join(map(str, sel))] = r
    print(fmt("greedy " + "+".join(f"s{x}" for x in sel), r))

json.dump({"regla_elegida": elegida, "umbrales_propuestos": th,
           "filas": {k: {"peor": v["peor"], "libres020": v["libres020"], "celdas": v["celdas"]}
                     for k, v in res.items()}},
          open("./graficas_eval_v3c/ens_val.json", "w"), indent=2, default=float)

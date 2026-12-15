"""v16 (R16-1): control de profundidad con el residuo medido ANTES del silencio como referencia (pilotos del deseado, misma
ganancia de RX, mismo modo). Referencia: media de las ultimas 10 tramas antes del silencio. Medida: media de K tramas
cuando la ventana creciente junto n_ev tramas propias con senal. Dispara si medida > referencia + 3 dB."""
import json, sys, numpy as np
L = lambda v: 10 * np.log10(np.mean(10 ** (np.array(v) / 10)))
rows = [json.loads(l) for l in open("logs/r152.jsonl") if l.startswith("{")]
print("lado SIR CFO fuga op | exceso de residuo (dB) por n_ev: media [max] | disparos por n_ev (K=4)")
tot = {}
for r in rows:
    o = {k: v for k, v in r["op"].items()}
    if any(k in o for k in ("rh", "solo_on", "reest")): continue
    R = {int(k): v for k, v in r["res"].items()}; f1 = 35 if r["lado"] == "cli" else 34
    txt, dis = [], []
    for nev in (4, 8, 12, 20):
        fs = [f for f in range(f1 + nev - 1, f1 + nev + 3) if f in R]
        ex = [L([R[f][s] for f in fs]) - L([R[f][s] for f in range(20, 30)]) for s in range(r["n"])]
        txt.append(f"{np.mean(ex):+5.1f} [{max(ex):+5.1f}]"); d = sum(e > 3 for e in ex); dis.append(d)
        key = (nev, o.get("hg", "0") if "hd" not in o else "hd", r["sir"]); a = tot.setdefault(key, [0, 0]); a[0] += d; a[1] += r["n"]
    print(f"{r['lado']:3s} {r['sir']:+4.0f} {r['cfo']:5.0f} {r['ldb']:+3.0f} {str(o):22s} | " + "  ".join(txt) + " | " + " ".join(map(str, dis)) + f" / {r['n']}")
print("\nresumen disparos (n_ev, ganancia, SIR): ")
for k in sorted(tot): print(k, tot[k])

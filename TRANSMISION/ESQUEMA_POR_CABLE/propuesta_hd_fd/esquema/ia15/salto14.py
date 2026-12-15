"""v14: opcion S. Silencio comun (TX propio deshabilitado y deseado callado) en las tramas 30-33; desde la 34 vuelven
los dos, con salto de fase de la SI (theta uniforme) y, opcional, cambio de la fuga de portadora. Hsi se estimo antes
(tramas 0-19) y NO se re-estima; la CPE es por trama (la de la SIC). Mide control y datos por trama despues del hueco.
uso: salto14.py lado sir n si_cfo leak_db reest(0/1) [modo_forzado]"""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import sim_s14 as S
lado, sir, n, cfo, ldb, re = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5]), sys.argv[6] == "1"
S.FORZAR_MODO = sys.argv[7] if len(sys.argv) > 7 else None
S.SI_CFO_HZ = cfo; S.REEST_TONO = re; F = 44; GAP = range(30, 34)
ok = tot = fal = 0; pt = {}; pd = {}; fx = []
for s_ in range(n):
    rng = np.random.default_rng([1414, s_, 1 if lado == "gw" else 2, int(abs(sir)), int(cfo), int(10 * ldb) + 1000, int(re)])
    S.SALTO_F = 34; S.SALTO_THETA = rng.uniform(0, 2 * np.pi); S.SALTO_LEAK_DB = ldb; S.SALTO_LEAK_PHI = rng.uniform(0, 2 * np.pi) if ldb != 0 else 0.0
    o = S.correr(sir, lado=lado, F=F, M=20, rng=rng, words=S.palabras(lado, F, rng), omitidas=GAP, omit_des=GAP, deshab=True)
    ok += o["ctl_ok"]; tot += o["ctl_tot"]; fal += S.INFO["falsas"]; fx += S.INFO["fallos_f"]
    for f, v in S.INFO["ctl_por_trama"].items(): pt.setdefault(f, []).append(v)
    for f, v in S.INFO["dat_por_trama"].items(): pd.setdefault(f, []).append(v)
pre = [f for f in pt if f < 30]; post = [f for f in pt if f >= 34]
c = lambda d, fs: (float(np.mean([np.mean(d[f]) for f in fs])), float(min(np.min(d[f]) for f in fs)))
print(f"S14 {lado} SIR {sir:+.0f} cfo {cfo} fuga {ldb:+.0f} dB reest {int(re)} modo {S.INFO.get('modo_sic')}: control {ok}/{tot} falsas {fal} fallos_f {sorted(set(fx))} | "
      f"ctl antes {c(pt, pre)[0]:.1f} (min {c(pt, pre)[1]:.1f}) despues {c(pt, post)[0]:.1f} (min {c(pt, post)[1]:.1f}); 34/35/36: {[round(float(np.mean(pt[f])),1) for f in (34,35,36)]} | "
      f"datos antes {c(pd, pre)[0]:.1f} despues {c(pd, post)[0]:.1f} (min {c(pd, post)[1]:.1f}); 34/35: {[round(float(np.mean(pd[f])),1) for f in (34,35)]}", flush=True)

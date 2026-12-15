"""verif16: driver propio (semillas base 16990, sin hash de str). Reusa sim16v.py (= sim_v16.py del proponente + CPE_T).
uso: s16v.py lado sir n cfo geom ldb modos [k=v ...]
  geom: real | nada ; modos: lista separada por comas de cpe_simbolo|off|cpe_trama|auto
  opciones: rh=<n> hg=<dB> hd=<muestras> reest=0/1 solo_on=0/1 cpet=0/1 seed=<base> F=<tramas>
Imprime una linea JSON por (modo) con medias y por-semilla."""
import sys, os, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, "/tmp/claude-1000/s/890697729072/scratchpad/esquema")
sys.path.insert(0, "/home/victors/Desktop/VRI/TVWS")
import sim16v as S
lado, sir, n, cfo, geom, ldb, modos = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]), sys.argv[5], float(sys.argv[6]), sys.argv[7].split(",")
op = dict(a.split("=") for a in sys.argv[8:])
base = int(op.get("seed", 16990)); F = int(op.get("F", 46)); j = 30
S.SI_CFO_HZ = cfo; S.REEST_TONO = op.get("reest", "1") == "1"; S.RHO_CPE = True; S.RAMPA = True
S.SOLO_ON = op.get("solo_on", "1") == "1"; S.REEST_H = int(op.get("rh", 0)); S.CPE_T = op.get("cpet", "0") == "1"
hg, hd = float(op.get("hg", 0)), int(op.get("hd", 0)); S.SALTO_H = (hg, hd) if (hg or hd) else None
P = S.P_S; FS = 6.144e6
if geom == "real":
    om, omd = (range(j + 1, j + 5), range(j, j + 4)) if lado == "cli" else (range(j, j + 4), range(j + 1, j + 5))
    a = (j + 1) * P + 6400 + int(0.1e-3 * FS); b = (j + 4) * P - int(0.3e-3 * FS)
    S.TX_OFF_INT = (a, b); S.T_ON = b
else:
    om, omd = (), (); S.TX_OFF_INT = None; S.T_ON = None
w2 = (37 if lado == "cli" else 36) if geom == "real" else 0
for modo in modos:
    S.FORZAR_MODO = None if modo == "auto" else modo
    res = []
    for s_ in range(n):
        rng = np.random.default_rng([base, s_, 1 if lado == "gw" else 2, int(round(sir)) + 100, int(cfo), int(10 * ldb) + 1000, int(10 * hg) + 500, hd, 7 if geom == "real" else 3])
        if geom == "real":
            S.SALTO_F = 34; S.SALTO_THETA = rng.uniform(0, 2 * np.pi); S.SALTO_LEAK_DB = ldb; S.SALTO_LEAK_PHI = rng.uniform(0, 2 * np.pi) if ldb else 0.0
        else:
            S.SALTO_F = None
        o = S.correr(sir, lado=lado, F=F, M=20, rng=rng, words=S.palabras(lado, F, rng), omitidas=om, omit_des=omd, deshab=False, seguir_dc=True, dc_est="hib")
        pt, pd = S.INFO["ctl_por_trama"], S.INFO["dat_por_trama"]
        pre = [f for f in pt if f < 30]; post = [f for f in pt if f >= w2] if geom == "real" else list(pt)
        lin = lambda d, fs: float(10 * np.log10(np.mean([10 ** (d[f] / 10) for f in fs])))
        res.append(dict(ok=o["ctl_ok"], tot=o["ctl_tot"], falsas=S.INFO["falsas"], fallos=[f for f in S.INFO["fallos_f"]],
                        fW2=sum(1 for f in S.INFO["fallos_f"] if f >= w2) if geom == "real" else len(S.INFO["fallos_f"]),
                        ctl_pre=lin(pt, pre) if pre else None, ctl_post=lin(pt, post), ctl_min_post=min(pt[f] for f in post),
                        dat_pre=lin(pd, pre) if pre else None, dat_post=lin(pd, post), dat_all=o["sinr_dat"], ctl_all=o["sinr_ctl"],
                        dat_tr={int(f): round(pd[f], 2) for f in pd}, modo_sic=S.INFO["modo_sic"], rho=S.INFO["rho_db"]))
    agg = lambda k: [r[k] for r in res if r[k] is not None]
    print(json.dumps(dict(lado=lado, sir=sir, cfo=cfo, geom=geom, ldb=ldb, modo=modo, op=op, n=n,
        ok=sum(agg("ok")), tot=sum(agg("tot")), fW2=sum(agg("fW2")), falsas=sum(agg("falsas")),
        ctl_pre=float(np.mean(agg("ctl_pre"))) if agg("ctl_pre") else None, ctl_post=float(np.mean(agg("ctl_post"))), ctl_min=float(min(agg("ctl_min_post"))),
        dat_pre=float(np.mean(agg("dat_pre"))) if agg("dat_pre") else None, dat_post=float(np.mean(agg("dat_post"))),
        dat_seeds=[round(x, 2) for x in agg("dat_post")], ctl_seeds=[round(x, 2) for x in agg("ctl_post")], modos=sorted(set(agg("modo_sic"))))), flush=True)

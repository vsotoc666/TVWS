"""v16: driver de la vuelta del TX (puntos 1, 2, 3 y 4) sobre sim17.py. Semillas nuevas (base 17160).
uso: s17.py lado sir n cfo ldb [rh=20 crec=1 hg= hd= reest=1 solo_on=1 cpet=1 F=62 geom=real modo=cpe_simbolo seed=]
Una linea JSON con SINR de datos, de control y residuo en pilotos por trama (media y por semilla)."""
import sys, os, json, numpy as np
sys.path.insert(0, "/tmp/claude-1000/s/890697729072/scratchpad/esquema"); sys.path.insert(0, "/home/victors/Desktop/VRI/TVWS")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim17 as S
lado, sir, n, cfo, ldb = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5])
op = dict(a.split("=") for a in sys.argv[6:])
g = lambda k, d: type(d)(op.get(k, d))
F = g("F", 62); j = 30; geom = g("geom", "real")
S.SI_CFO_HZ = cfo; S.REEST_TONO = g("reest", 1) == 1; S.RHO_CPE = True; S.RAMPA = True
S.SOLO_ON = g("solo_on", 1) == 1; S.REEST_H = g("rh", 20); S.CRECIENTE = g("crec", 1) == 1; S.CPE_T = g("cpet", 1) == 1
hg, hd = g("hg", 0.0), g("hd", 0); S.SALTO_H = (hg, hd) if (hg or hd) else None
P = S.P_S; FS = 6.144e6
if geom == "real":
    om, omd = (range(j + 1, j + 5), range(j, j + 4)) if lado == "cli" else (range(j, j + 4), range(j + 1, j + 5))
    a = (j + 1) * P + 6400 + int(0.1e-3 * FS); b = (j + 4) * P - int(0.3e-3 * FS); S.TX_OFF_INT = (a, b); S.T_ON = b
    w2 = 37 if lado == "cli" else 36
else:
    om = omd = (); w2 = 20; S.REEST_H = 0; S.CRECIENTE = False
res = []
for modo in g("modo", "cpe_simbolo").split(","):
    S.FORZAR_MODO = modo; D, C, R, falls, ok, tot, fal = [], [], [], [], 0, 0, 0
    for s in range(n):
        rng = np.random.default_rng([g("seed", 17160), s, lado == "gw", int(sir) + 100, int(cfo), int(10 * ldb) + 1000, int(10 * hg) + 500, hd, geom == "real"])
        S.SALTO_F = None
        if geom == "real":
            S.SALTO_F = 34; S.SALTO_THETA = rng.uniform(0, 2 * np.pi); S.SALTO_LEAK_DB = ldb; S.SALTO_LEAK_PHI = rng.uniform(0, 2 * np.pi) if ldb else 0.0
        o = S.correr(sir, lado=lado, F=F, M=20, rng=rng, words=S.palabras(lado, F, rng), omitidas=om, omit_des=omd, deshab=False, seguir_dc=True, dc_est="hib")
        D.append(S.INFO["dat_por_trama"]); C.append(S.INFO["ctl_por_trama"]); R.append(S.INFO["res_pil"])
        falls += [f for f in S.INFO["fallos_f"]]; ok += o["ctl_ok"]; tot += o["ctl_tot"]; fal += S.INFO["falsas"]
    tr = lambda L: {int(f): [round(x[f], 2) for x in L] for f in L[0]}
    print(json.dumps(dict(lado=lado, sir=sir, cfo=cfo, ldb=ldb, geom=geom, modo=modo, op=op, n=n, w2=w2, ok=ok, tot=tot, falsas=fal,
          fW2=sum(f >= w2 for f in falls), fpre=sum(f < 30 for f in falls), dat=tr(D), ctl=tr(C), res=tr(R))), flush=True)

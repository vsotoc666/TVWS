"""verif15: R14-2 y modo de SIC con CFO de la SI. Driver propio, semillas propias (base 15150).
uso: s15v.py lado sir n cfo geom leak_db reest modo [opciones k=v]
 geom: 'prop' = geometria del proponente (propio y deseado callados en 30-33, vuelven en 34)
       'real' = geometria de S: VS1 en j=30. DL j..j+3 omitidos; UL j+1..j+4 omitidos; TX off solo en el silencio comun
                [(j+1)P+6400 + 0.1 ms, (j+4)P - 0.3 ms) y habilitado (en ceros) fuera de el.
       'nada' = sin silencio (referencia)
 modo: auto | cpe_simbolo | cpe_trama | off ; opciones: rho_cpe=1 rampa=1 hg=<dB> hd=<muestras> theta=1"""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, "/tmp/claude-1000/s/890697729072/scratchpad/esquema")
sys.path.insert(0, "/home/victors/Desktop/VRI/TVWS")
import sim_v16 as S
lado, sir, n, cfo, geom, ldb, re, modo = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]), sys.argv[5], float(sys.argv[6]), sys.argv[7] == "1", sys.argv[8]
op = dict(a.split("=") for a in sys.argv[9:])
S.FORZAR_MODO = None if modo == "auto" else modo
S.SI_CFO_HZ = cfo; S.REEST_TONO = re; S.RHO_CPE = op.get("rho_cpe") == "1"; S.RAMPA = op.get("rampa") == "1"; S.SOLO_ON = op.get("solo_on") == "1"; S.REEST_H = int(op.get("rh", 0))
hg, hd = float(op.get("hg", 0)), int(op.get("hd", 0)); S.SALTO_H = (hg, hd) if (hg or hd) else None
P = S.P_S; F = 46; j = 30; FS = 6.144e6
if geom == "prop":
    om, omd, desh = range(30, 34), range(30, 34), True; S.TX_OFF_INT = None; S.T_ON = None
elif geom == "real":
    if lado == "cli": om, omd = range(j + 1, j + 5), range(j, j + 4)
    else: om, omd = range(j, j + 4), range(j + 1, j + 5)
    a = (j + 1) * P + 6400 + int(0.1e-3 * FS); b = (j + 4) * P - int(0.3e-3 * FS)
    S.TX_OFF_INT = (a, b); S.T_ON = b; desh = False
else:
    om, omd, desh = (), (), False; S.TX_OFF_INT = None; S.T_ON = None
ok = tot = fal = 0; pt = {}; pd = {}; fx = []; rh = []; md = []
for s_ in range(n):
    rng = np.random.default_rng([16160, s_, 1 if lado == "gw" else 2, int(abs(sir)) * (1 if sir >= 0 else 3), int(cfo), int(10 * ldb) + 1000, int(re), hash(geom) % 997, int(10 * hg) + 500, hd])
    if geom == "nada": S.SALTO_F = None
    else:
        S.SALTO_F = 34; S.SALTO_THETA = rng.uniform(0, 2 * np.pi) if op.get("theta", "1") == "1" else 0.0
        S.SALTO_LEAK_DB = ldb; S.SALTO_LEAK_PHI = rng.uniform(0, 2 * np.pi) if ldb != 0 else 0.0
    o = S.correr(sir, lado=lado, F=F, M=20, rng=rng, words=S.palabras(lado, F, rng), omitidas=om, omit_des=omd, deshab=desh, seguir_dc=(geom != "prop"), dc_est="hib")
    ok += o["ctl_ok"]; tot += o["ctl_tot"]; fal += S.INFO["falsas"]; fx += S.INFO["fallos_f"]; rh.append(S.INFO["rho_db"]); md.append(S.INFO["modo_sic"])
    for f, v in S.INFO["ctl_por_trama"].items(): pt.setdefault(f, []).append(v)
    for f, v in S.INFO["dat_por_trama"].items(): pd.setdefault(f, []).append(v)
pre = [f for f in pt if f < 30]; w2 = 34 if geom != "real" else (37 if lado == "cli" else 36)
post = [f for f in pt if f >= w2]
okw = sum(1 for _ in [0])
mm = lambda d, fs: (float(np.mean([np.mean(d[f]) for f in fs])), float(min(np.min(d[f]) for f in fs)))
nf_post = sum(1 for f in fx if f >= w2); nf_pre = sum(1 for f in fx if f < 30)
print(f"V15 {lado} SIR {sir:+.0f} cfo {cfo:g} geom {geom} fuga {ldb:+.0f} reest {int(re)} modo {modo}->{sorted(set(md))} {op} rho {np.mean(rh):.1f} [{min(rh):.1f},{max(rh):.1f}] | "
      f"control {ok}/{tot} fallos_pre {nf_pre} fallos_W>=2 {nf_post} falsas {fal} fallos_f {sorted(set(fx))} | ctl antes {mm(pt,pre)[0]:.1f} (min {mm(pt,pre)[1]:.1f}) despues {mm(pt,post)[0]:.1f} (min {mm(pt,post)[1]:.1f}) "
      f"34..37 {[round(float(np.mean(pt[f])),1) for f in (34,35,36,37) if f in pt]} | datos antes {mm(pd,pre)[0]:.1f} despues {mm(pd,post)[0]:.1f} (min {mm(pd,post)[1]:.1f})", flush=True)

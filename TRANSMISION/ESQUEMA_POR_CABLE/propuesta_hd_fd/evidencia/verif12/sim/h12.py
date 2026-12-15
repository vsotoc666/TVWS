"""verif12: R10-6 con el simulador vigente del proponente (ESQ/sim_fd6.py, solo lectura; W_CPE, DC_EN_OFF, FORZAR_MODO,
FORZAR_SIN_CPE, B_DESCONOCIDO), semillas propias (base 1212). Adaptado de verif10/sim/h10.py.
uso: h11.py lado sir n si_cfo eps F INI [k=v: wcpe=20 dcoff=1 modo=None sincpe=0 bdesc=0 dcrx=None pn=0.13]
Reporta: palabras ok/total, falsas, SINR ctl medio, minimo por realizacion (peor trama del hueco de cada realizacion), p1."""
import sys, numpy as np, zlib
sys.path.insert(0, "/tmp/claude-1000/s/890697729072/scratchpad/esquema")
import sim_fd6 as S
a = sys.argv
lado, sir, n, cfo, eps, F, INI = a[1], float(a[2]), int(a[3]), float(a[4]), float(a[5]), int(a[6]), int(a[7])
op = dict(x.split("=") for x in a[8:])
S.W_CPE = int(op.get("wcpe", "20")); S.DC_EN_OFF = op.get("dcoff", "1") == "1"
S.FORZAR_MODO = None if op.get("modo", "None") == "None" else op["modo"]
S.FORZAR_SIN_CPE = op.get("sincpe", "0") == "1"; S.B_DESCONOCIDO = op.get("bdesc", "0") == "1"
dcrx = None if op.get("dcrx", "None") == "None" else float(op["dcrx"]); pn = float(op.get("pn", "0.13"))
S.SI_CFO_HZ = cfo; S.EPS_CFO = eps
om = tuple(range(INI, F + 1)); tag = zlib.crc32(" ".join(a[1:]).encode())
ok = tot = fal = 0; sc = []; mins = []; allv = []; modos = set(); fx = []
for s_ in range(n):
    rng = np.random.default_rng([1212, s_, tag])
    o = S.correr(sir, lado=lado, F=F, M=20, rng=rng, words=S.palabras(lado, F, rng), omitidas=om, omit_des=(),
                 adapt=False, seguir_dc=True, act_dc=1, k_dc=20, dc_est="hib", dc_rx_db=dcrx, pn_deg=pn)
    ok += o["ctl_ok"]; tot += o["ctl_tot"]; fal += S.INFO["falsas"]; sc.append(o["sinr_ctl"]); fx += S.INFO["fallos_f"]
    modos.add(S.INFO.get("modo_sic"))
    v = [S.INFO["ctl_por_trama"][f] for f in S.INFO["ctl_por_trama"] if f >= INI]
    if v: mins.append(min(v)); allv += v
print(f"V12 {lado} SIR {sir:+.0f} cfo {cfo} eps {eps} F {F} INI {INI} {op} modo_sic {sorted(map(str,modos))}: control {ok}/{tot} falsas {fal} "
      f"SINR_ctl {np.mean(sc):.1f} min_realizacion {min(mins):.1f} p1 {np.percentile(allv,1):.1f} fallos_f {sorted(set(fx))[:10]}", flush=True)

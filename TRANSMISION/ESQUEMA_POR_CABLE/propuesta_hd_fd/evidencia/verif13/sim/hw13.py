"""verif13: R12-5 (control del bin DC solo con W >= 2) con el simulador del proponente ESQ/sim_fd6.py (solo lectura),
arnes y semillas propios (base 13013). uso: hw13.py lado sir n cfo eps W dcrx(None|dB) [F INI]
Hueco propio desde la trama INI hasta F; reporta palabras ok, falsas, minimo por realizacion (peor trama del hueco) y p1."""
import sys, zlib, numpy as np
sys.path.insert(0, "/tmp/claude-1000/s/890697729072/scratchpad/esquema")
import sim_fd6 as S
lado, sir, n, cfo, eps, W, dcrx = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5]), int(sys.argv[6]), sys.argv[7]
F = int(sys.argv[8]) if len(sys.argv) > 8 else 60; INI = int(sys.argv[9]) if len(sys.argv) > 9 else 19
dcrx = None if dcrx == "None" else float(dcrx)
S.W_CPE = W; S.DC_EN_OFF = True; S.FORZAR_MODO = None; S.FORZAR_SIN_CPE = False; S.B_DESCONOCIDO = False
S.SI_CFO_HZ = cfo; S.EPS_CFO = eps
tag = zlib.crc32(" ".join(sys.argv[1:]).encode()); ok = tot = fal = 0; mins = []; todas = []
for s in range(n):
    rng = np.random.default_rng([13013, s, tag])
    o = S.correr(sir, lado=lado, F=F, M=20, rng=rng, words=S.palabras(lado, F, rng), omitidas=tuple(range(INI, F + 1)), omit_des=(),
                 adapt=False, seguir_dc=True, act_dc=1, k_dc=20, dc_est="hib", dc_rx_db=dcrx, pn_deg=0.13)
    ok += o["ctl_ok"]; tot += o["ctl_tot"]; fal += S.INFO["falsas"]
    v = [S.INFO["ctl_por_trama"][f] for f in S.INFO["ctl_por_trama"] if f >= INI]
    if v: mins.append(min(v)); todas += v
print(f"V13 {lado} SIR {sir:+.0f} CFO {cfo:g} eps {eps} W {W} dcrx {dcrx} F {F} INI {INI} n {n}: control {ok}/{tot} falsas {fal} "
      f"min_realizacion {min(mins):.1f} p1 {np.percentile(todas,1):.1f} media {np.mean(todas):.1f}", flush=True)

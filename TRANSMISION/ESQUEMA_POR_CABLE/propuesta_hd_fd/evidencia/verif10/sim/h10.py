"""verif10: hueco propio largo / fase HD con el estimador R9-1 ("hib"), semillas propias (base 1010).
uso: h10.py lado caso sir n si_cfo eps F INI [opciones k=v: est=hib modo=None sincpe=0 bdesc=0 dcrx=None pn=0.13 adapt=0 snr=39]
caso: largo | hdfiel
Reporta: palabras ok/total, falsas, SINR ctl medio, min de la media por trama (como ESQ),
min por trama por corrida (mas estricto), p1 por trama-corrida, w estimado (Hz) media/desvio."""
import sys, numpy as np, sim_fd6v as S
a = sys.argv
lado, caso, sir, n, cfo, eps, F, INI = a[1], a[2], float(a[3]), int(a[4]), float(a[5]), float(a[6]), int(a[7]), int(a[8])
op = dict(x.split("=") for x in a[9:])
est = op.get("est", "hib")
S.FORZAR_MODO = None if op.get("modo", "None") == "None" else op["modo"]
S.FORZAR_SIN_CPE = op.get("sincpe", "0") == "1"
S.B_DESCONOCIDO = op.get("bdesc", "0") == "1"
dcrx = None if op.get("dcrx", "None") == "None" else float(op["dcrx"])
pn = float(op.get("pn", "0.13")); adapt = op.get("adapt", "0") == "1"; snr = float(op.get("snr", "39"))
S.SI_CFO_HZ = cfo; S.EPS_CFO = eps
M = 20
if caso == "hdfiel":
    S.GEOM = "hd"; M = 40; F = max(F, 80)
    par = 0 if lado == "gw" else 1
    om = tuple(f for f in range(F + 1) if f % 2 != par)
    od = tuple(f for f in range(-1, F + 1) if f % 2 == par)
else:
    om = tuple(range(INI, F + 1)); od = ()
ok = tot = fal = 0; sc = []; pt = {}; mins = []; allv = []; ws = []; fx = []; modos = set()
import zlib; tag = zlib.crc32(" ".join(a[1:]).encode())
for s_ in range(n):
    rng = np.random.default_rng([1010, s_, tag])
    o = S.correr(sir, lado=lado, F=F, M=M, rng=rng, words=S.palabras(lado, F, rng), omitidas=om, omit_des=od,
                 adapt=adapt, seguir_dc=True, act_dc=1, k_dc=20, dc_est=est, dc_rx_db=dcrx, pn_deg=pn, snr_db=snr)
    ok += o["ctl_ok"]; tot += o["ctl_tot"]; fal += S.INFO["falsas"]; sc.append(o["sinr_ctl"]); fx += S.INFO["fallos_f"]
    modos.add(S.INFO["modo_sic"])
    v = [S.INFO["ctl_por_trama"][f] for f in S.INFO["ctl_por_trama"] if f >= INI]
    if v: mins.append(min(v)); allv += v
    for f, x in S.INFO["ctl_por_trama"].items():
        pt.setdefault(f, []).append(x)
    w = [x for x in S.INFO.get("w_cpe_hz", []) if x is not None]
    if w: ws.append(w[0])
vals = [float(np.mean(pt[f])) for f in sorted(pt) if f >= INI]
wtxt = f"w_est {np.mean(ws):.3f}+-{np.std(ws):.3f}Hz" if ws else "w_est respaldo"
print(f"V10 {lado} {caso} SIR {sir:+.0f} cfo {cfo} eps {eps} F {F} INI {INI} {op} modo_sic {sorted(modos)}: control {ok}/{tot} falsas {fal} "
      f"SINR_ctl {np.mean(sc):.1f} min_media_trama {min(vals):.1f} min_trama_corrida {min(mins):.1f} p1 {np.percentile(allv,1):.1f} "
      f"{wtxt} fallos_f {sorted(set(fx))[:20]}", flush=True)

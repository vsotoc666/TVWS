"""Verificador 9: hueco propio largo / fase HD fiel con semillas propias, sobre ESQ/sim_fd6.py (sin modificarlo).
uso: hueco9.py lado caso sir modo n si_cfo est [F] [eps] [pn] [ini] [kdc] [adcfijo]
caso: largo | hdfiel ; modo: dc | hold | sin ; est: media | pend"""
import sys, os; sys.path.insert(0, "/tmp/claude-1000/s/890697729072/scratchpad/esquema")
import numpy as np, sim_fd6 as S
a = sys.argv
lado, caso, sir, modo, n = a[1], a[2], float(a[3]), a[4], int(a[5])
S.SI_CFO_HZ = float(a[6]); est = a[7]
F = int(a[8]) if len(a) > 8 else 60
S.EPS_CFO = float(a[9]) if len(a) > 9 else 0.12
pn = float(a[10]) if len(a) > 10 else 0.13
INI = int(a[11]) if len(a) > 11 else 19
kdc = int(a[12]) if len(a) > 12 else 20
S.ADC_FIJO = (a[13] != "0") if len(a) > 13 else True
M = 20
if caso == "hdfiel":
    S.GEOM = "hd"; M = 40; F = max(F, 80)
    pp = 0 if lado == "gw" else 1
    om = tuple(f for f in range(F + 1) if f % 2 != pp)
    od = tuple(f for f in range(-1, F + 1) if f % 2 == pp)
else:
    om = tuple(range(INI, F + 1)); od = ()
ok = tot = fal = 0; sc = []; pt = {}; fx = []; sd = []
for s_ in range(n):
    rng = np.random.default_rng([990909, s_, 7 if lado == "gw" else 9, int(abs(sir)) + (1000 if sir > 0 else 0), int(S.SI_CFO_HZ), len(est), len(caso), int(1000*S.EPS_CFO), int(100*pn), F, INI, kdc, len(modo)])
    o = S.correr(sir, lado=lado, F=F, M=M, rng=rng, words=S.palabras(lado, F, rng), omitidas=om, omit_des=od, adapt=False, pn_deg=pn,
                 seguir_dc=(modo == "dc"), sin_tono_hueco=(modo == "sin"), act_dc=1, k_dc=kdc, dc_est=est)
    ok += o["ctl_ok"]; tot += o["ctl_tot"]; sc.append(o["sinr_ctl"]); sd.append(o["sinr_dat"]); fx += S.INFO["fallos_f"]; fal += S.INFO["falsas"]
    for f, v in S.INFO["ctl_por_trama"].items():
        pt.setdefault(f, []).append(v)
fs = sorted(pt); vals = [float(np.mean(pt[f])) for f in fs]
gap = [v for f, v in zip(fs, vals) if f > INI] if caso == "largo" else vals
pre = [v for f, v in zip(fs, vals) if f < INI] if caso == "largo" else []
print(f"V9 {lado} {caso} SIR {sir:+.0f} modo {modo} est {est} si_cfo {S.SI_CFO_HZ} eps {S.EPS_CFO} pn {pn} F {F} ini {INI} kdc {kdc} adcfijo {S.ADC_FIJO}: "
      f"control {ok}/{tot} falsas {fal} SINR_ctl {np.mean(sc):.1f} min_hueco {min(gap):.1f} max_hueco {max(gap):.1f} "
      f"pre_hueco {[round(v,1) for v in pre]} ultimas {[round(v,1) for v in vals[-4:]]} SINR_dat {np.mean(sd):.1f} fallos_f {sorted(set(fx))}", flush=True)

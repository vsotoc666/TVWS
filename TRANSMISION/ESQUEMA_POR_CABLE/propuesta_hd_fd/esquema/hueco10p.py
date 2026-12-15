"""v8: hueco propio largo con CFO de SI, estimador del bin DC (media / pend) y k_dc; fase HD fiel (geometria hd,
sin solape); ADC con fondo de escala fijo (sim_fd6.ADC_FIJO).
uso: hueco8p.py lado caso sir modo n [si_cfo_hz] [k_dc] [dc_est] [F] [eps]
caso: largo (propio sin tramas desde la 19) | hdfiel (ciclo HD real: propio y deseado en tramas alternas)
modo: hold | sin | dc"""
import sys, os, numpy as np, sim_fd6 as S
DCRX = float(os.environ["DC_RX_DB"]) if os.environ.get("DC_RX_DB") else None
PN = float(os.environ.get("PN_DEG", "0.13"))
S.W_CPE = int(os.environ.get("W_CPE", "20")); S.DC_EN_OFF = os.environ.get("DC_EN_OFF", "1") == "1"
S.FORZAR_SIN_CPE = os.environ.get("SINCPE") == "1"; S.B_DESCONOCIDO = os.environ.get("BDESC") == "1"
S.FORZAR_MODO = os.environ.get("MODO_SIC") or None      # off | cpe_trama | cpe_simbolo (forzado)
a = sys.argv
lado, caso, sir, modo, n = a[1], a[2], float(a[3]), a[4], int(a[5])
S.SI_CFO_HZ = float(a[6]) if len(a) > 6 else 3.0
kdc = int(a[7]) if len(a) > 7 else 20
est = a[8] if len(a) > 8 else "media"
F = int(a[9]) if len(a) > 9 else 60
S.EPS_CFO = float(a[10]) if len(a) > 10 else 0.12
INI = int(a[11]) if len(a) > 11 else 19
M = 20
if caso == "hdfiel":
    S.GEOM = "hd"; M = 40; F = max(F, 80)
    par_propio = 0 if lado == "gw" else 1          # DL en tramas pares, UL en impares
    om = tuple(f for f in range(F + 1) if f % 2 != par_propio)
    od = tuple(f for f in range(-1, F + 1) if f % 2 == par_propio)
else:
    om = tuple(range(INI, F + 1)); od = ()
ok = tot = fal = 0; mr = []; sc = []; pt = {}; fx = []
for s_ in range(n):
    rng = np.random.default_rng([8808, s_, 1 if lado == "gw" else 2, int(abs(sir)) + (1000 if sir > 0 else 0), len(modo), int(S.SI_CFO_HZ), kdc, len(est), len(caso), INI, int(1000*S.EPS_CFO), F])
    o = S.correr(sir, lado=lado, F=F, M=M, rng=rng, words=S.palabras(lado, F, rng), omitidas=om, omit_des=od, adapt=False,
                 seguir_dc=(modo == "dc"), sin_tono_hueco=(modo == "sin"), act_dc=1, k_dc=kdc, dc_est=est, dc_rx_db=DCRX, pn_deg=PN)
    ok += o["ctl_ok"]; tot += o["ctl_tot"]; sc.append(o["sinr_ctl"]); fx += S.INFO["fallos_f"]; fal += S.INFO["falsas"]
    mr.append(min(S.INFO["ctl_por_trama"][f] for f in om if f in S.INFO["ctl_por_trama"]) if caso != "hdfiel" else min(S.INFO["ctl_por_trama"].values()))
    for f, v in S.INFO["ctl_por_trama"].items():
        pt.setdefault(f, []).append(v)
fs = sorted(pt); vals = [float(np.mean(pt[f])) for f in fs]
print(f"V10P modo {S.INFO.get('modo_sic')} wcpe {S.W_CPE} dcoff {S.DC_EN_OFF} sincpe {S.FORZAR_SIN_CPE} bdesc {S.B_DESCONOCIDO} {lado} {caso} SIR {sir:+.0f} eps {S.EPS_CFO} dcrx {DCRX} pn {PN} modo {modo} si_cfo {S.SI_CFO_HZ} kdc {kdc} est {est}: control {ok}/{tot} falsas {fal} "
      f"SINR_ctl {np.mean(sc):.1f} min_realizacion {min(mr):.1f} p1_realizacion {np.quantile(mr, 0.01):.1f} min_trama {min(vals):.1f} max {max(vals):.1f} primeras {[round(v,1) for v in vals[:4]]} "
      f"ultimas {[round(v,1) for v in vals[-4:]]} fallos_f {sorted(set(fx))}", flush=True)

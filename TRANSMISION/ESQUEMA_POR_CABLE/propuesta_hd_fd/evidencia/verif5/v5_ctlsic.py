"""Control con SIC, M=20, todos los bins (solo_datos=False), adapt, tono2; semillas propias, >=nmin palabras."""
import sys, numpy as np, time
sys.path.insert(0,'/tmp/claude-1000/s/890697729072/scratchpad/esquema'); sys.path.insert(0,'/home/victors/Desktop/VRI/TVWS')
lado, de, eps, sir, nmin = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), int(sys.argv[5])
dc = float(sys.argv[6]) if len(sys.argv)>6 and sys.argv[6] else None
import sim_fd, sim_fd_cli
mod = sim_fd if lado == "gw" else sim_fd_cli
mod.EPS_CFO = eps
from SDR.inband_control import InbandPacketBuilder as B
rng = np.random.default_rng((int(sys.argv[8]) if len(sys.argv)>8 else 0) + 31337 + 7*int(abs(sir)) + 13*abs(de) + (5 if dc else 0))
ok = tot = 0; t0=time.time(); sc=[]; malos=[]
while tot < nmin:
    F = int(sys.argv[7]) if len(sys.argv)>7 else 40
    if lado == "gw": w = [B.build_format_c(int(rng.integers(4)), 0, -60, rng.uniform(0, 40)) for _ in range(F + 1)]
    else: w = [B.build_format_b(int(rng.integers(4)), int(rng.integers(38)), int(rng.integers(3)), 0, 0) for _ in range(F + 1)]
    o = mod.correr(sir, snr_db=39, rng=rng, F=F, M=20, words_ul=w, sic=True, delta=de, adapt=True, solo_datos=False, tono2=True, dc_rx_db=dc)
    ok += o["ctl_ok"]; tot += o["ctl_tot"]; sc.append(o["sinr_ctl"]); malos.append(o["ctl_tot"]-o["ctl_ok"])
print(f"{lado} M20 todos Delta {de:+d} CFO {eps} SIR {sir:+.0f} dc {dc}: {ok}/{tot} fallos {tot-ok} SINR_ctl {np.mean(sc):.1f} fallos_por_bloque {malos} modo {mod.INFO.get('modo_sic')} ({time.time()-t0:.0f}s)", flush=True)

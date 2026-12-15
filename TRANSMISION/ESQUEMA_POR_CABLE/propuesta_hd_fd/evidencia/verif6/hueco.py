import sys, os, numpy as np, time
sys.path.insert(0,'/tmp/claude-1000/s/890697729072/scratchpad/verif6'); sys.path.insert(0,'/tmp/claude-1000/s/890697729072/scratchpad/esquema'); sys.path.insert(0,'/home/victors/Desktop/VRI/TVWS')
lado, sir, caso, nrun = sys.argv[1], float(sys.argv[2]), sys.argv[3], int(sys.argv[4])
ce = int(sys.argv[5]) if len(sys.argv)>5 else 0
import t_gw, t_cli
mod = t_gw if lado=="gw" else t_cli
mod.EPS_CFO=0.12
from SDR.inband_control import InbandPacketBuilder as B
kw={"no":{}, "ceros":{"omitidas":(30,31,32,33)}, "deshab":{"omitidas":(30,31,32,33),"deshab":True,"corte_err":ce},
    "deshab_sincorte":{"omitidas":(30,31,32,33),"deshab":True,"sin_corte":True}}[caso]
OK=TOT=0; pt={}; sd=[]; fal=[]
for s in range(nrun):
    rng=np.random.default_rng(55500+s+(100 if lado=="gw" else 0)+len(caso))
    F=60
    if lado=="gw": w=[B.build_format_c(int(rng.integers(4)),0,-60,rng.uniform(0,40)) for _ in range(F+1)]
    else: w=[B.build_format_b(int(rng.integers(4)),int(rng.integers(38)),int(rng.integers(3)),0,0) for _ in range(F+1)]
    o=mod.correr(sir,snr_db=39,rng=rng,F=F,M=20,words_ul=w,adapt=True,tono2=True,**kw)
    OK+=o["ctl_ok"]; TOT+=o["ctl_tot"]; sd.append(o["sinr_dat"]); fal+=mod.INFO["fallos_f"]
    for f,v in mod.INFO["ctl_por_trama"].items(): pt.setdefault(f,[]).append(v)
near=[np.mean(pt[f]) for f in range(28,36)]
far=np.mean([np.mean(pt[f]) for f in list(range(20,26))+list(range(40,58))])
print(f"{lado} SIR{sir:+.0f} {caso} ce={ce}: control {OK}/{TOT} fallos_f {fal} SINR_datos {np.mean(sd):.2f}; ctl por trama 28..35 {[round(x,1) for x in near]} lejanas {far:.2f}",flush=True)

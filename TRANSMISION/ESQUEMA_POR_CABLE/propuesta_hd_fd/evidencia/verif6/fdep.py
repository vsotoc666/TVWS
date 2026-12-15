import sys, numpy as np, time
sys.path.insert(0,'/tmp/claude-1000/s/890697729072/scratchpad/verif6'); sys.path.insert(0,'/tmp/claude-1000/s/890697729072/scratchpad/esquema'); sys.path.insert(0,'/home/victors/Desktop/VRI/TVWS')
lado=sys.argv[1]; F=int(sys.argv[2]); sir=float(sys.argv[3]); ns=int(sys.argv[4]); de=int(sys.argv[5]) if len(sys.argv)>5 else 0
import i_gw, i_cli
mod = i_gw if lado=="gw" else i_cli
import os; mod.EPS_CFO=float(os.environ.get("EPS","0.12"))
from SDR.inband_control import InbandPacketBuilder as B
t0=time.time(); OK=TOT=0; r=[]; pt={}; fal=[]
for s in range(ns):
    rng=np.random.default_rng(int(os.environ.get("SEED0","77000"))+s+F+1000*abs(de)+10*int(abs(sir)))
    if lado=="gw": w=[B.build_format_c(int(rng.integers(4)),0,-60,rng.uniform(0,40)) for _ in range(F+1)]
    else: w=[B.build_format_b(int(rng.integers(4)),int(rng.integers(38)),int(rng.integers(3)),0,0) for _ in range(F+1)]
    o=mod.correr(sir,snr_db=39,rng=rng,F=F,M=20,words_ul=w,delta=de,adapt=True,tono2=True)
    r.append(o["sinr_ctl"]); OK+=o["ctl_ok"]; TOT+=o["ctl_tot"]; fal+=[(f-F) for f in mod.INFO["fallos_f"]]
    for f,v in mod.INFO["ctl_por_trama"].items(): pt.setdefault(f-F,[]).append(v)
last=np.mean(pt[-1]); rest=np.mean([np.mean(v) for k,v in pt.items() if k<-1])
print(f"{lado} CFO{mod.EPS_CFO} {OK}/{TOT} F{F} SIR{sir:+.0f} D{de:+d}: SINR_ctl medio {np.mean(r):.2f} (por semilla {[round(x,1) for x in r]}); ultima trama {last:.2f}, resto {rest:.2f}, min trama {min(np.mean(v) for v in pt.values()):.2f}; fallos (f-F) {fal}; {time.time()-t0:.0f}s",flush=True)

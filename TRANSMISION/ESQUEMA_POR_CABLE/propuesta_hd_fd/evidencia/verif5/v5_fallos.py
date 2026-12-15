import sys, numpy as np
sys.path.insert(0,'/tmp/claude-1000/s/890697729072/scratchpad/verif5'); sys.path.insert(0,'/tmp/claude-1000/s/890697729072/scratchpad/esquema'); sys.path.insert(0,'/home/victors/Desktop/VRI/TVWS')
import sim_fd_cli_v5 as mod
from SDR.inband_control import InbandPacketBuilder as B
de=int(sys.argv[1]); sir=float(sys.argv[2]); F=int(sys.argv[3]); nmin=int(sys.argv[4]); seed=int(sys.argv[5]); excl=len(sys.argv)>6
mod.EPS_CFO=0.12
rng=np.random.default_rng(4242+seed+de); ok=tot=0; fallos=[]
while tot<nmin:
    w=[B.build_format_b(int(rng.integers(4)), int(rng.integers(38)), int(rng.integers(3)), 0, 0) for _ in range(F+1)]
    mod.INFO["fallos_f"]=[]
    o=mod.correr(sir,snr_db=39,rng=rng,F=F,M=20,words_ul=w,delta=de,adapt=True,tono2=True)
    fallos+=mod.INFO["fallos_f"]; ok+=o["ctl_ok"]; tot+=o["ctl_tot"]
ult=sum(1 for f,FF in fallos if f==FF-1)
print(f"cli CFO0.12 Delta {de:+d} SIR {sir:+.0f} F {F}: {ok}/{tot} fallos {tot-ok}; en la ultima trama (f=F-1): {ult}; resto: {tot-ok-ult}; palabras fuera de la ultima trama: {tot - tot//(F-20)}; fallos {fallos}",flush=True)

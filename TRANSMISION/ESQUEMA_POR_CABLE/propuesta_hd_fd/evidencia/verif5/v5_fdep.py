import sys, numpy as np
sys.path.insert(0,'/tmp/claude-1000/s/890697729072/scratchpad/esquema'); sys.path.insert(0,'/home/victors/Desktop/VRI/TVWS')
import sim_fd_cli as mod
mod.EPS_CFO=0.12
from SDR.inband_control import InbandPacketBuilder as B
F=int(sys.argv[1]); lado=sys.argv[2] if len(sys.argv)>2 else "cli"
if lado=="gw":
    import sim_fd as mod; mod.EPS_CFO=0.12
r=[]
for s in range(4):
    rng=np.random.default_rng(900+s)
    w=[B.build_format_b(1,5,1,0,0) for _ in range(F+1)]
    o=mod.correr(-24,snr_db=39,rng=rng,F=F,M=20,words_ul=w,delta=0,adapt=True,tono2=True)
    r.append((o["sinr_ctl"],o["sinr_dat"]))
print(lado,"F",F,"sinr_ctl/dat por semilla",[(round(a,1),round(b,1)) for a,b in r])

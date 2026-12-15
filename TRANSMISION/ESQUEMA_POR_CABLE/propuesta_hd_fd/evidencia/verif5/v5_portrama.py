import sys, numpy as np
sys.path.insert(0,'/tmp/claude-1000/s/890697729072/scratchpad/verif5'); sys.path.insert(0,'/tmp/claude-1000/s/890697729072/scratchpad/esquema'); sys.path.insert(0,'/home/victors/Desktop/VRI/TVWS')
import sim_fd_cli_v5 as mod
mod.EPS_CFO=float(sys.argv[2]); F=int(sys.argv[1]); dc=float(sys.argv[3]) if len(sys.argv)>3 else None
from SDR.inband_control import InbandPacketBuilder as B
for s in range(2):
    rng=np.random.default_rng(900+s); w=[B.build_format_b(1,5,1,0,0) for _ in range(F+1)]
    o=mod.correr(-24,snr_db=39,rng=rng,F=F,M=20,words_ul=w,delta=0,adapt=True,tono2=True,dc_rx_db=dc)
    print("F",F,"CFO",mod.EPS_CFO,"ok",o["ctl_ok"],"/",o["ctl_tot"],"SINR ctl por trama",mod.INFO["ctl_por_trama"])

import sys, numpy as np
sys.path.insert(0,'/tmp/claude-1000/s/890697729072/scratchpad/esquema'); sys.path.insert(0,'/home/victors/Desktop/VRI/TVWS')
import sim_fd_cli as m
from SDR.inband_control import InbandPacketBuilder as B
m.EPS_CFO=0.12
for tono in (False, True):
    m.TONO_CON_CPE=tono; rng=np.random.default_rng(5); ok=tot=0; sc=[]
    while tot<300:
        F=40; w=[B.build_format_b(int(rng.integers(4)),int(rng.integers(38)),int(rng.integers(3)),0,0) for _ in range(F+1)]
        o=m.correr(-30,snr_db=39,rng=rng,F=F,words_ul=w,sic=True,delta=0,adapt=True,solo_datos=True,M=20); ok+=o["ctl_ok"]; tot+=o["ctl_tot"]; sc.append(o["sinr_ctl"])
    print("TONO_CON_CPE",tono,f"{ok}/{tot}","SINR ctl %.1f"%np.mean(sc),flush=True)

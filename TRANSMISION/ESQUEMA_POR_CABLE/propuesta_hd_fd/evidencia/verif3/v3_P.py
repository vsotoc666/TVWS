import sys; sys.path.insert(0,"/tmp/claude-1000/s/890697729072/scratchpad/esquema"); sys.path.insert(0,"/home/victors/Desktop/VRI/TVWS")
import numpy as np, sim_fd
rng=np.random.default_rng(3)
for sir in (40,0):
    for sic in (True,False):
        o=sim_fd.correr(sir, snr_db=60, rng=rng, sic=sic); print(f"SNR60 SIR {sir} sic={sic}: SINR datos {o['sinr_dat']:.2f}", flush=True)

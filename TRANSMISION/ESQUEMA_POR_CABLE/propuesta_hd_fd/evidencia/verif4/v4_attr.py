import sys, numpy as np
sys.path.insert(0,'/tmp/claude-1000/s/890697729072/scratchpad/esquema'); sys.path.insert(0,'/home/victors/Desktop/VRI/TVWS')
import sim_fd
from sim_fd import correr
sir=float(sys.argv[1]); eps=float(sys.argv[2]); sim_fd.EPS_CFO=eps
for M in (6,20):
  for sd in (False,True):
    v=[correr(sir,snr_db=39,rng=np.random.default_rng(100+r),M=M,F=M+4,solo_datos=sd)["sinr_dat"] for r in range(2)]
    print(f"SIR {sir:+.0f} eps {eps} M {M:2d} solo_datos {sd}: SIC (CPE simbolo, sin adapt) {np.mean(v):5.1f}",flush=True)

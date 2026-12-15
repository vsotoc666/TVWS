import sys; sys.path.insert(0,"/tmp/claude-1000/s/890697729072/scratchpad/esquema"); sys.path.insert(0,"/home/victors/Desktop/VRI/TVWS")
import numpy as np, sim_fd
rng=np.random.default_rng(9)
for M,F in ((2,8),(6,12),(10,16)):
    o=sim_fd.correr(0, snr_db=60, rng=rng, sic=True, M=M, F=F); print(f"SNR60 SIR0 M={M}: SINR {o['sinr_dat']:.2f}", flush=True)
for evm in (None,):
    o=sim_fd.correr(0, snr_db=60, rng=rng, sic=True, evm_db=evm); print(f"SNR60 SIR0 sin EVM TX: SINR {o['sinr_dat']:.2f}", flush=True)

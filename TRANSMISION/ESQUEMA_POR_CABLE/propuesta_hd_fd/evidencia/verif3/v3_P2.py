import sys; sys.path.insert(0,"/tmp/claude-1000/s/890697729072/scratchpad/esquema"); sys.path.insert(0,"/home/victors/Desktop/VRI/TVWS")
import numpy as np, sim_fd
rng=np.random.default_rng(int(sys.argv[1]))
snr=float(sys.argv[2])
for sir in [float(s) for s in sys.argv[3:]]:
    a=sim_fd.correr(sir, snr_db=snr, rng=rng, sic=True); b=sim_fd.correr(sir, snr_db=snr, rng=rng, sic=False)
    m=-10*np.log10(10**(-snr/10)+10**(-3.38)+10**(-(sir+39.5)/10))
    print(f"SNR {snr} SIR {sir:+.0f}: con SIC {a['sinr_dat']:.2f} | sin SIC {b['sinr_dat']:.2f} | modelo §9.4 {m:.2f}", flush=True)

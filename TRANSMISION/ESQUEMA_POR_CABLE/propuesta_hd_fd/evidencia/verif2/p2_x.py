import numpy as np, time
from p2_per import sim
for mcs,s in ((4,12.75),(7,19.6)):
    t=time.time(); a=sim(mcs,s,300,np.random.default_rng(11)); b=sim(mcs,s,300,np.random.default_rng(11),own=True)
    c=sim(mcs,s,300,np.random.default_rng(11),esc=4.0); d=sim(mcs,s,300,np.random.default_rng(11),esc=25.0)
    print(f"MCS{mcs} @{s}: cc esc10 {a:.3f} | Viterbi propio float {b:.3f} | cc esc4 {c:.3f} | cc esc25 {d:.3f}  {time.time()-t:.0f}s",flush=True)

import sys, numpy as np
from v4_sic import correr
snr=float(sys.argv[1]); pn=float(sys.argv[2])
for sir in [int(s) for s in sys.argv[3].split(",")]:
    out=[correr(sir,snr,20,est="datos",modo="auto",eps=0.12,pn=pn,seed=s) for s in range(1,7)]
    d=[o[0]-o[1] for o in out]
    print(f"SNR {snr:.0f} pn {pn} SIR {sir:+3d}: rho {[round(o[2],1) for o in out]} modos {[o[3][0] for o in out]} conSIC-sinSIC min {min(d):+.2f} max {max(d):+.2f}",flush=True)

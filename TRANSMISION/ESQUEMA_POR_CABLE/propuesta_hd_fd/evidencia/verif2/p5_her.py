import numpy as np
from mi_phy import encode, viterbi
rng=np.random.default_rng(9)
def her(ver,snr,n):
    ninfo,tail,nsc=(72,32,399) if ver=="v1" else (80,6,397)
    info=rng.integers(0,2,(n,ninfo)).astype(np.uint8); s2=10**(-snr/10); ll=[]
    for b in info:
        c=encode(np.concatenate([b,np.zeros(tail,np.uint8)])); L=len(c); idx=np.arange(nsc)%L
        y=(2.0*c[idx]-1)+np.sqrt(s2/2)*rng.standard_normal(nsc)
        acc=np.zeros(L); np.add.at(acc,idx,4*y/s2); ll.append(acc)
    out=viterbi(ll); return np.mean(np.any(out[:,:ninfo]!=info,axis=1))
for s in (-5,-4,-3):
    print(f"Es/N0 {s} dB: HER v1 {her('v1',s,20000):.4f}  v2 {her('v2',s,20000):.4f}",flush=True)

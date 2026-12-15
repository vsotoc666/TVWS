import sys,time,json,numpy as np
from mi_phy import *
MCS={0:("BPSK","1/2"),4:("16QAM","3/4"),7:("64QAM","5/6"),9:("256QAM","5/6"),1:("QPSK","1/2"),2:("QPSK","3/4"),3:("16QAM","1/2"),5:("64QAM","2/3"),6:("64QAM","3/4"),8:("256QAM","3/4")}
def sim(mcs,snr,NF,rng,L=1500,esc=10.0,own=False,interleave=True):
    mod,t=MCS[mcs]; M=Mod(mod); nbits=L*8
    info=rng.integers(0,2,(NF,nbits)).astype(np.uint8)
    madres=[encode(np.concatenate([b,np.zeros(6,np.uint8)])) for b in info]
    mk=mask(len(madres[0]),t); tx=np.concatenate([m[mk] for m in madres])
    ntot=len(tx); pad=(-ntot)%M.nb; txp=np.concatenate([tx,np.zeros(pad,np.uint8)])
    P=stream_perm(len(txp),M.nb,interleave); inter=np.empty_like(txp); inter[P]=txp
    x=M.map(inter); s2=10**(-snr/10)
    y=x+np.sqrt(s2/2)*(rng.standard_normal(len(x))+1j*rng.standard_normal(len(x)))
    ll=M.llr(y,1/s2)[P][:ntot]
    per_f=mk.sum(); llrs=[]
    for i in range(NF):
        f=np.zeros(len(madres[0])); f[mk]=ll[i*per_f:(i+1)*per_f]; llrs.append(f)
    if own: out=[o[:nbits] for o in viterbi(llrs)]
    else: out=cc_decode([np.clip(l/esc,-1.27,1.27) for l in llrs],nbits)
    return np.mean([not np.array_equal(o,b) for o,b in zip(out,info)])
if __name__=="__main__":
    mcs=int(sys.argv[1]); pts=[float(v) for v in sys.argv[2].split(',')]; NF=int(sys.argv[3])
    res=[]
    for s in pts:
        t=time.time(); p=sim(mcs,s,NF,np.random.default_rng(int(s*100)+mcs)); res.append(p)
        print(f"MCS{mcs} {MCS[mcs]} Es/N0 {s:.2f} PER {p:.4f} (NF {NF}) {time.time()-t:.0f}s",flush=True)
    json.dump({"mcs":mcs,"snr":pts,"per":res},open(f"per_mcs{mcs}.json","w"))

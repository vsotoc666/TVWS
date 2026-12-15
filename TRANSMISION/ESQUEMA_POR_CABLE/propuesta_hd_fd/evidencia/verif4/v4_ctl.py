"""Modelo PROPIO de control FD SIN SIC con preambulo (E13). lado gw: deseado UL (#252/253/259), SI = DL propio;
lado cli: deseado DL (#254/255/257), SI = UL propio. Tramas de 23 simbolos (22 + hueco), deseado desfasado
11 (gw) o 12 (cli) simbolos + Delta. Preambulo n=0 en pares (viejo: con #252/#254; nuevo: sin bins de control).
EVM TX -40 en banda (incluye nulos), fuga -32 dBc en la SI, h_SI 5 taps, CFO eps del deseado (RX lo desrota)."""
import sys, numpy as np
N,CP,L,DC=512,64,576,256; NS=22; PS=23*L
CDL=[254,255,257]; CUL=[252,253,259]; CT=CDL+CUL
POOL=[k for k in range(26,487) if k not in CT+[DC]]
PRE_OLD=[k for k in range(26,487) if k%2==0 and k!=DC]
PRE_NEW=[k for k in PRE_OLD if k not in CT]
def trama(rng,ctrl,word_bits,pre):
    X=np.zeros((23,N),complex); X[0,pre]=np.sqrt(2)*rng.choice([-1,1],len(pre))
    X[1:NS,POOL]=(rng.choice([-1,1],(NS-1,len(POOL)))+1j*rng.choice([-1,1],(NS-1,len(POOL))))/np.sqrt(2)
    cb=np.ones((NS,3)); cb[1:12]=2*word_bits.reshape(11,3)-1; X[1:NS,ctrl]=np.sqrt(2)*cb[1:NS]
    t=np.fft.ifft(np.fft.ifftshift(X,axes=1),axis=1)*np.sqrt(N); t[22]=0
    return np.concatenate([np.concatenate([s[-CP:],s]) for s in t])
def bandnoise(n,p,rng):
    w=rng.standard_normal(n)+1j*rng.standard_normal(n); W=np.fft.fftshift(np.fft.fft(w))
    f=(np.arange(n)-n//2)/n*N+DC; W[(f<26)|(f>486)]=0; o=np.fft.ifft(np.fft.ifftshift(W)); return o*np.sqrt(p/np.mean(abs(o)**2))
def run(lado,sir,delta,eps,pre,nw,snr=39,seed=0):
    rng=np.random.default_rng(seed); cd,cs=(CUL,CDL) if lado=="gw" else (CDL,CUL); off=(11 if lado=="gw" else 12)*L+delta
    F=nw+2; Nt=(F+1)*PS; words=[rng.integers(0,2,33) for _ in range(F)]
    s=np.concatenate([trama(rng,cs,rng.integers(0,2,33),pre) for _ in range(F+1)])
    d=np.zeros(Nt,complex)
    for f in range(F):
        a=f*PS+off; x=trama(rng,cd,words[f],pre); d[a:a+PS]=x[:max(0,min(PS,Nt-a))]
    ps=np.mean(abs(s)**2); s=s+bandnoise(Nt,ps*1e-4,rng)+np.sqrt(ps*10**-3.2)*np.exp(1j*rng.uniform(0,6.3))
    h=np.array([1,0.45*np.exp(1.3j),0.2*np.exp(-.4j),0,0.08*np.exp(2.2j)]); h/=np.linalg.norm(h)
    s=np.convolve(s,h)[:Nt]*np.exp(1j*rng.uniform(0,6.3))
    pd=np.mean(abs(d[off:off+F*PS-PS])**2); d=d+bandnoise(Nt,pd*1e-4,rng)
    t=np.arange(Nt); d=d*np.exp(2j*np.pi*eps*t/N)
    s*=np.sqrt(pd*10**(-sir/10)/ps)
    y=d+s+np.sqrt(pd*10**(-snr/10)/2)*(rng.standard_normal(Nt)+1j*rng.standard_normal(Nt))
    ok=0; sig=[]; err=[]; perbin=[]
    for f in range(nw):
        Y=[]
        for n in range(NS):
            a=f*PS+off+n*L+CP-4; tt=np.arange(a,a+N)
            Y.append(np.fft.fftshift(np.fft.fft(y[a:a+N]*np.exp(-2j*np.pi*eps*tt/N)))[cd]/np.sqrt(N))
        Y=np.array(Y); H=Y[12:].mean(0)/np.sqrt(2)
        bits=(np.real(Y[1:12]/H)>0).astype(int).ravel(); ok+=np.array_equal(bits[:32],words[f][:32])
        e=abs(Y[12:]-np.sqrt(2)*H)**2; err.append(e.mean(0)); sig.append(abs(np.sqrt(2)*H)**2)
    sinr_bin=10*np.log10(np.mean(sig,0)/np.mean(err,0))
    return ok,nw,sinr_bin
if __name__=="__main__":
    lado=sys.argv[1]; sir=float(sys.argv[2]); delta=int(sys.argv[3]); eps=float(sys.argv[4]); pre=PRE_OLD if sys.argv[5]=="old" else PRE_NEW; nw=int(sys.argv[6])
    ok,n,sb=run(lado,sir,delta,eps,pre,nw,seed=int(abs(sir)*7+abs(delta)*3+100*eps+(int(sys.argv[7]) if len(sys.argv)>7 else 0)*1000))
    print(f"{lado} SIR {sir:+.0f} Delta {delta:+d} CFO {eps} pre {sys.argv[5]}: {ok}/{n}  SINR por bin {np.round(sb,1)}",flush=True)

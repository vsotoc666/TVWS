"""Modelo propio: control UL (#252/#253/#259, +3 dB) en el Gateway FD SIN SIC.
SI = DL propio (control DL #254/255/257 a +3 dB, nulos #252/#253/#259 y DC), EVM TX -40 dB en banda
(incluye bins nulos), fuga de portadora -32 dBc, h_SI de 5 taps, desfase de ventana Delta.
Deseado = UL del Cliente con CFO relativo eps (el RX lo desrota), EVM TX -40, SNR 39 dB.
Ecualizacion del control con la referencia n=12..21 (10 simbolos), decision dura, palabra OK si 32 bits OK."""
import sys, numpy as np
N,CP,L,DC=512,64,576,256; NS=22
rng=np.random.default_rng(int(sys.argv[1]) if len(sys.argv)>1 else 5)
import os
if os.environ.get("DIR")=="DL":
    cul=[254,255,257]; cdl=[252,253,259]
else:
    cdl=[254,255,257]; cul=[252,253,259]
pool=[k for k in range(26,487) if k not in cdl+cul+[DC]]
band=np.zeros(N,bool); band[26:487]=True; band[DC]=False
def stream(ctrl, ctrl_bits):  # ctrl_bits: (NS,3) en {0,1}; datos QPSK en pool
    X=np.zeros((NS,N),complex)
    X[:,pool]=((2*rng.integers(0,2,(NS,len(pool)))-1)+1j*(2*rng.integers(0,2,(NS,len(pool)))-1))/np.sqrt(2)
    X[:,ctrl]=np.sqrt(2)*(2*ctrl_bits-1)
    t=np.fft.ifft(np.fft.ifftshift(X,axes=1),axis=1)*np.sqrt(N)
    return X,np.concatenate([np.concatenate([s[-CP:],s]) for s in t])
def bandnoise(n,p):
    w=rng.standard_normal(n)+1j*rng.standard_normal(n); W=np.fft.fftshift(np.fft.fft(w))
    f=np.arange(n)/n*N - N/2 + DC; W[(f<26)|(f>486)]=0; o=np.fft.ifft(np.fft.ifftshift(W))
    return o*np.sqrt(p/np.mean(abs(o)**2))
hsi=np.array([1,0.45*np.exp(1.3j),0.2*np.exp(-.4j),0,0.08*np.exp(2.2j)]); hsi/=np.linalg.norm(hsi)
def slot(sir,delta,eps,snr=39,evm=-40):
    bits=rng.integers(0,2,33); cb=np.ones((NS,3),int); cb[1:12]=bits.reshape(11,3)
    _,d=stream(cul,cb); pd=np.mean(abs(d)**2)
    d=d+bandnoise(len(d),pd*10**(evm/10))
    tt=np.arange(len(d)); d=d*np.exp(2j*np.pi*eps*tt/N+1j*rng.uniform(0,6.3))
    # SI: 3 slots de DL para cubrir el desfase; recortar con desfase -delta
    _,s=stream(cdl,np.ones((NS,3),int)); _,s2=stream(cdl,rng.integers(0,2,(NS,3)))
    s=np.concatenate([s2,s,s2]); ps=np.mean(abs(s)**2)
    s=s+bandnoise(len(s),ps*10**(evm/10))+np.sqrt(ps*10**(-3.2))
    s=np.convolve(s,hsi)[:len(s)]
    off=len(s2)+delta + 3*L  # SI desplazado: ventana = inicio util SI + delta (desfase de 3 simbolos, arbitrario)
    si=s[off:off+len(d)]*np.sqrt(pd/ps*10**(-sir/10))
    y=d+si; y=y+np.sqrt(pd*10**(-snr/10)/2)*(rng.standard_normal(len(y))+1j*rng.standard_normal(len(y)))
    Y=np.array([np.fft.fftshift(np.fft.fft(y[n*L+CP:n*L+CP+N]*np.exp(-2j*np.pi*eps*np.arange(n*L+CP,n*L+CP+N)/N)))/np.sqrt(N) for n in range(NS)])
    H=Y[12:,cul].mean(0)/np.sqrt(2)
    dec=(np.real(Y[1:12,cul]/H)>0).astype(int).ravel()
    sig=np.mean(abs(np.sqrt(2)*H)**2); err=np.mean(abs(Y[12:,cul]-np.sqrt(2)*H)**2)
    return np.array_equal(dec[:32],bits[:32]), 10*np.log10(sig/err)
NW=int(sys.argv[2]) if len(sys.argv)>2 else 200
for delta,eps in ((0,0.12),(4,0.12),(-56,0.12),(0,0.1),(4,0.1)):
    row=[]
    for sir in (0,-5,-10):
        r=[slot(sir,delta,eps) for _ in range(NW)]
        row.append(f"{sir:4d}: {sum(x[0] for x in r)}/{NW} ({np.mean([x[1] for x in r]):.1f} dB)")
    print(f"Delta {delta:+4d} eps {eps}: "+" | ".join(row), flush=True)

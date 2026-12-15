"""Modelo propio minimo de SIC: x propio OFDM (CP 64, 576), TX con 'EVM' aditiva
en banda (no conocida por el RX), canal SI de 5 taps, sin ruido termico relevante.
Profundidad = P(SI en bins de datos de la ventana UL) / P(residuo)."""
import numpy as np
N,CP,L=512,64,576; DC=256
rng=np.random.default_rng(1)
band=np.zeros(N,bool); band[26:487]=True; band[DC]=False
nullUL=[252,253,259]; band_tx=band.copy(); band_tx[nullUL]=False
def ofdm(nsym):
    X=np.zeros((nsym,N),complex); X[:,band_tx]=((2*rng.integers(0,2,(nsym,band_tx.sum()))-1)+1j*(2*rng.integers(0,2,(nsym,band_tx.sum()))-1))/np.sqrt(2)
    t=np.fft.ifft(np.fft.ifftshift(X,axes=1),axis=1)*np.sqrt(N)
    return X,np.concatenate([np.concatenate([s[-CP:],s]) for s in t])
def bandnoise(n,p):
    w=rng.standard_normal(n)+1j*rng.standard_normal(n); W=np.fft.fftshift(np.fft.fft(w)); f=(np.arange(n)-n//2)/n*N+DC
    W[(f<26)|(f>486)]=0; o=np.fft.ifft(np.fft.ifftshift(W)); return o*np.sqrt(p/np.mean(abs(o)**2))
NS=200
X,x=ofdm(NS); px=np.mean(abs(x)**2)
def run(evm_db, delta, variante, eps_rx=0.0):
    e=bandnoise(len(x),px*10**(evm_db/10)) if evm_db is not None else 0
    h=np.array([1,0.45*np.exp(1.3j),0.2*np.exp(-.4j),0,0.08*np.exp(2.2j)]); h/=np.linalg.norm(h)
    si=np.convolve(x+e,h)[:len(x)]
    y=si+1e-5*(rng.standard_normal(len(x))+1j*rng.standard_normal(len(x)))
    # estimacion H_SI: LS en frecuencia con ventanas propias (simbolos 0..59) + suavizado en retardo taps -4..12
    taps=np.arange(-4,13); ks=[];hs=[]
    for n in range(60):
        a=n*L+CP; Y=np.fft.fftshift(np.fft.fft(y[a:a+N]))/np.sqrt(N); k=np.nonzero(band_tx)[0]; ks.append(k); hs.append(Y[k]/X[n,k])
    ks=np.concatenate(ks); hs=np.concatenate(hs); A=np.exp(-2j*np.pi*np.outer(ks-DC,taps)/N); ht=np.linalg.lstsq(A,hs,rcond=None)[0]
    kk=np.arange(N); Hsi=np.exp(-2j*np.pi*np.outer(kk-DC,taps)/N)@ht
    if variante=="td":
        full=np.convolve(x,ht); r=y-full[4:4+len(x)]
    out_si=[];out_r=[];leak=[]
    for n in range(80,190):   # ventanas UL desfasadas: inicio = n*L + CP - 4 + delta
        a=n*L+CP-4+delta; tt=np.arange(a,a+N); rot=np.exp(-2j*np.pi*eps_rx*tt/N)
        S=np.fft.fftshift(np.fft.fft(si[a:a+N]*rot))/np.sqrt(N)
        if variante=="td": R=np.fft.fftshift(np.fft.fft(r[a:a+N]*rot))/np.sqrt(N)
        elif variante=="fd":
            q=int(np.round((a-CP)/L)); tau=a-(q*L+CP)
            Shat=Hsi*X[q]*np.exp(2j*np.pi*(kk-DC)*tau/N)
            R=np.fft.fftshift(np.fft.fft(y[a:a+N]*rot))/np.sqrt(N)-Shat
        else: R=np.fft.fftshift(np.fft.fft(y[a:a+N]*rot))/np.sqrt(N)
        out_si.append(abs(S[band_tx])**2); out_r.append(abs(R[band_tx])**2); leak.append(abs(R[nullUL])**2)
    psi=np.mean(out_si); return 10*np.log10(psi/np.mean(out_r)), 10*np.log10(psi/np.mean(leak))
print("variante td (estimar en frecuencia, restar en el tiempo):")
for d in (-62,-40,0,16,32): print(f"  Delta {d:4d}: prof {run(-40,d,'td')[0]:5.1f} dB")
print("  td Delta 0, EVM -35:",f"{run(-35,0,'td')[0]:.1f}","  EVM -45:",f"{run(-45,0,'td')[0]:.1f}","  sin EVM:",f"{run(None,0,'td')[0]:.1f}")
print("variante fd (resta por bin con simbolo propio supuesto ciclico):")
for d in (-56,-40,0,4,8,16,32): print(f"  Delta {d:4d}: prof {run(-40,d,'fd')[0]:5.1f} dB")
print("Proteccion sin SIC de los bins nulos UL (SI por bin / SI que cae en #252/#253/#259):")
for d,eps in ((0,0.0),(0,0.08),(16,0.0),(16,0.08)):
    print(f"  Delta {d:3d}, CFO deseado-SI {eps} sc: aislamiento bins nulos {run(-40,d,'none',eps)[1]:5.1f} dB")

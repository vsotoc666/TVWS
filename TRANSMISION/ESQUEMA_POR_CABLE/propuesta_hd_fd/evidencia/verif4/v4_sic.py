"""Modelo PROPIO de SIC FD (independiente de ESQ/sim_fd.py).
Tramas de 23 simbolos (22 + 1 hueco), CP 64, FFT 512. Estructura por trama:
n=0 preambulo (pares fijos, PN), n=1..21 pilotos stride 8 offset (n-1)%8 fijos +-1,
control a sqrt2 (ref n=12..21 fija), datos 64QAM aleatorios. DL propio con control #254/255/257 y
nulos #252/253/259; deseado UL al reves. Deseado desfasado 11 simbolos + Delta, CFO eps.
Imperfecciones: EVM TX -40 dB en banda (ambos), fuga -32 dBc en el propio, ruido de fase
Wiener comun a la SI (LO TX vs RX) opcional. SI de 5 taps.
Estimador: LS por bin en ventanas propias, sobre (a) todos los bins no nulos de todos los
simbolos o (b) solo datos (n>=2), suavizado 17 taps (-4..12), M tramas. CPE opcional por simbolo
(polyfit por trama) o por trama. Resta en el tiempo + tono DC (con CPE). Metrica: SINR genio
de los bins de datos del deseado (error = Y - D_ref)."""
import sys, numpy as np
N,CP,L,DC=512,64,576,256; NS=22; PS=23*L; OFF=11*L
TAPS=np.arange(-4,13)
CDL=[254,255,257]; CUL=[252,253,259]
POOL=[k for k in range(26,487) if k not in CDL+CUL+[DC]]
PRE=[k for k in range(26,487) if k%2==0 and k!=DC and k not in CDL+CUL]
def pil(n): return POOL[((n-1)%8)::8]
def dat(n): s=set(pil(n)); return [k for k in POOL if k not in s]
lv=np.array([-7,-5,-3,-1,1,3,5,7])/np.sqrt(42)
def trama(rng,ctrl,dirn):
    X=np.zeros((23,N),complex)
    pr=np.random.default_rng(11 if dirn=="DL" else 22).choice([-1,1],len(PRE))*np.sqrt(2)
    X[0,PRE]=pr
    for n in range(1,NS):
        p=pil(n); X[n,p]=np.where(np.arange(len(p))%2==0,1,-1)
        d=dat(n); X[n,d]=rng.choice(lv,len(d))+1j*rng.choice(lv,len(d))
        X[n,ctrl]=np.sqrt(2)*(1 if n>=12 else rng.choice([-1,1],3))
    t=np.fft.ifft(np.fft.ifftshift(X,axes=1),axis=1)*np.sqrt(N); t[22]=0
    return X,np.concatenate([np.concatenate([s[-CP:],s]) for s in t])
def bandnoise(n,p,rng):
    w=rng.standard_normal(n)+1j*rng.standard_normal(n); W=np.fft.fftshift(np.fft.fft(w))
    f=(np.arange(n)-n//2)/n*N+DC; W[(f<26)|(f>486)]=0; o=np.fft.ifft(np.fft.ifftshift(W))
    return o*np.sqrt(p/np.mean(abs(o)**2))
def A(ks): return np.exp(-2j*np.pi*np.outer(np.asarray(ks)-DC,TAPS)/N)
def fftw(y,a): return np.fft.fftshift(np.fft.fft(y[a:a+N]))/np.sqrt(N)
def correr(sir,snr=39,M=20,F=None,delta=0,eps=0.12,est="datos",modo="auto",pn=0.0,seed=1,evm=-40):
    rng=np.random.default_rng(seed); F=F or M+3; Ntot=(F+2)*PS
    Xo=[];xo=np.zeros(Ntot,complex)
    for f in range(F):
        X,x=trama(rng,CDL,"DL"); Xo.append(X); xo[f*PS:(f+1)*PS]=x
    xd=np.zeros(Ntot,complex)
    for f in range(-1,F+1):
        _,x=trama(rng,CUL,"UL"); a=f*PS+OFF+delta
        lo=max(a,0); hi=min(a+PS,Ntot)
        if hi>lo: xd[lo:hi]=x[lo-a:hi-a]
    po=np.mean(abs(xo[:F*PS])**2); pd=po
    xo_t=xo+bandnoise(Ntot,po*10**(evm/10),rng)+np.sqrt(po*10**(-3.2))*np.exp(1j*rng.uniform(0,6.3))
    xo_t[F*PS:]=0
    t=np.arange(Ntot)
    xd_t=(xd+bandnoise(Ntot,pd*10**(evm/10),rng))*np.exp(2j*np.pi*eps*t/N+1j*rng.uniform(0,6.3))
    h=np.array([1,0.45*np.exp(1.3j),0.2*np.exp(-.4j),0,0.08*np.exp(2.2j)]); h=h/np.linalg.norm(h)*np.exp(1j*rng.uniform(0,6.3))
    si=np.convolve(xo_t,h)[:Ntot]
    if pn>0: si=si*np.exp(1j*np.cumsum(rng.standard_normal(Ntot))*np.deg2rad(pn)/np.sqrt(L))  # Wiener: pn grados rms por simbolo
    si*=np.sqrt(pd*10**(-sir/10)/np.mean(abs(si[:F*PS])**2))
    nz=np.sqrt(pd*10**(-snr/10)/2)*(rng.standard_normal(Ntot)+1j*rng.standard_normal(Ntot))
    dref=xd_t
    y=si+xd_t+nz
    # --- estimacion
    ks=[];hs=[];ws=[];leak=[]
    for f in range(M):
        for n in range(NS):
            if est=="datos" and n<2: continue
            Y=fftw(y,f*PS+n*L+CP); X=Xo[f][n]
            k=np.array(dat(n)) if est=="datos" else np.nonzero(abs(X)>0)[0]
            ks.append(k); hs.append(Y[k]/X[k]); ws.append(abs(X[k])**2)
    kcat=np.concatenate(ks); hcat=np.concatenate(hs); wcat=np.concatenate(ws)
    Am=A(kcat); G=(Am.conj().T*wcat)@Am
    ht=np.linalg.solve(G,(Am.conj().T*wcat)@hcat)
    res=hcat-Am@ht; var0=np.mean(wcat*abs(res)**2)/np.sum(wcat)
    rho=(np.sum(abs(ht)**2)-len(TAPS)*var0)/(len(TAPS)*var0); rho_db=10*np.log10(max(rho,1e-6))
    if modo=="auto": m="off" if rho_db<10 else ("trama" if rho_db<30 else "simbolo")
    else: m=modo
    Hall=A(np.arange(N))@ht
    def cpes(f):
        c=[]
        for n in range(NS):
            Y=fftw(y,f*PS+n*L+CP); X=Xo[f][n]; k=np.nonzero(abs(X)>0)[0]
            c.append(np.sum(Y[k]*np.conj(Hall[k]*X[k])))
        c=np.array(c)
        if m=="trama": return np.full(NS+1,np.angle(c.sum()))
        if m=="simbolo":
            ph=np.unwrap(np.angle(c)); p=np.polyfit(np.arange(NS),ph,1); return np.polyval(p,np.arange(NS+1))
        return np.zeros(NS+1)
    full=np.convolve(xo,ht)[4:4+Ntot]
    tono=np.mean([fftw(y,f*PS+n*L+CP)[DC] for f in range(M) for n in range(NS)])/np.sqrt(N)
    r=y.copy()
    if m!="off":
        sh=np.zeros(Ntot,complex)
        for f in range(F):
            c=cpes(f)
            for n in range(NS+1):
                a=f*PS+n*L; sh[a:a+L]=(full[a:a+L]+tono)*np.exp(1j*c[n])
        r=y-sh
    def sinr(z):
        e=[];p=[]
        for f in range(M,F):
            for n in range(2,NS):
                a=f*PS+OFF+delta+n*L+CP-4; tt=np.arange(a,a+N); der=np.exp(-2j*np.pi*eps*tt/N)
                Y=np.fft.fftshift(np.fft.fft(z[a:a+N]*der)); D=np.fft.fftshift(np.fft.fft(dref[a:a+N]*der))
                d=dat(n); e.append(abs(Y[d]-D[d])**2); p.append(abs(D[d])**2)
        return 10*np.log10(np.mean(np.concatenate(p))/np.mean(np.concatenate(e)))
    return sinr(r), sinr(y), rho_db, m
if __name__=="__main__":
    snr=float(sys.argv[1]); M=int(sys.argv[2]); est=sys.argv[3]; modo=sys.argv[4]; eps=float(sys.argv[5]); pn=float(sys.argv[6]) if len(sys.argv)>6 else 0.0
    sirs=[int(s) for s in sys.argv[7].split(",")] if len(sys.argv)>7 else [40,30,20,10,0,-10,-20,-30,-40]
    for sir in sirs:
        a=[correr(sir,snr,M,est=est,modo=modo,eps=eps,pn=pn,seed=s) for s in (1,2)]
        print(f"SNR {snr:.0f} M {M} est {est} modo {modo} eps {eps} pn {pn} SIR {sir:+4d}: conSIC {np.mean([x[0] for x in a]):5.1f} sinSIC {np.mean([x[1] for x in a]):5.1f} rho {a[0][2]:5.1f} modo {a[0][3]}",flush=True)

import sys, numpy as np
P="/home/victors/Desktop/VRI/TVWS/TRANSMISION/pruebas/"
for q in ("fase2_integracion_por_pares/prueba10_ofdm_tx","fase1_unitarias/prueba05_fec_roundtrip","fase1_unitarias/prueba04_mac_encap_decap","fase3_loopback_completo/prueba16_trama_slot","/home/victors/Desktop/VRI/TVWS"):
    sys.path.insert(0, q if q.startswith("/") else P+q)
import trama_slot as TS
import ofdm_symbol as OS
from mi_phy import POOL, piloto_idx, datos_idx
N=512; DC=256; k=np.arange(N)
CANAL={"plano":[(0,1.0)],"eco40":[(0,1.0),(17,0.5*np.exp(2j)),(39,0.3*np.exp(-0.7j))],"p16":[(0,1.0),(9,0.35*np.exp(1.1j))]}
def Hf(canal,adv):
    h=CANAL[canal]; nrm=np.sqrt(sum(abs(a)**2 for _,a in h))
    return sum(a/nrm*np.exp(-2j*np.pi*(k-DC)*(l-adv)/N) for l,a in h)
def qpsk(n,rng): return ((2*rng.integers(0,2,n)-1)+1j*(2*rng.integers(0,2,n)-1))/np.sqrt(2)
# ---------- "actual": rejilla del repo, estimador del repo ----------
def actual(canal,snr,adv,rng,NS=30):
    H=Hf(canal,adv); s2=10**(-snr/10); est=[];gen=[];loo=[]
    for _ in range(NS):
        for n in range(1,20):
            off=OS.offset_piloto_slot(n); X=np.zeros(N,complex)
            pi=OS.PILOTOS_POR_OFFSET[off]; X[pi]=[1.0 if i%2==0 else -1.0 for i in range(len(pi))]
            di=OS.DATOS_IDX_POR_OFFSET[off]; X[di]=qpsk(len(di),rng)
            X[list(OS.CONTROL_IDX)]=OS_AMP if n>=12 else OS_AMP*np.sign(rng.standard_normal(3))
            Y=H*X+np.sqrt(s2/2)*(rng.standard_normal(N)+1j*rng.standard_normal(N))
            He=TS._estimar_canal(Y,n)
            di=np.array(di); est.append(np.abs(He[di]-H[di])**2*np.abs(X[di])**2/np.abs(H[di])**2); gen.append(s2/np.abs(H[di])**2)
            loo.append(TS.errores_piloto_loo(Y,n))
    perd=10*np.log10(1+np.mean(np.concatenate(est))/np.mean(np.concatenate(gen)))
    return perd, TS.snr_pilotos_db(np.concatenate(loo))
OS_AMP=np.sqrt(2)
# ---------- "propuesto": rejilla nueva, LS en retardo con taps -8..71, CPE por simbolo ----------
TAPS=np.arange(-8,72)
PRE=[kk for kk in range(26,487) if kk%2==0 and kk!=DC]
CTRL=[254,255,257]
def A(ks): return np.exp(-2j*np.pi*np.outer(np.asarray(ks)-DC,TAPS)/N)
def propuesto(canal,snr,adv,rng,NS=30,cpe_std=0.01):
    H=Hf(canal,adv); s2=10**(-snr/10); est=[];gen=[];snr_res=[]
    for _ in range(NS):
        Ys={};Xs={};idx={}
        cpe=rng.normal(0,cpe_std,22)
        for n in range(22):
            X=np.zeros(N,complex)
            if n==0:
                X[PRE]=np.sqrt(2)*np.sign(rng.standard_normal(len(PRE))); pi=PRE
            else:
                off=(n-1)%8; pi=list(piloto_idx(off)); X[pi]=[1.0 if i%2==0 else -1.0 for i in range(len(pi))]
                di=datos_idx(off); X[di]=qpsk(len(di),rng)
                X[CTRL]=np.sqrt(2)*(1 if n>=12 else np.sign(rng.standard_normal(3)))
                if n>=12: pi=pi+CTRL
            Ys[n]=H*X*np.exp(1j*cpe[n])+np.sqrt(s2/2)*(rng.standard_normal(N)+1j*rng.standard_normal(N)); Xs[n]=X; idx[n]=np.array(pi)
        c=np.zeros(22)
        for it in range(3):
            ks=np.concatenate([idx[n] for n in range(22)]); xs=np.concatenate([Xs[n][idx[n]] for n in range(22)])
            ys=np.concatenate([Ys[n][idx[n]]*np.exp(-1j*c[n]) for n in range(22)])
            M=A(ks)*xs[:,None]; G=M.conj().T@M; G+=1e-3*np.trace(G).real/len(TAPS)*np.eye(len(TAPS))
            h=np.linalg.solve(G,M.conj().T@ys); He=A(k)@h
            if it<2:
                for n in range(22): c[n]=np.angle(np.sum(Ys[n][idx[n]]*np.conj(He[idx[n]]*Xs[n][idx[n]])))
        # residuo (sin preambulo para sigma; dof = taps + CPE)
        r=ys-(M@h); nobs=len(r); sig=np.sum(np.abs(r)**2/np.abs(xs)**0)/ (np.sum(np.abs(xs)**2)) * nobs/(nobs-len(TAPS)-22)
        # sigma^2 por subportadora de potencia unitaria: residuo por obs normalizado por |x|^2 promedio
        sig=np.sum(np.abs(r)**2)/(nobs-len(TAPS)-22)
        snr_res.append(10*np.log10(np.mean(np.abs(H[POOL])**2)/sig))
        for n in range(2,22):
            di=np.array(datos_idx((n-1)%8)); He_n=He[di]*np.exp(1j*c[n]); Ht=H[di]*np.exp(1j*cpe[n])
            est.append(np.abs(He_n-Ht)**2*np.abs(Xs[n][di])**2/np.abs(H[di])**2); gen.append(s2/np.abs(H[di])**2)
    perd=10*np.log10(1+np.mean(np.concatenate(est))/np.mean(np.concatenate(gen)))
    return perd, np.mean(snr_res), np.std(snr_res)
rng=np.random.default_rng(3)
print("canal adv SNR | perdida actual(repo) | SNR LOO repo | perdida propuesto(propio) | SNR residuo propio")
for canal in ("plano","p16","eco40"):
    for adv in (0,8):
        for snr in (5,15,25,32):
            pa,sl=actual(canal,snr,adv,rng); pp,sr,ss=propuesto(canal,snr,adv,rng)
            print(f"{canal:6s} {adv} {snr:3d} | {pa:6.2f} dB | {sl:6.2f} | {pp:5.2f} dB | {sr:6.2f} +-{ss:.2f}",flush=True)

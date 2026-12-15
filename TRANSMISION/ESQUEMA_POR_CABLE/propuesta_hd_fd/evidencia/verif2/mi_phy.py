"""Cadena propia, independiente de ESQ/phy.py."""
import numpy as np
from gnuradio import gr, fec, blocks
# --- rejilla ---
DC=256
POOL=[k for k in range(26,487) if k not in (252,253,254,255,256,257,259)]
def piloto_idx(off): return POOL[off::8]
def datos_idx(off):
    p=set(piloto_idx(off)); return [k for k in POOL if k not in p]
NSD=[len(datos_idx((n-1)%8)) for n in range(2,22)]
# --- codigo ---
G=[np.array([int(c) for c in format(g,'07b')]) for g in (0o133,0o171)]
def encode(bits):
    b=np.asarray(bits,np.int64); o=np.empty(2*len(b),np.uint8)
    o[0::2]=np.convolve(b,G[0])[:len(b)]&1; o[1::2]=np.convolve(b,G[1])[:len(b)]&1; return o
PAT={"1/2":(1,1),"2/3":(1,1,1,0),"3/4":(1,1,1,0,0,1),"3/4_hoy":(1,1,1,0,1,0),"5/6":(1,1,1,0,0,1,1,0,0,1)}
def mask(n,t): return np.resize(np.array(PAT[t],bool),n)
# --- constelacion ---
NB={"BPSK":1,"QPSK":2,"16QAM":4,"64QAM":6,"256QAM":8}
def pam(m):  # niveles indexados por etiqueta (bits MSB primero), Gray
    M=1<<m; lv=np.zeros(M)
    for pos in range(M): lv[pos^(pos>>1)]=2*pos-M+1
    return lv
class Mod:
    def __init__(s,name):
        s.nb=NB[name]
        if s.nb==1: s.m=1; s.lv=np.array([-1.,1.]); s.nrm=1.; s.ax=1
        else: s.m=s.nb//2; s.lv=pam(s.m); s.nrm=1/np.sqrt(2*((1<<s.nb)-1)/3); s.ax=2
        lab=np.arange(1<<s.m); s.bit=((lab[:,None]>>(s.m-1-np.arange(s.m)))&1)  # [label,j]
    def map(s,bits):
        b=bits.reshape(-1,s.nb).astype(np.int64); w=1<<np.arange(s.m-1,-1,-1)
        if s.ax==1: return s.lv[b@w].astype(complex)
        return (s.lv[b[:,:s.m]@w]+1j*s.lv[b[:,s.m:]@w])*s.nrm
    def llr(s,z,w):  # max-log, >0 -> 1
        comps=[z.real] if s.ax==1 else [z.real,z.imag]; pts=s.lv*s.nrm; out=[]
        for c in comps:
            d=(c[:,None]-pts[None,:])**2
            for j in range(s.m):
                d0=d[:,s.bit[:,j]==0].min(1); d1=d[:,s.bit[:,j]==1].min(1); out.append(w*(d0-d1))
        return np.stack(out,1).reshape(-1)
# --- entrelazador 802.11 (N_COL 16) definido para 400 sc, podado ---
_pc={}
def perm(nsd,nb):
    if (nsd,nb) not in _pc:
        N=400*nb; s=max(nb//2,1); k=np.arange(N)
        i=(N//16)*(k%16)+k//16
        j=s*(i//s)+(i+N-(16*i)//N)%s
        assert sorted(j)==list(range(N))
        _pc[(nsd,nb)]=j[j<nsd*nb]
    return _pc[(nsd,nb)]
def stream_perm(ntot,nb,interleave=True):
    """indice global: posicion de salida de cada bit del stream (por simbolo)."""
    out=np.empty(ntot,np.int64); p=0; si=0
    while p<ntot:
        nsd=NSD[si%20]; n=nsd*nb; j=perm(nsd,nb) if interleave else np.arange(n)
        k=min(n,ntot-p); out[p:p+k]=p+j[:k] if k==n else p+np.arange(k)  # ultimo parcial sin entrelazar
        p+=n; si+=1
    return out
# --- decodificador GNU Radio ---
def cc_decode(soft_list,nbits):
    dec=fec.cc_decoder.make(nbits,7,2,[109,79],0,-1,fec.CC_TERMINATED,False)
    tb=gr.top_block(); a=blocks.vector_source_f(np.concatenate(soft_list).astype(np.float32),False)
    d=fec.extended_decoder(dec,threading=None,ann=None,puncpat='11'); k=blocks.vector_sink_b(); tb.connect(a,d,k); tb.run()
    o=np.array(k.data(),np.uint8); return [o[i*nbits:(i+1)*nbits] for i in range(len(soft_list))]
# --- Viterbi propio (float, max-log, terminado) ---
_ns=np.arange(64); _x=np.arange(2)
_prev=((_ns[:,None]<<1)|_x[None,:])&63; _reg=(_ns[:,None]<<1)|_x[None,:]
def _par(v,g): return np.vectorize(lambda r: bin(r&g).count('1')&1)(v)
_oa=_par(_reg,0o133); _ob=_par(_reg,0o171); _bin=(_ns>>5)
def viterbi(llr_list):
    L=np.stack(llr_list); B,n2=L.shape; T=n2//2
    pm=np.full((B,64),-1e18); pm[:,0]=0; dec=np.empty((T,B,64),np.uint8)
    sa=2*_oa-1; sb=2*_ob-1
    for t in range(T):
        la=L[:,2*t][:,None,None]; lb=L[:,2*t+1][:,None,None]
        cand=pm[:,_prev]+la*sa+lb*sb  # B,64,2
        c=cand.argmax(2); dec[t]=c; pm=np.take_along_axis(cand,c[:,:,None],2)[:,:,0]
    s=np.zeros(B,np.int64); bits=np.empty((B,T),np.uint8)
    for t in range(T-1,-1,-1):
        bits[:,t]=s>>5; x=dec[t,np.arange(B),s]; s=_prev[s,x]
    return bits

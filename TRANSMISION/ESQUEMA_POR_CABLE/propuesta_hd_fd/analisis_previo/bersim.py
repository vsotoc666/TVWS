import sys, random
sys.path.insert(0,'/home/victors/Desktop/VRI/TVWS/TRANSMISION/pruebas/fase1_unitarias/prueba05_fec_roundtrip')
from ccsds_fec import codificar, decodificar, perforar, despuncturar, ber_bits
import numpy as np
rng=np.random.default_rng(1)
P_PROY=(True,True,True,False,True,False); P_STD=(True,True,True,False,False,True)
def run(pat, mode, param, nbytes=400, nfr=40):
    errs=0; tot=0; fe=0
    for _ in range(nfr):
        pl=bytes(rng.integers(0,256,nbytes,dtype=np.uint8))
        c=codificar(pl); n=len(c)
        t=perforar(c,pat) if pat else c
        s=np.array([1.0 if b else -1.0 for b in t])
        if mode=='hard':
            flip=rng.random(len(s))<param; s[flip]*=-1
        else:  # AWGN soft, param = Es/N0 dB per coded bit, scale to ~unit
            sig=np.sqrt(1/(2*10**(param/10)))
            s=s+sig*rng.standard_normal(len(s))*np.sqrt(2)
            s=np.clip(s*0.5,-1.27,1.27)  # scale like a reasonable LLR quantizer
        soft=despuncturar(list(s),n,pat) if pat else list(s)
        d=decodificar(soft,nbytes)
        e=ber_bits(pl,d); errs+=e*nbytes*8; tot+=nbytes*8; fe+= (e>0)
    return errs/tot, fe/nfr
for p in (0.01,0.02):
    print("hard p=%.2f"%p, "proy 3/4 BER=%.2e PER=%.2f"%run(P_PROY,'hard',p), "| std 3/4 BER=%.2e PER=%.2f"%run(P_STD,'hard',p))
for esn0 in (2.0,3.0,4.0):
    print("soft Es/N0=%.1f dB"%esn0, "proy BER=%.2e PER=%.2f"%run(P_PROY,'soft',esn0), "| std BER=%.2e PER=%.2f"%run(P_STD,'soft',esn0))

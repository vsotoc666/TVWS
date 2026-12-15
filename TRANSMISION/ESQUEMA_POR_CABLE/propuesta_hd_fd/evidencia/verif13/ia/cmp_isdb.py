import os
os.environ["OMP_NUM_THREADS"]="1"
import sys, numpy as np
sys.path.insert(0,"/home/victors/Desktop/VRI/TVWS/IA"); sys.path.insert(0,"/tmp/claude-1000/s/890697729072/scratchpad/verif12/det"); sys.path.insert(0,".")
import nucleo as Nu, g12, gv13 as G
from inferencia import ChannelClassifier
cl={m:ChannelClassifier(f"/home/victors/Desktop/VRI/TVWS/IA/{m}/spectral_sense.onnx") for m in ("modelos_v3","modelos_v3b_ens")}
N=int(4.17e-3*G.FS); g0=np.random.default_rng(1); piso=np.mean([Nu.calcular_psd(G.ruido(N,g0)) for _ in range(40)],0)
fLO=Nu.centro_canal_mhz(30)-12; cX=Nu.canal_en_frecuencia(fLO)
for gen in ("mio","g12"):
  for lf in (30,60,70):
    cnt={m:0 for m in cl}
    for i in range(30):
        g=np.random.default_rng(500+i)
        x=G.ruido(N,g)
        x+= G.fuga(N,g,lf,-6.43e6) if gen=="mio" else g12.tono(N,g,lf,-6.43e6,0.5)
        x+= G.isdb_tb(N,g,G.p_snr(-8)) if gen=="mio" else g12.isdb(N,g,g12.pw(-8),3,1/8)
        rel=Nu.iq_a_psd_rel_db(x,piso)
        for m in cl: cnt[m]+= cl[m].classify_entrada(Nu.escalar_entrada(rel),fLO)["canales"][cX]["prob_ocupado"]<0.2
    print(gen,lf,cnt,flush=True)

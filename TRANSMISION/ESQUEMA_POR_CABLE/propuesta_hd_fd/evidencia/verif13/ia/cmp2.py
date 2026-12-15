import os
os.environ["OMP_NUM_THREADS"]="1"
import sys, numpy as np
sys.path.insert(0,"/home/victors/Desktop/VRI/TVWS/IA"); sys.path.insert(0,"/tmp/claude-1000/s/890697729072/scratchpad/verif12/det"); sys.path.insert(0,".")
import nucleo as Nu, g12, gv13 as G
from inferencia import ChannelClassifier
cl={m:ChannelClassifier(f"/home/victors/Desktop/VRI/TVWS/IA/{m}/spectral_sense.onnx") for m in ("modelos_v3","modelos_v3b_ens")}
N=int(4.17e-3*G.FS); g0=np.random.default_rng(1); piso=np.mean([Nu.calcular_psd(G.ruido(N,g0)) for _ in range(40)],0)
fLO=Nu.centro_canal_mhz(30)-12; cX=Nu.canal_en_frecuencia(fLO)
for tg,ig in (("mio","g12"),("g12","mio")):
    cnt={m:0 for m in cl}; pv=[]
    for i in range(30):
        g=np.random.default_rng(900+i)
        x=G.ruido(N,g)
        x+= G.fuga(N,g,70,-6.43e6) if tg=="mio" else g12.tono(N,g,70,-6.43e6,0.5)
        x+= G.isdb_tb(N,g,G.p_snr(-8)) if ig=="mio" else g12.isdb(N,g,g12.pw(-8),3,1/8)
        rel=Nu.iq_a_psd_rel_db(x,piso)
        for m in cl: cnt[m]+= cl[m].classify_entrada(Nu.escalar_entrada(rel),fLO)["canales"][cX]["prob_ocupado"]<0.2
        pv.append(rel)
    pv=np.mean(pv,0); fb=Nu.frecuencias_bins_mhz()
    print("tono",tg,"isdb",ig,cnt, "rel en X(-2.5..2.5) media %.2f"%pv[np.abs(fb)<2.5].mean(), "rel a -3.5 %.1f"%pv[np.argmin(abs(fb+3.0))],flush=True)

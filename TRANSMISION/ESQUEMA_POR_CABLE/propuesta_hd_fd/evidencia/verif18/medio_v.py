"""§30 punto 2: salto de ganancia persistente de la SI A MITAD DE INTERVALO (trama 34, sin VS1). Dos cotas de Hsi:
fija (no se re-estima hasta la VS1 siguiente) y nueva (ventana de 1 a 20 tramas tras el salto, regimen que queda despues)."""
import sys,os,numpy as np
B="/tmp/claude-1000/s/890697729072/scratchpad/esquema"; sys.path[:0]=[B+"/ia17",B,"/home/victors/Desktop/VRI/TVWS"]
import sim17 as S
lado,sir,hg,caso=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]),sys.argv[4]; F=62
S.SI_CFO_HZ=3.;S.RHO_CPE=True;S.RAMPA=True;S.SOLO_ON=True;S.CPE_T=True;S.FORZAR_MODO="cpe_simbolo";S.T_ON=None;S.TX_OFF_INT=None
S.SALTO_H=(hg,0) if hg else None; S.SALTO_LEAK_DB=hg
S.REEST_H,S.CRECIENTE,S.REEST_TONO=(20,True,True) if caso=="nueva" else (0,False,False)
L=lambda v:10*np.log10(np.mean(10**(np.array(v)/10)))
ok=n=0;racha=[];ex=[];D0=[];D1=[];C0=[];C1=[]
for s in range(16):
    rng=np.random.default_rng([918273,s,lado=="gw",int(sir)+100,int(10*hg)+500]); S.SALTO_F=34
    S.correr(sir,lado=lado,F=F,M=20,rng=rng,words=S.palabras(lado,F,rng),deshab=False,seguir_dc=True,dc_est="hib")
    I=S.INFO; fa=set(f for f in I["fallos_f"] if 35<=f<F); c={f:v for f,v in I["ctl_por_trama"].items()}
    n+=F-35; ok+=F-35-len(fa); m=r=0
    for f in range(35,F): r=r+1 if f in fa else 0; m=max(m,r)
    racha.append(m); R=I["res_pil"]; ex.append(L([R[f] for f in range(54,60) if f in R])-L([R[f] for f in range(22,33) if f in R]))
    d=I["dat_por_trama"]; g=lambda q,a,b:np.mean([q[f] for f in range(a,b) if f in q])
    D0.append(g(d,22,33));D1.append(g(d,54,60));C0.append(g(c,22,33));C1.append(g(c,54,60))
print(f"{lado} SIR {sir:+.0f} salto {hg:+.0f} dB Hsi {caso:5s} | control ok {ok}/{n}, racha max de fallos {max(racha)} de {F-35} | exceso de residuo {np.mean(ex):+.1f} [{max(ex):+.1f}] | datos {np.mean(D0):.1f} -> {np.mean(D1):.1f} dB | control {np.mean(C0):.1f} -> {np.mean(C1):.1f} dB",flush=True)

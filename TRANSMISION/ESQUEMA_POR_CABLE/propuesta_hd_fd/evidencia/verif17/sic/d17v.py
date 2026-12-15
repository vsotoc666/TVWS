"""verif17: driver propio sobre sim17.py (semillas base 91717). uso: d17v.py lado sir cfo n [hg= ldb= rh= crec= cpet= modo= geom= F=]
Guarda por semilla: SINR datos, control y residuo en pilotos por trama, y fallos de control."""
import sys, os, json, numpy as np
B="/tmp/claude-1000/s/890697729072/scratchpad/esquema"
sys.path[:0]=[B+"/ia17",B,"/home/victors/Desktop/VRI/TVWS"]
import sim17 as S
lado,sir,cfo,n=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]),int(sys.argv[4])
o=dict(hg=0.,ldb=0.,rh=20,crec=1,cpet=1,modo="cpe_simbolo",geom="vs1",F=62); o.update({k:type(o[k])(float(v)) if not isinstance(o[k],str) else v for k,v in (a.split("=") for a in sys.argv[5:])})
P=S.P_S; FS=6.144e6; j=30
S.SI_CFO_HZ=cfo; S.REEST_TONO=True; S.RHO_CPE=True; S.RAMPA=True; S.SOLO_ON=True; S.CPE_T=bool(o["cpet"])
vs1=o["geom"]=="vs1"
S.REEST_H=o["rh"] if vs1 else 0; S.CRECIENTE=bool(o["crec"]) and vs1
S.SALTO_H=(o["hg"],0) if o["hg"] else None
if vs1:
    propias,des=(range(j+1,j+5),range(j,j+4)) if lado=="cli" else (range(j,j+4),range(j+1,j+5))
    a=(j+1)*P+6400+int(1e-4*FS); b=(j+4)*P-int(3e-4*FS); S.TX_OFF_INT=(a,b); S.T_ON=b
else: propias=des=()
for m in o["modo"].split(","):
    S.FORZAR_MODO=m; L=[]
    for s in range(n):
        r=np.random.default_rng([91717,s,lado=="cli",int(sir)+50,int(cfo),int(10*o["hg"])+200,int(10*o["ldb"])+200])
        S.SALTO_F=None
        if vs1: S.SALTO_F=j+4; S.SALTO_THETA=r.uniform(0,2*np.pi); S.SALTO_LEAK_DB=o["ldb"]; S.SALTO_LEAK_PHI=r.uniform(0,2*np.pi)
        q=S.correr(sir,lado=lado,F=o["F"],M=20,rng=r,words=S.palabras(lado,o["F"],r),omitidas=propias,omit_des=des,deshab=False,seguir_dc=True,dc_est="hib")
        I=S.INFO; g=lambda k:{int(f):round(float(v),2) for f,v in I[k].items()}
        L.append(dict(dat=g("dat_por_trama"),ctl=g("ctl_por_trama"),res=g("res_pil"),falls=[int(f) for f in I["fallos_f"]],falsas=int(I["falsas"])))
    print(json.dumps(dict(lado=lado,sir=sir,cfo=cfo,n=n,modo=m,o=o,r=L)),flush=True)

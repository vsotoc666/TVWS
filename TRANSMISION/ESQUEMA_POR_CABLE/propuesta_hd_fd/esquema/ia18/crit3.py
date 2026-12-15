import sys,os; os.chdir(sys.path[0]+"/../ia17"); sys.argv=["x"]
src=open("hist17.py").read().split("rng = np.random")[0]; exec(src)
rng=np.random.default_rng(1801); print("perdida maxima contra 'apagada' (dB), media movil de K VS1, 2 dB de histeresis, 3000 VS1 x 2 estados iniciales por punto")
for lado in("gw","cli"):
    res={}
    for k in sorted(W):
        if k[0]!=lado or not 22<=k[2]<=30: continue
        for m0 in("cpe_simbolo","off"):
            m=m0; p=[]
            for _ in range(3000):
                j=rng.integers(len(W[k]["off"])); p.append(max(0,D[k]["off"][j]-D[k][m][j])if 1 else 0); d=W[k]["cpe_simbolo"][j]-W[k]["off"][j]
                if m!="off" and d<=-2: m="off"
                elif m=="off" and d>=2: m="cpe_simbolo"
            p=np.array([x for x in p])
            for K in(1,2,4,8):
                a=np.convolve(p,np.ones(K)/K,"valid").max(); res.setdefault((k[2],K),[]).append(a)
    for s in range(22,31):
        if (s,1) in res: print(lado,f"+{s}",{K:round(max(res[(s,K)]),2) for K in(1,2,4,8)})

from base14v import *
g = np.random.default_rng(5151); N = G.N_VS1
bandas = [(0.2,0.3),(0.3,0.5),(0.5,0.7),(0.7,1.0),(1.0,1.5),(1.5,2.8)]
for m in ("plld","plld2"):
    print(f"{m}: fase rms {np.rad2deg(G.MODELOS[m](N,g).std()):.3f} deg")
    for L in (30, 35, 40, 45, 50, 60):
        r = np.mean([Nu.calcular_psd(G.ruido(N,g)+G.fuga(N,g,L,m)) for _ in range(20)],axis=0)-PISO
        print(f"  {L} dB: " + "  ".join(f"{a}-{b}: {np.mean(r[(np.abs(FB)>a)&(np.abs(FB)<=b)]):+6.2f}" for a,b in bandas))

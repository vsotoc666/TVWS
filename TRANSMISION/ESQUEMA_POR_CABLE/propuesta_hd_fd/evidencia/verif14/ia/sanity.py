from base14v import *
g = np.random.default_rng(5150)
N = G.N_VS1
for m in G.MODELOS:
    ph = G.MODELOS[m](N, g); print(f"{m}: fase rms {np.rad2deg(ph.std()):.3f} deg")
print("huella de la fuga de 45 dB (dB sobre piso, media de 20), por |f|:")
bandas = [(0.2,0.3),(0.3,0.5),(0.5,0.7),(0.7,1.0),(1.0,1.5),(1.5,2.8)]
for m in G.MODELOS:
    for L in (45, 60):
        r = np.mean([Nu.calcular_psd(G.ruido(N,g)+G.fuga(N,g,L,m)) for _ in range(20)],axis=0)-PISO
        print(f"  {m:8s} {L} dB: " + "  ".join(f"{a}-{b}: {np.mean(r[(np.abs(FB)>a)&(np.abs(FB)<=b)]):+6.2f}" for a,b in bandas))
for L in (30,45,60):
    for m in ("w2","pll"):
        e=[L_DC(G.ruido(N,g)+G.fuga(N,g,L,m)) for _ in range(20)]
        print(f"L_DC fuga {L} {m}: {np.mean(e):.2f} [{min(e):.2f},{max(e):.2f}]")
for s in (10, 30, 50, 55, 60, 61, 62, 65, 70):
    e=[L_DC(G.ruido(N,g)+G.isdb(N,g,s)) for _ in range(10)]
    print(f"ISDB {s:+d} dB sin fuga: L_DC {np.mean(e):.2f} [{min(e):.2f},{max(e):.2f}]")
for s in (30, 50, 60, 70):
    e=[L_DC(G.ruido(N,g)+G.ntsc(N,g,s)) for _ in range(10)]
    print(f"NTSC {s:+d} dB sin fuga: L_DC {np.mean(e):.2f}")
for s in (40, 46):
    e=[L_DC(G.ruido(N,g)+G.isdb(N,g,s)+G.fuga(N,g,30,'w2')) for _ in range(10)]
    print(f"fuga 30 + ISDB {s}: L_DC {np.mean(e):.2f} [{min(e):.2f},{max(e):.2f}]")

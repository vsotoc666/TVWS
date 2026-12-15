"""Cuentas propias v3: rejilla 454, capacidades exactas con perforado, modelo SINR, gate, margenes, ciclos."""
import numpy as np, math
FS=6.144e6; DC=256
ctrl_dl=[254,255,257]; ctrl_ul=[252,253,259]
pool=[k for k in range(26,487) if k not in ctrl_dl+ctrl_ul+[DC]]
print("pool",len(pool))
def ndat(n): off=(n-1)%8; return len(pool)-len(pool[off::8])
print("datos por offset", [len(pool)-len(pool[o::8]) for o in range(8)])
for nom,N,L,ciclo in (("banco",22,576,26496),("campo",20,640,26460)):
    sc=sum(ndat(n) for n in range(2,N)); print(f"{nom}: sc datos/slot {sc}, n=1 {ndat(1)}, slot {N*L} m = {N*L/FS*1e3:.4f} ms, ciclo {ciclo} = {ciclo/FS*1e3:.9f} ms, guarda {(ciclo-2*N*L)/2:.0f} m")
print("4.307ms en muestras", 4.307e-3*FS, "dif 26496", 26496-4.307e-3*FS, " 26460 mod 576", 26460%576)
print("VS1 HD banco", (2*22*576+3*576)/FS*1e3, "campo", (2*12800+3*430)/FS*1e3, " req", 76800/18.432e6*1e3)
# perforado exacto
PAT={"1/2":(1,1),"2/3":(1,1,1,0),"3/4":(1,1,1,0,0,1),"5/6":(1,1,1,0,0,1,1,0,0,1)}
MCS=[(1,"1/2"),(2,"1/2"),(2,"3/4"),(4,"1/2"),(4,"3/4"),(6,"2/3"),(6,"3/4"),(6,"5/6"),(8,"3/4"),(8,"5/6")]
def coded(ninfo,r):  # bits codificados de un frame terminado
    m=2*(ninfo+6); p=PAT[r]; return sum(p[i%len(p)] for i in range(m))
def maxpay(avail,r,nf):
    # nf frames iguales; max payload total en bytes (sin cabecera MAC 5 B), cada frame <=2047 B total
    best=0
    lo,hi=0,2042
    while lo<hi:
        mid=(lo+hi+1)//2
        if nf*coded(8*(mid+5),r)<=avail: lo=mid
        else: hi=mid-1
    return lo*nf, lo
for nom,N in (("banco",22),("campo",20)):
    sc=sum(ndat(n) for n in range(2,N))
    print(f"== {nom}")
    for m,(b,r) in enumerate(MCS):
        av=sc*b
        res=[(nf,)+maxpay(av,r,nf) for nf in (1,2,3,4)]
        # con frames no iguales el total puede ser algo mayor; aproximar con iguales
        nf1=res[0]
        best=max(res,key=lambda t:t[1])
        frag=math.ceil(1500/nf1[2]) if nf1[2]<1500 else 1
        frag2042=math.ceil(2042/nf1[2]) if nf1[2]<2042 else 1
        print(f"MCS{m}: 1 frame max payload {nf1[2]} B -> frag1500 {frag}, frag2042 {frag2042}; mejor total {best[1]} B en {best[0]} frames; Mbit/s HD {best[1]*8/({'banco':26496,'campo':26460}[nom]/FS)/1e6:.3f}")
# SINR modelo
def sinr(snr,sir,P=33.8,G=39.5): return -10*np.log10(10**(-snr/10)+10**(-P/10)+10**(-(sir+G)/10))
print("modelo SNR39:",[(s,round(sinr(39,s),2)) for s in (0,-10,-20,-30)], " sin SI", round(sinr(39,200),2))
print("P desde SNR60/SIR0->32.8:", -10*np.log10(10**(-3.28)-10**(-6)-10**(-3.95)))
us={0:1.3,4:13.2,7:20.1,8:24.0,9:25.6}
for snr in (39,28.07):
    for m,u in us.items():
        need=10**(-(u+3)/10)-10**(-snr/10)-10**(-3.38)
        print(f"gate SNR {snr} MCS{m}:", "no alcanzable" if need<=0 else round(-10*np.log10(need)-39.5,2))
for fl,lab in ((None,"ninguno"),(37.9,"37.9"),(33.8,"33.8")):
    e=28.07 if fl is None else -10*np.log10(10**(-2.807)+10**(-fl/10))
    print(f"piso {lab}: SNRef {e:.2f}; margenes MCS7/8/9 {e-20.1:.2f} {e-24.0:.2f} {e-25.6:.2f}")
print("piso TX-40/RX-42 combinado", -10*np.log10(1e-4+10**-4.2))
for c in (4.3125,4.306640625):
    print(c, "t_hop255",255*c,"A20",20*c,"D1x4",4*c,"T12",12*c,"VIDA64",64*c,"VS1 35",35*c,"evac250/c",250/c, "dif%", (c/4.307-1)*100)
print("bug: frames 1500B tasa1/2:", 2**23/(2*(8*1505+6)), " MCS0 HD banco s:", 2**23/7944*26496/FS, " campo s:", 2**23/7150*26460/FS)
print("FD MCS9 bits/trama", 7944*8*5/6, "Mbit/s", 7944*8*5/6/(23*576/FS)/1e6)
print("cabecera: 2*172+53 =",2*172+53, " 80+6 *2 =",(80+6)*2)
print("hueco DL k fin -> UL k+1 inicio campo (muestras)", 26460+430, (26460+430)/FS*1e3, " banco", (26496+576)/FS*1e3)
print("FD UL k tras DL k: fin cab DL (sim 2) -> UL k (sim 11):", 9*576/FS*1e3, " UL k+1 (sim 34):", 32*576/FS*1e3)

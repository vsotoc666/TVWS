import numpy as np
fs=6.144e6; Ls=576; Ts=Ls/fs
print(f"simbolo {Ts*1e6:.2f} us; slot 22 -> {22*Ls} muestras {22*Ts*1e3:.4f} ms; ciclo 46 -> {46*Ls} = {46*Ts*1e3:.4f} ms; trama FD 23 -> {23*Ts*1e3:.5f} ms; UL desfase 11 -> {11*Ls} muestras")
c=4.307e-3*fs; print(f"4.307 ms = {c:.1f} muestras = {c/Ls:.3f} simbolos; 46*576 - eso = {46*Ls-c:.1f} muestras ({(46*Ls-c)/fs*1e6:.2f} us)")
c2=(2*20*640+2*70e-6*fs); print(f"ciclo actual (CP128, 2x20x640 + 2x70us) = {c2:.0f} muestras = {c2/fs*1e3:.4f} ms; mod 576 = {c2%576:.0f}")
print(f"MUESTRAS_VS1 76800/18.432e6 = {76800/18.432e6*1e3:.4f} ms = {76800/18.432e6/Ts:.2f} simbolos")
# VS1 FD: DL k en [23k,23k+22); UL k en [23k+11,23k+33); UL k+1 requiere DL k
def gap(m, conv):
    act=[]
    for k in range(-3,m+6):
        dl = not (1<=k<=m)
        if dl: act.append((23*k,23*k+22))
        need = k-1 if conv=="UL k+1 tras DL k" else k
        if not (1<=need<=m): act.append((23*k+11,23*k+33))
    act.sort(); g=0
    for (a,b),(c,d) in zip(act,act[1:]): g=max(g,c-max(b,0)) if c>b else g
    # gap maximo entre fin de actividad y siguiente inicio
    ends=[]; mx=0; cur=act[0][1]
    for a,b in act[1:]:
        if a>cur: mx=max(mx,a-cur)
        cur=max(cur,b)
    return mx
for conv in ("UL k+1 tras DL k","UL k tras DL k"):
    print(conv, {m:(gap(m,conv), round(gap(m,conv)*Ts*1e3,3)) for m in (2,3,4)})
# HD VS1 (1 ciclo omitido): DL [0,22) guard UL [23,45) guard
print(f"HD VS1 1 ciclo: silencio 47 simbolos = {47*Ts*1e3:.3f} ms")
# capacidad y throughput
MCS=[(1,.5),(2,.5),(2,.75),(4,.5),(4,.75),(6,2/3),(6,.75),(6,5/6),(8,.75),(8,5/6)]
SC=7944
print("MCS bits/slot  B_MAC(nf)  HD  FD  maxL/frame")
for m,(nb,r) in enumerate(MCS):
    cap=SC*nb*r
    for nf in range(1,5):
        disp=(cap-6*nf)/8-5*nf
        if disp/nf<=2042 or nf==4: break
    bm=int(disp)
    print(f"{m} {cap:7.0f} {bm:5d}({nf})  {bm*8/(46*Ts)/1e6:5.2f}  {bm*8/(23*Ts)/1e6:5.2f}  frame MAC {bm/nf+5:.0f} B")
print("max carga 4x2047 =",4*2047,"B")
# HARQ
Ta=35
def harq_hd():
    # DL k: [0,22); UL k: [23,45); ciclo 46
    j=next(j for j in range(5) if 46*j+23-22>=Ta); hdr=46*j+23+2
    m=next(m for m in range(1,9) if 46*m-hdr>=Ta); return j,m
print("HD: ACK en UL k+%d, RTX en DL k+%d -> RTT %.4f ms"%(*harq_hd(),harq_hd()[1]*46*Ts*1e3))
j=next(j for j in range(9) if 23*j+11-22>=Ta); hdr=23*j+11+2; m=next(m for m in range(1,12) if 23*m-hdr>=Ta)
print(f"FD: ACK en UL k+{j}, RTX en DL k+{m} -> RTT {m*23*Ts*1e3:.3f} ms")
u10={0:0.76,4:12.74,7:19.57,9:25.06}
for m,v in u10.items(): print(f"gate MCS{m}: SIR_in >= {v+0.5-39.5+3:.2f} dB")
print("OLLA equilibrio p =", 0.056/(0.5+0.056), "; d_down para 10% =",0.5*0.1/0.9)
C=46*Ts*1e3; print(f"ciclo {C:.4f}: VS1 35 ciclos {35*C:.1f} ms; A x20 {20*C:.2f} ms; timeout 12 {12*C:.2f} ms; t_hop 255 {255*C:.1f} ms; evac 150+20c+4.3+10 = {35*C+20*C+C+10:.0f} ms")
print("cabecera v2 bits:",4+3+4*11+4+3+4+2+16,"; codificados",(80+6)*2,"; x2",(80+6)*4,"de 397")

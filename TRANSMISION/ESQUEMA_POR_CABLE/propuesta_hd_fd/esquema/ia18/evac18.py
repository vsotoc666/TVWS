"""Tabla unica de evacuacion (v16, §30). evac = 70P + kP + 20 ciclos + 10 ms; k = DL par del 1.er Formato A.
Captura lo mas tarde posible. Barre L_p y busca el limite de cada fila para su k y para quedar < 300 ms."""
FS=6144.0; P=13230; C=2*P; CAP=4.17*FS; M=0.1*FS; ms=lambda s:s/FS
def filas(LP):
    L=LP*FS; par=lambda t,d=0: next(k for k in range(d,300,2) if k*P>=t-1e-6)
    ev=lambda k: ms((70+k)*P+20*C)+10; R={}
    R["1 nominal FD N=4 / HD"]=par(4*P-M+L)
    for e in (1,2): R[f"{e+1} FD N=4, confirmacion, extra {e}"]=par((par(4*P-M+L)+4)*P+6400+1.048*FS+M+e*CAP+L)
    for e in (1,2): R[f"4 HD, confirmacion, extra {e}"]=par((par(4*P-M+L)-1)*P+12800+4.313*FS+M+e*CAP+L)
    for s in (8,10,12): R[f"5 N=4, extension con exito hasta j+{s}"]=par(s*P-M+L)
    R["6 N=4, extension sin exito, D1 directo"]=par(12*P-M+L)
    R["8 N=6, nominal"]=par(6*P-M+L)
    for e in (1,2): R[f"9 N=6, confirmacion, extra {e}"]=par((par(6*P-M+L)+4)*P+6400+5.355*FS+M+e*CAP+L)
    for s in (10,12,14): R[f"10 N=6, extension con exito hasta j+{s}"]=par(s*P-M+L)
    R["11 N=6, extension sin exito, D1 directo"]=par(14*P-M+L)
    R["(retirada) N=4, VS1 HD en j+18"]=par(22*P-M+L)
    out={k:(v,ev(v)) for k,v in R.items()}
    out["7 R11-4, 8 ciclos"]=(None,ev(par(4*P-M+L))+ms(8*C)); out["12 balizas"]=(None,ms(70*P+4*P)+LP)
    return out
if __name__=="__main__":
    base=filas(4.40)
    grid=[4.0+i*1e-3 for i in range(0,14000)]
    lk,l3={},{}
    for L in grid:
        for n,(k,v) in filas(L).items():
            if v<=base[n][1]+1e-6 and lk.get(n,L-1e-3)>=L-2e-3: lk[n]=L
            if v<300 and l3.get(n,L-1e-3)>=L-2e-3: l3[n]=L
    print("fila | DL | evacuacion (L_p=4.40) | L_p max sin cambiar de DL | L_p max con < 300 ms")
    for n in sorted(base,key=lambda x:(x[0]=="(",int(x.split()[0]) if x[0]!="(" else 0)): print(f"{n:44s} j+{base[n][0]} {base[n][1]:7.2f} | {lk[n]:.3f} | {l3[n]:.3f}")
    act=[n for n in base if n[0]!="("]
    print("peor de la tabla:",max((base[n][1],n) for n in act)); print("peor con L_p 4.41:",max((filas(4.41)[n][1],n) for n in act))
    print("L_p max para toda la tabla < 300 ms:",min((l3[n],n) for n in act), "| solo N=4 y HD:",min((l3[n],n) for n in act if "N=6" not in n))

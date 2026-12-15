"""verif17: evacuacion, recalculo propio en muestras (6.144 MSPS). Construye silencio -> captura lo mas tarde posible -> +L_p -> DL par."""
import sys
FS=6144.; P=13230; G=430; SL=12800; CAP=4.17*FS; M=.1*FS
def filas(LP,per=70,hop=20):
    L=LP*FS; ev=lambda k:((per+k)*P+hop*2*P)/FS+10
    par=lambda t:next(k for k in range(0,200,2) if k*P>=t-1e-6)
    R={}
    f=lambda n,k:R.__setitem__(n,(k,ev(k)))
    for N in(4,6):
        k0=par(N*P-M+L); f(f"N={N} nominal",k0)
        Toff=(1.048 if N==4 else 5.355)*FS
        for e in(1,2):
            # ultimo UL: regla de respaldo, N_conf=4 tramas DL omitidas desde k0; el UL k0+3 termina en (k0+4)P+6400
            ini=(k0+4)*P+6400+Toff+M; f(f"N={N} confirmacion extra {e}",par(ini+e*CAP+L))
        for s in range(N+4,N+9,2): f(f"N={N} extension ok hasta j+{s}",par(s*P-M+L))
    f("HD nominal",par(4*P-M+L))
    k0=par(4*P-M+L)
    for e in(1,2): f(f"HD confirmacion extra {e}",par(5*P+SL+4.313*FS+M+e*CAP+L))
    f("N=4 extension sin exito, VS1 HD j+18",par(22*P-M+L))
    f("N=4 extension sin exito, D1 directo (como N=6)",par(12*P-M+L))
    f("N=6 extension sin exito, D1 directo",par(14*P-M+L)); f("N=6 ext. sin exito con VS1 HD",par(24*P-M+L))
    R["R11-4 (8 ciclos)"]=(None,ev(par(4*P-M+L))+16*P/FS)
    R["balizas"]=(None,(per*P+4*P)/FS-.0+LP)
    return R
for a in((4.40,),(4.4066,),(4.407,),(4.41,),(8.70,),(4.41,68),(8.70,68),(4.41,70,19)):
    print("== L_p, periodo VS1, pre-anuncio:",a)
    for n,(k,v) in filas(*a).items(): print(f"  {n:48s} k={k} {v:7.2f} {'> 300' if v>300 else ''}")
print("holgura exacta (ms):",(2*P+M)/FS)
print("timeout maximo en HD = 12 ciclos + VS1 (2) + D0 de d ciclos, + T_off 4.313:")
for d in(0,1,2,3,4,8,16): print("  d",d,round((14+d)*2*P/FS+4.313,1),"ms")

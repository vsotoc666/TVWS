"""verif18: evacuacion en milisegundos exactos (fracciones), propio. Primario aparece justo despues de empezar la VS1 previa (70 tramas antes)."""
from fractions import Fraction as F
P=F(13230,6144); S=F(12800,6144); CAP=F(417,100); M=F(1,10)
def dl(t):            # 1.er DL par con inicio >= t
    k=0
    while k*P<t: k+=2
    return k
def ev(k): return float(70*P+k*P+40*P+10)
def tab(L):
    L=F(str(L)); R={}
    n4=dl(4*P-M+L); n6=dl(6*P-M+L); R['1']=ev(n4); R['8']=ev(n6)
    # extras: el Cliente sigue con UL hasta 4 tramas DL tras la ultima cabecera (N_conf): ultimo UL k0+3 (termina (k0+3.5)P+S)
    def ext(k0,toff,e): return dl((k0+3)*P+P/2+S+toff+M+e*CAP+L)
    def ext2(k0,toff,e): return dl((k0+4)*P+F(6400,6144)+toff+M+e*CAP+L)
    for e in(1,2):
        R[f'{1+e}']=ev(ext2(n4,F(1048,1000),e)); R[f'9.{e}']=ev(ext2(n6,F(5355,1000),e))
        # HD: DL j+4 sale, UL j+5 termina en 5P+S
        R[f'4.{e}']=ev(dl(5*P+S+F(4313,1000)+M+e*CAP+L))
    for s in(8,10,12): R[f'5.{s}']=ev(dl(s*P-M+L))
    R['6']=ev(dl(12*P-M+L)); R['11']=ev(dl(14*P-M+L))
    for s in(10,12,14): R[f'10.{s}']=ev(dl(s*P-M+L))
    R['7']=ev(n4)+float(16*P); R['12']=float(74*P+L)
    return R
for L in (4.40,4.4066,4.41,6.69,6.70,8.71,8.72):
    t=tab(L); n4={k:v for k,v in t.items() if k.split('.')[0] not in('8','9','10','11')}
    print(L,{k:round(v,1) for k,v in t.items()} if L in(4.40,4.41) else '', 'max todo',round(max(t.values()),2),'max N4/HD',round(max(n4.values()),2))
print('excl HD (14+d)C+Toff:',{d:round(float((14+d)*2*P)+4.313,1) for d in(0,1,2,3,4,8,16)},'FD:',round(float(24*P)+1.048,1),round(float(28*P)+1.048,1),round(float(32*P)+1.048,1),round(float(30*P)+5.355,1))
tc=max(4.313+3.6,float(10*P+S)+.1+4.313-20)+4.17+4.4+20
print('t_c',tc,'D_F36',38*tc+23.6,'D_F38',40*tc+23.6,'vuelta',36*tc,'D_C',[max(600,(n+2)*tc+23.6) for n in(9,13,17,29)],'canales',len([*range(14,37),*range(38,51)]))

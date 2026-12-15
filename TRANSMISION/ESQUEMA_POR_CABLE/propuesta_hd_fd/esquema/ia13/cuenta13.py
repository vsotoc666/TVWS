"""Cuenta de k (|k|<=37, k!=0) en que el canal X queda sin decidir por la regla de R12-1:
una posicion de emision propia (f_A + m*18.432 MHz) tapada +-3.2 MHz se solapa con la ventana de decision de X (+-2.8 MHz).
La posicion relativa a X no depende del LO de RX (R10-3), asi que vale para todas las geometrias."""
import numpy as np
FS=18.432; W=2.8; G=3.2
def d(k):
    x=6.0*k; return ((x+FS/2)%FS)-FS/2
tot=[]; 
for k in [k for k in range(-37,38) if k!=0]:
    dd=d(k)
    if abs(k)==1: continue  # A directo, adyacente: d=6.0 exacto, no solapa
    if abs(dd)<W+G-1e-9: tot.append((k,round(dd,3)))
print("solapan (sin decidir hasta MT-09):",len(tot),"de 74")
print(sorted(set(abs(k) for k,_ in tot)))
for k in range(2,13): print(k, round(d(k),3), "solapa" if abs(d(k))<6.0 else "-", "solape MHz", round(max(0,6.0-abs(d(k))),3))
# alias dentro de la ventana de X (tramo del alias dentro de +-2.8): conteo v11
v11=[k for k in range(-37,38) if k not in (0,1,-1) and abs(d(k))<2.8+0.192*1.5]
print("v11 aprox:",len(v11))

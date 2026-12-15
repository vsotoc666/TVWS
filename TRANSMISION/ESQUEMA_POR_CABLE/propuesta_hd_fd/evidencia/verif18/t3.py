"""T3/T4 con canal comun audible, y TTR_G maximo (tr_v2)."""
import numpy as np, tr_v2 as T
for nom,q in (('T3 no oye+arr',dict(esc='noOye',arr=1)),('T4 LG13',dict(esc='noOye',arr=1,nver=3)),('T4 LG17',dict(esc='noOye',arr=1,nver=4)),('T4 LG29',dict(esc='noOye',arr=1,nver=7))):
    K=[]; o=T.corrida
    def f(k): K.append(k); return o(k)
    T.corrida=f; c=[];s=[]; r=np.random.default_rng([555,len(nom),q.get('nver',2)])
    for _ in range(4000):
        n=len(K); z=T.caso(r,**q)
        if z is None: continue
        k=K[-1]; (c if (k.libre-k.sordo)&set(k.TCL+[14])&set(k.LG) else s).append(z[0])
    T.corrida=o; print(nom,'comun',len(c),'max',round(max(c)),'| sin comun',len(s),'max',round(max(s)) if s else '')

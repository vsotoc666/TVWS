"""FIFO de ACK pendientes (ESPEC v3 §6.3). Cada portador existente lleva el ACK pendiente mas viejo
cuyo portador nominal <= actual; ACK_ref = actual - nominal (oportunidades = indices de slot de la direccion portadora).
NACK espurio si actual - nominal > D_max sin haberse enviado."""
def sim(nombre, on_d, on_p, d, dmax, rango, extra=""):
    pend=[]; maxref=0; espurios=[]; envios=[]
    for c in rango:
        for k in rango:   # agregar slots de datos cuyo nominal es c
            if on_d(k) and k+d==c: pend.append((c,k))
        pend.sort()
        # vencidos
        for nom,k in list(pend):
            if c-nom>dmax: espurios.append(k); pend.remove((nom,k))
        if on_p(c) and pend:
            nom,k=pend.pop(0); ref=c-nom; maxref=max(maxref,ref)
            if ref>0: envios.append((c,k,ref))
    print(f"{nombre} {extra}: diferidos (portador,slot datos,ACK_ref) {envios} | max ACK_ref {maxref} | NACK espurios {espurios} | pendientes al final {len(pend)}")
K=10
sim("HD DL->ACK UL",lambda k:k!=K,lambda k:k!=K,1,2,range(0,20))
sim("HD UL->ACK DL",lambda k:k!=K,lambda k:k!=K,2,2,range(0,20))
# VS1 + salto/D0 adyacente: dos ciclos omitidos seguidos
sim("HD UL->ACK DL",lambda k:k not in (K,K+1),lambda k:k not in (K,K+1),2,2,range(0,20),"2 ciclos omitidos")
sim("HD UL->ACK DL",lambda k:k not in (K,K+2),lambda k:k not in (K,K+2),2,2,range(0,20),"omisiones K y K+2")
sim("HD DL->ACK UL",lambda k:k not in (K,K+1),lambda k:k not in (K,K+1),1,2,range(0,20),"2 ciclos omitidos")
J=10
fd_dl=lambda k: not (J<=k<=J+3); fd_ul=lambda k: not (J+1<=k<=J+4)
sim("FD DL->ACK UL",fd_dl,fd_ul,2,4,range(0,30))
sim("FD UL->ACK DL",fd_ul,fd_dl,3,4,range(0,30))
sim("FD UL->ACK DL",fd_ul,fd_dl,3,3,range(0,30),"(D_max 3)")
# VS1 FD 'UL k tras DL k' con 3 tramas (alternativa §9.2)
fd_dl3=lambda k: not (J<=k<=J+2); fd_ul3=lambda k: not (J<=k<=J+2)
sim("FD3 DL->ACK UL",fd_dl3,fd_ul3,2,4,range(0,30),"(VS1 3 tramas, UL k tras DL k)")
sim("FD3 UL->ACK DL",fd_ul3,fd_dl3,3,4,range(0,30),"(VS1 3 tramas, UL k tras DL k)")

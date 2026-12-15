import sys, itertools, heapq
sys.path.insert(0,'/home/victors/Desktop/VRI/TVWS/TRANSMISION/pruebas/fase1_unitarias/prueba05_fec_roundtrip')
from ccsds_fec import codificar
import numpy as np
z=np.array(codificar(bytes(8)))
x=np.array(codificar(bytes([0x80])+bytes(7)))
imp=(x^z)
nz=np.nonzero(imp)[0]
print("inverted G2 on zeros:", z[:8], "impulse nonzero coded positions:", nz)
# impulse: input bit at time 0 -> coded pairs at times 0..6
pairs=imp[:14].reshape(7,2)
g1=pairs[:,0]; g2=pairs[:,1]
print("G1 taps",g1,"G2 taps",g2)
def dfree(pattern, maxlen=60):
    P=len(pattern)  # in coded bits; period in input bits = P/2
    per=P//2
    best=99
    for ph in range(per):
        # Dijkstra over (state, phase) ; state = last 6 input bits
        start=(0,ph)
        # first step must input 1
        pq=[]
        def step(state,phase,b):
            reg=[b]+[(state>>i)&1 for i in range(6)]
            o1=sum(g1[i]*reg[i] for i in range(7))%2
            o2=sum(g2[i]*reg[i] for i in range(7))%2
            w=0
            if pattern[(2*phase)%P]: w+=o1
            if pattern[(2*phase+1)%P]: w+=o2
            ns=((state<<1)|b)&0x3F
            return ns,(phase+1)%per,w
        ns,np_,w=step(0,ph,1)
        heapq.heappush(pq,(w,ns,np_))
        seen={}
        while pq:
            d,s,p=heapq.heappop(pq)
            if s==0:
                best=min(best,d); break
            if seen.get((s,p),99)<=d: continue
            seen[(s,p)]=d
            for b in (0,1):
                ns,np2,w=step(s,p,b)
                heapq.heappush(pq,(d+w,ns,np2))
    return best
pats={
 "1/2":(True,True),
 "3/4 proyecto (1,1,1,0,1,0)":(1,1,1,0,1,0),
 "3/4 802.11 [110;101] -> (1,1,1,0,0,1)":(1,1,1,0,0,1),
 "2/3 802.11 [11;10] -> (1,1,1,0)":(1,1,1,0),
 "5/6 802.11n [11010;10101] -> (1,1,1,0,0,1,1,0,0,1)":(1,1,1,0,0,1,1,0,0,1),
}
for n,p in pats.items(): print(n, "dfree =", dfree(p))

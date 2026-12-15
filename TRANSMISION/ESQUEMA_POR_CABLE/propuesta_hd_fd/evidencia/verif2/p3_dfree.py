import heapq
def par(x): return bin(x).count('1')&1
def out(s,b): r=(b<<6)|s; return par(r&0o133),par(r&0o171),r>>1
def dfree(pat):
    per=len(pat)//2; best=99
    for ph in range(per):
        a,b,ns=out(0,1); w0=a*pat[2*ph]+b*pat[2*ph+1]
        h=[(w0,ns,(ph+1)%per)]; seen={}
        while h:
            w,s,f=heapq.heappop(h)
            if s==0: best=min(best,w); break
            if seen.get((s,f),99)<=w: continue
            seen[(s,f)]=w
            for bit in (0,1):
                a,b,n2=out(s,bit); heapq.heappush(h,(w+a*pat[2*f]+b*pat[2*f+1],n2,(f+1)%per))
    return best
for nm,p in (("1/2",(1,1)),("2/3 (1,1,1,0)",(1,1,1,0)),("3/4 802.11 (1,1,1,0,0,1)",(1,1,1,0,0,1)),("3/4 repo (1,1,1,0,1,0)",(1,1,1,0,1,0)),("5/6 (1,1,1,0,0,1,1,0,0,1)",(1,1,1,0,0,1,1,0,0,1))):
    print(nm,"dfree =",dfree(p))

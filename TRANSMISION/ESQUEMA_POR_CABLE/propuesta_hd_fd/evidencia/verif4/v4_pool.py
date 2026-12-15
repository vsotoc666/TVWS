DC=256
for nombre,excl in (("454",(252,253,254,255,256,257,259)),("457",(254,255,256,257))):
    POOL=[k for k in range(26,487) if k not in excl]
    nd=[len(POOL)-len(POOL[o::8]) for o in range(8)]
    for N,datos in ((22,range(2,22)),(20,range(2,20))):
        tot=sum(nd[(n-1)%8] for n in datos)
        print(nombre,len(POOL),"datos/offset",nd,"N",N,"sc datos/slot",tot,"cabecera n=1:",nd[0])

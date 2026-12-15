import re, glob, os
rows = {}
for d in ("logs", "logs_b"):
    for f in glob.glob(f"{d}/*.txt"):
        esc = os.path.basename(f)[:-4]
        for l in open(f):
            m = re.match(r"\s+X (.*?): (modelos_\w+): libres \{(.*)\}", l)
            if m:
                kv = dict((k.strip(" '"), int(v)) for k, v in (x.split(":") for x in m.group(3).split(",")))
                rows[(esc, m.group(1), m.group(2).replace("modelos_", ""))] = kv
escs = sorted(set(k[0] for k in rows))
prims = ["None", "('isdb', -8)", "('isdb', -6)", "('ntsc', -8)", "('ntsc', -4)"]
print("escenario | X | modelo: crudo / a / b / a+b / a+b(A>=0.65) | Aocc/marc")
for e in escs:
    for p in prims:
        line = []
        for mo in ("v3", "v3b_ens"):
            r = rows.get((e, p, mo))
            if r: line.append(f"{mo}: {r['crudo']:2d}/{r['a']:2d}/{r['b']:2d}/{r['ab']:2d}/{r['ab65']:2d} A{r['Aocc']}/M{r['marc']}")
        if line: print(f"{e:22s} {p:14s} " + " | ".join(line))

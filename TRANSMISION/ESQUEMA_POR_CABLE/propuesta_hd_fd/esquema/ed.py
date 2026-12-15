import sys
f = "ESPEC_v5.md"
s = open(f).read()
pares = eval(open(sys.argv[1]).read())
for a, b in pares:
    if a not in s:
        print("NO ENCONTRADO:", a[:90]); sys.exit(1)
    if s.count(a) > 1:
        print("AMBIGUO:", a[:90]); sys.exit(1)
    s = s.replace(a, b, 1)
open(f, "w").write(s)
print("ok", len(pares))

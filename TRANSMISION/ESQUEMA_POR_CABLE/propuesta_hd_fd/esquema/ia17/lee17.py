import json, sys, numpy as np
L = lambda v: 10 * np.log10(np.mean(10 ** (np.array(v) / 10)))
for f in sys.argv[1:]:
    for l in open(f):
        if not l.startswith("{"): print(l[:200]); continue
        r = json.loads(l); d = {int(k): v for k, v in r["dat"].items()}; c = {int(k): v for k, v in r["ctl"].items()}
        f0 = r["w2"]; fs = sorted(d); pre = [x for x in fs if x < 30]
        m = lambda q, t: L([v for x in t if x in q for v in q[x]])
        g = lambda a, b: [x for x in fs if a <= x < b]
        print(f"{r['lado']:3s} {r['sir']:+4.0f} {r['cfo']:5.0f} L{r['ldb']:+.0f} {' '.join(k+'='+v for k,v in r['op'].items() if k not in ('F',)):28s} W2f {r['fW2']:2d} fal {r['falsas']} | ctl {m(c,pre):5.1f} -> {m(c,g(f0,99)):5.1f} (min {min(v for x in g(f0,99) for v in c[x]):5.1f}) | "
              f"dat {m(d,pre):5.1f} -> t1 {m(d,[f0]):5.1f} t4 {m(d,g(f0+3,f0+5)):5.1f} t8 {m(d,g(f0+7,f0+9)):5.1f} t14 {m(d,g(f0+13,f0+15)):5.1f} fin {m(d,fs[-4:]):5.1f} (min {min(v for x in fs[-4:] for v in d[x]):5.1f})")

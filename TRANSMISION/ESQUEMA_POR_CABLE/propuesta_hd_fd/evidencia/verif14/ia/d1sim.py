"""verif14: D1 en 10 s sin primario con R12-3 + R13-2 (iid desde el pool de p_A medido). 66 VS1 en 10 s."""
import json, numpy as np
res = json.load(open("../logs/pa14v_nada.json"))
rng = np.random.default_rng(424242)
def corre(p, T=66):
    hist = []
    for _ in range(T):
        v = p[rng.integers(len(p))]
        if v is None: continue
        if v >= 0.95: return True
        nl = v >= 0.20; hist.append(nl)
        if nl:
            ex = [p[rng.integers(len(p))] for _ in range(2)]
            ex = [e for e in ex if e is not None]
            if any(e >= 0.95 for e in ex): return True
            hist += [e >= 0.2 for e in ex]
            if 1 + sum(e >= 0.2 for e in ex) >= 2: return True
        if sum(hist[-10:]) >= 4: return True
    return False
for k, v in res:
    for j, m in ((1, "v3"), (2, "ens")):
        p = [r[j] for r in v]
        if all(x is None for x in p) or max(x for x in p if x is not None) < 0.2: continue
        d = np.mean([corre(p) for _ in range(400)])
        print(f"{str(k[:3]):28s} {m:3s}: fraccion de corridas de 10 s con D1 = {d:.3f}")

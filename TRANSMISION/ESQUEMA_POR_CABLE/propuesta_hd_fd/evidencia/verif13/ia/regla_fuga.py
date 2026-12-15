import glob, numpy as np, importlib.util
spec = importlib.util.spec_from_file_location("r", "regla13v.py")
src = open("regla13v.py").read().split("g = np.random.default_rng(31337)")[0]
exec(src)
g = np.random.default_rng(4040)
for f in sorted(glob.glob("pa/fugaDC*.npy")):
    p = np.load(f); ts = [corre(p, g, (CIC, CIC), tmax=60000.0) for _ in range(2000)]
    ok = np.array([x for x in ts if x is not None])
    print(f"{f[3:-4]:40s} D1 antes de 60 s: {len(ok)/len(ts):.3f}" + (f"  t50 {np.percentile(ok,50):7.1f} ms  t90 {np.percentile(ok,90):8.1f} ms" if len(ok) else ""))

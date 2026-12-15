import json, glob, os
P = ["None", "('isdb', -8)", "('isdb', -6)", "('ntsc', -8)", "('ntsc', -6)"]
H = ["sin", "ISDB-8", "ISDB-6", "NTSC-8", "NTSC-6"]
for f in sorted(glob.glob("logs/*.json")):
    d = json.load(open(f)); r = d["res"]
    ex = "EXCL" if (d["excl_bin"] or d["excl_tr"]) else ""
    exb = "(bin)" if d["excl_bin"] else ("(tramo)" if d["excl_tr"] else "")
    print(f"{d['esc']:34s} {ex}{exb}")
    for m in ("modelos_v3", "modelos_v3b_ens"):
        s = "   ".join(f"{h}: {r[p][m]['crudo']:2d}/{r[p][m]['v11']:2d}/{r[p][m]['r12_sin_excl']:2d}/{r[p][m]['r12']:2d}" for h, p in zip(H, P))
        print(f"   {m[8:]:9s} crudo/v11/R12sinExcl/R12  {s}   marc {r['None'][m]['marc']} Anl {r['None'][m]['Anl']}")

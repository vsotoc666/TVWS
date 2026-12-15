"""Genera versiones instrumentadas (por trama) de sim_fd.py y sim_fd_cli.py v5."""
E='/tmp/claude-1000/s/890697729072/scratchpad/esquema/'
for src,dst in (('sim_fd.py','i_gw.py'),('sim_fd_cli.py','i_cli.py')):
    s=open(E+src).read()
    reps=[("    ctl_ok, ctl_tot = 0, 0\n","    ctl_ok, ctl_tot = 0, 0\n    PT = {}\n    INFO['fallos_f']=[]\n"),
          ("            pot_ctl.append(np.abs(D[ci]) ** 2)\n","            pot_ctl.append(np.abs(D[ci]) ** 2)\n            PT.setdefault(f, [[], []]); PT[f][0].append(np.abs(e[ci]) ** 2); PT[f][1].append(np.abs(D[ci]) ** 2)\n"),
          ("            ctl_ok += int(ok)\n","            ctl_ok += int(ok)\n            if not ok: INFO['fallos_f'].append(f)\n"),
          ("    sinr_dat = 10 *","    INFO['ctl_por_trama'] = {f: float(10 * np.log10(np.mean(np.concatenate(v[1])) / np.mean(np.concatenate(v[0])))) for f, v in PT.items()}\n    sinr_dat = 10 *")]
    for a,b in reps:
        assert s.count(a)==1,(src,a); s=s.replace(a,b)
    open(dst,'w').write(s)

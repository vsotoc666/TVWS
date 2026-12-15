"""Genera sim17.py desde verif16/sic/sim16v.py (reemplazos con cuenta exacta)."""
s = open("/tmp/claude-1000/s/890697729072/scratchpad/verif16/sic/sim16v.py").read()
def rep(a, b, n=1):
    global s
    assert s.count(a) == n, (s.count(a), a[:80]); s = s.replace(a, b)
rep("REEST_H = 0\n", "REEST_H = 0\nCRECIENTE = False   # v16: ventana de 1 a REEST_H tramas propias con senal desde T_on\n")
rep("from phy import FFT, CP, LSIM, N_SIM_SLOT, DC, TRAMA_FD, datos, offset", "from phy import FFT, CP, LSIM, N_SIM_SLOT, DC, TRAMA_FD, datos, offset, pilotos")
# normalizacion de la SI y fondo de escala del ADC con la SI de ANTES del cambio (ganancias fijas)
rep("np.mean(np.abs(si[m_o]) ** 2))\n    ruido", "np.mean(np.abs(si[m_ref]) ** 2))\n    ruido")
rep("    p_d = np.mean(np.abs(xd[m_d]) ** 2)\n", "    p_d = np.mean(np.abs(xd[m_d]) ** 2)\n    m_ref = m_o.copy()\n    if SALTO_F is not None: m_ref[SALTO_T0[0]:] = False\n")
rep("p_si_on = np.mean(np.abs(si[m_o]) ** 2)", "p_si_on = np.mean(np.abs(si[m_ref]) ** 2)")
# Hsi por trama con ventana creciente
rep("    Hf = lambda f: (H2 if (F1 is not None and f >= F1) else H_pre)\n", """    HC, TC = {}, {}
    if CRECIENTE and F1 is not None:
        obs = {}
        tr = [f for f in range(F + 1) if f not in omitidas and f >= F1]
        for f in tr:
            obs[f] = []
            for n, ini in ventanas(f):
                Y = fft_ventana(y, ini); X = vs_o[f][n]; k = np.nonzero(np.abs(X) > 0)[0]
                obs[f].append((k, Y[k] / X[k], np.abs(X[k]) ** 2))
        for i, f in enumerate(tr):
            o_ = [z for g in tr[max(0, i + 1 - REEST_H):i + 1] for z in obs[g]]
            K_ = np.concatenate([z[0] for z in o_]); W_ = np.concatenate([z[2] for z in o_])
            if i == 0:
                Ha, _t = suavizar(K_, np.concatenate([z[1] for z in o_]), W_, kk, TAPS_SI)
            for _ in range(2):      # arranca de la Hsi de la trama anterior (H2 con 1 trama en la primera)
                hh = np.concatenate([z[1] * np.exp(-1j * np.angle(np.sum(z[1] * np.conj(Ha[z[0]]) * z[2]))) for z in o_])
                Ha, _t = suavizar(K_, hh, W_, kk, TAPS_SI)
            HC[f], TC[f] = Ha, _t
    Hf = lambda f: HC[f] if f in HC else (H2 if (F1 is not None and f >= F1) else H_pre)
""")
rep("            full[tt0 - TAPS_SI[0]:] = full2[tt0 - TAPS_SI[0]:]\n", """            full[tt0 - TAPS_SI[0]:] = full2[tt0 - TAPS_SI[0]:]
            for f in sorted(TC):
                lo, hi = ini_simbolo(propio, f, 0), min(ini_simbolo(propio, f + 1, 0), N)
                a_ = max(lo - 64, 0); seg = np.convolve(xo[a_:hi], TC[f])
                full[lo - TAPS_SI[0]:hi - TAPS_SI[0]] = seg[lo - a_ - TAPS_SI[0]:hi - a_ - TAPS_SI[0]]
""")
# pendiente de la CPE en el tiempo real tambien para el w grueso
rep("gru = [(cpes[g][-1] - cpes[g][0]) / ((N_SIM_SLOT - 1) * LSIM) for g in fs_]",
    "gru = [PEND[g] if (CPE_T and g in PEND) else (cpes[g][-1] - cpes[g][0]) / ((N_SIM_SLOT - 1) * LSIM) for g in fs_]")
# residuo medido en los pilotos del deseado, por trama (potencia de error, sin normalizar)
rep("    for f in range(M, F):\n        if f in omit_des:\n            continue\n", "    INFO['res_pil'] = {}\n    for f in range(M, F):\n        if f in omit_des:\n            continue\n        ep_f = []\n")
rep("            e = Y - D\n", "            e = Y - D\n            pi_ = np.array(pilotos(offset(n))); ep_f.append(np.abs(e[pi_]) ** 2)\n")
rep('        INFO["ctl_por_trama"][f] =', '        INFO["res_pil"][f] = float(10 * np.log10(np.mean(np.concatenate(ep_f)) / p_d))\n        INFO["ctl_por_trama"][f] =')
open("sim17.py", "w").write(s)

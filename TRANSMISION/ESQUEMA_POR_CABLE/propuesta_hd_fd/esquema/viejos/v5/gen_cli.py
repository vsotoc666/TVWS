"""Genera sim_fd_cli.py (lado Cliente) a partir de sim_fd.py."""
s = open('sim_fd.py').read()
reps = [('vs_dl, x_dl = construir("DL", F, mod, rng, None)', 'vs_dl, x_dl = construir(PROPIO, F, mod, rng, None)'),
        ('vs_ul, x_ul = construir("UL", F + 1, mod, rng, words_ul)', 'vs_ul, x_ul = construir(DESEADO, F + 1, mod, rng, words_ul)'),
        ('ini0 = OFF_UL + delta - P_S', 'ini0 = OFF_DES + delta - P_S'),
        ('ci = np.array(CTRL_DL if trama.MISMA_REJILLA else CTRL["UL"])', 'ci = np.array(CTRL[DESEADO])'),
        ('ini_f = f * P_S + OFF_UL + delta', 'ini_f = f * P_S + OFF_DES + delta'),
        ('OFF_UL = 11 * LSIM          # 6336', 'OFF_UL = 11 * LSIM          # 6336\nPROPIO, DESEADO = "UL", "DL"\nOFF_DES = P_S - OFF_UL')]
for a, b in reps:
    assert a in s, a
    s = s.replace(a, b, 1)
open('sim_fd_cli.py', 'w').write(s)

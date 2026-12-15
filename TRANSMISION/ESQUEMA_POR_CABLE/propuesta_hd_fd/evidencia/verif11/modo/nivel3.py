"""verif11: 7 D0 de d=2 en FD con G >= 12 ciclos libres entre D0 y sin solapar la VS1 (2 ciclos cada 35), para toda fase de VS1."""
C = 26460 / 6.144e6 * 1e3
peor = 0; res = []
for phi in range(35):
    vs1 = lambda c: (c - phi) % 35 in (0, 1)
    t = 0; inicios = []
    while len(inicios) < 7:
        if inicios and t < inicios[-1] + 2 + 12: t = inicios[-1] + 2 + 12; continue
        if vs1(t) or vs1(t + 1): t += 1; continue
        inicios.append(t); t += 1
    span = inicios[-1] + 2 - inicios[0]; peor = max(peor, span); res.append(span)
print(f"7 D0 (d=2, G>=12): duracion desde el inicio de la 1.a al fin de la 7.a = {min(res)}..{peor} ciclos = {min(res)*C:.0f}..{peor*C:.0f} ms; capturas 7x3 = 21 >= 19 (T_retune 1 ms)")

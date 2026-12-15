"""v6: ajuste de E y G del modelo de la seccion 9.4 con las corridas de CP 1/4 y gate de la seccion 9.6.
Modelo: 1/SINR = 1/SNR + 1/E + 10^(-(SIR_in+G)/10). SNR = SINR sin SI de la misma corrida (SIR_in +40, SIC apagada).
E se ajusta por minimos cuadrados en dB en la region de CPE por simbolo (rho >= 30); G sale de prof6."""
import re, sys, numpy as np
U = [1.3, 4.3, 6.9, 9.9, 13.2, 17.4, 18.8, 20.1, 24.0, 25.6]
def leer(f):
    out = []
    for l in open(f):
        m = re.search(r"SNR (\d+) SIR_in\s+([+-]\d+): SIC adapt\s+([-\d.]+) \| sin SIC\s+([-\d.]+) \| rho\s+([-\d.]+) dB modo (\w+)", l)
        if m:
            out.append((float(m[2]), float(m[3]), float(m[4]), float(m[5]), m[6]))
    return out
G = float(np.mean([float(re.search(r"datos\s+([\d.]+)", l)[1]) for l in open("logs6/prof_gw.txt")]))
print(f"G (profundidad, prof6, media de Delta) = {G:.2f} dB")
lin = lambda x: 10 ** (x / 10)
for f in sys.argv[1:]:
    d = leer(f)
    snr = [s for s in d if s[0] == 40][0][1]
    pts = [s for s in d if s[4] == "cpe_simbolo" and s[0] >= -20]
    best = None
    for E in np.arange(30, 45, 0.05):
        err = sum((10 * np.log10(1 / (1 / lin(snr) + 1 / lin(E) + lin(-(s[0] + G)))) - s[1]) ** 2 for s in pts)
        best = min(best or (err, E), (err, E))
    print(f"{f}: SNR sin SI {snr:.1f}; E ajustado (CPE por simbolo, {len(pts)} puntos) = {best[1]:.2f} dB")
    for s in d:
        mod = 10 * np.log10(1 / (1 / lin(snr) + 1 / lin(best[1]) + lin(-(s[0] + G))))
        print(f"   SIR {s[0]:+.0f}: sim {s[1]:.1f} modelo {mod:.1f} ({s[4]})")
E_GATE = float(sys.argv[0] and __import__("os").environ.get("E_GATE", "34.5"))
CTL = float(__import__("os").environ.get("GATE_CTL", "-24"))
A = 20.0
print(f"\nGate con E = {E_GATE}, G = {G:.1f}, gate de control {CTL}, A = {A}")
for snr in (39.0, 28.07):
    techo = 10 * np.log10(1 / (1 / lin(snr) + 1 / lin(E_GATE)))
    print(f"SNR {snr}: techo con SIC {techo:.1f} dB")
    for m, u in enumerate(U):
        need = lin(-(u + 3))
        resto = need - 1 / lin(snr) - 1 / lin(E_GATE)
        piso = (-10 * np.log10(resto) - G) if resto > 0 else None
        if snr == 39.0:
            ge = max(piso, CTL)
            print(f"  MCS{m}: piso datos {piso:6.1f} | gate efectivo {ge:6.1f} | I >= {A + ge:+.1f} dB")
        else:
            print(f"  MCS{m}: piso datos {('%.1f' % piso) if piso is not None else 'no alcanzable'}")

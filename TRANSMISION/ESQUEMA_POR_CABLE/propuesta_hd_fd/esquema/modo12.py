"""v11 (ESQ, copia de verif11/modo/modo11.py): n baja de 1 en 1 por cada RACHA (30 por defecto) VS1 FD limpias seguidas (la racha
vuelve a 0 tras cada decremento y con cualquier VS1 marcada).
verif11: modelo de eventos propio (en ciclos de 4.306640625 ms) de R10-5 (vuelta a FD con backoff) y R10-7 (evacuacion).
Gateway: en FD, VS1 cada 35 ciclos; VS1 contaminada -> extension (<= 4 ciclos) -> si sigue, caida a HD (VS1 HD en j+18 tramas = 9 ciclos).
En HD espera H = 70*2^n ciclos (n = caidas previas desde la ultima racha de 10 VS1 FD limpias, tope 4), luego vuelve a FD:
2 cabeceras concordantes (2 ciclos) y la 1.a VS1 FD a 'fase0' ciclos de la vuelta."""
import numpy as np
C = 26460 / 6.144e6
import os
RACHA = int(os.environ.get("RACHA", "30"))
def correr(T_s, cliente, rng, fase0=None):
    T = int(T_s / C); t = 0; n = 0; racha = 0; caidas = []; hd_tiempos = []; modo = "FD"; marcas = 0; vs1fd = 0
    t_fd = 0
    while t < T:
        # sesion FD: primera VS1 a fase0 ciclos (2..35) de la entrada
        ph = fase0 if fase0 is not None else int(rng.integers(2, 36))
        t += ph
        while t < T:
            vs1fd += 1
            cont = cliente(vs1fd, rng)
            if not cont:
                racha += 1
                if racha >= RACHA: n = max(n - 1, 0); racha = 0
                t += 35; continue
            marcas += 1; racha = 0
            ext_ok = cliente.extension_ok(rng) if hasattr(cliente, "extension_ok") else False
            if ext_ok: t += 35; continue
            # caida a HD: extension 4 ciclos + VS1 HD en j+18 tramas (9 ciclos desde j)
            caidas.append(t * C)
            H = 70 * 2 ** min(n, 4)
            hd_tiempos.append(H)
            n = min(n + 1, 4)
            t += 9 + H + 2            # HD durante H, luego 2 cabeceras concordantes para volver
            break
    return caidas, hd_tiempos, marcas, vs1fd
class Siempre:
    def __call__(self, i, rng): return True
class Prob:
    def __init__(self, p): self.p = p
    def __call__(self, i, rng): return rng.random() < self.p
class CadaM:
    def __init__(self, m): self.m = m
    def __call__(self, i, rng): return i % self.m == 0
rng = np.random.default_rng(1111)
for nombre, cli in (("siempre", Siempre()), ("p=0.5", Prob(0.5)), ("p=0.1", Prob(0.1)), ("cada 10", CadaM(10)), ("cada 11", CadaM(11)), ("cada 20", CadaM(20)), ("cada 30", CadaM(30)), ("cada 31", CadaM(31)), ("cada 40", CadaM(40)), ("p=0.03", Prob(0.03)), ("p=0.05", Prob(0.05))):
    res = [correr(60.0, cli, np.random.default_rng([1111, k])) for k in range(200)]
    nc = [len(r[0]) for r in res]
    Hs = sorted(set(h for r in res for h in r[1]))
    tHD = np.mean([sum(r[1]) * C for r in res])
    print(f"R11-5 cliente {nombre}: caidas en 60 s min/med/max {min(nc)}/{np.median(nc):.0f}/{max(nc)}; H usados {Hs}; tiempo en HD medio {tHD:.1f} s; "
          f"caidas en los primeros 4.5 s (med) {np.median([sum(x < 4.5 for x in r[0]) for r in res]):.0f}", flush=True)
# peor caso determinista con la 1.a VS1 lo mas tarde posible (35 ciclos) y lo mas temprano (2)
for f0 in (2, 35):
    c, h, m, v = correr(60.0, Siempre(), rng, fase0=f0)
    print(f"R11-5 siempre contaminado, 1.a VS1 FD a {f0} ciclos de la vuelta: {len(c)} caidas en 60 s, primeras en {[round(x,2) for x in c[:6]]} s, H {h[:7]}")
# R10-7 evacuacion (muestras a 6.144 MSPS)
P = 13230; ms = lambda x: x / 6144.0
esp = 70 * P; A = 40 * P; G = 10.0; CAP = int(4.17e-3 * 6.144e6)
print(f"R10-7 nominal FD: espera {ms(esp):.2f} + DL j+4 {ms(4*P):.2f} + A x20 {ms(A):.2f} + guarda {G} = {ms(esp + 4*P + A) + G:.1f} ms; fin captura {ms(P + 6400 + CAP):.2f} ms tras j")
print(f"R10-7 nominal HD: {ms(esp + 2*P + A) + G:.1f} ms")
for v in (16, 18, 20):
    print(f"R10-7 VS1 HD en j+{v}: fin captura {ms((v-1)*P + 12800 + CAP):.2f} ms; Formato A desde DL j+{v+2}: evacuacion {ms(esp + (v+2)*P + A) + G:.1f} ms")
print(f"R10-7 con 3 perdidas (VS1 HD repetida en j+20): {ms(esp + 22*P + A) + G:.1f} ms")
# peor desde el inicio del primario (onset justo al final de la captura previa)
print(f"R10-7 nominal FD medido desde el inicio del primario (onset al fin de la captura previa): {ms(esp - (P + 6400 + CAP) + 4*P + A) + G:.1f} ms")

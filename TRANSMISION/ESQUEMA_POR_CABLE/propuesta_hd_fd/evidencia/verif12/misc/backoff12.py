"""verif12: modelo de eventos propio del backoff R11-5 (en ciclos TDD de 26460 muestras a 6.144 MSPS).
Gateway: VS1 FD cada 35 ciclos; VS1 marcada que la extension no resuelve -> caida a HD (costo de la caida: 9 ciclos hasta la
VS1 HD en j+18 tramas), luego HD durante H = 70*2^n ciclos (n sube 1 despues de calcular H, tope 4). Vuelta a FD: la 1.a VS1 FD
llega OFS ciclos despues (adversario: minimo). n baja 1 cada RACHA VS1 FD limpias seguidas; una VS1 FD marcada corta la racha.
Politicas del Cliente: periodica (contamina la VS1 FD numero m, 2m, ... contando globalmente), aleatoria p, umbral (contamina
solo si n <= t, conoce n), 'ventana' (contamina la 1.a VS1 tras cada vuelta y despues cada m)."""
import numpy as np, itertools
T = 26460 / 6.144e6; HORIZ = 60.0 / T          # ciclos en 60 s
def sim(pol, RACHA=30, OFS=1, CAIDA=9, NMAX=4, seed=0, resuelve_ext=False):
    rng = np.random.default_rng(seed); t = 0.0; n = 0; racha = 0; caidas = 0; k = 0; Hs = []; desde_vuelta = 0
    t += OFS
    while t < HORIZ:
        k += 1; desde_vuelta += 1
        cont = pol(k, n, rng, desde_vuelta)
        if cont:
            racha = 0
            caidas += 1; H = 70 * 2 ** n; Hs.append(H); n = min(n + 1, NMAX)
            t += CAIDA + H + OFS; desde_vuelta = 0
        else:
            racha += 1
            if racha >= RACHA: n = max(n - 1, 0); racha = 0
            t += 35
    return caidas, Hs
pols = {}
for m in (1, 2, 3, 5, 10, 11, 15, 20, 25, 29, 30, 31, 32, 40, 60):
    pols[f"periodica 1/{m}"] = (lambda m: lambda k, n, r, d: k % m == 0)(m)
for p in (0.02, 0.03, 0.05, 0.1, 0.2, 0.5):
    pols[f"aleatoria p={p}"] = (lambda p: lambda k, n, r, d: r.random() < p)(p)
for tt in range(5):
    pols[f"umbral n<={tt}"] = (lambda tt: lambda k, n, r, d: n <= tt)(tt)
for m in (1, 2, 5, 10, 30, 31):
    pols[f"1a tras vuelta y luego 1/{m}"] = (lambda m: lambda k, n, r, d: d == 1 or d % m == 0)(m)
peor = 0
for nombre, pol in pols.items():
    res = [sim(pol, seed=s)[0] for s in range(20 if "aleatoria" in nombre else 1)]
    peor = max(peor, max(res))
    print(f"{nombre:32s} caidas/60s: {min(res)}-{max(res)}")
print("PEOR (RACHA=30):", peor)
# sensibilidad: v10 (n=0 con 10 limpias) para comparar
def sim_v10(pol, seed=0):
    rng = np.random.default_rng(seed); t = 1.0; n = 0; racha = 0; c = 0; k = 0; d = 0
    while t < HORIZ:
        k += 1; d += 1
        if pol(k, n, rng, d):
            racha = 0; c += 1; H = 70 * 2 ** n; n = min(n + 1, 4); t += 9 + H + 1; d = 0
        else:
            racha += 1
            if racha >= 10: n = 0; racha = 0
            t += 35
    return c
print("v10 1/11:", sim_v10(pols["periodica 1/11"]), " v10 siempre:", sim_v10(pols["periodica 1/1"]))
# busqueda exhaustiva de secuencias binarias cortas repetidas (periodo <= 12) con RACHA=30
best = (0, None)
for L in range(1, 13):
    for bits in itertools.product([0, 1], repeat=L):
        if not any(bits): continue
        pol = lambda k, n, r, d, b=bits: b[(k - 1) % len(b)] == 1
        c = sim(pol)[0]
        if c > best[0]: best = (c, bits)
print("max sobre patrones periodicos de periodo <=12:", best)

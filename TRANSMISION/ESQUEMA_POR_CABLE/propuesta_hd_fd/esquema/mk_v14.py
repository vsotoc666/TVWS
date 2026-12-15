"""Genera ESPEC_v14.md a partir de ESPEC_v13.md: reemplaza los bloques v13_*.md por los v14_*.md y agrega §0.2i, E56-E61 y §27."""
s = open("ESPEC_v13.md").read()

def rep(a, b, n=1):
    global s
    c = s.count(a)
    assert c == n, (c, a[:90])
    s = s.replace(a, b)

B = lambda f: open(f).read()

# ---------- encabezado ----------
rep("Especificación v13\n\nPropuesta", "Especificación v14\n\nPropuesta")
rep("- v13 = v12 más las correcciones de la **decimotercera verificación**",
    "- v14 = v13 más las correcciones de la **decimocuarta verificación** (1 bloqueante y 6 menores, evidencia en `/tmp/claude-1000/s/890697729072/scratchpad/verif14/`) y las decisiones de la ronda 14 (§0.2i): **opción S**, toda VS1 con los dos TX silenciados; se retira R13-1. Criterio: robustez y simplicidad.\n- v13 = v12 más las correcciones de la **decimotercera verificación**")
rep("§25 (v11→v12) y **§26 (v12→v13)**.", "§25 (v11→v12), §26 (v12→v13) y **§27 (v13→v14)**.")
rep("y los de la v13 en `ESQ/ia14/logs/`.", "los de la v13 en `ESQ/ia14/logs/` y los de la v14 en `ESQ/ia15/logs/`.")

# ---------- §0.2i y marcas en decisiones anteriores ----------
rep("### 0.3 Cambios a `TRANSMISION/ESQUEMA_POR_CABLE/README.md`",
    B("v14_02i.md") + "\n### 0.3 Cambios a `TRANSMISION/ESQUEMA_POR_CABLE/README.md`")
rep("| TX | En operación el TX nunca se deshabilita.",
    "| TX | **(reformulada en la v14, R14-1: ningún TX cambia de estado mientras su nodo recibe una trama deseada; la VS1 se hace con los dos TX silenciados dentro del silencio común)** En operación el TX nunca se deshabilita.")
rep("| R10-5 | **(backoff corregido en la v11, R11-5)**", "| R10-5 | **(backoff corregido en la v11, R11-5; el 127 en HD se reemplaza en la v14 por la fase real, R14-3)**")
rep("| R13-1 | **Fuga en DC al leer A en la VS1", "| R13-1 | **(retirada entera en la v14: opción S, R14-1 y R14-4)** **Fuga en DC al leer A en la VS1")
rep("| R13-5 | **Correcciones de cifras y textos:** L_p ≤ 4.41 ms", "| R13-5 | **(L_p ≤ 4.40 ms en la v14, R14-6)** **Correcciones de cifras y textos:** L_p ≤ 4.41 ms")

# ---------- §8 HD ----------
rep("- **VS1:** se omiten DL k y UL k. El silencio común es 1 ciclo + 1 guarda",
    "- **(v14, R14-1) VS1 de 2 ciclos con los dos TX silenciados:** se omiten DL k, DL k+1, UL k y UL k+1. El silencio común es 53 350 muestras = **8.683 ms**, y deja **4.313 ms** para T_off + T_on. Se repite cada 35 ciclos (costo 2/35 = 5.7 %). El Cliente la conoce por `fase_vs1` (R14-3). Con 1 ciclo (texto de la v13, abajo) el presupuesto sería 7 µs.\n- (hasta la v13) **VS1:** se omiten DL k y UL k. El silencio común es 1 ciclo + 1 guarda")
old = """Throughput HD por dirección [C `ESQ/throughput_v6.py`], en Mbit/s, con goodput = MAC × (1 − 1/35 − 0.006) × 0.9:

| MCS | MAC | Goodput |
|---|---|---|
| 0 | 0.82 | 0.71 |
| 1 | 1.65 | 1.43 |
| 2 | 2.48 | 2.15 |
| 3 | 3.31 | 2.87 |
| 4 | 4.96 | 4.31 |
| 5 | 6.62 | 5.75 |
| 6 | 7.45 | 6.47 |
| 7 | 8.27 | 7.18 |
| 8 | 9.93 | 8.63 |
| 9 | 11.04 | 9.59 |"""
mac = [0.82, 1.65, 2.48, 3.31, 4.96, 6.62, 7.45, 8.27, 9.93, 11.04]
v13 = [0.71, 1.43, 2.15, 2.87, 4.31, 5.75, 6.47, 7.18, 8.63, 9.59]
new = "Throughput HD por dirección [C `ESQ/throughput_v6.py`], en Mbit/s. **(v14)** Con la VS1 de 2 ciclos, goodput = MAC × (1 − 2/35 − 0.006) × 0.9 (la v13 usaba 1/35):\n\n| MCS | MAC | Goodput v13 (VS1 de 1 ciclo) | **Goodput v14 (VS1 de 2 ciclos)** |\n|---|---|---|---|\n"
for i, (m, g) in enumerate(zip(mac, v13)):
    new += f"| {i} | {m:.2f} | {g:.2f} | **{m * (1 - 2 / 35 - 0.006) * 0.9:.2f}** |\n"
rep(old, new.rstrip("\n"))

# ---------- §9.2 ----------
rep("con un máximo de **8 tramas adicionales (17.2 ms)**",
    "con un máximo de **8 tramas adicionales (17.2 ms)** (**(v14, R14-5)** 12 tramas cuando la extensión lleva las VS1 extra de una confirmación de R12-3)")
rep("7. **(v10, R10-5) `fase_vs1` en HD y concordancia con 127.**",
    "7. **(v10, R10-5) `fase_vs1` en HD y concordancia con 127.** **(v14, R14-3) Reemplazado:** en HD el Gateway pone la fase real de la próxima VS1 HD (2 ciclos). El Cliente la usa solo para silenciar su TX en la VS1, y la concordancia en HD es la general del punto 2 (misma trama j; nunca entre `modo` distintos). 127 queda para \"sin VS1 programada\". Lo que sigue queda como historia.")
rep("**Fuga del TX propio durante la VS1.** El TX queda habilitado sin tramas,",
    "**Fuga del TX propio durante la VS1.** **(v14) Reemplazado por R14-1:** durante el silencio común de la VS1 los dos TX están silenciados y no hay fuga en el aire; lo que quede (residual) lo acota MT-09 y lo cubre la guarda de §9.2 (d). Texto de la v13: el TX queda habilitado sin tramas,")

# ---------- §9.3 paso 5 ----------
rep("   - **En operación el TX nunca se deshabilita** (ronda 6).",
    "   - **En operación el TX nunca se deshabilita** (ronda 6). **(v14, R14-1 y R14-2) Reformulado:** ningún TX cambia de estado mientras su nodo recibe una trama deseada. La VS1 se hace con los dos TX silenciados dentro del silencio común. Al volver se conserva Ĥ_SI, se reinicia la CPE y se re-estima el tono a con las tramas desde T_on (criterio 14).")
rep("Cualquier deshabilitación del TX (o cambio de ganancia TX o del LO) invalida Ĥ_SI y el tono: se repite la secuencia de arranque.",
    "Cualquier deshabilitación del TX (o cambio de ganancia TX o del LO) invalida Ĥ_SI y el tono: se repite la secuencia de arranque. **(v14)** Salvo el silencio planificado de la VS1 (R14-2), si MT-09 confirma la continuidad de Ĥ_SI.")


# ---------- R11-4 ----------
rep("- **(v12) Relación con la VS1 HD de A y con el backoff.**", "- **(v12) Relación con la VS1 HD de A y con el backoff.** **(v14)** Con la VS1 HD de 2 ciclos y L_p ≤ 4.40 ms la cota pasa a ≤ 294.2 ms (tabla de evacuación).")
rep("(decisión de la ronda 6, §9.3 paso 5). Es la única.", "(decisión de la ronda 6, §9.3 paso 5). Es la única. **(v14)** Ya no es la única: la VS1 también se hace con los dos TX silenciados (R14-1). Las dos cumplen la regla reformulada: ningún TX cambia de estado mientras su nodo recibe una trama deseada.")

# ---------- bloques ----------
for b in ("det", "evac", "p17det", "p18"):
    rep(B(f"v13_{b}.md"), B(f"v14_{b}.md"))
rep("**(v13) Cambios agregados por la ronda 13** (texto de reemplazo; no aplicados):", B("v14_123top.md") + "**(v13) Cambios agregados por la ronda 13** (texto de reemplazo; no aplicados):")

# ---------- §14 ----------
rep("| MT-09 (v13) |", "| MT-09 (v14) | Mecanismo de silencio del TX y sus T_off / T_on en p99.9 (≤ 1.048 ms FD N = 4; ≤ 4.313 ms HD); continuidad de Ĥ_SI al volver (≤ 1 dB); fuga residual en la VS1 con los dos TX silenciados: L_DC ≤ 10 dB en p99.9 y huella ≤ 1 dB sobre el piso por tramo en 0.2-2.8 MHz, por canal, ganancia y 3 h; perfil de ruido de fase relativo TX/RX (1 kHz-10 MHz) contra los modelos `pll` / `plld` / `plld2`; seguimiento de DC al volver. **Riesgo:** si ningún mecanismo entra en 4.313 ms, la opción S se reabre (R14-1) |\n| MT-09 (v13; la parte de la fuga en la VS1 se reemplaza en la v14) |")
rep("| MT-25 / MT-27 |", "| MT-12 (v14) | Fuga del Cliente silenciado en RX2 del Gateway en DC de la VS1 (L_DC ≤ 10 dB) y del Cliente con el TX habilitado sin tramas (si ≤ 20 dB, un Cliente que no silencia no cuesta nada; si no, da A no libre por la guarda, nunca libre) |\n| MT-26 (v14) | Asentamiento del PA en T_on en HD de campo, sumado a T_on (total ≤ 4.313 ms), sin conmutar la polarización del PA; ruido de salida del PA sin entrada en la cadena de sensado. Con S, la fuga propia de ~46 dB con PA estimada por el verificador para la VS1 de campo no está en el aire |\n| MT-11 (v14) | El CFO de la SI decide si la elección del modo de SIC por ρ sirve: con 100 Hz la simulación elige \"CPE por trama\" y el control falla (antes y después de la VS1; criterio 14). Si MT-11 da ≳ 30 Hz, se fija \"CPE por símbolo\" o se corrige ρ por el CFO |\n| MT-25 / MT-27 |")

# ---------- §15 ----------
e55 = [l for l in s.splitlines() if l.startswith("| E55 |")]
assert len(e55) == 1
rep(e55[0] + "\n", e55[0] + "\n" + B("v14_15.md"))

# ---------- §27 ----------
s = s.rstrip("\n") + "\n\n---\n\n" + B("v14_27.md")
open("ESPEC_v14.md", "w").write(s)
print("ESPEC_v14.md", s.count("\n"), "lineas")

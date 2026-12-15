"""Genera ESPEC_v12.md a partir de ESPEC_v11.md: reemplaza los bloques v11_*.md por los v12_*.md y agrega §0.2g, E44-E49 y §25."""
s = open("ESPEC_v11.md").read()

def rep(a, b, n=1):
    global s
    c = s.count(a)
    assert c == n, (c, a[:90])
    s = s.replace(a, b)

B = lambda f: open(f).read()

# ---------- encabezado ----------
rep("Especificación v11\n\nPropuesta", "Especificación v12\n\nPropuesta")
rep("- v11 = v10 más las correcciones de la **undécima verificación**",
    "- v12 = v11 más las correcciones de la **duodécima verificación** (1 bloqueante y 7 menores, evidencia en `/tmp/claude-1000/s/890697729072/scratchpad/verif12/`) y las decisiones de la ronda 12 (§0.2g). Criterio: robustez, con reglas simples.\n- v11 = v10 más las correcciones de la **undécima verificación**")
rep("§23 (v9→v10) y **§24 (v10→v11)**.", "§23 (v9→v10), §24 (v10→v11) y **§25 (v11→v12)**.")
rep("los de la v11 en `ESQ/logs11/` y `ESQ/det12/logs/`.",
    "los de la v11 en `ESQ/logs11/` y `ESQ/det12/logs/`, y los de la v12 en `ESQ/ia13/logs/`.")

# ---------- §0.2g y marcas en tablas anteriores ----------
rep("### 0.3 Cambios a `TRANSMISION/ESQUEMA_POR_CABLE/README.md`",
    B("v12_02g.md") + "\n### 0.3 Cambios a `TRANSMISION/ESQUEMA_POR_CABLE/README.md`")
rep("| R10-3 | **(captura con el TX deshabilitado acotada en la v11 por R11-4; cuenta 22/74 por R11-6)**",
    "| R10-3 | **(la exclusión estrecha está reemplazada en la v12 por R12-1: máscara de ±3.2 MHz y 48/74)** **(captura con el TX deshabilitado acotada en la v11 por R11-4; cuenta 22/74 por R11-6)**")
rep("| R10-7 | **Evacuación**", "| R10-7 | **(cifras con latencia de proceso y D1 con la VS1 HD marcada en la v12, R12-2)** **Evacuación**")
rep("| R11-1 | **Reglas de uso", "| R11-1 | **(generalizada en la v12 por R12-1 y R12-3)** **Reglas de uso")
rep("| R11-2 | **Detector:**", "| R11-2 | **(colocación reemplazada en la v12 por R12-4; Pfa como tasa, R12-6)** **Detector:**")
rep("| R11-3 | **Control por W:**", "| R11-3 | **(reemplazada en la v12 por R12-5: W ≤ 1 se borra)** **Control por W:**")
rep("| R11-4 | **Captura con el TX deshabilitado:**", "| R11-4 | **(relación con la VS1 HD de A, backoff y cota exacta en la v12, R12-6)** **Captura con el TX deshabilitado:**")
rep("| R11-6 | **Correcciones de cifras:**", "| R11-6 | **(298.5 ms y 22/74 corregidos en la v12, R12-2 y R12-6)** **Correcciones de cifras:**")

# ---------- bloques ----------
alias11 = B("v11_alias.md").replace(
    '- la marca del detector de contaminación (R10-1), que tiene su propia regla ("solo ocupado").',
    '- la marca del detector de contaminación y la máscara de A, que tienen sus propias reglas ((a) y (b) de R11-1). Los bins tapados por (a) pertenecen a A y su resguardo, no a otro canal.')
rep(alias11, B("v12_alias.md"))
for b in ("det", "evac", "modo", "sic", "crit", "p17det", "p18", "123"):
    rep(B(f"v11_{b}.md"), B(f"v12_{b}.md"))

# ---------- §14 ----------
rep("| MT-09 (v11) | T_off y T_on del módulo TX con asentamiento; ≤ 19.5 ms juntos para la captura en HD planificado (R11-4) |",
    "| MT-09 (v11) | T_off y T_on del módulo TX con asentamiento; ≤ 19.5 ms juntos para la captura en HD planificado (R11-4) |\n| MT-09 (v12) | Latencia fija del camino TX para la marca por timestamps (R12-4); nivel del alias por Δ, que decide qué imágenes dejan de taparse (R12-1); T_retune (reserva del criterio de 19.5 ms) |")

# ---------- §15 ----------
e43 = [l for l in s.splitlines() if l.startswith("| E43 |")]
assert len(e43) == 1
rep(e43[0] + "\n", e43[0] + "\n" + B("v12_15.md"))

# ---------- §25 ----------
s = s.rstrip("\n") + "\n\n---\n\n" + B("v12_25.md")
open("ESPEC_v12.md", "w").write(s)
print("ESPEC_v12.md", s.count("\n"), "lineas")

"""Genera ESPEC_v11.md a partir de ESPEC_v10.md: reemplaza los bloques v10_*.md por los v11_*.md y agrega §0.2f, E38-E43 y §24."""
s = open("ESPEC_v10.md").read()

def rep(a, b, n=1):
    global s
    c = s.count(a)
    assert c == n, (c, a[:90])
    s = s.replace(a, b)

B = lambda f: open(f).read()

# ---------- encabezado ----------
rep("Especificación v10\n\nPropuesta", "Especificación v11\n\nPropuesta")
rep("- v10 = v9 más las correcciones de la **décima verificación**",
    "- v11 = v10 más las correcciones de la **undécima verificación** (1 bloqueante y 9 menores, evidencia en `/tmp/claude-1000/s/890697729072/scratchpad/verif11/`) y las decisiones de la ronda 11 (§0.2f). Criterio: robustez y reglas simples.\n- v10 = v9 más las correcciones de la **décima verificación**")
rep("§22 (v8→v9) y **§23 (v9→v10)**.", "§22 (v8→v9), §23 (v9→v10) y **§24 (v10→v11)**.")
rep("los de la v9 en `ESQ/logs9/` y los de la v10 en `ESQ/logs10/`.",
    "los de la v9 en `ESQ/logs9/`, los de la v10 en `ESQ/logs10/` y los de la v11 en `ESQ/logs11/` y `ESQ/det12/logs/`.")

# ---------- §0.2f ----------
rep("### 0.3 Cambios a `TRANSMISION/ESQUEMA_POR_CABLE/README.md`",
    B("v11_02f.md") + "\n### 0.3 Cambios a `TRANSMISION/ESQUEMA_POR_CABLE/README.md`")
rep("| R10-1 | **Detector de contaminación por la estructura del CP (reemplaza R9-5).**",
    "| R10-1 | **(la regla de uso y la premisa de monotonía están reemplazadas en la v11 por R11-1; el detector, ajustado por R11-2)** **Detector de contaminación por la estructura del CP (reemplaza R9-5).**")
rep("| R10-3 | **Exclusión por la fuga solo donde cae su alias y solo hasta MT-09.**",
    "| R10-3 | **(captura con el TX deshabilitado acotada en la v11 por R11-4; cuenta 22/74 por R11-6)** **Exclusión por la fuga solo donde cae su alias y solo hasta MT-09.**")
rep("| R10-5 | **`fase_vs1` = 127 en HD**", "| R10-5 | **(backoff corregido en la v11, R11-5)** **`fase_vs1` = 127 en HD**")
rep("| R10-6 | **SIC:**", "| R10-6 | **(pisos por W corregidos en la v11, R11-3)** **SIC:**")

# ---------- bloques ----------
for b in ("det", "alias", "evac", "modo", "sic", "crit", "p17det", "p18", "123"):
    rep(B(f"v10_{b}.md"), B(f"v11_{b}.md"))

# ---------- §12.3 (M9) ----------
rep("(d) **banda útil del filtro del AD9361 a 18.432 MSPS**, que confirma o corrige la cota \\|Δ\\| ≤ 6.4 MHz del detector |",
    "(d) **banda útil del filtro del AD9361 a 18.432 MSPS**, que confirma o corrige la cota \\|Δ\\| ≤ 6.4 MHz del detector. **(v11) La cota \\|Δ\\| ≤ 6.4 MHz y el piso con el TX en ceros como referencia del detector están reemplazados** (R10-2, R11-2): ver las filas de MT-09 de la v10 y la v11 |")
rep("| `TRANSMISION/pruebas/README.md` | Lista de migraciones | Agregar R9-1 (estimador del bin DC), R9-3 (`modo` y concordancia), R9-5 (detector), R9-6 (blanqueo) y el criterio 13 de la Prueba 17 |",
    "| `TRANSMISION/pruebas/README.md` | Lista de migraciones | Agregar R9-1 (estimador del bin DC), R9-3 (`modo` y concordancia), R9-5 (detector; **reemplazado por R10-1/R11-2, ver las filas de la v10 y la v11**), R9-6 (blanqueo) y el criterio 13 de la Prueba 17 |")

# ---------- §14 ----------
rep("| MT-12 | **(v10)** Aislamiento intra-placa TX1→RX2 y **nivel de la fuga de portadora en RX2**",
    "| MT-09 (v11) | T_off y T_on del módulo TX con asentamiento; ≤ 19.5 ms juntos para la captura en HD planificado (R11-4) |\n| MT-12 | **(v11)** Además: fuga del TX **remoto** en RX2 del Gateway en f_A y en el tramo del alias (k = 3 y 6), y nivel del UL remoto en RX2 en 4a-4 (riesgo de Pd, §9.2). **(v10)** Aislamiento intra-placa TX1→RX2 y **nivel de la fuga de portadora en RX2**")

# ---------- §15 ----------
rep("| E37 | (v9) Evacuación estimada (289 / 293 ms) sin la VS1 HD fija | Cifras del verificador: 255.5 ms nominal, 289.9 ms con la VS1 HD en j+18 (R10-7) |\n",
    "| E37 | (v9) Evacuación estimada (289 / 293 ms) sin la VS1 HD fija | Cifras del verificador: 255.5 ms nominal, 289.9 ms con la VS1 HD en j+18 (R10-7) |\n" + B("v11_15.md"))


# ---------- "solo ocupado" -> regla (b) de R11-1 ----------
rep('- Si lo detecta, la captura va igual a la CNN como "solo ocupado" (R10-1), pero no cuenta',
    '- Si lo detecta, la captura va igual a la CNN, bloqueada por la regla (b) de R11-1 (no libera ni confirma), pero no cuenta')
rep('- **(v10)** Una captura VS2 marcada por el detector (R10-1) va a la CNN como "solo ocupado" y no se re-intenta en la misma VS2. Ya no se descarta.',
    '- **(v10, v11)** Una captura VS2 marcada por el detector va a la CNN bloqueada por la regla (b) de R11-1 y no se re-intenta en la misma VS2. Ya no se descarta.')
rep('- la marca del detector de contaminación (R10-1), que tiene su propia regla ("solo ocupado").',
    '- la marca del detector de contaminación y la máscara de A, que tienen sus propias reglas ((a) y (b) de R11-1). Los bins tapados por (a) pertenecen a A y su resguardo, no a otro canal.')

# ---------- §24 ----------
s = s.rstrip("\n") + "\n\n---\n\n" + B("v11_24.md")
open("ESPEC_v11.md", "w").write(s)
print("ESPEC_v11.md", s.count("\n"), "lineas")

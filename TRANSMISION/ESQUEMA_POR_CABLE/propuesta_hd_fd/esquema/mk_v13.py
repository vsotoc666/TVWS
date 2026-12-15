"""Genera ESPEC_v13.md a partir de ESPEC_v12.md: reemplaza los bloques v12_*.md por los v13_*.md y agrega §0.2h, E50-E55 y §26."""
s = open("ESPEC_v12.md").read()

def rep(a, b, n=1):
    global s
    c = s.count(a)
    assert c == n, (c, a[:90])
    s = s.replace(a, b)

B = lambda f: open(f).read()

# ---------- encabezado ----------
rep("Especificación v12\n\nPropuesta", "Especificación v13\n\nPropuesta")
rep("- v12 = v11 más las correcciones de la **duodécima verificación**",
    "- v13 = v12 más las correcciones de la **decimotercera verificación** (1 bloqueante y 7 menores, evidencia en `/tmp/claude-1000/s/890697729072/scratchpad/verif13/`) y las decisiones de la ronda 13 (§0.2h). Criterio: robustez, con reglas simples.\n- v12 = v11 más las correcciones de la **duodécima verificación**")
rep("§24 (v10→v11) y **§25 (v11→v12)**.", "§24 (v10→v11), §25 (v11→v12) y **§26 (v12→v13)**.")
rep("y los de la v12 en `ESQ/ia13/logs/`.", "los de la v12 en `ESQ/ia13/logs/` y los de la v13 en `ESQ/ia14/logs/`.")

# ---------- §0.2h y marcas ----------
rep("### 0.3 Cambios a `TRANSMISION/ESQUEMA_POR_CABLE/README.md`",
    B("v13_02h.md") + "\n### 0.3 Cambios a `TRANSMISION/ESQUEMA_POR_CABLE/README.md`")
rep("| R12-1 | **Máscara de emisión propia", "| R12-1 | **(exclusión por tramo en la v13, R13-4)** **Máscara de emisión propia")
rep("| R12-2 | **Latencia de proceso y evacuación:** requisito L_p ≤ 4.42 ms", "| R12-2 | **(L_p ≤ 4.41 ms y fila FD corregidas en la v13, R13-5)** **Latencia de proceso y evacuación:** requisito L_p ≤ 4.42 ms")
rep("| R12-3 | **Acción sobre A según", "| R12-3 | **(lectura de A con la fuga en DC, R13-1; extras por extensión, R13-2; D1 sin destino, R13-3, en la v13)** **Acción sobre A según")

rep("VS1 HD: 103.5 µs)", "VS1 HD: 103.3 µs, corregido en la v13)")

# ---------- bloques ----------
for b in ("det", "evac", "p17det", "p18", "123"):
    rep(B(f"v12_{b}.md"), B(f"v13_{b}.md"))

# ---------- MT-12 "k = 3 y 6" (§12.3 fila v11 y §14) ----------
rep("en f_A y en el tramo del alias para Δ = 18 y 36 MHz (k = 3 y 6).",
    "en f_A y en el tramo del alias para Δ = 18 y 36 MHz (k = 3 y 6; **(v13)** corregido en la fila de MT-12 de la v13: todas las \\|k\\| ≡ 0 o 1 mód 3, \\|k\\| ≥ 3, en la zona de ±3.2 MHz).")
rep("en f_A y en el tramo del alias (k = 3 y 6)",
    "en f_A y en la zona tapada del alias (±3.2 MHz, R12-1) para **todas las \\|k\\| ≡ 0 o 1 mód 3, \\|k\\| ≥ 3** (v13; la v11 decía k = 3 y 6), y en DC de la VS1 (L_DC, R13-1)")

# ---------- §14 ----------
rep("| MT-09 (v12) |", "| MT-09 (v13) | IRR de RX2; barrido de la captura completa con el TX habilitado en ceros en cada geometría (armónicos, espurios del PLL, piso blanco de fase); nivel, huella, deriva en 3 h y dependencia con la atenuación de TX de la fuga propia y remota en DC de la VS1 (L_DC): reemplaza los umbrales 30 / 45 dB y el ancho de ±0.5 MHz de R13-1 |\n| MT-09 (v12) |")

# ---------- §15 ----------
e49 = [l for l in s.splitlines() if l.startswith("| E49 |")]
assert len(e49) == 1
rep(e49[0] + "\n", e49[0] + "\n" + B("v13_15.md"))

# ---------- §26 ----------
s = s.rstrip("\n") + "\n\n---\n\n" + B("v13_26.md")
open("ESPEC_v13.md", "w").write(s)
print("ESPEC_v13.md", s.count("\n"), "lineas")

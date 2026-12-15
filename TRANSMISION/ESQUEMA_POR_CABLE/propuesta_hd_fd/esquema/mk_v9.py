"""Genera ESPEC_v9.md a partir de ESPEC_v8.md con reemplazos exactos y los bloques v9_*.md."""
s = open("ESPEC_v8.md").read()

def rep(a, b, n=1):
    global s
    c = s.count(a)
    assert c == n, (c, a[:90])
    s = s.replace(a, b)

def entre(a, b, nuevo, incluir_b=False):
    global s
    assert s.count(a) == 1, a[:80]
    i = s.index(a); j = s.index(b, i)
    if incluir_b:
        j += len(b)
    s = s[:i] + nuevo + s[j:]

B = lambda f: open(f).read()

# ---------- encabezado ----------
rep("Especificación v8\n\nPropuesta", "Especificación v9\n\nPropuesta")
rep("- v8 = v7 más las correcciones de la **octava verificación**",
    "- v9 = v8 más las correcciones de la **novena verificación** (sin bloqueantes; 8 pedidos, evidencia en `/tmp/claude-1000/s/890697729072/scratchpad/verif9/`) y las decisiones de la ronda 9 (§0.2d). Criterio: robustez.\n- v8 = v7 más las correcciones de la **octava verificación**")
rep("§20 (v6→v7) y **§21 (v7→v8)**.", "§20 (v6→v7), §21 (v7→v8) y **§22 (v8→v9)**.")
rep("los de la v7 en `ESQ/logs7/` y los de la v8 en `ESQ/logs8/`.",
    "los de la v7 en `ESQ/logs7/`, los de la v8 en `ESQ/logs8/` y los de la v9 en `ESQ/logs9/`.")

# ---------- §0 ----------
rep("**15 ciclos = 30 tramas FD = 64.6 ms** desde la 1.ª transmisión",
    "**15 ciclos = 30 tramas FD = 64.6 ms** (**(v9)** 19 ciclos = 38 tramas = 81.8 ms, R9-2) desde la 1.ª transmisión")
rep("**N = 1** (evacuación ≤ ~276 ms < 300 ms) | §9.2 |",
    "**N = 1** (evacuación ≤ ~276 ms < 300 ms; **(v9)** ≈ 289 ms con el cambio de modo, R9-8) | §9.2 |")
rep("| R8-7 | **Red del bin DC con pendiente de fase**",
    "| R8-7 | **(reemplazada en la v9 por R9-1)** **Red del bin DC con pendiente de fase**")
a = "### 0.3 Cambios a `TRANSMISION/ESQUEMA_POR_CABLE/README.md`"
rep(a, B("v9_02d.md") + "\n" + a)

# ---------- §4 cabecera ----------
rep("## 4. Cabecera PHY v2 (87 bits desde la v8) [V `ESQ/sim_cab_harq.py`, `ESQ/cab8.py`]",
    "## 4. Cabecera PHY v2 (88 bits desde la v9) [V `ESQ/sim_cab_harq.py`, `ESQ/cab8.py`, `ESQ/cab9.py`]")
entre("| **fase_vs1 (v8)** |", "**Costo en HER de los 7 bits**", B("v9_cab.md") + "\n(v8, histórico) ")
rep("Si la cabecera pasa el CRC pero tiene MCS 10-15,",
    "El campo `modo` no tiene valores reservados; en el UL el Gateway lo ignora. Si la cabecera pasa el CRC pero tiene MCS 10-15,")

# ---------- §5.3 ----------
rep("cabecera PHY v2 (10 B, otro largo y otra repetición)",
    "cabecera PHY v2 (88 bits desde la v9, otro largo, otra repetición y blanqueo, §4)")

# ---------- §6.3 ----------
rep("peor ACK_ref FD = 5 (preámbulo perdido en j−1 o j+4), HD = 2.",
    "peor ACK_ref FD = 5 (preámbulo perdido en j−1 o j+4), HD = 2. **(v9) Cifra histórica de la v6** (regla \"UL k+1 solo tras DL k\" y D_max 5). Vigente: FD = 4 con R7-2 (tabla de arriba), también con una VS2 de FD (§6.4).")

# ---------- §6.4 ----------
rep("1. **VIDA_HARQ = 15 ciclos = 26460 × 15 = 396 900 muestras = 64.6 ms, en HD y en FD** (en FD son 30 tramas).",
    "1. **(v9, R9-2) VIDA_HARQ = 19 ciclos = 26460 × 19 = 502 740 muestras = 81.8 ms, en HD y en FD** (en FD son 38 tramas; v6-v8: 15 ciclos / 30 tramas / 64.6 ms).")
rep("| **VIDA_HARQ** | 30 tramas | 30 tramas | 15 ciclos | 15 ciclos |",
    "| VIDA_HARQ (v6-v8) | 30 tramas | 30 tramas | 15 ciclos | 15 ciclos |\n| **VIDA_HARQ (v9, con VS2: tabla de abajo)** | **38 tramas** | **38 tramas** | **19 ciclos** | **19 ciclos** |")
rep("- El caso pedido (1.ª → 3.ª con la 2.ª perdida,", "- **(v7, histórico: la cifra vigente es la de la v9, abajo)** El caso pedido (1.ª → 3.ª con la 2.ª perdida,")
rep("VIDA_HARQ de 30 tramas / 15 ciclos se mantiene: margen de 7 tramas en FD y 2 ciclos en HD.",
    "VIDA_HARQ de 30 tramas / 15 ciclos se mantenía en la v8 (margen de 7 tramas en FD y 2 ciclos en HD); **la v9 la sube a 38 / 19 por la VS2**.")
rep("- Margen elegido: **+1 RTT** (5 tramas FD, 3 ciclos HD). Con ese margen se llega a 30 tramas FD = 15 ciclos HD = 64.6 ms,",
    "- Margen elegido: **+1 RTT** (5 tramas FD, 3 ciclos HD). Con ese margen se llegaba (v6-v8) a 30 tramas FD = 15 ciclos HD = 64.6 ms,")
a = "- **Hallazgo de v6:** el valor de la v5"
rep(a, B("v9_vida.md") + a)

# ---------- §9.2 ----------
rep("| **(v8)** 23 / 23 tramas (uno o dos extra mixtos), D_max 4 |",
    "| **(v8)** 23 / 23 tramas (uno o dos extra mixtos), D_max 4; **(v9)** 32 tramas con una VS2 de d ≤ 2: VIDA_HARQ 38 tramas |")
entre("   - **Regla del Cliente:** guarda la fase de la última cabecera DL válida", "\n",
      "   - **Regla del Cliente (reemplazada en la v9, R9-3):** la fase se mueve solo con 2 cabeceras concordantes, y mientras hay una candidata el Cliente calla en las dos VS1. Regla completa abajo, en \"Cambio de modo FD ↔ HD y cambio de fase de VS1\". (La v8 tomaba la fase de una sola cabecera nueva.)")
rep("**VS1 contaminada (R8-4).** El Gateway busca el preámbulo UL en la ventana de cada VS1 (su RX1 decodifica igual).",
    "**VS1 contaminada (R8-4).** El Gateway busca un UL en la ventana de cada VS1. **(v9)** Lo hace con el detector de R9-5 (energía en la banda del canal activo OR preámbulo, abajo); la v8 usaba solo el preámbulo, que no detecta un UL a 0 dB.")
rep("  | Caso | Evacuación (peor) |", "  (v8; **recalculada en la v9 con el offset de captura y el cambio de modo, R9-8, abajo**)\n\n  | Caso | Evacuación (peor) |")
entre("- Con las reglas R8-1 y R8-3 bien implementadas,", "\n",
      "- Con las reglas R8-1 y R8-3 bien implementadas, un Cliente que decodifica cabeceras conoce la VS1 a la trama, y uno que no las decodifica deja de transmitir. La contaminación solo aparece por un error de implementación o de rejilla, y la Prueba 18 la inyecta a propósito (§13.3).\n\n" + B("v9_modo.md").rstrip("\n"))
rep("- El `PlanificadorControl` no programa una VS2 que se solape con una VS1 del calendario.",
    "- El `PlanificadorControl` no programa una VS2 que se solape con una VS1 del calendario.\n- **(v9, R9-2) En FD, d ≤ 2 ciclos.** Una VS2 que necesite más se parte en varias D0. Así la vida HARQ queda acotada (§6.4).")
a = "**Por qué se revisa la regla en FD y no en HD.**"
rep(a, B("v9_det.md") + "\n" + a)
entre("**Alias de la fuga (v8).**", "**Requisito para el módulo IA", B("v9_alias.md") + "\n")

# ---------- §9.3 paso 5 ----------
rep("   - **(v8, R8-7) Estimador con pendiente de fase.**", "   - **(v8, R8-7; reemplazado en la v9 por R9-1, abajo) Estimador con pendiente de fase.**")
rep("A 3 Hz cuesta ~1 dB en el Cliente frente a la media simple (el ruido de ω̂); se acepta a cambio de no depender de una cifra sin medir.",
    "~~A 3 Hz cuesta ~1 dB en el Cliente frente a la media simple~~ **(v9) Incorrecto:** eso valía solo a −27 dB y ε 0.12; a −10 dB costaba 18.6 dB (R9-1).")
entre("     - Hasta medir el CFO de la SI (MT-11, §14), la pendiente es la propuesta.", "\n",
      "     - (v8) Hasta medir el CFO de la SI (MT-11, §14), la pendiente era la propuesta. **(v9)** Reemplazada por R9-1, que no depende de ese valor.\n" + B("v9_sic.md").rstrip("\n"))
rep("con la red del bin DC (con pendiente) en cada slot RX", "con la red del bin DC (**(v9)** con el estimador de R9-1) en cada slot RX")
rep("     - **Criterio, fijado con este resultado** (criterio 12): con el modelo fiel y el tono restado con la red con pendiente,",
    "     - **Criterio, fijado con este resultado** (criterio 12): con el modelo fiel y el tono restado con la red del bin DC (**(v9)** R9-1),")

# ---------- §11 ----------
rep("| Vida HARQ (15 ciclos, §6.4) | 64.6 ms |", "| Vida HARQ (**(v9)** 19 ciclos, §6.4) | 81.8 ms (v6-v8: 15 ciclos, 64.6 ms) |")

# ---------- §12.3 ----------
a = "**(v7) Revisión por grep (solo lectura)**"
rep(a, B("v9_123.md") + "\n" + a)

# ---------- §13.1 ----------
entre("    - **(v8) Requerido, CFO de la SI (M2/M9):**", "    - **(v8) Requerido (fondo de escala):**", B("v9_crit.md"))
rep("\n### 13.2 4a-3 (HD)", "\n" + B("v9_p17det.md") + "\n### 13.2 4a-3 (HD)")

# ---------- §13.3 ----------
rep("- VIDA_HARQ = 15 ciclos (HD) = 30 tramas (FD) desde la 1.ª transmisión.",
    "- **(v9)** VIDA_HARQ = 19 ciclos (HD) = 38 tramas (FD) desde la 1.ª transmisión (v6-v8: 15 / 30).")
rep("La referencia pasa a `ESQ/vida_v8.py`.", "La referencia pasa a `ESQ/vida_v8.py`, y **(v9)** a `ESQ/vida_v9.py` con la VS2 (abajo).")
entre("  - **Ancla:** el Cliente arranca sin fase;", "\n",
      "  - **Ancla (v9, R9-3):** el Cliente arranca sin fase, en la regla de respaldo. Con la primera cabecera DL válida con `fase_vs1` = v en la trama t, calla en las UL j+1..j+4 con j = t + v, pero sigue en respaldo. Con una 2.ª cabecera concordante (misma j) pasa a \"UL en todas las tramas\" y calla exactamente las UL j+1..j+4 y las de cada VS1 siguiente (j + 70·m), para t par e impar y v en 1..70. Con `fase_vs1` = 127 no calla nada y queda en la regla de respaldo.\n  - **(v9) Fase candidata:** con la fase confirmada en j, una cabecera inyectada que apunta a j' ≠ j hace que el Cliente calle en las UL de las dos VS1 hasta 2 cabeceras concordantes. Con 2 que apuntan a j', se mueve a j'. Con 2 que apuntan a j, descarta j'.")
rep("≤ 12 tramas + 2 ciclos en el segundo,", "≤ 12 tramas + 4 ciclos en el segundo (**(v9)**: 2 ciclos de cambio de modo y 2 de VS1 HD; +1 ciclo si se borra una cabecera `modo` = 0 más),")
a = "Cabecera:\n\n- RX ante MCS reservado"
rep(a, B("v9_p18.md") + "\n" + a)
rep("- RX ante MCS reservado o versión ≠ 01: descarta el slot y procesa el control.",
    "- RX ante MCS reservado o versión ≠ 01: descarta el slot y procesa el control.\n- **(v9)** Cabecera blanqueada: ida y vuelta de 88 bits con `prbs9(397, 0x0B5)`; una cabecera sin blanquear no pasa el CRC (salvo 2⁻¹⁶); CRC igual a `SDR.inband_control.crc16` en entradas de 72 bits.")

# ---------- §14 ----------
rep("| MT-09 | Ancho de la fuga DC:",
    "| MT-09 | **(v9)** Además: alias de la fuga para Δ hasta ±30 MHz, en Δ_a = ((Δ + 9.216) mod 18.432) − 9.216 MHz (R9-4); piso con el TX en ceros en cada geometría de captura y banda útil del filtro a 18.432 MSPS (detector, R9-5); DC estático residual con el seguimiento congelado (b de R9-1). Ancho de la fuga DC:")
rep("la propuesta se verificó hasta 100 Hz |",
    "la propuesta se verificó hasta 100 Hz. **(v9)** Además, la estabilidad de ese CFO en 1 s y entre capturas separadas 10 min, que justifica estimar ω con 20 tramas de historia (R9-1) |")
rep("(ganancia RX fija, AGC apagado) |",
    "(ganancia RX fija, AGC apagado). **(v9)** SINR de control antes, durante y después de un hueco propio largo (±0.5 dB) |")

# ---------- §15 ----------
rep("D_max HD = 2, FD = 5 |", "D_max HD = 2, FD = 4 (v8; FD = 5 en la v6-v7) |")
rep("| D_max FD = 4, 23 / 23 tramas (R8-8) |",
    "| D_max FD = 4, 23 / 23 tramas (R8-8) |\n"
    "| E26 | (v8) Red del bin DC con la pendiente de pares de un símbolo: el ruido de ω̂ hundía el control con señal débil y ε alto (Cliente −10 dB: 22.2 dB) | ω de la CPE de la SI + resta de b (R9-1) |\n"
    "| E27 | (v8) VIDA_HARQ de 30 tramas no cubría una VS2 de FD (32 tramas) | 38 tramas / 19 ciclos, d ≤ 2 en FD (R9-2) |\n"
    "| E28 | (v8) Sin señal de vuelta a HD; fase de VS1 movida por una sola cabecera | Bit `modo`, 2 cabeceras concordantes, silencio conservador (R9-3) |\n"
    "| E29 | (v8) Detector de contaminación de solo preámbulo: no detecta un UL a 0 dB | Energía en la banda del canal activo con Δ (R9-5) |\n"
    "| E30 | (v8) PAPR de n = 1 en el slot vacío: 18.2-18.6 dB p99.9 | Blanqueo PRBS-9 de la cabecera (R9-6) |")

rep("La cabecera pasa de 80 a 87 bits (~0.3 dB de HER).", "La cabecera pasa de 80 a 87 bits (~0.3 dB de HER; **(v9)** 88 bits con `modo`, R9-3).")
rep("  - **(v8) Cabecera de 87 bits:**", "  - **(v8) Cabecera de 87 bits (en la v9, 88 bits con `modo` y blanqueo: tabla de la ronda 9 abajo):**")
# ---------- §22 ----------
s = s.rstrip("\n") + "\n\n---\n\n" + B("v9_22.md")
open("ESPEC_v9.md", "w").write(s)
print("ok", len(s.splitlines()), "lineas")

"""Genera ESPEC_v10.md a partir de ESPEC_v9.md con reemplazos exactos y los bloques v10_*.md."""
s = open("ESPEC_v9.md").read()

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
rep("Especificación v9\n\nPropuesta", "Especificación v10\n\nPropuesta")
rep("- v9 = v8 más las correcciones de la **novena verificación**",
    "- v10 = v9 más las correcciones de la **décima verificación** (2 bloqueantes en los requisitos de sensado y 7 pedidos, evidencia en `/tmp/claude-1000/s/890697729072/scratchpad/verif10/`) y las decisiones de la ronda 10 (§0.2e). Criterio: robustez; simplificar donde se pueda.\n- v9 = v8 más las correcciones de la **novena verificación**")
rep("§21 (v7→v8) y **§22 (v8→v9)**.", "§21 (v7→v8), §22 (v8→v9) y **§23 (v9→v10)**.")
rep("los de la v8 en `ESQ/logs8/` y los de la v9 en `ESQ/logs9/`.",
    "los de la v8 en `ESQ/logs8/`, los de la v9 en `ESQ/logs9/` y los de la v10 en `ESQ/logs10/`.")

# ---------- §0.2e ----------
rep("### 0.3 Cambios a `TRANSMISION/ESQUEMA_POR_CABLE/README.md`",
    B("v10_02e.md") + "\n### 0.3 Cambios a `TRANSMISION/ESQUEMA_POR_CABLE/README.md`")
rep("| R9-4 | **Requisito IA generalizado.**", "| R9-4 | **(acotado en la v10 por R10-3)** **Requisito IA generalizado.**")
rep("| R9-5 | **Detector de contaminación** en VS1 y VS2,", "| R9-5 | **(reemplazado en la v10 por R10-1 y R10-2)** **Detector de contaminación** en VS1 y VS2,")
rep("| R9-8 | **Evacuación recalculada**", "| R9-8 | **(recalculada en la v10, R10-7)** **Evacuación recalculada**")
rep("No hace falta una separación mínima entre la VS1 y la VS2 aparte de no solaparse | §6.4, §9.2 |",
    "No hace falta una separación mínima entre la VS1 y la VS2 aparte de no solaparse. **(v10, R10-4)** Sí entre D0 sucesivas: G ≥ 12 ciclos | §6.4, §9.2 |")

# ---------- §6.4 (M1) ----------
rep("2 ciclos (8.6 ms) dan ~4 capturas de 1 ms, lo que cubre el nivel 2 (Top 4 y vecinos). El nivel 3 (19 capturas) se reparte en varias D0. En HD la D0 conserva el rango 1..127 del formato, porque ahí el HARQ no depende de d de la misma forma (el Cliente no transmite sin DL); la vida de 19 ciclos cubre d ≤ 2 en HD con 5 ciclos de margen.",
    "2 ciclos dan una ventana común de 53 350 muestras = 8.68 ms y **3 capturas de 1 ms** (n·(T_r + 1) + T_r ≤ 8.68 ms; la v9 decía ~4, verificador `verif10/modo/evac10.txt`). Con T_retune 0.5 ms serían 5. Eso cubre el nivel 2 (Top 4 y vecinos) en 2-3 D0. El nivel 3 (19 capturas) se reparte en 7 D0. En HD la D0 conserva el rango 1..127 del formato, porque ahí el HARQ no depende de d de la misma forma (el Cliente no transmite sin DL); la vida de 19 ciclos cubre d ≤ 2 en HD con 5 ciclos de margen. **(v10, R10-4) HD con d grande** [V `ESQ/vida_v10.py`, `MODO=hd FAM=una D=4/8/16`, logs `ESQ/logs10/vida_hd_d*.txt`]: d = 4 → 16 ciclos (se combina), d = 8 → 20 ciclos y d = 16 → 28 ciclos. Con d ≥ 8 la 3.ª transmisión que vencería VIDA_HARQ sale como transmisión nueva sin combinar (regla 3). Es benigno: se pierde la ganancia de Chase de ese frame, no el frame, y ACK_ref máximo sigue en 2. No se sube la vida.")
rep("  - **Separación mínima entre VS1 y VS2: no se agrega.** La separación casi no cambia el peor caso: el verificador obtuvo 31 tramas con la VS2 a ≥ 12 tramas de la VS1 y d ≤ 2, contra 32 con la VS2 adyacente (`verif9/harq/vs2_separacion.txt`). La regla sigue siendo solo \"la VS2 no se solapa con una VS1 del calendario\".",
    "  - **Separación mínima entre VS1 y VS2: no se agrega.** La separación casi no cambia el peor caso: el verificador obtuvo 31 tramas con la VS2 a ≥ 12 tramas de la VS1 y d ≤ 2, contra 32 con la VS2 adyacente (`verif9/harq/vs2_separacion.txt`). La regla sigue siendo solo \"la VS2 no se solapa con una VS1 del calendario\".\n"
    "  - **(v10, R10-4) Separación mínima entre D0 sucesivas en FD: G ≥ 12 ciclos libres** entre el fin de una VS2 y el inicio de la siguiente (24 tramas = 51.7 ms; la VS1 puede caer en ese hueco). El verificador mostró que con varias VS2 la vida llegaba a 38-64 tramas (`verif10/harq/log_dos.txt`, `log_sandwich.txt`, `log_tres.txt`). Modelo [V `ESQ/vida_v10.py`, `FAM=dos D=2 G=<g>`, con la VS1 antes, entre o después de las dos VS2 y δ ∈ {(−1,−1), (0,0), (1,1), (−1,1), (1,−1)}; logs `ESQ/logs10/vida_dos_g*.txt`, `vida_una_d2.txt`]:\n\n"
    "    | G (ciclos libres entre D0) | 0 | 4 | 8 | 10 | **12** | 14 | 16 | 19 | Una sola VS2 |\n"
    "    |---|---|---|---|---|---|---|---|---|---|\n"
    "    | Peor 1.ª → 3.ª, datos UL (tramas) | 40 | 40 | 39 | 39 | **32** | 32 | 32 | 32 | 32 |\n"
    "    | Peor 1.ª → 3.ª, datos DL (tramas) | 31 | 30 | 27 | 27 | **27** | 27 | 27 | 27 | 27 |\n"
    "    | ACK vencidos sin pérdidas (máx.) | 9 | 11 | 12 | 12 | 12 | 12 | 12 | 11 | 6 |\n\n"
    "    - Con G ≥ 12 el peor caso es el de una sola VS2, y **VIDA_HARQ = 38 tramas no cambia**. Con G < 12 una pérdida en la 1.ª VS2 y otra en la 2.ª se encadenan en la misma vida.\n"
    "    - Separación VS2-VS1 aparte: **no hace falta**, porque el modelo ya incluye la VS1 entre las dos VS2 (el caso \"sandwich\" del verificador, 35-36 tramas con G = 6).\n"
    "    - **Efecto en el sensado:** una D0 cada 14 ciclos (60.3 ms) como máximo. El nivel 3 (19 capturas, 3 por D0) entra en 7 × 60.3 = 422 ms, muy por debajo de su período de 10-30 s, y el nivel 2 en ≤ 3 D0. La evacuación no cambia: usa la VS1, y la VS2 no se solapa con ella.\n"
    "    - En HD no se exige G: la vida ahí depende de d, no de la separación (arriba).")

# ---------- §9.2: R8-4 con el detector nuevo ----------
rep("**VS1 contaminada (R8-4).** El Gateway busca un UL en la ventana de cada VS1. **(v9)** Lo hace con el detector de R9-5 (energía en la banda del canal activo OR preámbulo, abajo); la v8 usaba solo el preámbulo, que no detecta un UL a 0 dB.\n\n- Si lo detecta, **no** toma la captura. Sigue sin DL",
    "**VS1 contaminada (R8-4).** El Gateway busca un UL en la ventana de cada VS1. **(v10)** Lo hace con el detector por CP de R10-1 (abajo), y solo ese detector dispara la extensión y la vuelta a HD. La v9 usaba energía OR preámbulo, y la v8 solo preámbulo.\n\n- Si lo detecta, la captura va igual a la CNN como \"solo ocupado\" (R10-1), pero no cuenta como la VS1 del canal activo. Sigue sin DL")
rep("- Si la VS1 sigue contaminada al final de la extensión (un Cliente que no cumple la regla), el Gateway **vuelve a HD** y hace la VS1 en HD,",
    "- Si la VS1 sigue contaminada al final de la extensión (un Cliente que no cumple la regla), el Gateway **vuelve a HD** y hace la VS1 en HD (**(v10)** en la trama j+18, R10-7),")

# fase_vs1 en HD (M2)
rep("En HD el campo cuenta igual (medios ciclos), así un mismo Cliente lo lee en los dos modos.",
    "**(v10, R10-5)** En HD el Gateway pone 127 (la VS1 de HD es implícita), y 127 = 127 cuenta como concordante (punto 7 de \"Cambio de modo\", abajo). La v9 contaba igual en HD.")
rep("2. **Concordancia.** \"2 cabeceras concordantes\" son las 2 últimas cabeceras DL válidas que recibió el Cliente, sin importar cuántas tramas perdió entre ellas, con el mismo `modo` y con `fase_vs1` apuntando a la misma trama absoluta j (fase avanzada con el contador de tramas, ±0).",
    "2. **Concordancia.** \"2 cabeceras concordantes\" son las 2 últimas cabeceras DL válidas que recibió el Cliente, sin importar cuántas tramas perdió entre ellas, con el mismo `modo` y con `fase_vs1` apuntando a la misma trama absoluta j (fase avanzada con el contador de tramas, ±0), **o las dos con `fase_vs1` = 127** (v10).")
rep("6. **Lo que no cambia:** el Gateway no cambia la fase de VS1 durante una sesión FD (R8-1). El único cambio legítimo de fase es al pasar a HD y volver, y allí las 2 concordantes las da el arranque.\n",
    "6. **Lo que no cambia:** el Gateway no cambia la fase de VS1 durante una sesión FD (R8-1). El único cambio legítimo de fase es al pasar a HD y volver, y allí las 2 concordantes las da el arranque.\n" + B("v10_modo.md"))

# evacuación (M4)
entre("**Evacuación con el cambio de modo (R9-8).**",
      "**UL en una VS2 de FD (R8-5, aplica R7-6 a la D0).**",
      B("v10_evac.md") + "\n")

# VS2
rep("- El Gateway descarta toda captura VS2 en la que detecte preámbulo UL (no la re-intenta en la misma VS2, que es de canales que no son el activo).",
    "- **(v10)** Una captura VS2 marcada por el detector (R10-1) va a la CNN como \"solo ocupado\" y no se re-intenta en la misma VS2. Ya no se descarta.")
rep("- **(v9, R9-2) En FD, d ≤ 2 ciclos.** Una VS2 que necesite más se parte en varias D0. Así la vida HARQ queda acotada (§6.4).",
    "- **(v9, R9-2) En FD, d ≤ 2 ciclos.** Una VS2 que necesite más se parte en varias D0. Así la vida HARQ queda acotada (§6.4).\n- **(v10, R10-4) En FD, G ≥ 12 ciclos libres entre D0 sucesivas** (del fin de una VS2 al inicio de la siguiente). Con varias VS2 más juntas la vida llegaba a 39-40 tramas (§6.4).")

# detector (B1)
entre("**(v9, R9-5) Detector de contaminación por UL en las capturas de sensado (VS1 y VS2).**",
      "**Por qué se revisa la regla en FD y no en HD.**",
      B("v10_det.md") + "\n")

# línea 776: MT-11 -> MT-12
rep("[S: MT-09 la mide con el TX habilitado sin tramas; MT-11 el aislamiento hacia RX2]",
    "[S: MT-09 la mide con el TX habilitado sin tramas; **MT-12** el aislamiento hacia RX2 (la v9 decía MT-11, que mide hacia RX1)]")

# alias (B2)
entre("**Alias de la fuga (v8, generalizado en la v9 como R9-4).**",
      "**Requisito para el módulo IA (otro chat; este agente no modifica `IA/`):**",
      B("v10_alias.md") + "\n")
rep("**Requisito para el módulo IA (otro chat; este agente no modifica `IA/`):** en §12.3. [S: nivel, ancho y alias de la fuga en RX2 con el TX habilitado sin tramas, MT-09 y MT-11.]",
    "**Requisito para el módulo IA (otro chat; este agente no modifica `IA/`):** en §12.3. [S: nivel, ancho y alias de la fuga en RX2 con el TX habilitado sin tramas y deshabilitado, MT-09 y MT-12.]")

# ---------- §9.3 paso 5 (M3) ----------
rep("residuo de −4.8 a −13.5 dB re ruido del bin en todo TNR y CFO).\n",
    "residuo de −4.8 a −13.5 dB re ruido del bin en todo TNR y CFO). **(v10)** Se usa solo en la 1.ª trama tras un reinicio de la CPE (punto 7).\n" + B("v10_sic.md"))

# ---------- §12.3 ----------
rep("| `IA/inferencia.py` (`SpectralOccupancyMap`) o el `CognitiveEngine` que le entrega las capturas | **(v8, R8-6)** En **toda captura",
    "| `IA/inferencia.py` (`SpectralOccupancyMap`) o el `CognitiveEngine` que le entrega las capturas | **(v8, R8-6; la regla de alias de esta fila está reemplazada por R9-4 y R10-3, ver la tabla de la v10)** En **toda captura")
rep("| `IA/` (pedido al otro chat, no lo cambia este agente) | `SpectralOccupancyMap` / `CognitiveEngine` | **(v9, R9-4)** (1)",
    "| `IA/` (pedido al otro chat, no lo cambia este agente) | `SpectralOccupancyMap` / `CognitiveEngine` | **(v9, R9-4; reemplazado por la fila de la v10: el punto (3) ya no existe)** (1)")
rep("**(v9) Salidas versionadas a regenerar con la migración.**",
    B("v10_123.md") + "\n**(v9) Salidas versionadas a regenerar con la migración.**")

# ---------- §13.1 criterios 12 y 13 ----------
entre("    - **(v8, ampliado en la v9) Requerido, CFO de la SI y señal débil (M2/M9, R9-1):**",
      "    - **(v7, v8, v9) Requerido (fase HD de arranque):**",
      B("v10_crit.md"))
entre("13. **(v9, R9-5) Detector de contaminación en las capturas de sensado.**",
      "### 13.2 4a-3 (HD): ya no hay regresión separada",
      B("v10_p17det.md") + "\n")

# ---------- §13.3 Prueba 18 ----------
rep("→ la 3.ª transmisión se combina con las dos anteriores (peor: 25 tramas FD, 12 ciclos HD,",
    "→ la 3.ª transmisión se combina con las dos anteriores (peor **sin VS2**: 25 tramas FD, 12 ciclos HD; **con VS2, 32 tramas FD y 14 ciclos HD**, caso de abajo;")
rep("\nCabecera:\n\n- RX ante MCS reservado",
    "\n" + B("v10_p18.md") + "\nCabecera:\n\n- RX ante MCS reservado")

# ---------- §14 ----------
rep("| MT-11 | Aislamiento intra-placa TX1→RX1:",
    "| MT-09 (v10) | Fuga y alias con el **TX deshabilitado**; tiempo de deshabilitar/habilitar el TX; atenuación del diezmado en el alias para Δ = 18 y 36 MHz (R10-3). El piso con el TX en ceros ya no es referencia del detector (R10-1) |\n| MT-11 | Aislamiento intra-placa TX1→RX1:")
rep("| MT-14 | Latencia RX→TX:",
    "| MT-12 | **(v10)** Aislamiento intra-placa TX1→RX2 y **nivel de la fuga de portadora en RX2** con el TX habilitado sin tramas, en la VS1 y en la VS2 (§9.2; la v9 lo atribuía a MT-11) |\n| MT-14 | Latencia RX→TX:")

# ---------- §15 ----------
rep("| E30 | (v8) PAPR de n = 1 en el slot vacío: 18.2-18.6 dB p99.9 | Blanqueo PRBS-9 de la cabecera (R9-6) |\n",
    "| E30 | (v8) PAPR de n = 1 en el slot vacío: 18.2-18.6 dB p99.9 | Blanqueo PRBS-9 de la cabecera (R9-6) |\n" + B("v10_15.md"))
rep("| E29 | (v8) Detector de contaminación de solo preámbulo: no detecta un UL a 0 dB | Energía en la banda del canal activo con Δ (R9-5) |",
    "| E29 | (v8) Detector de contaminación de solo preámbulo: no detecta un UL a 0 dB | Energía en la banda del canal activo con Δ (R9-5; reemplazado por R10-1, E31) |")


# ---------- referencias viejas (v10) ----------
rep("**(v9)** ≈ 289 ms con el cambio de modo, R9-8) | §9.2 |",
    "**(v9)** ≈ 289 ms con el cambio de modo, R9-8; **(v10)** 289.9 ms con la VS1 HD en j+18, R10-7) | §9.2 |")
rep("(+1 ciclo si se borra una cabecera `modo` = 0 más), que es lo que da ≤ 293 ms de evacuación (§9.2).",
    "(+1 ciclo si se borra una cabecera `modo` = 0 más), que es lo que da ≤ 293 ms de evacuación (§9.2). **(v10)** Reemplazado por el caso \"VS1 HD en j+18\" de abajo (≤ 289.9 ms).")
rep("piso con el TX en ceros en cada geometría de captura y banda útil del filtro a 18.432 MSPS (detector, R9-5);",
    "piso con el TX en ceros en cada geometría de captura (**(v10)** ya no es referencia del detector, fila siguiente) y banda útil del filtro a 18.432 MSPS;")

# ---------- §23 ----------
s = s.rstrip("\n") + "\n\n---\n\n" + B("v10_23.md")

open("ESPEC_v10.md", "w").write(s)
print("ESPEC_v10.md", s.count("\n"), "lineas")

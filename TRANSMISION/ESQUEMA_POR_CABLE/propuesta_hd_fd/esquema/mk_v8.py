"""Genera ESPEC_v8.md a partir de ESPEC_v7.md con reemplazos exactos."""
s = open("ESPEC_v7.md").read()

def rep(a, b, n=1):
    global s
    c = s.count(a)
    assert c == n, (c, a[:90])
    s = s.replace(a, b)

def entre(a, b, nuevo, incluir_b=False):
    global s
    i = s.index(a); j = s.index(b, i)
    if incluir_b:
        j += len(b)
    s = s[:i] + nuevo + s[j:]

# ---------- encabezado ----------
rep("Especificación v7\n\nPropuesta", "Especificación v8\n\nPropuesta")
rep("- v7 = v6 más las correcciones de la **séptima verificación**",
    "- v8 = v7 más las correcciones de la **octava verificación** (1 bloqueante y 8 menores, evidencia en `/tmp/claude-1000/s/890697729072/scratchpad/verif8/`) y las decisiones de la ronda 8 (§0.2c). R7-3 (red del tono) quedó validada por el verificador con huecos de hasta 231 tramas.\n- v7 = v6 más las correcciones de la **séptima verificación**")
rep("§19 (v5→v6) y **§20 (v6→v7)**.", "§19 (v5→v6), §20 (v6→v7) y **§21 (v7→v8)**.")
rep("y los nuevos de la v7 en `ESQ/logs7/`.", "los de la v7 en `ESQ/logs7/` y los de la v8 en `ESQ/logs8/`.")

# ---------- §0.2b: R7-2 y R7-5 quedan modificadas; §0.2c ----------
rep("| R7-6 | **Salto en FD:**", "| R7-6 | **Salto en FD:**")
rep("Así Ĥ_SI, la CPE y el tono se siguen actualizando | §9.2, §9.3 paso 5 |",
    "Así Ĥ_SI, la CPE y el tono se siguen actualizando. **(v8)** El relleno es PRBS-15 (M1) | §9.2, §9.3 paso 5 |")
rep("Solo calla en las 4 tramas UL del **calendario de VS1** (fijado al habilitar FD),",
    "Solo calla en las 4 tramas UL del **calendario de VS1** (**(v8)** ya no se fija con una D0: ver R8-1),")
rep("| R7-5 | **Fuga del TX en la VS2:** el TX queda habilitado (en ceros) y el canal activo se descarta de toda captura VS2.",
    "| R7-5 | **Fuga del TX en la VS2:** el TX queda habilitado (en ceros) y el canal activo se descarta de toda captura VS2 (**(v8)** ampliado a toda captura con LO de RX ≠ LO de TX y al alias: R8-6).")
a = "### 0.3 Cambios a `TRANSMISION/ESQUEMA_POR_CABLE/README.md`"
rep(a, open("v8_02c.md").read() + "\n" + a)

# ---------- §0.3: M8 ----------
rep("\"Los Formatos A/B/D (DL, en #254/#255/#257) y C/D1 (UL, en #252/#253/#259) se decodifican…\"",
    "\"Los Formatos A, B y D (D0 y D1; los cuatro DL, Gateway→Cliente, en #254/#255/#257) y C (UL, Cliente→Gateway, en #252/#253/#259) se decodifican…\"")

# ---------- §4 cabecera ----------
rep("## 4. Cabecera PHY v2 (10 B) [V `ESQ/sim_cab_harq.py`]", "## 4. Cabecera PHY v2 (87 bits desde la v8) [V `ESQ/sim_cab_harq.py`, `ESQ/cab8.py`]")
entre("| N_frames | 3 | 0..4; 5..7 reservados |", "HER [V; modelo por subportadora, no depende del CP]:", open("v8_cab.md").read().rstrip("\n") + "\n", incluir_b=True)
rep("ACK_ref fuera de rango (en HD, 3-6; en FD, 6)", "ACK_ref fuera de rango (en HD, 3-6; en FD, 5-6)")

# ---------- §6.3 D_max ----------
rep("| FD | **5** | 0..5 | 4 (5 con un preámbulo DL perdido adyacente) |",
    "| FD | **4** (v8; era 5) | 0..4 | 4 (también con preámbulos DL o UL perdidos adyacentes, con la regla R7-2) |")
rep("Valores reservados: 3-6 en HD y 6 en FD; 7 = sin ACK.",
    "Valores reservados: 3-6 en HD y **5-6 en FD**; 7 = sin ACK.\n\n"
    "**(v8) D_max FD = 4.** Con la regla de la v6 (\"UL k+1 solo tras DL k\") un DL perdido junto a la VS1 suprimía además un UL portador y el retraso llegaba a 5. Con R7-2 el UL portador existe aunque se pierda el DL, y el retraso máximo es **4** con uno o dos preámbulos extra, DL o UL [V verificador `verif8/harq/vida8.txt`; mío `ESQ/vida_v8.py`, `ESQ/logs8/ackref_r7_dmax*.txt`]. Por eso D_max baja a 4: el NACK por vencimiento llega una trama antes y la vida HARQ baja (§6.4). En la regla de respaldo (R8-3, Cliente sin contador) un DL perdido junto a la VS1 puede volver a pedir 5: ahí vence D_max y sale una RTX redundante que la deduplicación elimina, el mismo caso aceptado en HD. El receptor nunca emite ACK_ref > D_max (la entrada vencida sale de la cola).")
rep("En FD, con las 4 tramas DL omitidas desde j, las 4 UL omitidas (j+1..j+4) liberan los portadores DL j+4..j+7. Esos portadores llevan los ACK de UL j−3..j con ACK_ref = 4, y DL j+8 vuelve a 0 [C].",
    "En FD, con las 4 tramas DL omitidas desde j, las 4 UL omitidas (j+1..j+4) liberan los portadores DL j+4..j+7. Esos portadores llevan los ACK de UL j−3..j con ACK_ref = 4, y DL j+8 vuelve a 0 [C]. Es exactamente D_max FD.")
rep("| FD | DL k → UL k+2 (d = 2 tramas) |", "| FD | DL k → UL k+2 (d = 2 tramas) |")

# ---------- §6.4 vida ----------
rep("| **VIDA_HARQ** | 30 tramas | 30 tramas | 15 ciclos | 15 ciclos |",
    "| **(v8)** Con R7-2 y **D_max FD = 4**, un preámbulo DL o UL extra sin perder la 2.ª / perdiendo la 2.ª / perdiendo la 2.ª más dos extra mixtos | 19 / **23** / 23 tramas | 19 / **23** / 23 tramas | 10 / 12 / 12 ciclos | 10 / 12 / **13** ciclos |\n"
    "| **VIDA_HARQ** | 30 tramas | 30 tramas | 15 ciclos | 15 ciclos |")
rep("- **(v7)** Con la regla de UL de FD nueva (R7-2: UL en todas las tramas salvo el calendario de VS1) las cifras FD no cambian (`ESQ/logs7/vida_regla7.txt`, `vida_regla7_doble.txt`): el peor caso lo fijan los preámbulos perdidos, no la habilitación del UL.",
    "- **(v7, corregido en la v8)** La v7 decía que con R7-2 dos pérdidas extra daban 20 / 25 tramas: el modelo solo combinaba pares de preámbulos DL. Con pares mixtos DL/UL y D_max 5 el peor es **25 / 25** (verificador `verif8/harq/vida8.txt`; mío `ESQ/logs8/vida_r7_doble_dmax5.txt`). Con D_max 4 (v8): **23 / 23** (`ESQ/logs8/vida_r7_doble_dmax4.txt`). VIDA_HARQ de 30 tramas / 15 ciclos se mantiene: margen de 7 tramas en FD y 2 ciclos en HD.")

# ---------- §9.2 ----------
rep("**Regla del UL en FD (R7-2, propuesta).** El Cliente transmite el UL de **todas** las tramas (con datos o vacío), aunque no haya detectado el DL anterior. Solo calla en tres casos:",
    "**Regla del UL en FD (R7-2, con el calendario y el respaldo de la v8).** El Cliente transmite el UL de **todas** las tramas (con datos o vacío), aunque no haya detectado el DL anterior, mientras tenga el contador de VS1 confirmado. Calla en el calendario de VS1, en las VS2 y con el enlace caído:")
entre("1. **Calendario de VS1:** las UL j+1..j+4", "**Por qué se revisa la regla en FD y no en HD.**", open("v8_cal.md").read() + "\n")
rep("| VS1 | Implícita (el Gateway omite el DL) | Calendario fijado una vez; protegido por la detección de preámbulo UL en el Gateway |",
    "| VS1 | Implícita (el Gateway omite el DL) | **(v8)** Regla determinista sobre `fase_vs1` de cada cabecera DL; respaldo a la regla de la v6 sin contador confirmado; extensión de hasta 8 tramas y N = 1 VS1 contaminada |")
rep("| \"El Cliente nunca transmite si el Gateway no está\" | Sí | No, hasta 24 tramas. En el banco no importa: el FD es solo de banco y por cable (§0.1), sin emisión al aire |",
    "| \"El Cliente nunca transmite si el Gateway no está\" | Sí | **(v8)** Casi: a lo sumo 4 tramas DL después de la última cabecera (R8-3). En el banco no importa igual: el FD es solo de banco y por cable (§0.1) |")
rep("| Presupuesto de reacción RX→TX | 2.987 ms (MT-14) | No hace falta para habilitar el UL; solo rige T_ack ≤ 3.265 ms (§6.2) |",
    "| Presupuesto de reacción RX→TX | 2.987 ms (MT-14) | Con contador confirmado no hace falta; **(v8)** en la regla de respaldo vuelve a regir el de la v6 (2.987 ms), más T_ack ≤ 3.265 ms (§6.2) |")
rep("| Vida HARQ FD [V `ESQ/vida_v7.py --regla7`] | 25 tramas (un extra), 22 / 26 (dos extra DL / UL) | 25 tramas (un extra), **20 / 25** (dos extra) |",
    "| Vida HARQ FD, 2.ª perdida [V `ESQ/vida_v8.py`] | 25 tramas (un extra), 25 / 26 (dos extra, DL / UL), D_max 5 | **(v8)** 23 / 23 tramas (uno o dos extra mixtos), D_max 4 |")
entre("**Fuga del TX propio durante la VS2 (R7-5, nuevo en la v7).**", "### 9.3 SIC", open("v8_vs2.md").read() + "\n")

rep("- Las 7150 subportadoras de datos llevan **relleno conocido**: bits en 0 pasados por el aleatorizador y el FEC del MCS vigente (la misma cadena que un frame, así la potencia y el PAPR no cambian).",
    "- Las 7150 subportadoras de datos llevan **relleno PRBS-15 (v8, M1)**: secuencia x¹⁵ + x¹⁴ + 1 (la de ITU-T O.150), estado inicial 0x7FFF al habilitar el TX, que corre sin reiniciarse sobre los slots vacíos sucesivos; sus bits se mapean **directo** a la constelación del MCS vigente, sin FEC (no hace falta decodificarlo). La cadena no tiene aleatorizador: la v7 decía \"bits en 0 por el aleatorizador y el FEC\", y ceros por el K=7 dan una salida casi constante con PAPR de 25 dB. Con PRBS-15 la potencia media es la de la constelación y el PAPR es el de datos [V `ESQ/papr8.py`, `ESQ/logs8/papr.txt`, 40 slots, sobremuestreo ×4]:\n\n"
    "  | Relleno | PAPR p99.9 (BPSK / QPSK / 64QAM) | Máximo |\n  |---|---|---|\n"
    "  | Ceros por el FEC K=7 (v7) | 24.5 / 24.5 / 24.9 dB | 25.3-25.7 dB |\n"
    "  | **PRBS-15 directo (v8)** | **10.5 / 10.6 / 10.5 dB** | 13.6-15.9 dB |\n"
    "  | Datos aleatorios (referencia) | 10.5 / 10.5 / 10.5 dB | 13.5-14.0 dB |\n")

# ---------- §9.3 paso 5 y ADC ----------
entre("   - **Desde cuántas tramas.**", "   - **Por qué no se deshabilita en las tramas omitidas (sensibilidad, ronda 6).**", open("v8_935.md").read())

# ---------- §10 ----------
# (sin cambios)

# ---------- §12.3 ----------
rep("| `IA/inferencia.py` (`SpectralOccupancyMap`) o el `CognitiveEngine` que le entrega las capturas | En toda captura VS2, ignorar la lectura del canal en el que el nodo transmite (tampoco como `evidencia_parcial`): la fuga del TX habilitado cae en su tramo central (§9.2, R7-5). Si MT-09 muestra una falda > 3 MHz, extender a los tramos vecinos que toque |",
    "| `IA/inferencia.py` (`SpectralOccupancyMap`) o el `CognitiveEngine` que le entrega las capturas | **(v8, R8-6)** En **toda captura cuyo LO de RX difiera del LO de TX** (VS2 y capturas re-sintonizadas en geometría VS1 de `cola_confirmacion_vs1()` sobre otro canal), ignorar la lectura del canal en el que el nodo transmite, también como `evidencia_parcial`. Además, si \\|f_TX − f_LO_RX\\| cae entre 9.216 y 18.432 MHz, excluir el tramo donde cae el alias de la fuga (f_TX − f_LO_RX ∓ 18.432 MHz) y sus dos vecinos, salvo que MT-09 muestre el alias bajo el piso calibrado. Si MT-09 muestra una falda > 3 MHz, extender a los tramos vecinos que toque (§9.2) |")
rep("**(v7) Revisión por grep (solo lectura)**", open("v8_123.md").read() + "\n**(v7) Revisión por grep (solo lectura)**")
rep("| `.claude/agents/tvws-transmision-proposer.md` línea 32 | Ya está en la lista de D-A; lo edita una persona |",
    "| `.claude/agents/tvws-transmision-proposer.md` línea 32 | Ya está en la lista de D-A; lo edita una persona |\n"
    "| **(v8)** `LINK_BUDGET/app.py` línea 329 (\"…frente a los 90-110 dB típicamente necesarios en IBFD\") | Texto de la calculadora sobre el FD **de campo** (IBFD con antenas): correcto en ese contexto. No es un gate del banco |")
rep("  - **(v7) Slot vacío:** `armar_slot` acepta `frames_mac = []` y arma el slot completo con N_frames = 0 y relleno conocido (§9.2); `demodular_slot` devuelve la cabecera y el control y no decodifica datos.",
    "  - **(v7, v8) Slot vacío:** `armar_slot` acepta `frames_mac = []` y arma el slot completo con N_frames = 0 y relleno **PRBS-15** (§9.2); `demodular_slot` devuelve la cabecera y el control y no decodifica datos. **Caso explícito nuevo en `test_trama_slot.py` (M9):** slot vacío DL y UL, en HD y en el UL FD con la guarda interna, con CFO y multitrayecto: cabecera con N_frames = 0 y `fase_vs1` recuperados, palabra de control correcta, ningún frame entregado, y PAPR del slot (p99.9 de la potencia instantánea, sobremuestreo ×4) ≤ 11 dB.\n"
    "  - **(v8) Cabecera de 87 bits:** `codificar_cabecera` / `decodificar_cabecera` (líneas 112-144) con `fase_vs1` y como vector de bits; repetición 2 × 186 + 25.")

# ---------- §13.1 Prueba 17 ----------
rep("8. **VS1 FD**: 4 tramas DL omitidas desde una trama par j y las UL j+1..j+4 del calendario de VS1 (R7-2). El Cliente no transmite durante el silencio. **(v7)** Si el Gateway detecta un preámbulo UL dentro de la ventana de la VS1, descarta esa captura para el sensado y re-ancla el calendario (§9.2).",
    "8. **VS1 FD**: 4 tramas DL omitidas desde una trama par j y las UL j+1..j+4 del calendario de VS1. El Cliente no transmite durante el silencio. **(v8)** El calendario sale de `fase_vs1` (R8-1); los casos de calendario están en la Prueba 18 y aquí se corre uno de punta a punta: el Cliente aprende la fase de las cabeceras DL de la cadena completa (con SIC, SIR_in −24) y calla exactamente las UL j+1..j+4 en 10 VS1 seguidas.")
rep("si se borra el preámbulo del DL k (o de N < 24 DL seguidos), el Cliente **transmite igual** el UL k+1 (slot vacío si no tiene datos).",
    "si se borra el preámbulo del DL k (o de hasta 3 DL seguidos, **(v8)** con el contador confirmado: R8-3), el Cliente **transmite igual** el UL k+1 (slot vacío si no tiene datos); desde la 4.ª trama DL sin cabecera aplica la regla de respaldo (criterio 9a).")
rep("9b. **Slot vacío (v7, R7-1)**:", "9a. **(v8) Respaldo sin contador (R8-3)**: borrando todas las cabeceras DL desde la trama k, el Cliente sigue con \"UL en todas las tramas\" hasta la k+3 y desde la 4.ª trama DL esperada sin cabecera pasa a \"UL k+1 solo tras DL k\"; con la primera cabecera válida vuelve.\n9b. **Slot vacío (v7, R7-1)**:")
rep("    - **(v7) Requerido (fase HD de arranque):** con el TX propio en un slot de cada ciclo y el tono restado en los slots RX y re-estimado cada ciclo, el control del deseado en los slots RX da 0 fallos en ≥ 299 palabras con SIR_in −24 y −27 dB en los dos lados (evidencia en §9.3 paso 5).",
    open("v8_crit12.md").read().rstrip("\n"))
rep("    - **Requerido (detección de deshabilitación):**",
    "    - **(v8) Requerido (re-estimación tras cambio de LO, M9):** se cambia el LO (salto, o re-sintonía de prueba) con un salto de fase aleatorio de la SI y un canal de SI nuevo. El nodo no decodifica en FD con la Ĥ_SI ni el tono del LO anterior: pasa a HD, completa M = 20 slots propios y vuelve a FD en \"CPE por símbolo\". Después de volver, el control cumple el criterio 5 y el SINR de datos queda a ≤ 1 dB del de antes del cambio. Se verifica además que, si se omitiera la re-estimación, el control falla (la prueba detecta el error).\n"
    "    - **Requerido (detección de deshabilitación):**")

# ---------- §13.3 Prueba 18 ----------
rep("  - **Caso VS1 en FD**: ACK_ref = 4 sin vencer D_max.", "  - **Caso VS1 en FD**: ACK_ref = 4 sin vencer D_max (= 4 desde la v8).")
rep("  - **VS1 + preámbulo DL perdido adyacente**: ACK_ref = 2 (HD) / 5 (FD) sin NACK espurio.",
    "  - **VS1 + preámbulo DL o UL perdido adyacente**: ACK_ref = 2 (HD) / **4** (FD, con R7-2) sin NACK espurio. **(v8)** En la regla de respaldo (R8-3) el mismo caso pide 5: vence D_max = 4, sale una RTX redundante y la deduplicación la elimina (se verifica que no se entrega duplicado).")
rep("Con dos preámbulos DL perdidos además de la 2.ª transmisión (peor: 26 tramas FD, 13 ciclos HD) también.",
    "Con dos preámbulos DL o UL perdidos además de la 2.ª transmisión también (**(v8)** peor: **25 tramas FD con D_max 5 y 23 con D_max 4**, 13 ciclos HD; la v7 decía 26 tramas, que era la regla de la v6). La referencia pasa a `ESQ/vida_v8.py`.")
rep("- **(v7)** Regla del UL en FD (R7-2): el UL sale aunque falte el DL anterior; solo calla en el calendario de VS1 (UL j+1..j+4), en VS2 anunciadas y tras 24 tramas sin DL.",
    "- **(v7)** Regla del UL en FD (R7-2): el UL sale aunque falte el DL anterior; solo calla en el calendario de VS1 (UL j+1..j+4), en VS2 anunciadas y tras 24 tramas sin DL.\n" + open("v8_p18.md").read().rstrip("\n"))

# ---------- §14 ----------
rep("y, **(v7)**, en la geometría VS2 (LO de RX a ±3 MHz del canal activo): nivel en RX2 en el tramo central del canal activo y en los vecinos (§9.2) |",
    "y, **(v7)**, en la geometría VS2 (LO de RX a ±3 MHz del canal activo): nivel en RX2 en el tramo central del canal activo y en los vecinos (§9.2). **(v8)** Además: (a) **alias de la fuga** con el LO de RX a ±12-15 MHz del LO de TX (cae a f − 18.432 MHz dentro de la captura); (b) **estado fijo del seguimiento de DC del AD9361**: se especifica RF DC tracking y BB DC tracking **congelados tras la calibración de arranque** (no adaptativos durante FD), porque un seguimiento adaptativo cambia la componente b del tono mientras la SIC la tiene estimada; MT-09 mide la fuga en los dos estados y verifica que congelado la componente b sea estable (≤ 1 dB y ≤ 5° en 1 min) |")
rep("| MT-11 | Aislamiento intra-placa TX1→RX1: P_SI en el puerto RX, para SIR_in |",
    "| MT-11 | Aislamiento intra-placa TX1→RX1: P_SI en el puerto RX, para SIR_in. **(v8)** Además, **frecuencia relativa entre el LO de TX y el de RX** de la misma placa (el CFO de la SI): tono CW por TX1, captura de 1 s en RX1 con los dos LO a la misma frecuencia nominal, frecuencia del tono recibido por ajuste de fase lineal; en los canales 14, 33 y 51 y a 3 temperaturas de placa. Es el parámetro que dimensiona la red del bin DC (§9.3 paso 5): la propuesta se verificó hasta 100 Hz |")
rep("| MT-14 | Latencia RX→TX: (b) más Δ_loop para el TA; HD p99 < 2.08 ms (\"UL k tras DL k\", sin cambio); T_ack y T_rtx ≤ 3.265 ms (§6.2). **(v7)** Se retiran los umbrales FD de reacción de la v6 (0.83 / 2.98 ms): en FD el UL no depende del DL anterior |",
    "| MT-14 | Latencia RX→TX: (b) más Δ_loop para el TA; HD p99 < 2.08 ms (\"UL k tras DL k\", sin cambio); T_ack y T_rtx ≤ 3.265 ms (§6.2). **(v8)** Vuelve el umbral FD de p99 < 2.98 ms para la regla de respaldo (\"UL k+1 solo tras DL k\", R8-3); el de 0.83 ms sigue retirado |")
rep("  - MT-14: agregar Δ_loop en (b). **(v7)** En FD el UL ya no depende del DL anterior (R7-2), así que los umbrales FD de reacción de la v6 (0.83 / 2.98 ms) se retiran; en FD solo rige T_ack, T_rtx ≤ 3.265 ms (§6.2). El criterio de HD (p99 < 2.08 ms, \"UL k tras DL k\") no cambia.",
    "  - MT-14 (fila de la tabla, línea 196, y texto, líneas 657 y 678): agregar Δ_loop en (b). **(v8)** En FD con contador confirmado el UL no depende del DL anterior (R7-2); en la regla de respaldo (R8-3) sí, con p99 < 2.98 ms (\"UL k+1 solo tras DL k\"). El umbral de 0.83 ms de la v6 queda retirado. La fila 196 (\"regla 'UL solo tras DL' (también por trama en full-duplex)\") pasa a \"(en full-duplex, solo en la regla de respaldo sin contador de VS1)\". El criterio de HD (p99 < 2.08 ms) no cambia.")
rep("| MT-21 | Degradación FD: SIR_in tolerable, G, E y ρ, control en #252/#253/#259 y #254/#255/#257, estado del seguimiento de DC. Mide EVM relativa (degradación), no el piso absoluto |",
    "| MT-21 | Degradación FD: SIR_in tolerable, G, E y ρ, control en #252/#253/#259 y #254/#255/#257, estado del seguimiento de DC. Mide EVM relativa (degradación), no el piso absoluto. **(v8)** Con el fondo de escala del ADC fijo en el punto de operación FD (ganancia RX fija, AGC apagado) |")

# ---------- §15 ----------
rep("| E20 | (v6) Fuga del TX habilitado en la VS2: cae dentro del canal activo (LO de RX a ±3 MHz), no en el DC | Canal activo descartado de toda captura VS2 (R7-5; requisito para IA) |",
    "| E20 | (v6) Fuga del TX habilitado en la VS2: cae dentro del canal activo (LO de RX a ±3 MHz), no en el DC | Canal activo descartado de toda captura VS2 (R7-5; requisito para IA) |\n" + open("v8_err.md").read().rstrip("\n"))

# ---------- §21 ----------
s = s.rstrip("\n") + "\n\n---\n\n" + open("v8_21.md").read()
open("ESPEC_v8.md", "w").write(s)
print("ok", len(s.splitlines()))

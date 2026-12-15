"""Genera ESPEC_v7.md a partir de ESPEC_v6.md con reemplazos exactos (cada uno debe aparecer una vez)."""
import re
s = open("ESPEC_v6.md").read()
R = []

def rep(a, b, n=1):
    global s
    c = s.count(a)
    assert c == n, (c, a[:80])
    s = s.replace(a, b)

# ---------- encabezado ----------
rep("Especificación v6\n\nPropuesta", "Especificación v7\n\nPropuesta")
rep("- v6 = v5 (confirmada con menores en la quinta verificación) más las **decisiones de la ronda 6**, que el coordinador comunicó como delegadas por el usuario con un criterio: robustez del enlace (tolerancia a pérdidas) antes que throughput. Esas decisiones están en §0.2 y no se reabren acá.",
    "- v7 = v6 más las correcciones de la **séptima verificación** (1 bloqueante y 7 menores, evidencia en `/tmp/claude-1000/s/890697729072/scratchpad/verif7/`) y las decisiones de la ronda 7 (§0.2b). El criterio sigue siendo la robustez del enlace antes que el throughput.\n- v6 = v5 más las **decisiones de la ronda 6**, que el coordinador comunicó como delegadas por el usuario. Esas decisiones están en §0.2 y no se reabren acá.")
rep("- Las tablas de cambios entre versiones están en §16 (v2→v3), §17 (v3→v4), §18 (v4→v5) y §19 (v5→v6).",
    "- Las tablas de cambios entre versiones están en §16 (v2→v3), §17 (v3→v4), §18 (v4→v5), §19 (v5→v6) y **§20 (v6→v7)**.")
rep("Los logs de esta versión están en `ESQ/logs6/`.", "Los logs de la v6 están en `ESQ/logs6/` y los nuevos de la v7 en `ESQ/logs7/`.")

# ---------- §0.2 D-A: "sin mapeo que dependa del modo" ----------
rep("Razones: una sola trama en todas partes, sin mapeo que dependa del modo;",
    "Razones: una sola trama en todas partes, sin mapeo **en frecuencia** que dependa del modo (en el tiempo sí hay una diferencia: el UL FD lleva la guarda interna de 430 muestras entre n = 9 y n = 10, §9.1 y §12.3);")
rep("| TX | En operación el TX nunca se deshabilita: manda ráfagas de ceros. Solo se deshabilita al arrancar o al parar, y después se re-estiman Ĥ_SI y el tono antes de habilitar FD | §9.3 paso 5 y criterio 12 de la Prueba 17 |",
    "| TX | En operación el TX nunca se deshabilita. Solo se deshabilita al arrancar o al parar, y después se re-estiman Ĥ_SI y el tono antes de habilitar FD. **(v7)** Ya no manda tramas en ceros fuera de las VS1: ver §0.2b | §9.3 paso 5 y criterio 12 de la Prueba 17 |\n\n"
    "### 0.2b Decisiones de la ronda 7\n\n"
    "| # | Decisión | Dónde |\n|---|---|---|\n"
    "| R7-1 | **En FD queda prohibida la trama propia en ceros fuera de las VS1** (decisión del coordinador). Un slot sin datos se transmite igual como **slot vacío**: preámbulo, cabecera (N_frames = 0, con ACK), pilotos, control y relleno conocido en las subportadoras de datos. Así Ĥ_SI, la CPE y el tono se siguen actualizando | §9.2, §9.3 paso 5 |\n"
    "| R7-2 | **Regla del UL en FD (propuesta):** el Cliente transmite el UL de **todas** las tramas, aunque haya perdido el DL anterior. Solo calla en las 4 tramas UL del **calendario de VS1** (fijado al habilitar FD), en las VS2 anunciadas con D0 y después del timeout de enlace caído. La regla \"UL solo tras DL\" sigue vigente en HD (campo y 4a-3) | §9.2 |\n"
    "| R7-3 | **Red de seguridad del tono:** en toda trama propia sin señal (VS1, VS2, enlace caído, o un hueco por falla) el tono se sigue por el bin DC (nulo en las dos señales), **desde la primera trama del hueco** | §9.3 paso 5 |\n"
    "| R7-4 | **Fase HD de arranque:** el tono se resta en los slots RX y se re-estima cada ciclo con el slot propio | §9.3 paso 5 |\n"
    "| R7-5 | **Fuga del TX en la VS2:** el TX queda habilitado (en ceros) y el canal activo se descarta de toda captura VS2. Es un requisito para el módulo IA (otro chat), no un cambio a `IA/` | §9.2 |\n"
    "| R7-6 | **Salto en FD:** el Cliente no transmite el UL 2c−1 (el que se solaparía con el DL 2c); la palabra de control del ciclo c−1 y su referencia viajan completas en el UL 2c−2 | §9.1 |")

# ---------- §0.3: filas nuevas ----------
rep("La cifra de 90-110 dB es del enlace de campo con antenas (pérdida de trayecto ~100 dB y sin SIC) y no aplica al banco\" |",
    "La cifra de 90-110 dB es del enlace de campo con antenas (pérdida de trayecto ~100 dB y sin SIC) y no aplica al banco\" |\n"
    "| **(v7)** \"subportadoras de control #254/255/257\" | Línea 64 (párrafo de introducción de §1.1) | \"subportadoras de control DL #254/#255/#257 y UL #252/#253/#259 (#256 = DC, nulo)\" |\n"
    "| **(v7)** \"Por qué es viable reusar la misma estructura: … no depende de si el otro nodo transmite en simultáneo. El duplexado es una decisión de scheduling, no de formato. Por eso no hace falta rediseñar ni re-validar MAC/FEC/MOD/OFDM (Fases 1-3, ✅ 16/16) para el esquema full-duplex.\" | Líneas 70-75 | \"La trama de símbolo (pilotos, control, FFT/CP) es la misma en HD y FD: cada dirección usa su conjunto de control y deja nulo el de la otra, en los dos modos. En el tiempo, FD agrega la guarda interna del UL (430 muestras entre n = 9 y n = 10). Las Fases 1-3 se re-validan con la migración de la especificación (MCS 0-9, cabecera v2, MAC v2, D-A), no por FD\" |\n"
    "| **(v7)** \"cada nodo recibe su propio control leakeado (#254/255/257) superpuesto al control real del otro nodo, en los mismos bins\" | Líneas 77-82 | \"cada nodo recibe su propia señal (SI) superpuesta a la del otro nodo. El control no comparte bins: el propio va en el conjunto de su dirección y el remoto en el otro, con el conjunto ajeno nulo también en el preámbulo. Queda la SI de los bins vecinos (con CFO) y el tono de fuga del TX propio junto al DC; mitigación: guarda común (rejillas alineadas), SIC en el tiempo con tono de dos componentes y seguimiento del tono por el bin DC en los huecos (§9.3 de la especificación)\" |\n"
    "| **(v7)** Criterio 3 de 4a-3: \"Los Formatos A/B/C/D en #254/255/257\" | Línea 133 (§1.2) | \"Los Formatos A/B/D (DL, en #254/#255/#257) y C/D1 (UL, en #252/#253/#259) se decodifican…\" |\n"
    "| **(v7)** Checklist de 4a-4: \"aislamiento intra-chip TX1→RX1 reportado ≥ ~90-110dB\" | Línea 374 | Igual que el criterio 0: \"aislamiento I medido en MT-11 que cumpla I ≥ A + gate(MCS) (§9.6 de la especificación), y que el RX no sature (MT-05)\" |")

# ---------- §6.4 tabla de vida ----------
rep("| VS1 + 1 preámbulo DL perdido que no cae sobre las transmisiones | 16 tramas | **20 tramas** | 9 ciclos | 10 ciclos |\n| VS1 + **2.ª transmisión perdida** + 1 preámbulo DL extra en j−10..j+20 | 21 tramas | **25 tramas (53.8 ms)** | 11 ciclos | **12 ciclos (51.7 ms)** |",
    "| VS1 + 1 preámbulo DL perdido que no cae sobre las transmisiones | 16 tramas | **20 tramas** | 9 ciclos | 10 ciclos |\n"
    "| **(v7)** VS1 + 1 preámbulo **DL o UL** perdido que no cae sobre las transmisiones | **20 tramas** | 20 tramas | **10 ciclos** | 10 ciclos |\n"
    "| VS1 + **2.ª transmisión perdida** + 1 preámbulo DL extra en j−10..j+20 | 21 tramas | **25 tramas (53.8 ms)** | 11 ciclos | **12 ciclos (51.7 ms)** |\n"
    "| **(v7)** VS1 + 2.ª transmisión perdida + 1 preámbulo **DL o UL** extra en j−10..j+20 | **25 tramas (53.8 ms)** | 25 tramas | **12 ciclos (51.7 ms)** | 12 ciclos |")
rep("- El caso pedido (1.ª → 3.ª con la 2.ª perdida, más un preámbulo DL extra en cualquier posición cercana a la VS1) da **25 tramas FD (53.8 ms) y 12 ciclos HD (51.7 ms), los dos con datos UL**.",
    "- El caso pedido (1.ª → 3.ª con la 2.ª perdida, más un preámbulo extra en cualquier posición cercana a la VS1) da **25 tramas FD (53.8 ms) y 12 ciclos HD (51.7 ms)**. **(v7)** Con un preámbulo extra que puede ser DL o UL, el mismo peor caso aparece también con **datos DL**: un preámbulo UL perdido es un ACK de datos DL perdido (verificador, `verif7/harq/vida_verif.py`; mío, `ESQ/vida_v7.py`, `ESQ/logs7/vida.txt`). Sin perder la 2.ª, un preámbulo UL perdido sube los datos DL de 16 a 20 tramas FD y de 9 a 10 ciclos HD. Ninguno supera VIDA_HARQ.\n"
    "- **(v7)** Con la regla de UL de FD nueva (R7-2: UL en todas las tramas salvo el calendario de VS1) las cifras FD no cambian (`ESQ/logs7/vida_regla7.txt`, `vida_regla7_doble.txt`): el peor caso lo fijan los preámbulos perdidos, no la habilitación del UL.")

# ---------- §9.1: salto ----------
rep("- Los eventos A y D0 se ejecutan al inicio de la trama DL 2c.",
    "- Los eventos A y D0 se ejecutan al inicio de la trama DL 2c.\n"
    "- **(v7) UL en el instante del salto (R7-6).** El UL k ocupa la segunda mitad de la trama k y la primera de la k+1, así que el UL 2c−1 se solaparía con el DL 2c, que ya va en el canal nuevo. Opciones:\n\n"
    "  | Opción | Formato C y referencia del ciclo c−1 | Costo |\n|---|---|---|\n"
    "  | Cortar el UL 2c−1 en el salto | Se pierden sus n = 10..19 (control n = 10, 11 y toda la referencia n = 12..19); la palabra de ese slot no pasa el CRC | Una copia de la palabra perdida y SI truncada en el Gateway |\n"
    "  | Retrasar el salto del RX del Gateway 10 símbolos | Se conservan | RX y TX del Gateway en canales distintos durante 10 símbolos: Ĥ_SI y tono inválidos en ese intervalo; depende del T_retune (sin medir) |\n"
    "  | **No transmitir el UL 2c−1 (la elegida)** | **Se conservan:** las dos tramas de un ciclo llevan la misma palabra, y el UL 2c−2 la lleva completa con su referencia, entero en el canal viejo (termina en (2c−1)·13230 + 6400) | Una copia de la palabra (la segunda) y una trama UL de datos; los paquetes quedan en la cola MAC, que el salto igual vacía de HARQ |\n\n"
    "  El `ConfirmadorControl` usa una decodificación por ciclo, así que el ciclo c−1 no pierde su palabra. El hueco propio del Cliente es de 1.5 tramas y lo cubre el seguimiento del tono por el bin DC (§9.3, paso 5). Después del salto el LO cambia: Ĥ_SI y el tono se re-estiman con la secuencia de arranque (HD, M = 20 slots, ≈ 86 ms) antes de volver a FD [S: si MT-11 muestra que Ĥ_SI no cambia entre canales, se puede acortar; no se propone].")

# ---------- §9.2: regla y VS1 ----------
a0 = s.index("### 9.2 Regla de habilitación del UL y VS1")
a1 = s.index("### 9.3 SIC")
s = s[:a0] + open("v7_92.md").read() + "\n" + s[a1:]

# ---------- §9.3 ρ ----------
rep("+30 → 10.2-10.8;", "+30 → **10.0-11.0** (v6 decía 10.2-10.8; el verificador midió 10.0-10.5 en el Gateway y 10.2-11.0 en el Cliente);")
rep("Con la trama de CP 1/4, ρ en SIR_in +30 y +10 queda a 0.2-0.8 dB de los umbrales (10.2-10.8 y 30.1): en esos dos puntos el modo lo decide la histéresis y el modo previo. Por eso el criterio 11 de la Prueba 17 barre esos puntos.",
    "Con la trama de CP 1/4, ρ en SIR_in +30 y +10 queda a 0-1 dB de los umbrales (10.0-11.0 y 30.1): en esos dos puntos el modo lo decide la histéresis y el modo previo. Por eso el criterio 11 de la Prueba 17 barre esos puntos.\n"
    "   - **Caso del Gateway en \"off\" (verificador, `verif7/sim/logs/sirhi_gw_39.txt`):** en SIR_in +30, una de tres corridas dio ρ = 10.0 y, como el simulador **no implementa la histéresis**, quedó con la SIC apagada: 29.6 dB en vez de ~36 (media de las tres, 33.2 dB). No viola el criterio 3 (es igual a sin SIC), pero pierde ~6 dB. Con la histéresis de la tabla no pasa: al bajar desde \"CPE por símbolo\" el modo solo se apaga con ρ < 8 dB, y al subir desde \"apagada\" se enciende con ρ > 12. Es la razón por la que la Prueba 17 debe implementar la histéresis (criterio 11) y no copiar el umbral seco del simulador.")

# ---------- §9.3 paso 5 ----------
a0 = s.index("5. **TX siempre habilitado en operación (decisión de la ronda 6) y cobertura temporal de la reconstrucción.**")
a1 = s.index("**Profundidad** (deseado en SIR_in −40")
s = s[:a0] + open("v7_935.md").read() + "\n" + s[a1:]

# ---------- §9.5 bordes: referencia a la red ----------
rep("La reconstrucción del tono en el hueco, con la última CPE, no degrada ninguna trama vecina: la peor trama queda a 0.1 dB de las lejanas.",
    "La reconstrucción del tono en el hueco, con la última CPE, no degrada ninguna trama vecina: la peor trama queda a 0.1 dB de las lejanas. **(v7)** Con la red de seguridad (tono seguido por el bin DC desde la primera trama del hueco, §9.3 paso 5) el hueco de 4 tramas da lo mismo: 320/320 en los dos lados, peor trama de datos 12.1 dB (Gateway, lejanas 12.25) y 12.3 dB (Cliente, lejanas 12.37) [V `ESQ/borde6.py <lado> ceros_dc`, `ESQ/logs7/borde_*_ceros_dc.txt`]. Este caso (4 tramas) era seguro también sin la red; lo que la v6 no cubría eran los huecos largos (§9.3 paso 5).")

# ---------- §10: 5.1 s ----------
rep("- En tiempo: ≈ 5.1 s al MCS0 (CP 1/4, la única numerología). MCS0 todavía **no existe en el repo**; hoy la Prueba 05 usa BPSK 1/2 sin la trama de slot.",
    "- En tiempo, al MCS0 (CP 1/4, la única numerología): **≈ 5.1 s en HD** (un slot por ciclo y por dirección) y **≈ 2.5 s en FD** (dos tramas por ciclo y por dirección; 2²³ / 7150 ≈ 1173 slots × 2.153 ms = 2.53 s). MCS0 todavía **no existe en el repo**; hoy la Prueba 05 usa BPSK 1/2 sin la trama de slot.")
rep("> El bloque falla de forma permanente a partir de 2²³ = 8 388 608 símbolos blandos acumulados en la\n> misma instancia (≈ 350 frames de 1500 B a tasa 1/2),",
    "> El bloque falla de forma permanente a partir de 2²³ = 8 388 608 símbolos blandos acumulados en la\n> misma instancia (≈ 350 frames de 1500 B a tasa 1/2; ≈ 5.1 s de una dirección en TDD al MCS0, ≈ 2.5 s\n> en el full-duplex del banco),")

# ---------- §11 ----------
rep("- El `PlanificadorControl` salta los 2 ciclos de la VS1 FD.",
    "- El `PlanificadorControl` salta los 2 ciclos de la VS1 FD.\n- **(v7)** Timeout de enlace caído en FD: 12 ciclos = **24 tramas** sin DL válido fuera de VS1/VS2 (§9.2).")

# ---------- §12.3 ----------
a = "**Resto de `SDR/inband_control.py`**"
rep(a, open("v7_123a.md").read() + "\n" + a)
rep("- `prueba16_trama_slot/trama_slot.py`: `IDX_PREAMBULO` (líneas 72-73) sin los seis bins de control; control por dirección (líneas 43 y 262-263); cabecera v2 con repetición cíclica; estimador nuevo (taps −8..135); `snr_residuo` en lugar de `errores_piloto_loo` / `FACTOR_LOO`; test de 25 casos por dirección.",
    "- `prueba16_trama_slot/trama_slot.py`: `IDX_PREAMBULO` (líneas 72-73) sin los seis bins de control; control por dirección (líneas 43 y 262-263); cabecera v2 con repetición cíclica; estimador nuevo (taps −8..135); `snr_residuo` en lugar de `errores_piloto_loo` / `FACTOR_LOO`; test de 25 casos por dirección.\n"
    "  - **(v7) Guarda interna del UL FD.** `slot_a_tiempo` (líneas 192-193) recibe el modo y, para el UL en FD, inserta **430 muestras de ceros entre n = 9 y n = 10** (el slot UL FD mide 13230 muestras, como la trama). `demodular_slot` (líneas 298-350) suma 430 al inicio de ventana de n ≥ 10 (línea 321) y al control de largo (línea 312). El DL FD y los dos sentidos en HD no cambian (la guarda va después de n = 19). Casos nuevos en `test_trama_slot.py`: UL FD con la guarda interna, con CFO y multitrayecto; y que un UL FD demodulado sin la guarda falla (la prueba detecta el desfase).\n"
    "  - **(v7) Slot vacío:** `armar_slot` acepta `frames_mac = []` y arma el slot completo con N_frames = 0 y relleno conocido (§9.2); `demodular_slot` devuelve la cabecera y el control y no decodifica datos.\n"
    "  - Docstrings: `README.md` de la Prueba 16, línea 21 (\"Mensaje de control en #254/#255/#257\" → \"en el conjunto de control de la dirección del slot\") y `test_trama_slot.py`, línea 9 (\"control en #254/#255/#257\" → \"control DL en #254/#255/#257 y UL en #252/#253/#259\").")
rep("- `prueba10_ofdm_tx/test_ofdm_tx.py`: líneas 155-166 y 216",
    "- `prueba10_ofdm_tx/test_ofdm_tx.py`: línea 76 (mensaje del caso de control) y líneas 155-166 y 216")
rep("- `prueba04_mac_encap_decap/mac_frame.py`: `encapsular` (líneas 78-90);",
    "- `prueba04_mac_encap_decap/mac_frame.py`: docstring de la línea 19 y `README.md` de la Prueba 04, línea 18 (los dos dicen que el control va en \"#254/255/257\": por dirección); `encapsular` (líneas 78-90);")
rep("- `claudedocs/riesgos_arquitectura_transmision.md`: Problema 3 (§10 c); línea 400 (ciclo 4.307 → 26460 muestras); revisión del 10/12, ítem 1 (control en #254/#255/#257 en las dos direcciones → rejilla común, D-A cerrada el 14/12/2026 con su motivo); SNR LOO inválido (Problemas 8 y 9). El ítem 15 no cambia (D-B rechazada).",
    "- `claudedocs/riesgos_arquitectura_transmision.md`: Problema 3 (§10 c); línea 400 (ciclo 4.307 → 26460 muestras); revisión del 10/12, ítem 1 (control en #254/#255/#257 en las dos direcciones → rejilla común, D-A cerrada el 14/12/2026 con su motivo); SNR LOO inválido (Problemas 8 y 9). El ítem 15 no cambia (D-B rechazada). **(v7)** Además:\n"
    "  - Línea 13 (tabla de estado, Problema 2: \"control en #254/#255/#257\") → \"control DL en #254/#255/#257 y UL en #252/#253/#259\"; falta medir la fuga sobre los seis bins (MT-09).\n"
    "  - Línea 102 (decisión del 10/12: \"control en #254/#255/#257\") → agregar la rejilla común por dirección (D-A, 14/12/2026).\n"
    "  - Líneas 109-110 (imagen IQ): agregar los pares del control UL: **#253↔#259** (los dos son control UL) y **#260 → #252** (la imagen del dato #260 cae sobre el control UL #252; la imagen TX no está publicada, MT-31). El +3 dB y la referencia en n = 12..19 lo mitigan igual que en el DL.\n"
    "  - Línea 534 (ítem 1 de la tabla de la revisión) y línea 545 (ítem 12, \"Documentada (#255↔#257)\") → \"#255↔#257 y #254↔#258 (DL); #253↔#259 y #260→#252 (UL)\".\n"
    "  - Problema 1 (TDD de campo): una línea que diga que el FD del banco usa \"UL en todas las tramas\" (R7-2) y no la regla \"UL solo tras DL\", que sigue siendo la de campo (línea 275).")
rep("  - MT-09: medir el ancho de la fuga DC sobre **los seis** bins de control (#252, #253, #254, #255, #257, #259),",
    "  - MT-09 (fila de la tabla, línea 191: \"Subportadoras de control #254/255/257 junto al DC #256\" → los seis bins; cuerpo, líneas 482, 509 y 510: \"#254, #255 y #257\" → los seis bins, y el criterio del plan B sobre los seis): medir el ancho de la fuga DC sobre **los seis** bins de control (#252, #253, #254, #255, #257, #259),")
rep("  - MT-21: agregar #252/#253/#259; medir ρ, G y E; registrar el estado del seguimiento de DC.",
    "  - MT-21 (línea 830, \"control in-band (#254/255/257)\" → los dos conjuntos): agregar #252/#253/#259; medir ρ, G y E; registrar el estado del seguimiento de DC; **(v7)** medir el control remoto durante un hueco propio largo (enlace caído simulado) con la red de seguridad del tono (§9.3 paso 5).\n"
    "  - **(v7)** MT-09 también en la **geometría VS2** (LO de RX corrido ±3 MHz respecto del canal activo, TX habilitado en ceros en el canal activo): nivel de la fuga en RX2 respecto del piso calibrado, en el tramo de 192 kHz del centro del canal activo y en los dos vecinos (§9.2).")
rep("  - MT-14: agregar Δ_loop en (b) y los umbrales FD (§9.2): p99 < 0.83 ms (\"UL k tras DL k\") y < 2.98 ms (\"UL k+1 tras DL k\").",
    "  - MT-14: agregar Δ_loop en (b). **(v7)** En FD el UL ya no depende del DL anterior (R7-2), así que los umbrales FD de reacción de la v6 (0.83 / 2.98 ms) se retiran; en FD solo rige T_ack, T_rtx ≤ 3.265 ms (§6.2). El criterio de HD (p99 < 2.08 ms, \"UL k tras DL k\") no cambia.")
rep("- `TRANSMISION/pruebas/README.md`: Prueba 5 (§10 b), Pruebas 17 y 18, lista de migraciones.",
    "- `TRANSMISION/pruebas/README.md`: Prueba 5 (§10 b), Pruebas 17 y 18, lista de migraciones; **(v7)** línea 59 (\"#256 nulo, control en #254/#255/#257\") → \"#256 nulo; control DL en #254/#255/#257 y UL en #252/#253/#259 (rejilla común, 14/12/2026)\".")
rep("- `TRANSMISION/ESQUEMA_POR_CABLE/README.md`: los tres reemplazos de §0.3.",
    "- `TRANSMISION/ESQUEMA_POR_CABLE/README.md`: los ocho reemplazos de §0.3 (líneas 64, 66-69, 70-75, 77-82, 88, 133, 140, 374; las líneas 88 y 140 son el criterio 0 de la v6).")
rep("- `claudedocs/brief_pruebas_banco_cableado_fullduplex.md`: gate §9.6, SIC adaptativa, trama FD de 13230 muestras con guarda común, VS1 de 4 tramas, TX siempre habilitado en operación.",
    "- `claudedocs/brief_pruebas_banco_cableado_fullduplex.md`: gate §9.6, SIC adaptativa, trama FD de 13230 muestras con guarda común, VS1 de 4 tramas, TX siempre habilitado en operación; **(v7)** línea 69 (pregunta 1: \"Formatos A/B/C, subportadoras #254/255/257\") → \"A/B en #254/#255/#257 (DL) y C en #252/#253/#259 (UL)\"; slot vacío en lugar de tramas en ceros, UL en todas las tramas con calendario de VS1, red de seguridad del tono.\n"
    "- `claudedocs/arquitectura_enlace_datos.md` §2.5, línea 159 (\"Regla de MAC 'UL solo tras DL'\"): agregar que en el FD del banco no rige (R7-2) y por qué (hueco propio largo con SIC).\n"
    "- `claudedocs/arquitectura_transmision_datos.md`, línea 198: además del vaciado de FIFO y HARQ, \"`t_hop` en ciclos TDD de ~4.307 ms\" → \"de 4.306640625 ms (26460 muestras)\"; y en FD, el UL 2c−1 no se transmite y la SIC se re-estima tras el salto (§9.1).\n\n"
    "**(v7) Revisión por grep (solo lectura)** de `#25[2-9]`, `254/25`, `254–257`, `254-257`, `4.307` y `90-110` en `*.md` y `*.py` del repo (sin `venv/`, `.git/` ni datasets). Todas las apariciones están en esta lista o en la de D-A, salvo estas, que **no se cambian** y por qué:\n\n"
    "| Aparición | Por qué no cambia |\n|---|---|\n"
    "| `README.md` líneas 182 y `brief_…` línea 93, `riesgos_…` líneas 25 y 33, Prueba 4a-1 (`README.md` líneas 9, 170 y 174; `calcular_aislamiento.py` líneas 87-89) | 90-110 dB como requisito del FD **de campo** con antenas (Problema 1): es correcto en ese contexto. Solo cambian los usos como gate del banco (§0.3) |\n"
    "| `README.md` líneas 316-317, 330 y 357; `ofdm_symbol.py` líneas 3, 13, 28, 49-55; `rx_chain.py` línea 40; Prueba 10 `README.md` líneas 19, 48, 76, 102; Prueba 11 `README.md` línea 48; `inband_control.py` líneas 6, 50, 54, 227, 476, 511 | Ya están en la lista de D-A o de PHY (rangos de líneas) |\n"
    "| `.claude/agents/tvws-transmision-proposer.md` línea 32 | Ya está en la lista de D-A; lo edita una persona |\n"
    "| **`IA/README.md` línea 39** (diagrama: \"Control in-band: subportadoras OFDM #254/256/257\") | **Pendiente para el chat de IA** (este agente no toca `IA/`). Además de D-A, la línea tiene un error previo: el #256 es el DC nulo, no un bin de control. Texto propuesto: \"Control in-band: DL #254/#255/#257, UL #252/#253/#259 (#256 = DC, nulo)\" |")

# ---------- §13.1 criterios ----------
rep("8. **VS1 FD**: 4 tramas DL omitidas desde una trama par, regla \"UL k+1 tras DL k\". El Cliente no transmite durante el silencio.",
    "8. **VS1 FD**: 4 tramas DL omitidas desde una trama par j y las UL j+1..j+4 del calendario de VS1 (R7-2). El Cliente no transmite durante el silencio. **(v7)** Si el Gateway detecta un preámbulo UL dentro de la ventana de la VS1, descarta esa captura para el sensado y re-ancla el calendario (§9.2).")
rep("9. **Regla de habilitación del UL**: si se borra el preámbulo del DL k, el Cliente no transmite el UL k+1.",
    "9. **Regla del UL en FD (v7, R7-2)**: si se borra el preámbulo del DL k (o de N < 24 DL seguidos), el Cliente **transmite igual** el UL k+1 (slot vacío si no tiene datos). Con 24 DL seguidos sin detectar fuera de VS1/VS2, el Cliente declara el enlace caído, deja el TX habilitado sin tramas (con la red del tono activa) y al volver a detectar DL pasa por la secuencia de arranque. En HD (4a-3) rige la regla de campo: sin DL k no hay UL k.\n"
    "9b. **Slot vacío (v7, R7-1)**: en FD ninguna trama propia fuera de las VS1, VS2 o del enlace caído sale en ceros: un slot sin datos lleva preámbulo, cabecera (N_frames = 0), pilotos, control y relleno conocido, y el RX remoto lo acepta sin entregar frames.")
rep("12. **Bordes de la VS1 y TX siempre habilitado** (decisión de la ronda 6):",
    "12. **Bordes de la VS1, huecos largos y TX siempre habilitado** (decisiones de las rondas 6 y 7):")
rep("    - **Requerido (secuencia de arranque):** con el TX recién habilitado,",
    "    - **(v7) Requerido (hueco propio largo):** el TX propio queda sin tramas (habilitado) durante **≥ 30 tramas** seguidas (caso del enlace caído), mientras el deseado sigue, con SIR_in = **−24 y −27 dB**, CFO 0.12, en los dos lados. Con la red de seguridad del tono (bin DC desde la primera trama del hueco) se exige 0 fallos de control en ≥ 600 palabras y que el SINR de control de cada trama del hueco no baje del de las tramas con SI. Evidencia [V `ESQ/hueco7.py <lado> largo <SIR> dc 15 1`, `ESQ/logs7/largo_<lado>_<SIR>_dc.txt`, hueco de 42 tramas, de la 19 a la 60]: 600/600 en los 4 puntos; SINR de control 39.5 / 37.7 dB (Gateway, −24 / −27) y 35.0 / 32.6 dB (Cliente), estable de la primera a la última trama del hueco. Sin la red (CPE congelada, v6): Cliente 226/320 en −24 y 154/320 en −27, con el SINR de control cayendo de ~29 a −0.7 / −3.7 dB; sin restar el tono: Cliente 2.6 dB en −24 y 1/320 en −27.\n"
    "    - **(v7) Requerido (fase HD de arranque):** con el TX propio en un slot de cada ciclo y el tono restado en los slots RX y re-estimado cada ciclo, el control del deseado en los slots RX da 0 fallos en ≥ 299 palabras con SIR_in −24 y −27 dB en los dos lados (evidencia en §9.3 paso 5).\n"
    "    - **Requerido (secuencia de arranque):** con el TX recién habilitado,")

# ---------- §13.3 Prueba 18 ----------
rep("- **Casos exigidos** (referencia `ESQ/vida_v6.py`), en las dos direcciones de datos: VS1 + 2.ª transmisión perdida + un preámbulo DL perdido en cualquier posición entre j−10 y j+20 → la 3.ª transmisión se combina con las dos anteriores (peor: 25 tramas FD, 12 ciclos HD).",
    "- **Casos exigidos** (referencia `ESQ/vida_v7.py`), en las dos direcciones de datos: VS1 + 2.ª transmisión perdida + un preámbulo **DL o UL** perdido en cualquier posición entre j−10 y j+20 → la 3.ª transmisión se combina con las dos anteriores (peor: 25 tramas FD, 12 ciclos HD, **también con datos DL cuando el preámbulo perdido es UL**). Sin perder la 2.ª, un preámbulo UL perdido: 20 tramas FD / 10 ciclos HD con datos DL.")
rep("- Vaciado de HARQ y de la FIFO al saltar.",
    "- Vaciado de HARQ y de la FIFO al saltar.\n- **(v7)** En FD el Cliente no transmite el UL 2c−1 cuando el salto se ejecuta en el DL 2c, y la palabra de control del ciclo c−1 se confirma con el UL 2c−2 (§9.1).\n- **(v7)** Regla del UL en FD (R7-2): el UL sale aunque falte el DL anterior; solo calla en el calendario de VS1 (UL j+1..j+4), en VS2 anunciadas y tras 24 tramas sin DL.")

# ---------- §14 ----------
rep("| MT-09 | Ancho de la fuga DC: si afecta a alguno de los seis bins de control (#252, #253, #254, #255, #257, #259). Fija el estado del seguimiento de DC del AD9361. Medir también la fuga con el TX habilitado en ceros (§9.2, §9.3 paso 5) |",
    "| MT-09 | Ancho de la fuga DC: si afecta a alguno de los seis bins de control (#252, #253, #254, #255, #257, #259). Fija el estado del seguimiento de DC del AD9361. Medir también la fuga con el TX habilitado en ceros (§9.2, §9.3 paso 5) y, **(v7)**, en la geometría VS2 (LO de RX a ±3 MHz del canal activo): nivel en RX2 en el tramo central del canal activo y en los vecinos (§9.2) |")
rep("| MT-14 | Latencia RX→TX: (b) más Δ_loop para el TA; umbrales FD nuevos, p99 < 0.83 ms (\"UL k tras DL k\") y < 2.98 ms (\"UL k+1 tras DL k\"); T_ack y T_rtx ≤ 3.265 ms (§6.2) |",
    "| MT-14 | Latencia RX→TX: (b) más Δ_loop para el TA; HD p99 < 2.08 ms (\"UL k tras DL k\", sin cambio); T_ack y T_rtx ≤ 3.265 ms (§6.2). **(v7)** Se retiran los umbrales FD de reacción de la v6 (0.83 / 2.98 ms): en FD el UL no depende del DL anterior |")

# ---------- §15 ----------
rep("| E17 | (error propio de la v5) Vida HARQ de 8 ciclos / 16 tramas: no cubría datos UL con el ACK perdido (20 tramas) ni la 2.ª transmisión perdida | 15 ciclos = 30 tramas, regla explícita (§6.4) |",
    "| E17 | (error propio de la v5) Vida HARQ de 8 ciclos / 16 tramas: no cubría datos UL con el ACK perdido (20 tramas) ni la 2.ª transmisión perdida | 15 ciclos = 30 tramas, regla explícita (§6.4) |\n"
    "| E18 | (error propio de la v6, bloqueante de la 7.ª verificación) Tono reconstruido con la CPE congelada en los huecos propios: diverge en huecos largos (Cliente, −24 dB: control de 29.7 a 2.8 dB en ~25 tramas, fallos desde la trama 47). La regla \"UL k+1 tras DL k\" producía esos huecos cuando el enlace se degrada | Slot vacío en vez de tramas en ceros (R7-1), UL en todas las tramas en FD (R7-2), tono seguido por el bin DC desde la primera trama del hueco (R7-3): 600/600 con hueco de 42 tramas a −24 y −27 dB |\n"
    "| E19 | (v6) Fase HD de arranque sin decir qué pasa con el tono en los slots RX: sin restarlo, el control DL del Cliente cae a 2.6 dB (−24) y 2/320 (−27) | Tono restado en los slots RX y re-estimado cada ciclo (R7-4) |\n"
    "| E20 | (v6) Fuga del TX habilitado en la VS2: cae dentro del canal activo (LO de RX a ±3 MHz), no en el DC | Canal activo descartado de toda captura VS2 (R7-5; requisito para IA) |")

# ---------- §20 ----------
s = s.rstrip("\n") + "\n\n---\n\n" + open("v7_20.md").read()
open("ESPEC_v7.md", "w").write(s)
print("ok", len(s.splitlines()))

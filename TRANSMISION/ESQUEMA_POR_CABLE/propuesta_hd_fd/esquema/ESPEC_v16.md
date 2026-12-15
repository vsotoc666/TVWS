# Esquema de transmisión del banco cableado: 4a-3 (HD TDD) y 4a-4 (FD). Especificación v16 (cierre)

Propuesta de `tvws-transmision-proposer`, 14/12/2026.

- **No está aplicada al repo ni aprobada.** La aprobación técnica la decide `tvws-transmision-verifier`.
- v16 = v15 (que el coordinador comunicó como confirmada, sin bloqueantes) más los **14 menores de la decimosexta verificación** (evidencia en `/tmp/claude-1000/s/890697729072/scratchpad/verif16/`; decisiones en §0.2k). Versión de cierre: ningún mecanismo fuera de esos 14 puntos. **Corregida tras la verificación de la v16 (10 menores, sin bloqueantes): ver §30.** Donde un texto marcado con fecha anterior contradiga a §30 o a la tabla única de evacuación de §9.2, valen estos últimos.
- v15 = v14 más las correcciones de la **decimoquinta verificación** (2 bloqueantes y 10 menores, evidencia en `/tmp/claude-1000/s/890697729072/scratchpad/verif15/`) y las decisiones de la ronda 15 (§0.2j): Targeted Rendezvous sin bloqueo mutuo, vuelta del TX con Ĥ_SI y tono re-estimados con tramas con señal, SIC de dos modos elegidos por medición, D1 sin extras dentro de una extensión. La opción S queda confirmada. Criterio: robustez y simplicidad.
- v14 = v13 más las correcciones de la **decimocuarta verificación** (1 bloqueante y 6 menores, evidencia en `/tmp/claude-1000/s/890697729072/scratchpad/verif14/`) y las decisiones de la ronda 14 (§0.2i): **opción S**, toda VS1 con los dos TX silenciados; se retira R13-1. Criterio: robustez y simplicidad.
- v13 = v12 más las correcciones de la **decimotercera verificación** (1 bloqueante y 7 menores, evidencia en `/tmp/claude-1000/s/890697729072/scratchpad/verif13/`) y las decisiones de la ronda 13 (§0.2h). Criterio: robustez, con reglas simples.
- v12 = v11 más las correcciones de la **duodécima verificación** (1 bloqueante y 7 menores, evidencia en `/tmp/claude-1000/s/890697729072/scratchpad/verif12/`) y las decisiones de la ronda 12 (§0.2g). Criterio: robustez, con reglas simples.
- v11 = v10 más las correcciones de la **undécima verificación** (1 bloqueante y 9 menores, evidencia en `/tmp/claude-1000/s/890697729072/scratchpad/verif11/`) y las decisiones de la ronda 11 (§0.2f). Criterio: robustez y reglas simples.
- v10 = v9 más las correcciones de la **décima verificación** (2 bloqueantes en los requisitos de sensado y 7 pedidos, evidencia en `/tmp/claude-1000/s/890697729072/scratchpad/verif10/`) y las decisiones de la ronda 10 (§0.2e). Criterio: robustez; simplificar donde se pueda.
- v9 = v8 más las correcciones de la **novena verificación** (sin bloqueantes; 8 pedidos, evidencia en `/tmp/claude-1000/s/890697729072/scratchpad/verif9/`) y las decisiones de la ronda 9 (§0.2d). Criterio: robustez.
- v8 = v7 más las correcciones de la **octava verificación** (1 bloqueante y 8 menores, evidencia en `/tmp/claude-1000/s/890697729072/scratchpad/verif8/`) y las decisiones de la ronda 8 (§0.2c). R7-3 (red del tono) quedó validada por el verificador con huecos de hasta 231 tramas.
- v7 = v6 más las correcciones de la **séptima verificación** (1 bloqueante y 7 menores, evidencia en `/tmp/claude-1000/s/890697729072/scratchpad/verif7/`) y las decisiones de la ronda 7 (§0.2b). El criterio sigue siendo la robustez del enlace antes que el throughput.
- v6 = v5 más las **decisiones de la ronda 6**, que el coordinador comunicó como delegadas por el usuario. Esas decisiones están en §0.2 y no se reabren acá.
- **Toda cifra que depende del largo de símbolo o de trama se re-simuló con CP 1/4** (ESQ/`logs6/`). Las cifras de CP 1/8 de las versiones anteriores solo aparecen marcadas como históricas o como sensibilidad del verificador (§9.3, paso 5).
- Las tablas de cambios entre versiones están en §16 (v2→v3), §17 (v3→v4), §18 (v4→v5), §19 (v5→v6), §20 (v6→v7), §21 (v7→v8), §22 (v8→v9), §23 (v9→v10), §24 (v10→v11), §25 (v11→v12), §26 (v12→v13), §27 (v13→v14), §28 (v14→v15) y **§29 (v15→v16)**.

Marcas usadas en el texto:

| Marca | Significado |
|---|---|
| **[V]** | verificado por simulación o código (se indica el script y el log) |
| **[C]** | cálculo |
| **[S]** | supuesto (a medir o a decidir) |

`ESQ/` = `/tmp/claude-1000/s/890697729072/scratchpad/esquema/`. Los logs de la v6 están en `ESQ/logs6/` los de la v7 en `ESQ/logs7/`, los de la v8 en `ESQ/logs8/`, los de la v9 en `ESQ/logs9/`, los de la v10 en `ESQ/logs10/` y los de la v11 en `ESQ/logs11/` y `ESQ/det12/logs/`, los de la v12 en `ESQ/ia13/logs/` los de la v13 en `ESQ/ia14/logs/` los de la v14 en `ESQ/ia15/logs/`, los de la v15 en `ESQ/ia16/logs/` y los de la v16 en `ESQ/ia17/logs/`. El código de las versiones v2-v5 (CP 1/8) se reproduce con `ESQ_CP=18`; las copias de la v5 están en `ESQ/viejos/v5/`.

---

## 0. Alcance y decisiones

### 0.1 Decisiones que no se reabren

- TDD de campo (Problema 1).
- Código convolucional K=7 (133,171) (Problema 3; cambia el decodificador y el patrón de perforado, no el código).
- Pilotos comb stride 8 (Problema 4).
- Regla "el frame cabe en el slot al MCS vigente" (Problema 5).
- DC = #256 nulo.
- Control in-band sin canal fuera de banda.
- FD (4a-4) es solo de banco.
- Las decisiones de la ronda 6 (§0.2).

### 0.2 Decisiones de la ronda 6 (cerradas)

| # | Decisión | Consecuencia en esta especificación |
|---|---|---|
| D-A | **Adoptada.** El control UL va en **#252/#253/#259** en la rejilla común, igual en campo y en banco. El DC #256 sigue nulo y el DL sigue en #254/#255/#257 a +3 dB. Razones: una sola trama en todas partes, sin mapeo **en frecuencia** que dependa del modo (en el tiempo sí hay una diferencia: el UL FD lleva la guarda interna de 430 muestras entre n = 9 y n = 10, §9.1 y §12.3); control robusto sin SIC; 4a-3 valida la trama exacta de campo | Pool de 454 en todas partes (§1.1). Cambios a `CLAUDE.md`, `README.md` y `SDR/inband_control.py` listados en §12.3 |
| D-B | **Rechazada.** El banco usa **CP 1/4**, igual que el campo. CP 1/8 queda descartado | Una sola numerología (§1.2). La trama FD se rehízo con 20 símbolos de 640 muestras y guarda común de 430 (§9.1). Desaparece la regresión 4a-3 con CP 1/4 (§13.2) y la propuesta MT-30 (§14) |
| §0.3 | **Aceptado.** Se aplican los tres cambios a `TRANSMISION/ESQUEMA_POR_CABLE/README.md` | Texto de reemplazo en §0.3, actualizado a v6 |
| Vida HARQ | Se sube para cubrir la pérdida del preámbulo de una retransmisión | **15 ciclos = 30 tramas FD = 64.6 ms** (**(v9)** 19 ciclos = 38 tramas = 81.8 ms, R9-2) desde la 1.ª transmisión, con regla explícita (§6.4) |
| TX | **(reformulada en la v14, R14-1: ningún TX cambia de estado mientras su nodo recibe una trama deseada; la VS1 se hace con los dos TX silenciados dentro del silencio común)** En operación el TX nunca se deshabilita. Solo se deshabilita al arrancar o al parar, y después se re-estiman Ĥ_SI y el tono antes de habilitar FD. **(v7)** Ya no manda tramas en ceros fuera de las VS1: ver §0.2b | §9.3 paso 5 y criterio 12 de la Prueba 17 |

### 0.2b Decisiones de la ronda 7

| # | Decisión | Dónde |
|---|---|---|
| R7-1 | **En FD queda prohibida la trama propia en ceros fuera de las VS1** (decisión del coordinador). Un slot sin datos se transmite igual como **slot vacío**: preámbulo, cabecera (N_frames = 0, con ACK), pilotos, control y relleno conocido en las subportadoras de datos. Así Ĥ_SI, la CPE y el tono se siguen actualizando. **(v8)** El relleno es PRBS-15 (M1) | §9.2, §9.3 paso 5 |
| R7-2 | **Regla del UL en FD (propuesta):** el Cliente transmite el UL de **todas** las tramas, aunque haya perdido el DL anterior. Solo calla en las 4 tramas UL del **calendario de VS1** (**(v8)** ya no se fija con una D0: ver R8-1), en las VS2 anunciadas con D0 y después del timeout de enlace caído. La regla "UL solo tras DL" sigue vigente en HD (campo y 4a-3) | §9.2 |
| R7-3 | **Red de seguridad del tono:** en toda trama propia sin señal (VS1, VS2, enlace caído, o un hueco por falla) el tono se sigue por el bin DC (nulo en las dos señales), **desde la primera trama del hueco** | §9.3 paso 5 |
| R7-4 | **Fase HD de arranque:** el tono se resta en los slots RX y se re-estima cada ciclo con el slot propio | §9.3 paso 5 |
| R7-5 | **Fuga del TX en la VS2:** el TX queda habilitado (en ceros) y el canal activo se descarta de toda captura VS2 (**(v8)** ampliado a toda captura con LO de RX ≠ LO de TX y al alias: R8-6). Es un requisito para el módulo IA (otro chat), no un cambio a `IA/` | §9.2 |
| R7-6 | **Salto en FD:** el Cliente no transmite el UL 2c−1 (el que se solaparía con el DL 2c); la palabra de control del ciclo c−1 y su referencia viajan completas en el UL 2c−2 | §9.1 |

### 0.2c Decisiones de la ronda 8

La decisión de diseño de B1 la tomó el coordinador (calendario determinista sobre un contador, sin mensajes; las D0 de VS2 no lo tocan; respaldo a la regla HD sin contador confirmado; vuelta a HD tras N VS1 contaminadas). Lo demás es propuesta mía.

| # | Decisión | Dónde |
|---|---|---|
| R8-1 | **Calendario de VS1 por un campo de la cabecera PHY:** `fase_vs1`, 7 bits, tramas hasta la próxima VS1, en todos los DL. La cabecera pasa de 80 a 87 bits (~0.3 dB de HER; **(v9)** 88 bits con `modo`, R9-3). Período y fase fijos durante la sesión FD | §4, §9.2 |
| R8-2 | Las D0 (VS2) **no** tocan el calendario de VS1 | §9.2 |
| R8-3 | **Respaldo:** sin una cabecera DL válida en las últimas **N_conf = 4** tramas DL esperadas, el Cliente usa "UL k+1 solo tras DL k" | §9.2 |
| R8-4 | **VS1 contaminada:** extensión del silencio DL de hasta 8 tramas (17.2 ms); **(§30-5)** si falla, D1 directo. **N = 1.** Cifras vigentes: **277.0 ms** en este caso (281.3 con N = 6) y 294.2 ms en el peor caso del diseño (tabla única de §9.2). Historia: vuelta a HD, con ≤ ~276 ms (v8), ≈ 289 (v9), 289.9 (v10) y 298.5 ms (v16 antes de §30) | §9.2 |
| R8-5 | **UL en una VS2 de FD:** el Cliente calla los UL 2c_i−3 .. 2(c_i+d)+1 (R7-6 aplicado a la D0, más ±1 ciclo por la confirmación) | §9.2 |
| R8-6 | **Requisito IA ampliado:** el canal activo se ignora en toda captura con LO de RX ≠ LO de TX (VS2 y capturas re-sintonizadas de `cola_confirmacion_vs1`), y se excluye el tramo del alias de la fuga | §9.2, §12.3 |
| R8-7 | **(reemplazada en la v9 por R9-1)** **Red del bin DC con pendiente de fase** (media compensada en rotación, k_dc = 20): sostiene el control hasta 100 Hz de CFO de la SI; la media simple de la v7 caía a 4.2 dB | §9.3 paso 5 |
| R8-8 | **D_max FD = 4** (era 5): con R7-2 el ACK_ref máximo es 4 | §6.3 |
| R8-9 | **Relleno del slot vacío: PRBS-15** (x¹⁵ + x¹⁴ + 1) mapeado directo a la constelación; PAPR p99.9 10.5 dB, igual que datos | §9.2 |
| R8-10 | **Seguimiento de DC del AD9361 congelado** tras la calibración de arranque en FD | §14 (MT-09) |

### 0.2d Decisiones de la ronda 9

Las líneas de diseño de R9-1 a R9-5 las fijó el coordinador: ω de largo plazo, VIDA_HARQ que cubra la VS2, señal explícita de modo con 2 cabeceras concordantes, requisito de alias general para IA y detector de contaminación con desplazamiento Δ. La forma concreta de cada una y R9-6 a R9-8 son propuesta mía.

| # | Decisión | Dónde |
|---|---|---|
| R9-1 | **Red del bin DC con ω de largo plazo (reemplaza la pendiente de R8-7).** ω sale de la **pendiente de la CPE de la SI** en las últimas 20 tramas propias con señal antes del hueco, porque el CFO de la SI es estable. El tono se promedia en los últimos k_dc = 20 símbolos rotados con ese ω, **después de restar la componente estática b** de la estimación con SI. Si no hay CPE previa, usa ω de todos los pares del hueco. Control ≥ 25.1 dB por trama en todo el barrido (SIR_in −27 a +10, ε 0.12 a 0.5, CFO de la SI 3 a 100 Hz) | §9.3 paso 5 |
| R9-2 | **VIDA_HARQ = 19 ciclos = 38 tramas FD = 81.8 ms** (era 15 / 30). **d de una VS2 en FD ≤ 2 ciclos**: una VS2 más larga se parte en varias D0. No hace falta una separación mínima entre la VS1 y la VS2 aparte de no solaparse. **(v10, R10-4)** Sí entre D0 sucesivas: G ≥ 12 ciclos | §6.4, §9.2 |
| R9-3 | **Campo `modo` (1 bit) en la cabecera** (1 = FD, 0 = HD), que pasa a 88 bits. El Cliente cambia de modo, o mueve su calendario de VS1, solo con **2 cabeceras concordantes**. Mientras tiene una sola cabecera que lo contradice, aplica el silencio más conservador: deja el UL FD al ver la 1.ª cabecera con `modo` = HD, y calla en las dos fases candidatas de VS1 | §4, §9.2 |
| R9-4 | **(acotado en la v10 por R10-3)** **Requisito IA generalizado.** El alias de la fuga va en Δ_a = ((Δ + 9.216) mod 18.432) − 9.216 MHz para cualquier Δ = f_TX − f_LO_RX con \|Δ\| > 9.216 MHz, hasta donde MT-09 lo vea bajo el piso. Además, **ningún canal se libera ni se confirma** con una captura en la que alguno de sus tramos estuvo excluido. Se pide una prueba en `IA/` | §9.2, §12.3 |
| R9-5 | **(reemplazado en la v10 por R10-1 y R10-2)** **Detector de contaminación** en VS1 y VS2, desplazado digitalmente por Δ = f_activo − f_LO_RX. Usa la energía en la banda del canal activo contra el piso calibrado con el TX en ceros, OR el preámbulo UL. Vale para \|Δ\| ≤ 6.4 MHz. Con \|Δ\| mayor la captura no se verifica y solo puede **ocupar** canales, nunca liberarlos | §9.2, §13.1 |
| R9-6 | **Blanqueo de la cabecera:** los 397 bits BPSK de n = 1 se hacen XOR con PRBS-9 (x⁹ + x⁵ + 1, semilla 0x0B5) en **todas** las cabeceras. El PAPR p99.9 de n = 1 en un slot vacío baja de 18.3 a 10.5 dB, sin cambio de HER | §4 |
| R9-7 | **Convención del CRC-16:** CRC-16/CCITT-FALSE (poly 0x1021, init 0xFFFF, MSB primero, sin reflexión, sin xorout) sobre los **72** bits anteriores al CRC, bit a bit. Coincide con `SDR.inband_control.crc16` cuando el largo es múltiplo de 8 | §4 |
| R9-8 | **(reemplazada por §30-5)** **(recalculada en la v10, R10-7)** **Evacuación recalculada** con el offset de captura en FD y la latencia del cambio de modo: **≈ 289 ms** (293 ms si se pierde una cabecera más), < 300 ms | §9.2 |

### 0.2e Decisiones de la ronda 10

Las líneas de diseño las fijó el coordinador tras rechazar la v9 (bloqueantes B1 = R9-5 y B2 = R9-4(3)). Criterio: robustez, y una regla simple antes que un mecanismo nuevo. La forma concreta y las cifras son propuesta mía. R9-1, R9-6 y R9-7 quedaron confirmados por el verificador y no cambian.

| # | Decisión | Dónde |
|---|---|---|
| R10-1 | **(la regla de uso y la premisa de monotonía están reemplazadas en la v11 por R11-1; el detector, ajustado por R11-2)** **Detector de contaminación por la estructura del CP (reemplaza R9-5).** Ninguna captura se descarta por sospecha. Toda captura va a la CNN. Si el detector la marca, solo puede aportar **"ocupado"**, nunca liberar ni confirmar. El detector correlaciona la captura con ella misma corrida 512 muestras (a 6.144 MSPS) y pliega el resultado con período 640. Un primario (ISDB-Tb, NTSC), el piso, la TV adyacente y la fuga no tienen esa periodicidad. Umbral ETA = 0.30. Desempeño: **0 falsas alarmas en 23 400 capturas sin UL** (ISDB-Tb y NTSC de −8 a +30 dB, TV adyacente de 30 a 60 dB, piso +1/+2/+3 dB, fuga, imagen), salvo 1/1000 con una fuga de 60 dB y ruido de fase de 2° rms. Pd 100 % con un UL a 25 dB. Se retiran la rama de energía, la rama de preámbulo y la categoría "sin verificación de UL" | §9.2, criterio 13 |
| R10-2 | **El detector vale para todo Δ.** Correr la captura por Δ o por su alias Δ_a da las mismas muestras a 18.432 MSPS. Si el UL entra en la captura, directo o por alias, el detector lo ve donde cae. Si no entra, la captura no está contaminada. Esto cierra B2 sin regla nueva: una captura a 2 o más canales del activo se usa como cualquier otra | §9.2 |
| R10-3 | **(la exclusión estrecha está reemplazada en la v12 por R12-1: máscara de ±3.2 MHz y 48/74)** **(captura con el TX deshabilitado acotada en la v11 por R11-4; cuenta 22/74 por R11-6)** **Exclusión por la fuga solo donde cae su alias y solo hasta MT-09.** La posición del alias **respecto del canal objetivo** es f_A − f_X − m·18.432 MHz y **no depende del LO de RX**. Ninguna otra geometría a 18.432 MSPS la mueve (`ESQ/alias10.py`). Por eso la captura que confirma un canal tocado por el alias es **una tomada con el módulo TX deshabilitado**. MT-09 mide el alias y la fuga con el TX deshabilitado, y es previa a 4a-3/4a-4. Así el supuesto conservador nunca rige en una corrida real con el alias sobre el piso sin salida. La zona DC y la banda de transición no cuentan como exclusión | §9.2, §12.3, §14 |
| R10-4 | **Separación mínima entre VS2 en FD: G ≥ 12 ciclos libres** entre el fin de una D0 y el inicio de la siguiente. Con esa separación, dos VS2 (con la VS1 entre ellas o no) dan **32 tramas**, igual que una sola. Con G = 8 o 10 dan 39. VIDA_HARQ sigue en 38 tramas. En HD, d sigue en 1..127, y con d ≥ 8 la 3.ª transmisión puede salir como nueva, sin combinar (benigno) | §6.4, §9.2 |
| R10-5 | **(§30-5: la espera vale, pero ahora se cumple en HD en el canal nuevo, después del salto; reglas en §9.2, punto 8)** **(backoff corregido en la v11, R11-5; el 127 en HD se reemplaza en la v14 por la fase real, R14-3)** **`fase_vs1` = 127 en HD**, y 127 = 127 cuenta como concordante. **Vuelta a FD tras caer a HD por contaminación**: espera H = 70·2^n ciclos, con n = número de caídas por contaminación anteriores desde la última racha de 10 VS1 FD limpias, y tope n = 4 (1120 ciclos = 4.8 s) | §9.2 |
| R10-6 | **(pisos por W corregidos en la v11, R11-3)** **SIC:** (a) b se resta y la red del bin DC funciona **en todos los modos**, incluido el apagado (antes 15.9-25.1 dB, ahora 38.1-40.8 dB); (b) la historia de CPE se **reinicia en cada re-sintonía del LO de RX** (VS2, captura re-sintonizada, salto; la VS1 no re-sintoniza); (c) la primera trama propia tras un reinicio usa el respaldo, con su propio criterio (≥ 12 dB por realización, 0 fallos). Con 1 trama de historia ya da ≥ 27.4 dB (b conocida). (d) El criterio 12 se mide **por realización** | §9.3 paso 5, criterio 12 |
| R10-7 | **(§30-5: se retira la VS1 HD en j+18)** **(cifras con latencia de proceso y D1 con la VS1 HD marcada en la v12, R12-2)** **Evacuación** (cifras del verificador): nominal FD 255.5 ms. VS1 HD fijada en **j+18**, que tolera 2 cabeceras `modo` = 0 perdidas: **289.9 ms** | §9.2 |

### 0.2f Decisiones de la ronda 11

El coordinador rechazó la v10 con 1 bloqueante (B1: la premisa de monotonía de R10-1 es falsa) y 9 menores, y fijó las dos reglas de R11-1. El detector por CP y el alias quedaron confirmados: 0 falsas alarmas en 75 600 capturas del verificador, y el alias es invariante al LO. La forma concreta y las cifras son propuesta mía.

| # | Decisión | Dónde |
|---|---|---|
| R11-1 | **(generalizada en la v12 por R12-1 y R12-3)** **Reglas de uso de las capturas (reemplaza la regla de uso de R10-1).** (a) Para cualquier canal X ≠ A, en toda captura con A visible, los bins de **f_A ± 3.2 MHz** van a 0 dB sobre el piso antes de la CNN. A se evalúa sin máscara y solo en la VS1. (b) Una captura con A ocupado (VS1) o marcada no libera ni confirma ningún canal. Se retira la premisa de monotonía. Con `modelos_v3` y `modelos_v3b_ens`, el caso "primario de 30 dB en A + UL" con un vecino de −8 dB pasa de 46/60 y 60/60 libres a **0/60**. En todos los escenarios, (a)+(b) dan 0-1/60, por debajo de la referencia sin nada en A (1-5/60) | §9.2, criterio 13, §12.3 |
| R11-2 | **(colocación reemplazada en la v12 por R12-4; Pfa como tasa, R12-6)** **Detector:** media DC de **16** muestras (era 128) y **e simétrica**. Sigue con 0 falsas alarmas en 75 600, y la Pd a 5 dB pasa de 62-98 % a 100 %. Con fuga de 60 dB más UL de 25 dB pasa de 0 % a 100 % en la VS2. **Colocación:** la captura queda a ≥ 100 µs de los símbolos propios a cada lado | §9.2, criterio 13 |
| R11-3 | **(reemplazada en la v12 por R12-5: W ≤ 1 se borra)** **Control por W:** la trama con W = 0 no entrega control (8.5 dB en el peor caso); W = 1 → ≥ 18 dB (20.1 medido); W ≥ 2 → ≥ 25 dB (28.9 medido) | §9.3 paso 5, criterio 12 |
| R11-4 | **(relación con la VS1 HD de A, backoff y cota exacta en la v12, R12-6)** **Captura con el TX deshabilitado:** excepción explícita a "TX siempre habilitado". Solo en el arranque o en HD planificado (nunca en FD), anunciada con una D0 y en ≤ 8 ciclos (timeout del Cliente: 12). Solo limpia el alias si la fuga del TX remoto queda bajo el piso (MT-12) | §9.2, §14, Prueba 18, criterio 12 |
| R11-5 | **(§30-5: vigente; la espera se cumple en HD en el canal nuevo y n sobrevive al salto)** **Backoff:** n baja de 1 en 1 por cada 30 VS1 FD seguidas sin marca, y cualquier VS1 FD marcada corta la racha. ≤ 16 caídas en 60 s en todos los patrones (1 de cada 11: de 31 a 12) | §9.2 |
| R11-6 | **(§30-5: ningún camino llega ya a 298.5 ms)** **(298.5 ms y 22/74 corregidos en la v12, R12-2 y R12-6)** **Correcciones de cifras:** evacuación con 3 cabeceras perdidas, 298.5 ms; alias, 22/74 con la ventana de ±2.8 MHz; G = 10, 41 tramas | §9.2, §6.4, Prueba 18 |

### 0.2g Decisiones de la ronda 12

El coordinador rechazó la v11 con 1 bloqueante (B1: la máscara de A no tapa el alias de la fuga propia) y 7 menores, y fijó la dirección de R12-1 (generalizar (a) a toda posición conocida de emisión propia) y de R12-5 (control solo con W ≥ 2). Se confirmaron el detector (Pfa 2/93 600), R11-4, R11-5, la compatibilidad de (a) con `_mascara` y la cobertura de NTSC en A. La forma concreta y las cifras son propuesta mía.

| # | Decisión | Dónde |
|---|---|---|
| R12-1 | **(exclusión por tramo en la v13, R13-4)** **Máscara de emisión propia (reemplaza (a) de R11-1 y la exclusión de R10-3).** Para decidir X ≠ A se tapa ±3.2 MHz, a 0 dB sobre el piso, toda posición f_A + m·18.432 MHz que toque la captura: A directo (entero o parcial) siempre, y las imágenes con m ≠ 0 (alias) mientras MT-09 no las deje bajo el piso. Un X con un bin tapado en su ventana de ±2.8 MHz no se libera ni se confirma con esa captura: 48 de 74 distancias k hasta MT-09, iguales en las 5 geometrías. Con los dos ONNX, un X con ISDB-Tb de −8 dB pasa de 54-60/60 libres (k = 2, 5, 8, 11, alias de 70 dB) a **0/60** en todos los escenarios | §9.2, criterio 13, §12.3 |
| R12-2 | **(§30-5: D1 sale directo de la extensión fallida, sin VS1 HD: 277.0 ms)** **(L_p ≤ 4.41 ms y fila FD corregidas en la v13, R13-5)** **Latencia de proceso y evacuación:** requisito L_p ≤ 4.42 ms (1 ciclo más la holgura de la VS1 HD). Evacuación ≤ 259.8 ms en FD y 294.2 ms en el camino HD. **Una VS1 HD marcada tras una extensión sin éxito dispara D1** sin repetir la captura: el caso de 3 cabeceras perdidas queda en 294.2 ms en lugar de 302.9 ms. Se corrige el texto de las 298.5 ms de la v11 (se transmite el DL j+20 y se omite solo el j+22) | §9.2, Prueba 18 |
| R12-3 | **(lectura de A con la fuga en DC, R13-1; extras por extensión, R13-2; D1 sin destino, R13-3, en la v13)** **Acción sobre A según `clasificar_estado`:** p_A ≥ 0.95 → D1; p_A en [0.20, 0.95) → captura bloqueada, 2 VS1 extra y D1 si A no es libre en 2 de 3, o en 4 de las últimas 10. Sin primario: 0 D1 en 10 s; con lo que el modelo ve, D1 en ≤ 2 ciclos en la mediana. Define "A visible" (incluye A parcial) | §9.2, criterio 13, §12.3 |
| R12-4 | **Colocación y marca por timestamps:** márgenes ≥ 100 µs con el error presupuestado (≤ 35 µs), captura centrada cuando el silencio sobra (VS1 FD: 624 µs por lado; VS1 HD: 103.3 µs, corregido en la v13). Toda captura con una muestra propia a menos de 100 µs queda marcada por timestamps: el DL propio que entra hasta 108 µs, que el detector no ve y hacía leer A ≥ 0.65, ya no dispara D1. Se retira "~200 µs" | §9.2, criterio 13, MT-09 |
| R12-5 | **Control del bin DC solo con W ≥ 2** (piso ≥ 25 dB en toda la grilla de CFO de 3 a 1000 Hz; peor medido 26.5 dB). W = 0 y W = 1 se borran (W = 1: 13.0 dB a 300 Hz y 6.3 dB a 1000 Hz) | §9.3 paso 5, criterio 12 |
| R12-6 | **Correcciones de cifras y criterios:** Pfa del detector como tasa con cota del 95 % (VS1 y VS2 ≤ 10⁻⁴; VS2 con TV adyacente ≤ 10⁻³; medido 5/18 000 con adyacente y multitrayecto); Pd a 0 dB en la VS2, 180-187/200; alias de la v11, 22-24/74 según la geometría (superado por R12-1); R11-4: 285.7 ms con la VS1 HD de A, el HD planificado no cambia n, T_off + T_on ≤ 23.85 ms exacto y 19.5 ms como criterio | §9.2, criterio 13, Prueba 18 |

### 0.2h Decisiones de la ronda 13

El coordinador rechazó la v12 con 1 bloqueante (B1: la fuga propia en el DC de la VS1, con R12-3, dispara D1 en cada canal) y 7 menores, y fijó la dirección de R13-1 (tapar la huella DC de la fuga para leer A, con evidencia de los dos ONNX, o restar el piso calibrado si la máscara degrada mucho la Pd). Se confirmaron R12-1 (48/74 en las 5 geometrías, reproducido de forma independiente), R12-2, M6, M7 y R12-5 (W = 2, peor 27.5 dB). La forma concreta y las cifras son propuesta mía.

| # | Decisión | Dónde |
|---|---|---|
| R13-1 | **(retirada entera en la v14: opción S, R14-1 y R14-4)** **Fuga en DC al leer A en la VS1, por niveles de L_DC** (nivel en DC medido en cada VS1, en dB sobre el ruido por muestra; incluye la fuga remota): ≤ 30 dB, A sin máscara; 30-45 dB, máscara de \|f\| ≤ 0.5 MHz; > 45 dB, la VS1 no juzga a A y el Gateway pasa a HD con VS1 con el TX deshabilitado. Sin primario, 0 D1 en 10 s en todo el rango con 4 modelos de ruido de fase y los dos ONNX. Costo: unos 2 dB de Pd de ISDB-Tb en A entre 30 y 45 dB. Se descarta restar el piso calibrado: frágil a 2 dB de deriva y, con 70 dB, lee A libre con un ISDB-Tb de +10 dB. MT-09 reemplaza 30 / 45 dB y ±0.5 MHz | §9.2 (d), criterio 13, §12.3, MT-09 |
| R13-2 | **VS1 extra de R12-3 por la extensión de R8-4**; una captura marcada nunca cuenta como libre y, dentro de una confirmación, cuenta como no libre. Evacuación con confirmación: 277.0 / 281.3 ms (la v12 decía 268.4) | §9.2, tabla de evacuación, Prueba 18 |
| R13-3 | **D1 sin destino confirmado ⇒ cesar el TX en A** dentro del presupuesto de evacuación, y Targeted Rendezvous o arranque. Hasta MT-09 solo son decidibles 12-15 de los 36 canales por cada A, y la confirmación vence a los 30 s | §9.2, criterio 13, Prueba 18 |
| R13-4 | **Exclusión por tramo** (`mascara_tramos`), no por bin: excluye además al adyacente en 2 de las 5 geometrías; para \|k\| ≥ 2 sigue 48/74 | §9.2 (a), criterio 13, §12.3 |
| R13-5 | **(L_p ≤ 4.40 ms en la v14, R14-6)** **Correcciones de cifras y textos:** L_p ≤ 4.41 ms (exacto 4.410 con centrado); fila FD: j+6 y holgura 0.62 ms; HER³ con pérdidas independientes declarado como supuesto; MT-12 en todas las \|k\| ≡ 0 o 1 mód 3; Prueba 18 con la zona de ±3.2 MHz; riesgos de MT-09 (IRR, barrido con el TX en ceros, fuga en la VS1) | §9.2, §12.3, §14, Prueba 18 |

### 0.2i Decisiones de la ronda 14

El coordinador rechazó la v13 con 1 bloqueante y 6 menores. El bloqueante (B1) es que L_DC no separa la fuga de un primario: un ISDB-Tb en A da L_DC ≈ SNR − 16.3 dB, y con +62/+65 dB la VS1 dejaba de juzgar a A en 52-60 de 60 casos. El paso 4 no eximía a la VS1 con el TX deshabilitado, así que A no se volvía a juzgar nunca. El coordinador pidió evaluar primero una alternativa simple, la **opción S**: toda VS1 se hace con el TX de **los dos nodos** silenciado. **Se adopta la opción S y se retira R13-1 entero**: L_DC como criterio de lectura, la máscara de ±0.5 MHz, los umbrales 30 / 45 dB, el modo HD con VS1 con el TX deshabilitado y la VS1 de medición. Se confirmaron R13-2 (con L_p coherente), R13-4 (48/74 por tramo) y la fila nominal FD (j+6, 0.62 ms). Las cifras y la forma concreta son propuesta mía.

**Por qué S y no el arreglo del verificador.** Las tres causas de los bloqueantes de las rondas 12 a 14 eran la misma: sensar A con el TX propio emitiendo su fuga de portadora dentro de A. Con S esa fuga no está en el aire durante la captura, y desaparecen L_DC como regla de lectura, las máscaras, los dos umbrales, el modo con el TX deshabilitado, la histéresis y su interacción con el backoff. El costo es de throughput, solo en HD, y es acotado (−3.0 % de goodput, R14-1). El arreglo del verificador también servía, pero suma tres reglas nuevas (VS1 deshabilitada que siempre juzga, plazo de la VS1 que juzga, histéresis 45/42 dB contada en el backoff) sobre una lectura de A que seguiría dependiendo del ruido de fase real. Con el perfil de PLL del verificador (`plld2`), la máscara de ±0.5 MHz da A no libre en el 69-100 % de las VS1 a 43-45 dB sin primario.

| # | Decisión | Dónde |
|---|---|---|
| R14-1 | **Opción S: toda VS1 se hace con los dos TX silenciados.** Los dos nodos empiezan T_off cuando empieza el silencio común (fin del último UL) y terminan T_on antes de que termine. El Gateway sigue silenciado hasta la última captura de la ventana (VS1 más las extras de confirmación). **(v15, R15-5: reemplazado, cada captura tiene su propio silencio.)** El Cliente conoce la VS1 por el calendario de `fase_vs1`, en FD y ahora también en HD (R14-3). **Ningún TX cambia de estado mientras su nodo recibe una trama deseada.** **Presupuesto (T_off + T_on, el mayor de los dos nodos):** ≤ 1.048 ms en FD con N = 4 tramas, sin costo (5.7 %, como hoy); ≤ 4.313 ms en HD, con la VS1 HD de **2 ciclos** (2/35 = 5.7 % en lugar de 2.9 %: goodput −3.0 %). Con 1 ciclo el presupuesto en HD sería 7 µs. Si en FD no entra en 1.048 ms, se usa la variante N = 6 (+2.9 puntos de costo); en esa variante una extensión de R8-4 sin éxito dispara D1 sin pasar por la VS1 HD. Si ningún mecanismo de MT-09 entra en 4.313 ms, la opción S se reabre: queda documentado el arreglo del verificador como alternativa | §8, §9.2 (d), tabla de evacuación, §14 |
| R14-2 | **(Reemplazada en la v15 por R15-2.)** **Vuelta del TX (T_on) sin re-estimar Ĥ_SI.** Se reinicia la historia de CPE, como en una re-sintonía (R10-6b; el control con W < 2 se borra, R12-5). El tono a se re-estima solo con las tramas propias desde T_on. La b del RX se mantiene, porque la VS1 de A no re-sintoniza el LO de RX. Simulado con un salto de fase de la SI y con la fuga cambiada ±6 dB al volver (recalibración): sin la re-estimación del tono, el control cae de 14.6 a 2.1 dB en el Gateway y a −5.3 dB en el Cliente (SIR_in −27 dB). Con la re-estimación queda igual que antes del silencio. Ĥ_SI se mantiene si MT-09 la ve continua; si no, el gate de FD (§9.6) baja a HD con M = 20 | §9.3 paso 5, criterio 14 (nuevo) |
| R14-3 | **`fase_vs1` real también en HD** (reemplaza el 127 de R10-5). El Cliente la usa solo para silenciar su TX en la VS1. La regla de UL de HD ("UL k solo tras DL k") no cambia. La concordancia en HD es la general (la misma trama j). El 127 queda para "sin VS1 programada". Si el Cliente no silencia (por cabeceras perdidas o por un error de implementación), lo cubre la guarda de R14-4 | §9.2 "Cambio de modo" punto 7, Prueba 18 |
| R14-4 | **Guarda de una sola dirección.** En cada VS1 se mide L_DC (el estimador de la v13). Con **L_DC > 20 dB**, A cuenta como **no libre** en esa VS1: entra a R12-3 como p_A en [0.20, 0.95), salvo que la CNN dé ≥ 0.95, que es D1. **Ninguna VS1 deja de juzgar a A.** Con S, sobre 20 dB solo puede haber un primario fuerte (ISDB-Tb ≳ +37 dB, NTSC ≳ +48 dB, que la CNN ya lee como emergencia) o un TX que no se silenció, y en los dos casos "no libre" es lo correcto. **Por qué 20 dB:** con fuga residual ≤ 20 dB, 0 de 3000 VS1 no libres por ONNX sin primario (5 modelos de ruido de fase, incluidos los de PLL del verificador; cota 95 % 1.0·10⁻³), y la fuga no baja la Pd de un primario débil. A 30-45 dB sí la baja: con el ensamble, un NTSC de −8 dB pasa de 1.00 a 0.05 no libre con 45 dB de fuga (`plld2`) | §9.2 (d), criterio 13 |
| R14-5 | **Extras de confirmación (R12-3) sin anuncio.** En FD van por la extensión de R8-4, como en la v13. En HD el Gateway sigue omitiendo DL. El Cliente no está silenciado en las extras (no las conoce de antemano): su fuga remota queda cubierta por R14-4. **Máximo de DL omitidos de R8-4:** 8 tramas por contaminación (sin cambio) y **12 tramas** para la confirmación (la v13 omitía 10-12 sin decirlo). **(v15, R15-4)** 14 en la variante N = 6 | §9.2, tabla de evacuación |
| R14-6 | **(§30-5: peor caso 294.2 ms)** **Correcciones:** L_p ≤ 4.40 ms (holgura exacta 4.4066 ms en los dos caminos que la usan); tabla de evacuación rehecha, todo < 300 ms (peor 298.5 ms); D1 sin destino con confirmación de Top 4 en una captura con el TX deshabilitado antes de emitir balizas; el Cliente va al canal de arranque después de **K = 3** pasadas sin baliza (**(v15)** reemplazado por R15-1); criterios cuantitativos para MT-09; se corrigen las frases de la v13 "0 D1" y "el modelo más pesimista" | tabla de evacuación, §9.2, §14, §27 |

### 0.2j Decisiones de la ronda 15

El coordinador rechazó la v14 con 2 bloqueantes y 10 menores, y confirmó la opción S como dirección. El verificador reprodujo la guarda L_DC, los presupuestos, la tabla de evacuación y la vida HARQ (`verif15/`).

- **B1:** el Targeted Rendezvous podía quedar en bloqueo mutuo: el Cliente esperaba en el canal de arranque sin plazo y el Gateway emitía balizas en X también sin plazo.
- **B2:** el tono se re-estimaba con un UL en ceros, y la geometría del criterio 14 no era la real.

Las direcciones de las decisiones son del coordinador; la forma concreta y las cifras son propuesta mía.

| # | Decisión | Dónde |
|---|---|---|
| R15-1 | **(Reemplazada en la v16 por R16-5 a R16-11; las cifras de esta fila son históricas.)** **Targeted Rendezvous en 3 fases, sin bloqueo mutuo** (B1; reemplaza el punto de R14-6).<br>**(1) Top 4.** Como en la v14. El Gateway deja X si no recibe ningún UL a los **300 ms** de empezar las balizas.<br>**(2) Canal de arranque.** El Gateway lo confirma con el TX silenciado y, si está libre, emite balizas 600 ms.<br>**(3) Recorrido común.** Sobre la lista L = canal de arranque + Top 4, con velocidades distintas. El Cliente escucha **600 ms por canal**. El Gateway recorre L_G = canal de arranque + los Top 4 que envió en los últimos 10 s (≤ 9 canales); en cada canal confirma con el TX silenciado y, si está libre, emite balizas 20 ms. Su vuelta dura ≤ 270 ms. Como 600 ≥ 2·270 + 20, mientras el Cliente escucha un canal el Gateway pasa por él con una ráfaga completa, sin reloj común. Se repite sin plazo, y nunca se emite en un canal no confirmado en esa vuelta.<br>**(Punto 11)** Hasta t_DL + 60 ms las confirmaciones mantienen la exclusión por tramo respecto de A (R12-1), porque el Cliente puede seguir en A con el TX habilitado.<br>**TTR** [V `ESQ/ia16/tr16.py`, 3000 casos por escenario]:<br>• destino oído: ≤ 212 ms (simulado ≤ 129);<br>• "Cliente no oye X" o "Top 4 desactualizado": ≤ 0.4 s (383 ms);<br>• además, canal de arranque ocupado: ≤ 3.0 s (2.76 s);<br>• 0 casos sin encuentro con un canal común libre y audible | §9.2 (d), Prueba 18, `README.md` §7.4 |
| R15-2 | **(Corregida en la v16: ventana de Ĥ_SI, R16-2; control de profundidad, R16-1. Las pérdidas "≤ 0.3 / 0.8 dB" valían solo a SIR_in −27 dB.)** **Vuelta del TX (T_on) con Ĥ_SI y tono re-estimados con tramas con señal** (B2 y punto 4; reemplaza R14-2).<br>• **Tono a:** se re-estima **solo con las tramas propias con señal** desde T_on. Las omitidas, en ceros con fuga, no cuentan: en el Cliente es el UL j+4.<br>• **Ĥ_SI:** se re-estima **siempre** con la **1.ª trama propia con señal** después de T_on, que se cancela con su propia estimación (procesado por trama, sin costo de aire). Con el deseado a SIR_in −27 dB, el SINR de datos queda a ≤ 0.3 dB del de antes con 3 Hz y a ≤ 0.8 dB con 100-1000 Hz; el control, a ≤ 0.6 dB. Una 2.ª trama no mejora nada.<br>• **Robustez:** con 1 a 3 muestras de retardo nuevo vuelve al valor de antes, y con un cambio de ganancia el SINR cambia solo lo que cambia la SI. Sin re-estimar, +0.5 dB de ganancia ya llevaba el control a 9.0 / 11.4 dB (verificador).<br>• **Control de profundidad:** tras la re-estimación, si el residuo medido en la trama siguiente supera en > 3 dB el esperado (modelo §9.4 con E), el gate (§9.6) baja a HD y se re-estima con M = 20.<br>• La b del RX y la historia de CPE siguen como en R14-2 (la CPE se reinicia; W < 2 se borra) | §9.3 paso 5, criterio 14 |
| R15-3 | **(Histéresis corregida en la v16, R16-14.)** **SIC con dos modos, elegidos por medición** (punto 3; reemplaza la tabla por ρ).<br>• **Modos:** "apagada" y "CPE por símbolo con rampa". La rampa interpola la fase de la recta de CPE dentro del símbolo.<br>• **Elección:** después de cada VS1, el modo con mayor SINR medido en los pilotos de la ventana de decisión, calculando los dos residuos sobre las mismas muestras. Cambia solo si el otro modo gana por ≥ 1 dB.<br>• **Se retiran** los umbrales de ρ (10 / 30 dB) y el modo "CPE por trama". ρ se sigue calculando, después de desrotar la CPE por símbolo, solo como diagnóstico.<br>• **Por qué:** la elección por ρ dependía del CFO de la SI. Con 20 Hz ya elegía "por trama", y el control fallaba 0/104 a −27 dB. El modo "por trama" solo gana con CFO ≲ 10 Hz y SIR_in +25..+30 dB, donde ya hay ≥ 29.6 dB | §9.3 paso 2, criterios 11 y 14, MT-11 |
| R15-4 | **Una VS1 válida dentro de una extensión de R8-4 con A no libre dispara D1 sin extras** (puntos 5 y 6). Elimina el caso de 302.9 ms: la extensión con silencio hasta el DL j+8 / j+10 / j+12 da D1 en 268.4 / 272.7 / 277.0 ms. **Máximo de DL omitidos por confirmación:** 12 con N = 4 y **14** con la variante N = 6 (la v14 decía 12 para las dos) | tabla de evacuación, Prueba 18 |
| R15-5 | **Cada captura tiene su propio silencio** (punto 7; reemplaza la frase de R14-1 "el Gateway sigue silenciado hasta la última captura").<br>• **T_off** de cada nodo empieza al comenzar el silencio común de esa captura, es decir después de la última trama que el nodo transmite y de la última que recibe antes de ella. En las extras HD, el Gateway transmite el DL j+4 y recibe el UL j+5, y su T_off empieza después de ese UL (**(v16, R16-13)** redacción corregida).<br>• **T_on** de cada nodo termina antes de la primera trama que ese nodo **transmite o recibe** después del silencio | §9.2 (d), Prueba 18 |
| R15-6 | **Exenciones explícitas** (puntos 8 y 12).<br>• El silencio planificado de la VS1 no dispara la secuencia de arranque (criterio 12) y sigue R15-2.<br>• En HD, el Cliente silencia su TX también en la fase candidata que da una sola cabecera (la misma regla que en FD) | criterio 12, §9.2 punto 7 |
| R15-7 | **Redacción** (puntos 9 y 10).<br>• Criterio 13: "0 VS1 no libres" vale para la CNN sola con 5-20 dB, y con la guarda para 5-15 dB. A 20 dB la guarda dispara en el 88-96 % (verificador).<br>• `README.md` §7.4 con el TTR de R15-1 y la VS1 HD de 8.7 ms | criterio 13, §12.3 |

### 0.2k Decisiones de la ronda 16 (versión de cierre)

El coordinador comunicó la v15 como confirmada, sin bloqueantes, con 14 menores. Esta versión aplica solo esos puntos. Evidencia del verificador en `/tmp/claude-1000/s/890697729072/scratchpad/verif16/`; la mía, con semillas nuevas, en `ESQ/ia17/`.

| # | Decisión | Dónde |
|---|---|---|
| R16-1 | **Control de profundidad contra el residuo de antes del silencio.** El control mide el residuo en los pilotos del deseado en las tramas propias 20 a 23 desde T_on y lo compara con la media de las 10 tramas anteriores al silencio, en el mismo modo. Dispara con > 3 dB. Simulado: 0 disparos en 480 corridas con ganancia 0 (toda la grilla) y 64 de 64 con +6 dB a SIR_in −27 y −10 dB. A +10 dB, +6 dB dispara 5 de 32: el SINR de datos solo baja de 35 a 33 dB | §9.3 paso 5, criterio 14 |
| R16-2 | **Ĥ_SI con ventana creciente de 1 a M = 20 tramas desde T_on.** Reemplaza "con la 1.ª trama propia con señal" de R15-2. Sin costo de aire. Con la ventana completa, el SINR de datos vuelve a ≤ 0.6 dB del de antes a −10 y +10 dB en los dos lados. En la 1.ª trama útil el Cliente pierde hasta 2.0 dB (−10) y 5.6 dB (+10); con 10 a 12 tramas, ≤ 1.3 dB. Con la ventana fija de 1 trama de la v15 la pérdida era permanente: 3.1 y 8.2 dB | §9.3 paso 5, criterio 14 |
| R16-3 | **La recta de CPE y la rampa se ajustan sobre el tiempo real de cada símbolo**, con la guarda interna de 430 muestras del UL entre los símbolos 9 y 10. Con 1000 Hz, el control del Cliente a −27 dB pasa de 11.4 (mín 9.6) a 14.4 dB (mín 12.6) | §9.3 pasos 2 y 5, criterio 14 |
| R16-4 | La regresión del tono (re-estimarlo con una trama en ceros) se detecta por **SINR de control < 12 dB**, no por un número de fallos | criterio 14 |
| R16-5 | **Una sola tabla de TTR** (§9.2 (d)), con T_retune = 3.6 ms y T_off + T_on = 4.313 ms: **(cifras de §30)** máximos sin pérdidas de 222 ms / 540 ms / 3.00 s; lista fija 12.7 s y peor caso 56.1 s | §9.2 (d), §12.3, Prueba 18 |
| R16-6 | **C_G incluye T_off + T_on del Gateway por canal.** Condición de encuentro de una pasada: D_C − T_retune ≥ C_G + 20 ms. Con D_C de 600 ms y 9 canales se cumple hasta T_retune ≈ 28 ms | §9.2 (d), §14 |
| R16-7 | **L_G sin tope**: todos los canales de los Top 4 de los 10 s anteriores a t_DL. D_C = máx(600 ms, (n + 2)·t_c + 20 ms + T_retune) | §9.2 (d) |
| R16-8 | **Respaldo de vivacidad**: tras N = 2 vueltas del Cliente sin encuentro, **(§30-4)** lista fija de configuración, idéntica en los dos nodos y limitada a canales autorizados (por defecto 14-36 y 38-50), con las mismas reglas de confirmación | §9.2 (d), Prueba 18 |
| R16-9 | **Encuentro parcial**: si deja de llegar el DL, el Cliente silencia su TX y sigue el recorrido donde estaba. **(§30-3)** El Cliente da el enlace por hecho a los 6 ciclos seguidos; el Gateway, con 12 ciclos sin UL, recorre de nuevo | §9.2 (d), Prueba 18 |
| R16-10 | **Exclusión respecto de A** hasta t_DL + 12 ciclos + los ciclos excluidos del timeout + T_off; en HD, **(14 + d) ciclos + T_off (§30-1)**. La misma exclusión respecto de todo X en que emitió y cuyo límite no venció (§30-6) | §9.2 (d), Prueba 18 |
| R16-11 | **Las balizas son la trama HD completa**, con VS1 cada 35 ciclos y D1 | §9.2 (d), tabla de evacuación |
| R16-12 | Restos de la v14 retirados: gate "ρ ≥ 30 dB", criterios 2, 3 y 11, salvaguarda de 0.5 dB, "Targeted Rendezvous no cambia" | §9.4, §9.6, §11, criterios 2, 3 y 11 |
| R16-13 | Redacción de R15-5: en las extras HD el Gateway **transmite el DL j+4 y recibe el UL j+5**; T_on termina antes de la primera trama que el nodo **transmite o recibe** | §0.2j, §9.2 (d), Prueba 18 |
| R16-14 | **Elección del modo de SIC:** histéresis de **2 dB**, sin promedio. Un solo cambio por cruce en el barrido lento, y ≤ 80 por cada 1000 VS1 en el peor punto del cruce (la v15, con 1 dB, 346). La OLLA sube a MCS9 solo con ≥ 27.6 dB, y eso cubre el caso de 25.8 dB | §9.3 paso 2, §9.4, criterios 3 y 11 |

### 0.3 Cambios a `TRANSMISION/ESQUEMA_POR_CABLE/README.md` (aceptados; texto de reemplazo)

| Texto vigente | Dónde | Reemplazo |
|---|---|---|
| 4a-4: "Nada en la trama — cambia solo el scheduling" | §1.1, tabla de esquemas | "4a-4 usa la misma trama de slot que 4a-3 y el campo (CP 1/4, 20 símbolos, control DL en #254/#255/#257 y UL en #252/#253/#259 con el conjunto de la otra dirección nulo, también en el preámbulo). Cambia el scheduling: tramas continuas de 20 símbolos más 430 muestras de guarda (13230 muestras, medio ciclo TDD); el UL empieza en el símbolo 10 de la trama DL y la guarda de 430 muestras ocupa el mismo intervalo absoluto en las dos direcciones, así que el UL lleva la guarda entre sus símbolos 9 y 10" |
| Criterio 2 de 4a-4: el control remoto se decodifica "en los mismos bins" que el propio fugado | §1.2 | "El receptor decodifica el control del nodo remoto en su conjunto de bins (DL #254/#255/#257, UL #252/#253/#259), con el conjunto propio nulo, con los umbrales del esquema (§9.5-§9.6 de la especificación): sin SIC, SIR_in ≥ −4 dB; con SIC, SIR_in ≥ −24 dB" |
| Criterio 0 de 4a-4: gate de aislamiento intra-chip ≥ ~90-110 dB (también "~90-110 dB necesarios" en §1.1) | §1.2 y §1.1 | "Gate por SIR_in en el puerto RX. Con ganancias TX iguales en los dos nodos, SIR_in = I − A (I = aislamiento intra-placa TX→RX medido en MT-11, A = atenuación del cable). Requisito: I ≥ A + gate(MCS), con el gate de §9.6; I ≥ A − 4 dB para el control sin SIC (canal de rescate). Con A = 20 dB: I ≥ −4.0 dB (MCS0-3), −3.0 (MCS4), +1.3 (MCS5), +2.8 (MCS6), +4.2 (MCS7), +8.9 (MCS8), +11.2 dB (MCS9), e I ≥ 16 dB para el control sin SIC. Las cotas negativas se cumplen con cualquier aislamiento físico. El RX no debe saturar con la SI (MT-05). La cifra de 90-110 dB es del enlace de campo con antenas (pérdida de trayecto ~100 dB y sin SIC) y no aplica al banco" |
| **(v7)** "subportadoras de control #254/255/257" | Línea 64 (párrafo de introducción de §1.1) | "subportadoras de control DL #254/#255/#257 y UL #252/#253/#259 (#256 = DC, nulo)" |
| **(v7)** "Por qué es viable reusar la misma estructura: … no depende de si el otro nodo transmite en simultáneo. El duplexado es una decisión de scheduling, no de formato. Por eso no hace falta rediseñar ni re-validar MAC/FEC/MOD/OFDM (Fases 1-3, ✅ 16/16) para el esquema full-duplex." | Líneas 70-75 | "La trama de símbolo (pilotos, control, FFT/CP) es la misma en HD y FD: cada dirección usa su conjunto de control y deja nulo el de la otra, en los dos modos. En el tiempo, FD agrega la guarda interna del UL (430 muestras entre n = 9 y n = 10). Las Fases 1-3 se re-validan con la migración de la especificación (MCS 0-9, cabecera v2, MAC v2, D-A), no por FD" |
| **(v7)** "cada nodo recibe su propio control leakeado (#254/255/257) superpuesto al control real del otro nodo, en los mismos bins" | Líneas 77-82 | "cada nodo recibe su propia señal (SI) superpuesta a la del otro nodo. El control no comparte bins: el propio va en el conjunto de su dirección y el remoto en el otro, con el conjunto ajeno nulo también en el preámbulo. Queda la SI de los bins vecinos (con CFO) y el tono de fuga del TX propio junto al DC; mitigación: guarda común (rejillas alineadas), SIC en el tiempo con tono de dos componentes y seguimiento del tono por el bin DC en los huecos (§9.3 de la especificación)" |
| **(v7)** Criterio 3 de 4a-3: "Los Formatos A/B/C/D en #254/255/257" | Línea 133 (§1.2) | "Los Formatos A, B y D (D0 y D1; los cuatro DL, Gateway→Cliente, en #254/#255/#257) y C (UL, Cliente→Gateway, en #252/#253/#259) se decodifican…" |
| **(v7)** Checklist de 4a-4: "aislamiento intra-chip TX1→RX1 reportado ≥ ~90-110dB" | Línea 374 | Igual que el criterio 0: "aislamiento I medido en MT-11 que cumpla I ≥ A + gate(MCS) (§9.6 de la especificación), y que el RX no sature (MT-05)" |

---

## 1. Numerología única (banco y campo)

### 1.1 Parámetros [V `ESQ/phy.py`, `ESQ/trama.py`]

| Parámetro | Valor |
|---|---|
| fs OFDM / FFT | 6.144 MSPS / 512 (Δf = 12 kHz) |
| CP | 128 muestras (1/4); símbolo de 640 muestras = 104.17 µs (sin cambio respecto de hoy) |
| Guardas | 0-25 y 487-511 (sin cambio) |
| DC | #256, nulo |
| Control DL | #254, #255, #257 a +3 dB (amplitud √2) |
| Control UL | **#252, #253, #259** a +3 dB (D-A) |
| Rejilla común | en cada dirección, el conjunto de control de la otra va **nulo** en todos los símbolos, **también en el preámbulo** (nota siguiente) |
| Pool de datos + pilotos | 457 − 3 = **454** posiciones |
| Pilotos | comb stride 8, offset `(n−1) % 8` |
| Datos por símbolo | 397 (offsets 0-5) / 398 (offsets 6-7) |
| Slot | 20 símbolos: n=0 preámbulo (distinto DL/UL); n=1 cabecera PHY; n=2..19 datos |
| Palabra de control | 32 bits en n=1..11 (3 bits por símbolo, 33 posiciones; la 33.ª es relleno 0, como hoy: README.md:491, `SDR/inband_control.py:209`, `inject` con `+[0]`) |
| Referencia de control | n = 12..19 (como hoy) |

**Nota del preámbulo (hallazgo E13) [V].** El preámbulo de hoy (Schmidl-Cox en las subportadoras pares, `trama_slot.py:72-73` `IDX_PREAMBULO`) ocupa #252 y #254, que son bins de control de la otra dirección.

- En FD (§9.1), el preámbulo propio cae sobre el símbolo n=10 del deseado en los dos nodos (un símbolo de **mensaje** de control).
- Corrección: `IDX_PREAMBULO` excluye #252, #253, #254, #255, #257 y #259 (solo cambian #252 y #254, los pares).
- Efecto con CP 1/4, sin SIC, Δ=0, CFO 0, SIR_in −10 dB, ≥ 308 palabras [V `ESQ/pre6.py`, `ESQ/logs6/pre_*.txt`]: con el preámbulo de hoy, 174/320 palabras en el Gateway y 186/320 en el Cliente (SINR de control 6.2 y 6.1 dB); con el preámbulo corregido, 320/320 en los dos (30.7 dB).
- En HD el cambio no tiene efecto (el preámbulo pierde 2 de 230 bins).

**Imagen IQ (corregido H3).**

- La Tabla 1 del AD9361 (Rev. G) **no publica la imagen TX**. El −50 dBc que citaba la v2 es la *carrier leakage* del TX, no la imagen.
- Del RX publica un error de cuadratura de 0.2 % / 0.2°, lo que da IRR ≈ 10·log10((ε² + φ²)/4) ≈ −53.9 dB [C].
- La imagen de la subportadora k cae en 512 − k. La imagen TX del **dato DL #260 cae sobre el control UL #252**, y la del control DL #254 sobre el dato #258. Las parejas #253↔#259 y #255↔#257 quedan dentro del control.
- En FD, la imagen del propio TX sobre #252 **no la cancela la SIC lineal**, que no tiene rama conjugada.
- La simulación modela la imagen TX a −50 dB (`irr_db=50` en `tx_impar`), así que ya está dentro del residuo simulado de la SIC: ~10.7 dB bajo la profundidad de SIC de 39.3 dB (§9.3).
- Si la imagen TX medida (MT-31, §14) resulta peor que −45 dBc, se agrega una rama conjugada a la SIC.

### 1.2 Tiempos [C `ESQ/throughput_v6.py`, `ESQ/logs6/throughput.txt`]

| | Valor |
|---|---|
| Slot | 20 × 640 = 12800 muestras = 2.0833 ms |
| Ciclo (HD y FD) | **26460 muestras = 4.306640625 ms** (2 × 12800 + 2 × 430) |
| Guarda HD | 2 × 430 muestras (70.0 µs) |
| Trama FD | **20 × 640 + 430 = 13230 muestras = 2.153320 ms = medio ciclo** (§9.1) |
| Subportadoras de datos por slot | **7150** (n = 2..19) |
| Cabecera (n=1) | 397 subportadoras |

**Ciclo en muestras y deriva** [C]:

- `CICLO_TDD_MS` = `CICLO_MUESTRAS / 6144` = 4.306640625 ms, en HD y en FD (la trama FD es exactamente medio ciclo). Hoy el código usa 4.307 ms (`SDR/inband_control.py:54`).
- 4.307 ms × 6.144 MSPS = 26462.2 muestras: el error es de 2.2 muestras (0.36 µs, 8.3·10⁻⁵ relativo) por ciclo.
- Efecto en `ms_a_ciclos` (techo): solo cambia el resultado si t_ms cae en (n·4.306640625, n·4.307], una ventana de n·0.36 µs (≤ 92 µs para n = 255). En t_hop, VIDA del `ConfirmadorControl` o el timeout no hay efecto práctico, porque esos tiempos ya se cuentan en ciclos. Se corrige igual, para que ciclos y muestras coincidan.
- Deriva entre nodos: con ±1 ppm por nodo, la rejilla del Cliente se corre 26460 × 2·10⁻⁶ ≈ 0.053 muestras por ciclo respecto de la del Gateway (≈ 5.3 muestras cada 100 ciclos). En FD eso mueve Δ (§9.7): el Cliente realinea su TX con el tiempo del preámbulo DL en cada trama, o se usa la referencia común de MT-16.

---

## 2. Tabla MCS y cadena de bits

### 2.1 MCS 0-9 [V `ESQ/sim_mcs.py`, `ESQ/per_awgn_a.json`, `ESQ/per_awgn_b.json`]

Condiciones: AWGN por subportadora, CSI ideal, `fec.cc_decoder`, frames de 1500 B, Es/N0 por subportadora.

- Umbral de selección = PER 10 % + 0.5 dB (pérdida de estimación medida, §3).
- **No depende del CP ni del largo del slot** [C]: el modelo es en frecuencia, por subportadora, sin ISI; solo usa el número de datos por símbolo (397/398), que no cambia. Por eso no se re-simuló.
- **El SNR de entrada a la selección es el SNR medido** (estimador por residuo, §3), que ya incluye el piso de EVM del hardware.

| MCS | mod | R | PER 10 % (dB) | PER 1 % (dB) | Umbral de selección |
|---|---|---|---|---|---|
| 0 | BPSK | 1/2 | 0.76 | 1.51 | 1.3 |
| 1 | QPSK | 1/2 | 3.80 | 4.50 | 4.3 |
| 2 | QPSK | 3/4 | 6.41 | 7.28 | 6.9 |
| 3 | 16QAM | 1/2 | 9.39 | 10.35 | 9.9 |
| 4 | 16QAM | 3/4 | 12.74 | 13.67 | 13.2 |
| 5 | 64QAM | 2/3 | 16.86 | 17.90 | 17.4 |
| 6 | 64QAM | 3/4 | 18.26 | 19.20 | 18.8 |
| 7 | 64QAM | 5/6 | 19.57 | 20.53 | 20.1 |
| 8 | 256QAM | 3/4 | 23.53 | 24.68 | 24.0 |
| 9 | 256QAM | 5/6 | 25.06 | 25.95 | 25.6 |

Con ecos, PER 10 % [V `ESQ/log_ganancias.txt`; canal fijo por subportadora, ecos de 17 y 39 muestras, dentro del CP de 128]:

| Canal | MCS1 | MCS4 | MCS7 |
|---|---|---|---|
| eco40 | 5.37 dB | 15.33 dB | 22.45 dB |
| p16 | 4.09 dB | 13.46 dB | 20.47 dB |

**Márgenes de campo (corregido H1)** [C]. Peor caso: 698 MHz con 10 dB de fading = 28.07 dB por subportadora.

| Piso de EVM | SNR efectiva | MCS7 | MCS8 | MCS9 |
|---|---|---|---|---|
| Sin piso | 28.07 | +8.0 | +4.1 | +2.5 |
| −37.9 dB combinado (EVM TX −40 dB y RX −42 dB, típicos, hoja del AD9361 Rev. G Tabla 1, 800 MHz, referencias 19.2/30.72 MHz) | 27.64 | +7.5 | +3.6 | +2.0 |

- **MCS9 de campo tiene 2.0-2.5 dB de margen.** MT-21 y MT-22 miden EVM, pero relativa (degradación FD y TX durante el re-sintonizado). Lo que falta es el **piso absoluto de EVM** del bladeRF (TX→RX, sin otra interferencia) y la **EVM con PA** (MT-25 mide ganancia y compresión, MT-27 el ACLR; ninguna mide EVM). La propuesta MT-31 (§14) cubre el piso absoluto; la EVM con PA queda sin MT [S].
- Con el piso de −37.9 dB, el banco satura en 35.4 dB de SNR por subportadora cuando el atenuador fija SNR 39 dB [C]. Por eso los criterios del banco se expresan contra el **SNR medido**, no contra el SNR del atenuador.

### 2.2 Cadena de bits [V]

| Etapa | Especificación | Respaldo |
|---|---|---|
| Codificador | K=7 (133,171), terminado con 6 bits de cola; salida en orden G1=133, G2=171 | Encoder numpy idéntico bit a bit al de GR |
| Perforado | 2/3 (1,1,1,0); **3/4 (1,1,1,0,0,1)**; 5/6 (1,1,1,0,0,1,1,0,0,1) | dfree 6 / **5** / 4. El 3/4 de hoy (1,1,1,0,1,0) tiene dfree 4 y pierde 0.45-0.50 dB |
| Entrelazador | 802.11 de dos permutaciones, N_COL=16, 400 × N_BPSC podado a 397/398 | +2.0 / +4.65 / +5.1 dB en eco40 (MCS1/4/7) |
| Mapeo | Gray por eje, energía media 1, BPSK a 256QAM | `ESQ/phy.py` |
| LLR | max-log ponderado por \|Ĥ\|²/σ̂²; LLR > 0 ↔ bit 1 | +3.7 / +6.8 dB frente a LLR sin ponderar (eco40, MCS4/7) |
| Escalado | r = clip(LLR/10, ±1.27); con HARQ, LLR/(10·n_tx) | Meseta entre 8 y 12 en `ESQ/cal_escala2.py` (cc_decoder) |
| Decodificador | `fec.cc_decoder`, polys [109, 79], CC_TERMINATED, VOLK | 102 Mbit/s en un i7-12700H, frente a 6.25 de `decode_ccsds_27_fb` |

Notas:

- `ESQ/cal_escala.py`, la primera calibración con `decode_ccsds_27_fb`, quedó contaminado por el bug de 2²³ (§10). No debe citarse.
- La peor PER de `decode_ccsds_27_fb` en 3/4 se observa también con un proceso nuevo y menos de 2²³ símbolos: en MCS2 a 6.5 dB da PER 0.41 contra 0.08; en tasa 1/2 los dos decodificadores coinciden. No se debe a la convención de borrado. La causa es **probablemente** la retención fija de 32 bits en streaming [S].

---

## 3. Estimación de canal y SNR [V `ESQ/trama.py`, `ESQ/sim_canal.py`, `ESQ/logs6/canal_rv*.txt`]

Algoritmo:

1. LS en todos los pilotos y en el preámbulo.
2. CPE iterativa por símbolo, más la rampa de SFO derivada del CFO (requiere referencia común, MT-16).
3. Suavizado LS ponderado en el dominio del retardo, taps −8..135 (CP + 8 muestras a cada lado; con CP 1/8 eran −8..71).
4. Interpolación conjunta.

Pérdida frente al canal genio, CP 1/4, slot de 20 símbolos, 40 slots por punto (`canal_rv0.txt`: ventana en el borde; `canal_rv8.txt`: adelantada 8 muestras; `canal_rv8_taps72.txt`: ventana de retardo corta):

| Condición | Hoy (Prueba 16) | Propuesto, taps −8..135 | Propuesto, taps −8..71 (comparación) |
|---|---|---|---|
| Ventana en el borde del CP (plano / p16 / eco40, SNR 5-32 dB) | 2.1-22.2 dB | 0.37-0.83 dB | — |
| Ventana adelantada 8 muestras (ídem) | hasta 24.6 dB | 0.37-0.75 dB | 0.22-0.58 dB |
| Peor caso con SNR ≤ 25 dB (los umbrales de MCS0-9 están por debajo de 25.6 dB) | — | 0.51 dB | 0.33 dB |
| Plano 32 dB, SFO compensado / sin compensar | — | 0.50 / 1.47 dB | 0.35 / 1.34 dB |
| Plano 32 dB, sin PN / PN 0.74° | — | 0.43 / 1.43 dB | 0.28 / 1.28 dB |

- La ventana de retardo −8..135 cubre ecos hasta el largo del CP. La de −8..71 pierde 0.15-0.2 dB menos, pero no estima ecos de más de 63 muestras (10 µs). Con el criterio de robustez de la ronda 6 se elige **−8..135**.
- Hasta SNR 25 dB la pérdida queda en ≤ 0.51 dB, consistente con los 0.5 dB que suman los umbrales de §2.1. En 32 dB llega a 0.75-0.83 dB, pero ahí MCS9 (umbral 25.6 dB) tiene más de 6 dB de margen.
- Sin referencia común (SFO sin compensar) se pierde ~1 dB más (0.50 → 1.47 dB): MT-16.

**SNR del Formato C.** El estimador por "dejar uno afuera" (`FACTOR_LOO`) es inválido: está sesgado y no sigue el SNR real con ecos (con eco40 el LOO da −6.2 a −0.1 dB cuando el SNR real es 5 a 32 dB). Se reemplaza por el **SNR por residuo**:

σ̂² = Σ|Y_p − Ĥ_p X_p|² / (N_p − g.l. del suavizado)

- Error y desviación con CP 1/4: error ≤ 0.6 dB (31.4-31.7 en 32 dB) y ≤ 0.25 dB hasta 25 dB, desviación 0.11-0.36 dB [V].
- El campo de 5 bits del Formato C no cambia.
- La validación en hardware es MT-17.

---

## 4. Cabecera PHY v2 (88 bits desde la v9) [V `ESQ/sim_cab_harq.py`, `ESQ/cab8.py`, `ESQ/cab9.py`]

| Campo | Bits | Contenido |
|---|---|---|
| MCS | 4 | 0..9; 10..15 reservados (§4.1) |
| N_frames | 3 | 0..4; 5..7 reservados. **0 = slot vacío** (§9.2) |
| largo_i, i = 0..3 | 4 × 11 | Bytes del frame MAC i, incluida su cabecera de 5 B; 0..2047 |
| bitmap_ACK | 4 | |
| ACK_ref | 3 | §6.3; 7 = sin ACK |
| bitmap_RTX | 4 | |
| **fase_vs1 (v8)** | **7** | Tramas FD (medios ciclos) hasta la próxima VS1; 127 = sin VS1 programada; 0 no se usa. Solo lo escribe el Gateway; en el UL va en 0 (§9.2, R8-1). **(v9)** Cuenta en los dos modos |
| **modo (v9)** | **1** | 1 = FD, 0 = HD. Solo lo escribe el Gateway; en el UL va en 0 y el Gateway lo ignora (§9.2, R9-3) |
| versión | 2 | **01** = PHY/MAC v2 (antes "reservados"; ver §5.3) |
| CRC-16 | 16 | **(v9)** CRC-16/CCITT-FALSE sobre los **72** bits anteriores (R9-7) |
| **Total** | **88** | |

**(v9) Convención del CRC-16 (R9-7).** Polinomio 0x1021, valor inicial 0xFFFF, bits procesados MSB primero en el orden de la tabla, sin reflexión de entrada ni de salida, sin xorout. Se calcula bit a bit sobre los 72 bits, porque 72 no es un número de bytes cómodo de empaquetar con los campos. Los 16 bits del CRC se transmiten MSB primero. Con entradas de 72 bits empaquetadas en 9 bytes da el mismo valor que `SDR.inband_control.crc16` (2000 de 2000 casos) [V `ESQ/cab9.py`, `ESQ/logs9/cab9.txt`].

Codificación (v9):

- 88 + 6 bits de cola = 94 bits → tasa 1/2 → 188 bits codificados, BPSK, en las 397 subportadoras de n = 1.
- Repetición cíclica: 2 copias completas más los primeros 21 bits de una tercera (397 = 2 × 188 + 21; con 87 bits eran 2 × 186 + 25).
- **(v9) Blanqueo (R9-6):** el bit de la subportadora i (i = 0..396, en el orden de `datos(offset(1))`) se hace XOR con el bit i de PRBS-9 (x⁹ + x⁵ + 1, semilla 0x0B5, la función `prbs9` de `trama_slot.py`). La secuencia se reinicia en cada cabecera y es la misma en DL y UL. El RX la deshace cambiando el signo de la LLR de cada subportadora **antes** del MRC de las copias, así que la ganancia del MRC no cambia.
- El RX combina las 2 o 3 copias de cada bit (MRC) antes de decodificar.
- 88 bits son 11 B, pero los campos no están alineados a byte. La cadena de bits la arma como vector de bits, no de bytes. La migración de `trama_slot.py` (§12.3) cambia `codificar_cabecera` y `decodificar_cabecera` en ese sentido.

**(v9) Por qué hace falta el blanqueo.** En un slot vacío casi todos los campos van en 0 y el código convolucional produce largas corridas iguales. El símbolo n = 1 queda con un pico p99.9 de **18.3 dB**, contra 10.5 dB del resto del slot (verificador, `verif9/logs/papr9.txt`; mío, igual). Con el blanqueo baja a **10.5 dB** [V `ESQ/cab9.py`, `ESQ/logs9/cab9.txt`; 40 slots vacíos por MCS, sobremuestreo 4, potencia respecto de la media del slot]:

| Slot vacío, cabecera real de 88 bits | n = 1, p99.9 | n = 1, máx. | Slot completo, p99.9 | Slot completo, máx. |
|---|---|---|---|---|
| BPSK, sin blanqueo | 18.3 dB | 22.1 dB | 10.9 dB | 22.1 dB |
| **BPSK, con blanqueo** | **10.5 dB** | **12.2 dB** | **10.4 dB** | 16.1 dB |
| 64-QAM, sin blanqueo | 18.2 dB | 22.0 dB | 10.9 dB | 22.0 dB |
| **64-QAM, con blanqueo** | **10.6 dB** | **12.3 dB** | **10.5 dB** | 14.2 dB |

El blanqueo se aplica a todas las cabeceras y no solo a las del slot vacío: así el RX no tiene dos hipótesis, y una cabecera con datos y largos chicos tampoco queda con corridas.

**Costo en HER del bit `modo` y efecto del blanqueo** [V `ESQ/cab9.py`, `ESQ/logs9/cab9.txt`, 20 000 cabeceras por punto, SNR por subportadora; la cifra de 87 bits reproduce la de la v8 dentro del ruido de Monte Carlo]:

| SNR/sc | AWGN 87 | AWGN 88 | AWGN 88, blanqueo | eco40 87 | eco40 88 | eco40 88, blanqueo |
|---|---|---|---|---|---|---|
| −5 dB | 0.256 | 0.261 | 0.259 | 0.417 | 0.418 | 0.417 |
| −4 dB | 0.054 | 0.053 | 0.053 | 0.135 | 0.140 | 0.136 |
| −3 dB | 0.0045 | 0.0047 | 0.0060 | 0.030 | 0.029 | 0.025 |
| −2 dB | 0.0001 | 0.0002 | 0.0005 | 0.0042 | 0.0042 | 0.0038 |
| −1 dB | 0 | 0 | 0 | 0.0006 | 0.0004 | 0.0004 |

- El bit `modo` no cambia la HER de forma medible: pasar de 25 a 21 bits de tercera copia cuesta < 0.1 dB.
- El blanqueo no cambia la HER: las diferencias entre columnas están dentro del ruido de 20 000 muestras (por ejemplo, 0.0047 contra 0.0060 en AWGN a −3 dB son 94 contra 120 errores). Era lo esperado, porque deshacerlo es un cambio de signo de LLR conocido.
- El CRC no dejó pasar ninguna cabecera errónea en el modelo del verificador (`verif9/logs/cab9_agregado.txt`), y el blanqueo no lo afecta: se aplica después del código y se deshace antes del Viterbi.

(v8, histórico) **Costo en HER de los 7 bits** [V `ESQ/cab8.py`, `ESQ/logs8/cab8.txt`, 20 000 cabeceras por punto, SNR por subportadora]:

| SNR/sc | AWGN, 80 bits | AWGN, 87 bits | eco40, 80 bits | eco40, 87 bits |
|---|---|---|---|---|
| −5 dB | 0.185 | 0.254 | 0.309 | 0.420 |
| −4 dB | 0.034 | 0.054 | 0.095 | 0.138 |
| −3 dB | 0.0039 | 0.0050 | 0.019 | 0.029 |
| −2 dB | 0.0003 | 0.0001 | 0.0020 | 0.0042 |
| −1 dB | 0 | 0 | 0.0004 | 0.0007 |

La pérdida es de ~0.3 dB (menos copias de la tercera repetición). El MCS más robusto pide 0.76 dB para PER 10 % (§2.1), así que la cabecera sigue con ≥ 1.8 dB de margen sobre los datos en eco40 (HER < 10⁻³ desde −1 dB). Se acepta a cambio de un calendario de VS1 sin mensajes.

**Alternativas descartadas para llevar la fase:** en el preámbulo (variantes de secuencia por fase: multiplica las hipótesis del sincronizador y su tasa de falsa alarma); en un formato de control (es un mensaje, con confirmación doble de ±1 ciclo: justo la ambigüedad de B1); recortar otro campo de la cabecera (los largos de 11 bits y ACK_ref ya están al mínimo).

HER de la cabecera de 80 bits contra la v1 [V; modelo por subportadora, no depende del CP]:


| SNR/sc | AWGN v1 | AWGN v2 | eco40 v1 | eco40 v2 |
|---|---|---|---|---|
| −4 dB | 0.064 | 0.033 | 0.156 | 0.095 |
| −3 dB | 0.0057 | 0.0047 | 0.027 | 0.014 |
| −2 dB | 0 | 0 | 0.0017 | 0.0013 |

### 4.1 Comportamiento del RX ante valores reservados

El campo `modo` no tiene valores reservados; en el UL el Gateway lo ignora. Si la cabecera pasa el CRC pero tiene MCS 10-15, N_frames 5-7, ACK_ref fuera de rango (en HD, 3-6; en FD, 5-6), versión ≠ 01, o una suma de largos mayor que la capacidad del slot a ese MCS:

- El slot **se descarta entero**: no se decodifican datos ni se procesa el ACK.
- Se cuenta como `cabecera_invalida`.
- El TX de datos lo trata como pérdida (vence el plazo D_max).
- El control in-band del slot (n = 1..19) **sí se procesa**, porque no depende de la cabecera.

---

## 5. MAC: cambios de formato **incompatibles y silenciosos**

### 5.1 Cabecera MAC (5 B)

| Byte | Hoy | Propuesta |
|---|---|---|
| 0 | seq_num | seq_num |
| 1 | frag_flags: bit 0 MF; bits 1-7 reservados = 0 | bit 0 MF; **bits 1-3 frag_idx**; bits 4-7 reservados = 0 |
| 2 | mod_scheme ∈ {0, 1, 2} | **tipo**: 0 = IP, 1 = A-MSDU, 2 = gestión; 3..255 reservados |
| 3-4 | CRC-16 | CRC-16 |

**La incompatibilidad es silenciosa (corregido H8).**

- `encapsular` (`mac_frame.py:78-90`) valida los bits reservados y el `mod_scheme`, pero `decapsular` (`mac_frame.py:93-111`) **no valida** ni `frag_flags` ni `mod_scheme`.
- Un frame nuevo pasa el CRC en un receptor viejo, que lo entrega: interpreta `tipo` como modulación (sin efecto) e ignora frag_idx.
- `reensamblar` ordena solo por MF, así que un paquete fragmentado y recibido fuera de orden se reensamblaría corrupto **sin error**.

### 5.2 Fragmentación y agregación

**Regla.** Un frame MAC debe caber en la capacidad del slot al MCS vigente. Se fragmenta cuando el paquete no cabe en `cap_MAC(MCS)` (tabla siguiente) y siempre por encima de 2042 B de payload.

Capacidad MAC por slot (7150 subportadoras de datos) [V `ESQ/throughput_v6.py`]:

| MCS | B/slot | Fragmentos de 1500 B |
|---|---|---|
| 0 | 441 | 4 |
| 1 | 888 | 2 |
| 2 | 1334 | 2 |
| 3 | 1781 | 1 |
| ≥4 | ≥2669 | 1 |

Reglas:

- Un fragmento ocupa un slot entero.
- frag_idx de 3 bits admite hasta 8 fragmentos. El peor caso es 2042 B a MCS0, que da 5 fragmentos.
- El reensamblado es por (seq, frag_idx).
- Un A-MSDU (tipo = 1) lleva subtramas [largo 2 B | paquete], cabe en un frame de ≤ 2042 B y **nunca se fragmenta**.
- Hasta 4 frames por slot.
- Deduplicación con una ventana de 64 seq por dirección.

### 5.3 Cómo se evita la mezcla de versiones

1. **En el aire la mezcla es improbable, no imposible.** Los frames MAC v2 solo viajan dentro de slots con cabecera PHY v2 (88 bits desde la v9, otro largo, otra repetición y blanqueo, §4). Un receptor v1, con cabecera de 9 B, en general no la decodifica: falla el CRC-16 y descarta el slot. Pero un CRC-16 deja pasar una cabecera ajena con probabilidad ~1/2^16 por slot, así que no es una garantía. Los chequeos de coherencia de la cabecera v1 (`trama_slot.decodificar_cabecera`) bajan esa probabilidad sin anularla. Por eso el campo `versión` (§4), la validación del punto 3 y la migración conjunta de los dos nodos (§12) son las protecciones reales.
2. **En software** (pruebas 08, 12 y 14, que pasan frames MAC sin PHY), la migración es **atómica**: `mac_frame.py` y todos sus llamadores cambian en el mismo commit (§12.3).
3. A partir de ahí, `decapsular` **valida** la cabecera: rechaza `tipo` > 2 y bits 4-7 de frag_flags ≠ 0, y lanza `MACFrameError`. Un frame mal formado deja de pasar en silencio.

---

## 6. HARQ con Chase

### 6.1 Combinación [V `ESQ/sim_cab_harq.py`]

- Suma de LLR a nivel de código madre.
- La retransmisión (RTX) puede usar otro MCS.
- Máximo 3 transmisiones.

Fracción residual de frames sin decodificar (modelo por subportadora, no depende del CP):

| MCS | SNR | Tras 1 | Tras 2 | Tras 3 |
|---|---|---|---|---|
| 1 | 3.0 dB | 0.627 | 0 | 0 |
| 4 | 11.0 dB | 1.0 | 0.0075 | 0 |
| 7 | 18.0 dB | 0.922 | 0 | 0 |
| 9 | 23.5 dB | 0.917 | 0.005 | 0 |

### 6.2 Mapeo implícito [C, derivado en muestras por `ESQ/vida_v6.py`]

- **ACK:** va en el primer slot opuesto que empieza al menos T_ack después del fin del slot reconocido.
- **RTX:** va en el primer slot de la misma dirección que empieza al menos T_rtx después del fin de la cabecera del slot que llevó el ACK.
- **Presupuesto: T_ack, T_rtx ≤ 20060 muestras = 3.265 ms** [S, CPU]. Es el hueco más corto que deja la trama FD (DL k → UL k+2 y UL j → DL j+3, los dos iguales a 2 × 13230 + 6400 − 12800 = 20060 muestras). Con CP 1/8 eran 3.28 ms.

| Modo | Datos → ACK (d nominal) | Hueco datos → ACK | RTX | RTT |
|---|---|---|---|---|
| HD | DL k → UL k+1 (d = 1) | 26890 muestras (4.38 ms) | DL k+3 | 3 ciclos = 12.92 ms |
| HD | UL k → DL k+2 (d = 2) | 26890 muestras (4.38 ms) | UL k+3 | 3 ciclos |
| FD | DL k → UL k+2 (d = 2 tramas) | 20060 muestras (3.265 ms) | DL k+5 | 5 tramas = 10.77 ms |
| FD | UL j → DL j+3 (d = 3 tramas) | 20060 muestras (3.265 ms) | UL j+5 | 5 tramas |

Con T_rtx ≤ 3.05 ms la RTX DL pasaría a k+4, y con ≤ 2.98 ms la UL a j+4 (RTT de 4 tramas). No se propone: deja menos margen de CPU.

### 6.3 ACK_ref: cola FIFO de ACK pendientes (corregido H5)

**Definición.** ACK_ref es el número de oportunidades de portador (slots de la dirección que lleva el ACK) entre el portador **nominal** del slot reconocido y el slot actual. El slot reconocido es aquel cuyo portador nominal es el slot (actual − ACK_ref).

**Regla FIFO:**

- Cada receptor mantiene una cola de ACK pendientes, ordenada por portador nominal.
- **Solo generan ACK los slots cuya cabecera se decodificó.** Un slot no detectado (preámbulo o cabecera perdidos) no entra en la cola; el TX lo da por NACK al vencer D_max. Sin esta regla, cada preámbulo perdido deja un retraso permanente de 1 en la cola, que una VS1 no drena [V `ESQ/fifo_ack.py`].
- Cada slot portador lleva el ACK **más viejo** de la cola.
- Un portador nominal omitido (VS1, salto, trama sin transmitir) no pierde su ACK: el ACK queda en la cola.
- El TX de datos declara NACK de todos los frames del slot **solo cuando vence** nominal + D_max sin haber recibido ese ACK.

| Modo | D_max | Rango de ACK_ref | Retraso máximo de la FIFO con una VS1 [V] |
|---|---|---|---|
| HD | **2** | 0..2 | 1 (2 con un preámbulo DL perdido adyacente) |
| FD | **4** (v8; era 5) | 0..4 | 4 (también con preámbulos DL o UL perdidos adyacentes, con la regla R7-2) |

Valores reservados: 3-6 en HD y **5-6 en FD**; 7 = sin ACK.

**(v8) D_max FD = 4.** Con la regla de la v6 ("UL k+1 solo tras DL k") un DL perdido junto a la VS1 suprimía además un UL portador y el retraso llegaba a 5. Con R7-2 el UL portador existe aunque se pierda el DL, y el retraso máximo es **4** con uno o dos preámbulos extra, DL o UL [V verificador `verif8/harq/vida8.txt`; mío `ESQ/vida_v8.py`, `ESQ/logs8/ackref_r7_dmax*.txt`]. Por eso D_max baja a 4: el NACK por vencimiento llega una trama antes y la vida HARQ baja (§6.4). En la regla de respaldo (R8-3, Cliente sin contador) un DL perdido junto a la VS1 puede volver a pedir 5: ahí vence D_max y sale una RTX redundante que la deduplicación elimina, el mismo caso aceptado en HD. El receptor nunca emite ACK_ref > D_max (la entrada vencida sale de la cola).

Modelo [V `python3 fifo_ack.py solo_detectados`, re-corrido en v6: `ESQ/logs6/fifo_ack.txt`]: el modelo cuenta en oportunidades (tramas o ciclos), no en muestras; lo único que depende de la trama son los d nominales (FD 2 y 3, HD 1 y 2), que `ESQ/vida_v6.py` vuelve a derivar en muestras con la trama de CP 1/4 y dan los mismos valores (`ESQ/logs6/vida.txt`, línea "mapeo"). Resultado: VS1 más un preámbulo DL perdido en cualquier posición entre −6 y +9 tramas (FD) o entre −4 y +5 ciclos (HD): peor ACK_ref FD = 5 (preámbulo perdido en j−1 o j+4), HD = 2. **(v9) Cifra histórica de la v6** (regla "UL k+1 solo tras DL k" y D_max 5). Vigente: FD = 4 con R7-2 (tabla de arriba), también con una VS2 de FD (§6.4). Sin la regla de "solo detectados", FD daría 5 también con pérdidas en j−6..j−2 (`ESQ/logs6/fifo_ack_v3regla.txt`).

**Caso del error que encontró la verificación**, HD, dirección UL→DL, con VS1 en el ciclo k (se omiten DL k y UL k):

- Con la regla v2, el ACK de UL k−2 (portador nominal DL k, omitido) y el de UL k−1 (portador nominal DL k+1) chocaban en DL k+1. El resultado era un NACK espurio en ~1/35 = 2.9 % de los slots UL.
- Con la FIFO: DL k+1 lleva UL k−2 (ACK_ref = 1); DL k+2, nominal de UL k que no existe, lleva UL k−1 (ACK_ref = 1); DL k+3 vuelve a ACK_ref = 0. Resultado: 0 NACK espurios.
- D_max HD = 2 cubre el caso de VS1 + preámbulo perdido adyacente (retraso 2). Dos omisiones adicionales en la misma ventana ya producen un NACK espurio; se acepta, porque ese caso solo agrega un RTX redundante.

En FD, con las 4 tramas DL omitidas desde j, las 4 UL omitidas (j+1..j+4) liberan los portadores DL j+4..j+7. Esos portadores llevan los ACK de UL j−3..j con ACK_ref = 4, y DL j+8 vuelve a 0 [C]. Es exactamente D_max FD.

Otras reglas:

- La RTX conserva la posición i y marca bitmap_RTX.
- El RX combina con el buffer de igual (posición, largo); si falla, decodifica solo.
- Una cabecera de portador perdida (HER) hace que venza D_max. El RTX resultante es redundante y lo elimina la deduplicación.

### 6.4 Vida, saltos y ventanas (decisión de la ronda 6)

**Regla de vida (explícita):**

1. **(v9, R9-2) VIDA_HARQ = 19 ciclos = 26460 × 19 = 502 740 muestras = 81.8 ms, en HD y en FD** (en FD son 38 tramas; v6-v8: 15 ciclos / 30 tramas / 64.6 ms). Se cuenta desde el inicio del slot de la **1.ª transmisión**.
2. El RX descarta el buffer blando de un frame al decodificarlo, al vencer VIDA_HARQ o en un salto.
3. El TX **no programa** una RTX cuyo slot terminaría después de 1.ª + VIDA_HARQ. En ese caso manda el frame como transmisión nueva (bitmap_RTX = 0, contador de intentos en 1), y el RX no combina.
4. Máximo 3 transmisiones por frame dentro de la vida; después el frame vuelve a la cola MAC (o se descarta, según la política de la capa superior).

**De dónde sale el valor** [V `ESQ/vida_v6.py`, `ESQ/logs6/vida.txt`, `ESQ/logs6/vida_doble.txt`]: modelo de eventos con la FIFO de §6.3, los d y RTX de §6.2 derivados en muestras, D_max de §6.3, la VS1, y preámbulos perdidos. Peor tramo de la 1.ª a la 3.ª transmisión, inclusive:

| Caso (VS1 de 4 tramas FD / 1 ciclo HD) | Datos DL, FD | Datos UL, FD | Datos DL, HD | Datos UL, HD |
|---|---|---|---|---|
| VS1 + 1 preámbulo DL perdido que no cae sobre las transmisiones | 16 tramas | **20 tramas** | 9 ciclos | 10 ciclos |
| **(v7)** VS1 + 1 preámbulo **DL o UL** perdido que no cae sobre las transmisiones | **20 tramas** | 20 tramas | **10 ciclos** | 10 ciclos |
| VS1 + **2.ª transmisión perdida** + 1 preámbulo DL extra en j−10..j+20 | 21 tramas | **25 tramas (53.8 ms)** | 11 ciclos | **12 ciclos (51.7 ms)** |
| **(v7)** VS1 + 2.ª transmisión perdida + 1 preámbulo **DL o UL** extra en j−10..j+20 | **25 tramas (53.8 ms)** | 25 tramas | **12 ciclos (51.7 ms)** | 12 ciclos |
| VS1 + 2.ª transmisión perdida + 2 preámbulos DL extra (`--doble`) | 22 tramas | 26 tramas (56.0 ms) | 12 ciclos | 13 ciclos (56.0 ms) |
| **(v8)** Con R7-2 y **D_max FD = 4**, un preámbulo DL o UL extra sin perder la 2.ª / perdiendo la 2.ª / perdiendo la 2.ª más dos extra mixtos | 19 / **23** / 23 tramas | 19 / **23** / 23 tramas | 10 / 12 / 12 ciclos | 10 / 12 / **13** ciclos |
| VIDA_HARQ (v6-v8) | 30 tramas | 30 tramas | 15 ciclos | 15 ciclos |
| **VIDA_HARQ (v9, con VS2: tabla de abajo)** | **38 tramas** | **38 tramas** | **19 ciclos** | **19 ciclos** |

- **(v7, histórico: la cifra vigente es la de la v9, abajo)** El caso pedido (1.ª → 3.ª con la 2.ª perdida, más un preámbulo extra en cualquier posición cercana a la VS1) da **25 tramas FD (53.8 ms) y 12 ciclos HD (51.7 ms)**. **(v7)** Con un preámbulo extra que puede ser DL o UL, el mismo peor caso aparece también con **datos DL**: un preámbulo UL perdido es un ACK de datos DL perdido (verificador, `verif7/harq/vida_verif.py`; mío, `ESQ/vida_v7.py`, `ESQ/logs7/vida.txt`). Sin perder la 2.ª, un preámbulo UL perdido sube los datos DL de 16 a 20 tramas FD y de 9 a 10 ciclos HD. Ninguno supera VIDA_HARQ.
- **(v7, corregido en la v8)** La v7 decía que con R7-2 dos pérdidas extra daban 20 / 25 tramas: el modelo solo combinaba pares de preámbulos DL. Con pares mixtos DL/UL y D_max 5 el peor es **25 / 25** (verificador `verif8/harq/vida8.txt`; mío `ESQ/logs8/vida_r7_doble_dmax5.txt`). Con D_max 4 (v8): **23 / 23** (`ESQ/logs8/vida_r7_doble_dmax4.txt`). VIDA_HARQ de 30 tramas / 15 ciclos se mantenía en la v8 (margen de 7 tramas en FD y 2 ciclos en HD); **la v9 la sube a 38 / 19 por la VS2**.
- Margen elegido: **+1 RTT** (5 tramas FD, 3 ciclos HD). Con ese margen se llegaba (v6-v8) a 30 tramas FD = 15 ciclos HD = 64.6 ms, que además es el mismo tiempo en los dos modos.
- **(v9, R9-2) La VS2 de FD sube el peor caso y VIDA_HARQ pasa a 19 ciclos = 38 tramas.** La v8 no modelaba la VS2. El verificador mostró que una VS2 de d = 2 junto a la VS1, con la 2.ª transmisión perdida y un preámbulo extra, da **32 tramas** de la 1.ª a la 3.ª transmisión, más que las 30 de VIDA_HARQ (`verif9/harq/vs2_detalle.txt`, `vs2_dmax4_uno2a.txt`). Modelo propio [V `ESQ/vida_v9.py`, logs `ESQ/logs9/vida_*.txt`]: el de la v8 más la VS2 (el Gateway omite los DL 2c_i .. 2(c_i+d)−1; el Cliente, que ubica c_i con ±1 ciclo de ambigüedad, calla los UL 2c'−3 .. 2(c'+d)+1 y no cuenta esas tramas DL para N_conf), la regla de respaldo R8-3 con N_conf = 4, y la VS2 en todas las posiciones de j−24 a j+29 que no se solapan con la VS1 (incluidas las adyacentes). La vida se mide de la 1.ª a la 3.ª transmisión inclusive, con la 2.ª perdida y un preámbulo DL o UL extra en j−10..j+20:

  | Caso | Datos DL, FD | Datos UL, FD | Datos DL, HD | Datos UL, HD | ACK vencidos solo por la VS2 (RTX redundantes) |
  |---|---|---|---|---|---|
  | Sin VS2 (D_max FD 4; con dos extra mixtos, igual) | 23 tramas | 23 tramas | 12 ciclos | 12 ciclos | 0 |
  | VS2 d = 1, δ = −1 / 0 / +1 | 25 | **30** | 13 | 13 | 5-6 (FD), 0 (HD) |
  | **VS2 d = 2**, δ = −1 / 0 / +1 | 27 | **32 (68.9 ms)** | **14 (60.3 ms)** | 14 | 5-6 (FD), 2 (HD) |
  | VS2 d = 3 (fuera de la regla, informativo) | 29 | 34 | — | — | 5-7 |
  | **VIDA_HARQ (v9)** | **38 tramas** | **38 tramas** | **19 ciclos** | **19 ciclos** | |

  - **Regla nueva: d ≤ 2 ciclos en FD.** El peor caso crece 2 tramas por ciclo de d, así que sin cota no hay vida finita. Con T_retune ≈ 1 ms (sin medir, MT-03/4a-0), 2 ciclos dan una ventana común de 53 350 muestras = 8.68 ms y **3 capturas de 1 ms** (n·(T_r + 1) + T_r ≤ 8.68 ms; la v9 decía ~4, verificador `verif10/modo/evac10.txt`). Con T_retune 0.5 ms serían 5. Eso cubre el nivel 2 (Top 4 y vecinos) en 2-3 D0. El nivel 3 (19 capturas) se reparte en 7 D0. En HD la D0 conserva el rango 1..127 del formato, porque ahí el HARQ no depende de d de la misma forma (el Cliente no transmite sin DL); la vida de 19 ciclos cubre d ≤ 2 en HD con 5 ciclos de margen. **(v10, R10-4) HD con d grande** [V `ESQ/vida_v10.py`, `MODO=hd FAM=una D=4/8/16`, logs `ESQ/logs10/vida_hd_d*.txt`]: d = 4 → 16 ciclos (se combina), d = 8 → 20 ciclos y d = 16 → 28 ciclos. Con d ≥ 8 la 3.ª transmisión que vencería VIDA_HARQ sale como transmisión nueva sin combinar (regla 3). Es benigno: se pierde la ganancia de Chase de ese frame, no el frame, y ACK_ref máximo sigue en 2. No se sube la vida.
  - **Separación mínima entre VS1 y VS2: no se agrega.** La separación casi no cambia el peor caso: el verificador obtuvo 31 tramas con la VS2 a ≥ 12 tramas de la VS1 y d ≤ 2, contra 32 con la VS2 adyacente (`verif9/harq/vs2_separacion.txt`). La regla sigue siendo solo "la VS2 no se solapa con una VS1 del calendario".
  - **(v10, R10-4) Separación mínima entre D0 sucesivas en FD: G ≥ 12 ciclos libres** entre el fin de una VS2 y el inicio de la siguiente (24 tramas = 51.7 ms; la VS1 puede caer en ese hueco). El verificador mostró que con varias VS2 la vida llegaba a 38-64 tramas (`verif10/harq/log_dos.txt`, `log_sandwich.txt`, `log_tres.txt`). Modelo [V `ESQ/vida_v10.py`, `FAM=dos D=2 G=<g>`, con la VS1 antes, entre o después de las dos VS2 y δ ∈ {(−1,−1), (0,0), (1,1), (−1,1), (1,−1)}; logs `ESQ/logs10/vida_dos_g*.txt`, `vida_una_d2.txt`]:

    | G (ciclos libres entre D0) | 0 | 4 | 8 | 10 | **12** | 14 | 16 | 19 | Una sola VS2 |
    |---|---|---|---|---|---|---|---|---|---|
    | Peor 1.ª → 3.ª, datos UL (tramas) | 40 | 40 | 39 | 39 | **32** | 32 | 32 | 32 | 32 |
    | Peor 1.ª → 3.ª, datos DL (tramas) | 31 | 30 | 27 | 27 | **27** | 27 | 27 | 27 | 27 |
    | ACK vencidos sin pérdidas (máx.) | 9 | 11 | 12 | 12 | 12 | 12 | 12 | 11 | 6 |

    - Con G ≥ 12 el peor caso es el de una sola VS2, y **VIDA_HARQ = 38 tramas no cambia**. Con G < 12 una pérdida en la 1.ª VS2 y otra en la 2.ª se encadenan en la misma vida.
    - Separación VS2-VS1 aparte: **no hace falta**, porque el modelo ya incluye la VS1 entre las dos VS2 (el caso "sandwich" del verificador, 35-36 tramas con G = 6).
    - **Efecto en el sensado:** una D0 cada 14 ciclos (60.3 ms) como máximo. El nivel 3 (19 capturas, 3 por D0) entra en 7 × 60.3 = 422 ms, muy por debajo de su período de 10-30 s, y el nivel 2 en ≤ 3 D0. La evacuación no cambia: usa la VS1, y la VS2 no se solapa con ella.
    - En HD no se exige G: la vida ahí depende de d, no de la separación (arriba).
  - **VIDA_HARQ = peor caso + 1 RTT**: 32 + 5 = 37 tramas, que se redondea a **38 tramas = 19 ciclos** para que la vida sea la misma en los dos modos (19 ciclos HD = 14 + 5 de margen). Son 26460 × 19 = 502 740 muestras = **81.8 ms**.
  - **RTX redundantes por VS2.** Sin ninguna pérdida, una VS2 de FD deja vencer D_max = 4 a **5-6 entradas** de la FIFO de ACK (7 con d = 3). Son ACK que no encuentran portador antes de vencer porque la VS2 corta los dos sentidos 2d tramas y el Cliente calla 4 UL más por la ambigüedad. El TX las da por NACK y retransmite frames que el RX ya decodificó, y la deduplicación del RX (ventana de 64) las descarta. Cuesta ≤ 6 slots por VS2 (con VS2 de nivel 2 cada ~1-2 s, ≤ 0.6 % de los slots de una dirección) y no afecta la corrección. No se propone pausar D_max durante la VS2: agregaría estado que depende de la ambigüedad ±1 del Cliente, que justo la VS2 no resuelve.
  - ACK_ref máximo con VS2: **4** en FD y 2 en HD, sin cambio (D_max no cambia).
- **Hallazgo de v6:** el valor de la v5 (16 tramas FD) no alcanzaba ni siquiera sin perder la 2.ª transmisión, para **datos UL**: si se pierde el preámbulo DL que lleva el ACK de una transmisión UL cercana a la VS1, el Cliente espera hasta nominal + D_max y la 3.ª transmisión llega 20 tramas después de la 1.ª. El modelo del verificador (`verif6/vida_var.py`) solo cubría datos DL.

Otras reglas:

- Las VS1 y VS2 no consumen intentos.
- Un salto (Formato A ejecutado) vacía los buffers HARQ en ambos extremos y vacía la FIFO de ACK. Los paquetes sin ACK vuelven a la cola MAC.

---

## 7. Adaptación de enlace

### 7.1 OLLA [V `ESQ/olla.py`, modelo abstracto con curvas AWGN; re-corrido con la capacidad y el ciclo de CP 1/4: `ESQ/logs6/olla.txt`]

- SNR medido: EWMA con α = 1/8, cuantizado a 1.5 dB.
- Histéresis de +2 dB para subir y −1 dB para bajar.
- Δ_OLLA: +0.5 dB por NACK de primer intento, −0.056 dB por ACK, acotado a −3..+10 dB.

Goodput MAC HD por dirección, Mbit/s (BLER de primer intento):

| Caso | Sin OLLA (umbral solo) | **+2/−1 + OLLA (propuesta)** | +1/0 + OLLA | +0.5/−0.5 + OLLA |
|---|---|---|---|---|
| SNR 39 | 11.04 (0.00) | **11.04 (0.00)** | 11.04 (0.00) | 11.04 (0.00) |
| SNR 21 | 8.23 (0.01) | **8.22 (0.01)** | 8.23 (0.01) | 8.23 (0.01) |
| SNR 15 | 4.96 (0.00) | **4.96 (0.00)** | 4.96 (0.00) | 4.63 (0.10) |
| SNR 21 con desajuste de 2 dB | 6.30 (0.31) | **6.95 (0.10)** | 6.92 (0.10) | 6.92 (0.10) |
| SNR variable 18 ± 3 dB, ~1 s | 6.08 (0.01) | **6.12 (0.06)** | 6.14 (0.07) | 6.09 (0.08) |

La propuesta +2/−1 + OLLA se mantiene: es la única que no pierde en ningún caso frente a las demás por más de 0.02 Mbit/s y corrige el desajuste de 2 dB (BLER 0.31 → 0.10). Las cifras bajan ~10 % respecto de la v5 porque la capacidad del slot es 7150 sc (antes 7944).

### 7.2 Señalización

- **DL:** el Gateway elige el MCS a partir del Formato C.
- **UL:** el OLLA lo corre el Gateway, que emite D1 **solo cuando cambia el MCS**.
- **Arranque:** el MCS inicial es `mcs_ini` del Formato B (§12.1).
- El MCS de cada slot viaja en la cabecera PHY.

---

## 8. Half-duplex (4a-3 = campo)

- Es exactamente la trama y el ciclo de campo: 4a-3 valida la trama de campo (D-A y D-B).
- TDD 50/50 con la regla "UL k solo tras DL k" (la de hoy).
- **(v14, R14-1) VS1 de 2 ciclos con los dos TX silenciados:** se omiten DL k, DL k+1, UL k y UL k+1. El silencio común es 53 350 muestras = **8.683 ms**, y deja **4.313 ms** para T_off + T_on. Se repite cada 35 ciclos (costo 2/35 = 5.7 %). El Cliente la conoce por `fase_vs1` (R14-3). Con 1 ciclo (texto de la v13, abajo) el presupuesto sería 7 µs.
- (hasta la v13) **VS1:** se omiten DL k y UL k. El silencio común es 1 ciclo + 1 guarda = 26890 muestras = **4.377 ms** (80 670 muestras a 18.432 MSPS), por encima de los 4.17 ms (76 800 muestras) necesarios [C]. Se repite cada 35 ciclos (150.7 ms).
- **2DL:1UL:** opción, no es el valor por defecto.

Throughput HD por dirección [C `ESQ/throughput_v6.py`], en Mbit/s. **(v14)** Con la VS1 de 2 ciclos, goodput = MAC × (1 − 2/35 − 0.006) × 0.9 (la v13 usaba 1/35):

| MCS | MAC | Goodput v13 (VS1 de 1 ciclo) | **Goodput v14 (VS1 de 2 ciclos)** |
|---|---|---|---|
| 0 | 0.82 | 0.71 | **0.69** |
| 1 | 1.65 | 1.43 | **1.39** |
| 2 | 2.48 | 2.15 | **2.09** |
| 3 | 3.31 | 2.87 | **2.79** |
| 4 | 4.96 | 4.31 | **4.18** |
| 5 | 6.62 | 5.75 | **5.58** |
| 6 | 7.45 | 6.47 | **6.28** |
| 7 | 8.27 | 7.18 | **6.97** |
| 8 | 9.93 | 8.63 | **8.37** |
| 9 | 11.04 | 9.59 | **9.31** |

- Latencia en un sentido: 4.3-8.6 ms.
- RTT de HARQ: 3 ciclos = 12.92 ms (38.8 ms con 2 RTX).

---
## 9. Full-duplex (4a-4, solo banco, CP 1/4)

Todas las cifras de esta sección salen del simulador `ESQ/sim_fd6.py` (un solo archivo para los dos lados, `lado="gw"` o `"cli"`), con la numerología de campo. El modelo de imperfecciones es el de la v5: PN 0.13°, imagen TX −50 dB y RX −54 dB, EVM TX −40.5 dB solo donde hay señal, fuga de portadora −32 dBc mientras el TX está habilitado, canal SI de 5 taps con CFO de 3 Hz, ADC de 12 bits, SNR 39 dB salvo que se diga otra cosa. **M5 (ronda 6):** el TX propio transmite una trama más (0..F) que las tramas deseadas que se decodifican (M..F−1), así la última trama deseada tiene la misma SI que las demás. SIR_in y SNR se definen con las potencias medidas mientras cada señal transmite (máscaras de símbolo), no promediadas con las guardas.

### 9.1 Trama FD, geometría y "ciclo"

**Trama FD = 20 símbolos de 640 muestras + 430 muestras de guarda = 13230 muestras = medio ciclo** [C]. Dos tramas FD forman exactamente el ciclo de 26460 muestras, así que el ciclo TDD es el mismo en HD y en FD.

**Guarda común** (la propuesta): la guarda de 430 muestras ocupa el **mismo intervalo absoluto en las dos direcciones**, [k·13230 + 12800, (k+1)·13230).

| | DL k | UL k |
|---|---|---|
| Símbolos n = 0..9 | absolutos 0..9 de la trama k | absolutos 10..19 de la trama k |
| Guarda de 430 muestras | después de n = 19 (igual que el slot DL de HD con su guarda) | entre n = 9 y n = 10 |
| Símbolos n = 10..19 | absolutos 10..19 de la trama k | absolutos 0..9 de la trama k+1 |
| Inicio | k·13230 | k·13230 + 6400 (10 símbolos) |

Con esto los símbolos propios y los deseados quedan **alineados** (Δ = 0) en los dos nodos, como en la v5, aunque 13230 no es múltiplo de 640.

- **Por qué la guarda común y no un UL contiguo.** Con un UL de 20 símbolos contiguos desde la mitad de la trama (13230/2 = 6615 muestras), la rejilla deseada queda corrida 215 muestras (o 215 + 430) respecto de la propia: la ventana FFT del deseado corta un borde de símbolo propio, la SI deja de ser cíclica en la ventana y se derrama sobre los bins de control, que el TX propio deja nulos. Sin SIC, en SIR_in −5 dB, Δ 0, CFO 0.12 [V `ESQ/ctl6.py ... contigua`, `ESQ/logs6/geom_contigua_*`, `ESQ/logs6/nosic_*_0_0.12_-5.txt`, 320 palabras]:

  | Lado | UL contiguo (sin alinear) | Guarda común (alineado) |
  |---|---|---|
  | Gateway (control UL) | 4/320, SINR de control −0.9 dB | 320/320, 7.7 dB |
  | Cliente (control DL) | 92/320, 3.0 dB | 320/320, 12.1 dB |

  Con SIC (SIR_in −27) las dos geometrías dan 600/600 y 14.2-14.3 dB: la SIC en el tiempo no depende de la alineación. Pero la decisión D-A se tomó porque el control es robusto **sin** SIC, y eso solo vale con la guarda común.
- **Por qué el UL empieza en el símbolo 10 (S0 = 10)** [C]:
  - Pilotos: el offset del piloto propio y el del deseado difieren en S0 mod 8 = 2 o en (S0 + 4) mod 8 = 6, nunca 0, así que con Δ = 0 los pilotos no coinciden. S0 = 8 o 12 los haría coincidir en un lado.
  - Los huecos ACK son iguales en las dos direcciones: DL k → UL k+2 y UL j → DL j+3 dejan 20060 muestras (3.265 ms) (§6.2).
  - El preámbulo propio cae en n = 10 del deseado en los dos nodos (un símbolo de mensaje; sin efecto con `IDX_PREAMBULO` corregido, §1.1).
- **Ciclo FD:** el ciclo c contiene las tramas 2c y 2c+1. Las dos tramas de un ciclo llevan la misma palabra de control.
- El RX entrega al `ConfirmadorControl` a lo sumo una decodificación válida por ciclo, con `ciclo = trama // 2`. El `ConfirmadorControl` no cambia, y `CICLO_TDD_MS` es el mismo que en HD (§11).
- El `PlanificadorControl` se ejecuta **una vez por ciclo** (en la trama par) y su salida se repite en la trama impar.
- Los eventos A y D0 se ejecutan al inicio de la trama DL 2c.
- **(v7) UL en el instante del salto (R7-6).** El UL k ocupa la segunda mitad de la trama k y la primera de la k+1, así que el UL 2c−1 se solaparía con el DL 2c, que ya va en el canal nuevo. Opciones:

  | Opción | Formato C y referencia del ciclo c−1 | Costo |
|---|---|---|
  | Cortar el UL 2c−1 en el salto | Se pierden sus n = 10..19 (control n = 10, 11 y toda la referencia n = 12..19); la palabra de ese slot no pasa el CRC | Una copia de la palabra perdida y SI truncada en el Gateway |
  | Retrasar el salto del RX del Gateway 10 símbolos | Se conservan | RX y TX del Gateway en canales distintos durante 10 símbolos: Ĥ_SI y tono inválidos en ese intervalo; depende del T_retune (sin medir) |
  | **No transmitir el UL 2c−1 (la elegida)** | **Se conservan:** las dos tramas de un ciclo llevan la misma palabra, y el UL 2c−2 la lleva completa con su referencia, entero en el canal viejo (termina en (2c−1)·13230 + 6400) | Una copia de la palabra (la segunda) y una trama UL de datos; los paquetes quedan en la cola MAC, que el salto igual vacía de HARQ |

  El `ConfirmadorControl` usa una decodificación por ciclo, así que el ciclo c−1 no pierde su palabra. El hueco propio del Cliente es de 1.5 tramas y lo cubre el seguimiento del tono por el bin DC (§9.3, paso 5). Después del salto el LO cambia: Ĥ_SI y el tono se re-estiman con la secuencia de arranque (HD, M = 20 slots, ≈ 86 ms) antes de volver a FD [S: si MT-11 muestra que Ĥ_SI no cambia entre canales, se puede acortar; no se propone].

Throughput FD por dirección [C `ESQ/throughput_v6.py`]: dos tramas por ciclo y por dirección, el doble que HD.

| MCS | MAC (Mbit/s) | Goodput (Mbit/s), con VS1 de 4/70 tramas, VS2 0.6 % y × 0.9 |
|---|---|---|
| 0 | 1.64 | 1.38 |
| 1 | 3.30 | 2.78 |
| 2 | 4.96 | 4.18 |
| 3 | 6.62 | 5.58 |
| 4 | 9.92 | 8.36 |
| 5 | 13.24 | 11.16 |
| 6 | 14.90 | 12.56 |
| 7 | 16.54 | 13.94 |
| 8 | 19.86 | 16.74 |
| 9 | 22.07 | 18.61 |

Para decodificar MCS9 en FD hacen falta 22.14 Mbit/s de información por dirección (2 × 47 667 bits por ciclo) [C]; MT-02 pide ≥ 22.2. `cc_decoder` da 102 Mbit/s en el i7; en el Orange Pi 5 está **sin medir** (MT-02, §14).

### 9.2 Regla del UL, slot vacío y VS1 (reescrita en la v7)

**Slot vacío (R7-1).** En FD ninguna trama propia sale en ceros fuera de las VS1, las VS2 y el estado de enlace caído. Si un nodo no tiene datos, transmite un **slot vacío**:

- Preámbulo de su dirección, cabecera PHY v2 con **N_frames = 0** (valor ya válido, §4) y con su ACK, pilotos y control (palabra del ciclo o relleno del planificador).
- Las 7150 subportadoras de datos llevan **relleno PRBS-15 (v8, M1)**: secuencia x¹⁵ + x¹⁴ + 1 (la de ITU-T O.150), estado inicial 0x7FFF al habilitar el TX, que corre sin reiniciarse sobre los slots vacíos sucesivos; sus bits se mapean **directo** a la constelación del MCS vigente, sin FEC (no hace falta decodificarlo). La cadena no tiene aleatorizador: la v7 decía "bits en 0 por el aleatorizador y el FEC", y ceros por el K=7 dan una salida casi constante con PAPR de 25 dB. Con PRBS-15 la potencia media es la de la constelación y el PAPR es el de datos [V `ESQ/papr8.py`, `ESQ/logs8/papr.txt`, 40 slots, sobremuestreo ×4]:

  | Relleno | PAPR p99.9 (BPSK / QPSK / 64QAM) | Máximo |
  |---|---|---|
  | Ceros por el FEC K=7 (v7) | 24.5 / 24.5 / 24.9 dB | 25.3-25.7 dB |
  | **PRBS-15 directo (v8)** | **10.5 / 10.6 / 10.5 dB** | 13.6-15.9 dB |
  | Datos aleatorios (referencia) | 10.5 / 10.5 / 10.5 dB | 13.5-14.0 dB |

- El RX remoto decodifica la cabecera, procesa el ACK y el control y no decodifica datos.
- La SIC no necesita conocer el relleno de antemano: como todo símbolo propio, lo toma del TX.

Con esto Ĥ_SI, la CPE de la SI y el tono se actualizan en cada trama, y además cada trama lleva un portador de ACK.

**Regla del UL en FD (R7-2, con el calendario y el respaldo de la v8).** El Cliente transmite el UL de **todas** las tramas (con datos o vacío), aunque no haya detectado el DL anterior, mientras tenga el contador de VS1 confirmado. Calla en el calendario de VS1, en las VS2 y con el enlace caído:

1. **Calendario de VS1 (R8-1, reemplaza el de la v7):** las UL j+1..j+4 de cada VS1. El calendario **no viaja en ningún mensaje**: es una regla determinista sobre el campo `fase_vs1` de la cabecera PHY (§4), que el Gateway pone en **todos** sus DL y el Cliente aprende de cada DL cuya cabecera pasa el CRC.
   - `fase_vs1` (7 bits) = número de tramas FD (medios ciclos de 13230 muestras) desde el inicio de la trama de este slot hasta el inicio de la próxima VS1 (la primera trama DL omitida, j). Valores 1..126; **127 = sin VS1 programada**; 0 no se usa (no hay DL en una trama de VS1). **(v10, R10-5)** En HD el Gateway pone 127 (la VS1 de HD es implícita), y 127 = 127 cuenta como concordante (punto 7 de "Cambio de modo", abajo). La v9 contaba igual en HD. En el UL va en 0 y el Gateway lo ignora.
   - **Por qué 7 bits y en tramas, no en ciclos.** La VS1 FD se repite cada 70 tramas (35 ciclos): ⌈log2 70⌉ = 7 bits. Contar en ciclos (6 bits, 0..35) dejaría al Cliente sin saber si un DL es la trama par o la impar del ciclo, y una VS1 corrida una trama contamina el silencio. 7 bits cubren hasta 126 tramas (271 ms) por si se alarga el período de la VS1.
   - **Regla del Gateway:** VS1 cada 70 tramas desde una trama par, con período y fase fijos durante toda la sesión FD. La única excepción es la extensión por contaminación (abajo). Cualquier otro cambio exige volver a HD.
   - **Regla del Cliente (reemplazada en la v9, R9-3):** la fase se mueve solo con 2 cabeceras concordantes, y mientras hay una candidata el Cliente calla en las dos VS1. Regla completa abajo, en "Cambio de modo FD ↔ HD y cambio de fase de VS1". (La v8 tomaba la fase de una sola cabecera nueva.)
   - Ni las D0 ni ningún otro formato tocan el calendario (R8-2).
2. **Contador sin confirmar → regla HD (R8-3).** El Cliente solo aplica "UL en todas las tramas" si decodificó una cabecera DL con `fase_vs1` ≠ 127 en alguna de sus **últimas N_conf = 4 tramas DL esperadas** (no cuentan las tramas DL de una VS1 o VS2 programada). Si no, vuelve a "**UL k+1 solo tras DL k**" (la regla de la v6 en FD, que es la de HD llevada a tramas) hasta la siguiente cabecera válida. Al habilitar FD arranca en esta regla.
   - **Por qué N_conf = 4** (2 ciclos, 8.6 ms): fija cuánto puede seguir transmitiendo un Cliente que ya no decodifica DL, y con eso el largo de la extensión de una VS1 contaminada (abajo). Un N_conf menor haría caer en la regla de respaldo con pérdidas cortas de DL, sin ganancia, porque la fase avanzada no se equivoca mientras la rejilla esté enganchada. Los huecos propios que genera la regla de respaldo ya no son un riesgo para la SIC: la red del bin DC sostiene el control con huecos de hasta 231 tramas (verificador, `verif8/logs/largo250_*`).
3. **VS2** anunciadas con D0 (abajo, "UL en una VS2 de FD").
4. **Enlace caído:** 12 ciclos = **24 tramas** sin DL válido fuera de VS1/VS2 (el mismo timeout de campo). El Cliente deja el TX habilitado sin tramas, con la red de seguridad del tono activa (§9.3, paso 5), y al volver a detectar el DL pasa por la secuencia de arranque (HD y re-estimación) antes de volver a FD. **(§30-14)** El plazo vence al **inicio** del 12.º DL esperado (HD) o de la 24.ª trama DL (FD), no al final.

**VS1 contaminada (R8-4).** El Gateway busca un UL en la ventana de cada VS1. **(v10)** Lo hace con el detector por CP de R10-1 (abajo), y solo ese detector dispara la extensión y, si falla, D1. La v9 usaba energía OR preámbulo, y la v8 solo preámbulo.

- Si lo detecta, la captura va igual a la CNN, bloqueada por la regla (b) de R11-1 (no libera ni confirma), pero no cuenta como la VS1 del canal activo. Sigue sin DL (extensión) hasta juntar 4 tramas seguidas sin UL (33 290 muestras de silencio común), con un máximo de **8 tramas adicionales (17.2 ms)** (**(v14, R14-5)** 12 tramas cuando la extensión lleva las VS1 extra de una confirmación de R12-3). El máximo sale de N_conf: un Cliente que no decodifica las cabeceras DL deja de transmitir, a más tardar, 4 tramas DL después de la última. Con 4 tramas más de silencio se completa la VS1.
- Si la extensión da el silencio, la captura es válida y el calendario no cambia (la VS1 siguiente sigue en j + 70).
- **(§30-5) Si la extensión falla** (al terminar las 8 tramas adicionales no hubo 4 seguidas sin UL), el Gateway **dispara D1 directo**, sin extras, con N = 4 igual que con N = 6. El Formato A sale en el DL j+14 (**277.0 ms**); con N = 6, en el DL j+16 (281.3 ms). Si no hay destino confirmado, vale R13-3: deja de emitir en A y pasa a Targeted Rendezvous. No se cae a HD para repetir la VS1. **N = 1 VS1 contaminada.**
  - **Costo:** un salto que puede ser innecesario, porque el canal quedó sin juzgar, no declarado ocupado.
  - **Frecuencia esperada** [C]: ~0 con un Cliente que cumple R8-1 y R8-3 (calla a más tardar 4 tramas después de la última cabecera). Por falsas alarmas del detector (≤ 10⁻⁴ por VS1, 6.6 VS1/s): la cota holgada, suponiendo que toda falsa alarma arruina también la extensión, es un salto cada ~25 min. Para fallar, la extensión necesita al menos una falsa alarma más: si son independientes, ≤ ~10⁻⁸ por VS1, uno cada ~6 meses [S: independencia].
  - **Después del salto por extensión fallida, el enlace arranca en HD en el canal nuevo y espera antes de habilitar FD** (R11-5, punto 8 de abajo). Cada extensión fallida registra un evento `extension_fallida`.
- **Por qué N = 1, con la cota de evacuación** [C, `arquitectura_enlace_datos.md` §2.5]:

  **(§30-5)** Las cifras están en la tabla única de evacuación, más abajo: con N = 1 la contaminación cuesta **277.0 ms** (fila 6); con N = 2, esperando la VS1 FD siguiente, serían ≈ 404 ms.

  El objetivo es < 300 ms, así que N = 1 es lo máximo que cabe. Si se toleraran 2 VS1 contaminadas, el canal activo (que por R7-5 y R8-6 solo se evalúa en VS1) quedaría sin sensar ~300 ms.
- Con las reglas R8-1 y R8-3 bien implementadas, un Cliente que decodifica cabeceras conoce la VS1 a la trama, y uno que no las decodifica deja de transmitir. La contaminación solo aparece por un error de implementación o de rejilla, y la Prueba 18 la inyecta a propósito (§13.3).

**(v9, R9-3) Cambio de modo FD ↔ HD y cambio de fase de VS1 con 2 cabeceras concordantes.**

La v8 decía "vuelta a HD" (R8-4) sin decir cómo se entera el Cliente, y movía el calendario del Cliente con una sola cabecera. Una cabecera que pasa el CRC con un error (≈ 2⁻¹⁶ por cabecera errónea) o un Gateway con un error de implementación movían el silencio del Cliente sin redundancia. Reglas nuevas:

1. **Señal explícita de modo.** El Gateway pone `modo` = 1 en todas sus cabeceras DL mientras opera en FD y `modo` = 0 en HD (§4). El valor cambia en la primera cabecera DL del modo nuevo: no hay aviso previo ni cuenta regresiva.
   - La trama DL es la misma en los dos modos: el DL k empieza en k·13230 en FD y el DL del ciclo c en 2c·13230 en HD. Por eso el Cliente sigue decodificando las cabeceras DL durante el cambio, en un sentido o en el otro.
2. **Concordancia.** "2 cabeceras concordantes" son las 2 últimas cabeceras DL válidas que recibió el Cliente, sin importar cuántas tramas perdió entre ellas, con el mismo `modo` y con `fase_vs1` apuntando a la misma trama absoluta j (fase avanzada con el contador de tramas, ±0), **o las dos con `fase_vs1` = 127** (v10).
3. **FD → HD (Cliente en FD).**
   - Con **una** cabecera `modo` = 0, el Cliente **deja de transmitir UL FD** de inmediato (silencio conservador) y no transmite UL HD todavía.
   - Con **dos** concordantes en `modo` = 0, pasa a HD: "UL k solo tras DL k" con la trama HD.
   - Si la siguiente cabecera vuelve a `modo` = 1 (la de `modo` = 0 era un error que pasó el CRC), el Cliente sigue callado hasta tener 2 concordantes en FD, y vuelve a FD sin pasar por la secuencia de arranque, porque su TX no cambió.
4. **HD → FD (Cliente en HD).**
   - El Cliente sigue en HD ("UL k solo tras DL k") hasta tener 2 cabeceras concordantes con `modo` = 1.
   - Entra a FD por la regla de respaldo (R8-3), igual que en la v8.
   - En la transición no hay riesgo de silencio: en HD el Cliente solo transmite después de un DL, y el Gateway en FD omite los DL de la VS1.
5. **Cambio de fase de VS1 (reemplaza la "Regla del Cliente" de R8-1).** El Cliente guarda la fase confirmada f₀ (la de 2 cabeceras concordantes).
   - Si llega una cabecera cuya fase avanzada no coincide con f₀, la toma como **candidata** f₁ y cuenta un evento `fase_incoherente`.
   - Mientras tenga una candidata, calla en las UL de **las dos** VS1 (la de f₀ y la de f₁).
   - Con una 2.ª cabecera concordante con f₁, f₁ pasa a ser la confirmada y se descarta f₀. Con 2 concordantes con f₀ seguidas, se descarta f₁.
   - **Arranque:** sin fase confirmada el Cliente está en la regla de respaldo (R8-3) y calla en la VS1 de la primera cabecera. Pasa a "UL en todas las tramas" recién con 2 concordantes. N_conf = 4 sigue contando cabeceras válidas con `fase_vs1` ≠ 127.
   - El costo es un UL de más callado por candidata espuria, durante como mucho 4 tramas, y solo cuando hay una cabecera incoherente.
6. **Lo que no cambia:** el Gateway no cambia la fase de VS1 durante una sesión FD (R8-1). El único cambio legítimo de fase es al pasar a HD y volver, y allí las 2 concordantes las da el arranque.
7. **(v10, R10-5) `fase_vs1` en HD y concordancia con 127.** **(v14, R14-3) Reemplazado:** en HD el Gateway pone la fase real de la próxima VS1 HD (2 ciclos). El Cliente la usa solo para silenciar su TX en la VS1, y la concordancia en HD es la general del punto 2 (misma trama j; nunca entre `modo` distintos). 127 queda para "sin VS1 programada". **(v15, R15-6)** Con una sola cabecera HD que mueve la fase (candidata), el Cliente silencia su TX en la VS1 vigente y en la candidata, como en FD. Lo que sigue queda como historia.
   - En HD el Gateway pone **`fase_vs1` = 127** en todas sus cabeceras DL. La VS1 de HD es implícita (omite un DL y el Cliente calla por "UL k solo tras DL k"), así que el Cliente no necesita su fase. Además, un 127 en HD no se puede confundir con una fase FD vieja.
   - **127 = 127 cuenta como concordante**: dos cabeceras con el mismo `modo` y `fase_vs1` = 127 son concordantes. Una con 127 y otra con una fase no lo son.
   - Al pasar a FD, la 1.ª cabecera con `modo` = 1 trae la fase real. El Cliente entra a FD por la regla de respaldo y fija la fase con 2 concordantes (punto 5).
8. **(R11-5, restaurado en §30-5) Vuelta a FD después de un salto por extensión fallida.**
   - La extensión fallida dispara D1 directo. En el canal nuevo el enlace arranca en **HD** y no habilita FD durante **H = 70·2^n ciclos** desde el primer DL en ese canal, con n ∈ 0..4. Cada salto por esta causa sube n en 1 (tope 4) después de calcular su H: 0.3, 0.6, 1.2 y 2.4 s.
   - **Tope: FD deshabilitado.** El salto que entra con n = 4 (le tocaría H = 4.8 s; es el 5.º si nada bajó n) deja **FD deshabilitado**: el enlace sigue en HD, también después de otros saltos, y el Gateway avisa al operador (evento `fd_deshabilitado`). FD solo se rearma a mano, y eso pone n = 0. El enlace no cesa.
   - **n es del par de nodos, no del canal:** lo lleva el Gateway y sobrevive al salto y al Targeted Rendezvous. Solo vuelve a 0 al bajar de a 1 (punto siguiente) o al reiniciar la sesión a mano. Un salto por un primario no cambia n.
   - **(v11) n baja de 1 en 1:** cada **30 VS1 FD seguidas sin marca** (≈ 4.5 s en FD) baja n en 1 (mínimo 0), y la racha vuelve a 0. La v10 ponía n = 0 con 10 VS1 limpias, y con un Cliente que contamina 1 VS1 de cada 11 eso daba 31 caídas en 60 s con H siempre de 70 ciclos (verificador).
   - **Qué corta la racha:** cualquier VS1 FD marcada por el detector, la resuelva o no la extensión. Un salto por un primario no la corta. Las VS1 en HD y el tiempo fuera de FD no la cortan ni la suman. Los pasos a HD por otras causas (gate de FD, §9.6; re-estimación) no cambian n ni la racha. **(v12)** El paso a HD planificado para una captura con el TX deshabilitado (R11-4) tampoco: no cambia n, y sus VS1 HD no suman ni cortan la racha. Al volver a FD sigue la racha que había.
   - Pasado H, y si cumple el gate de §9.6, vuelve a FD con la secuencia normal: `modo` = 1, 2 concordantes en el Cliente, respaldo R8-3 y calendario.
   - **En HD el mismo Cliente no contamina** si respeta "UL k solo tras DL k": la VS1 HD omite los 2 DL, así que no hay UL que transmitir aunque ignore el calendario. [V `ESQ/ia18/back18.py` (A)] 0 de 4000 VS1 con UL dentro del silencio, con 0, 10 y 50 % de DL perdidos. En FD, 4000 de 4000.
   - **Final para el que también contamina en HD.** Hay dos formas: transmite sin haber recibido DL (extensión fallida en HD), o deja el TX habilitado y su fuga da L_DC > 20 dB (A no libre solo por la guarda, con la CNN en libre). El Gateway cuenta m = eventos de estas dos clases **en HD**; 30 VS1 HD limpias seguidas ponen m = 0. **Con m = 3 no salta: deja de emitir, no entra en Targeted Rendezvous y avisa al operador** (evento `enlace_detenido_contaminacion`). Solo se rearma a mano. El Gateway calla, pero no puede callar a un Cliente que transmite sin recibir DL: por eso el aviso pide apagarlo.
   - [V `ESQ/ia18/tope18.py`, `ESQ/ia18/logs/tope18.txt`, 400 corridas por celda; la última columna, `ESQ/ia18/back18.py`] Saltos en mediana (mín-máx si difieren):

     | Cliente | Saltos en 60 s / 10 min | Queda en HD a los | Tiempo en FD, 60 s / 10 min | Sin espera ni tope: saltos en 60 s / 10 min |
     |---|---|---|---|---|
     | Cumple | 0 / 0 | nunca | 99.8 / 100 % | 0 / 0 |
     | Nunca calla en FD, limpio en HD | **5 / 5** | **5.7 s** | 1.6 / 0.2 % | 203 / 2034 |
     | Falla 1 de cada 11 VS1 FD | **5 / 5** | **13.2 s** | 14.2 / 1.4 % | 33 / 332 |
     | Falla 1 de cada 30 VS1 FD | 5 / 5 | 27.5 s | 38 / 3.8 % | — |
     | **Falla 1 de cada 31 VS1 FD** | 11 (11-12) / **119** | **nunca** | 94 / 94 % | — |
     | Falla 1 de cada 40 VS1 FD | 9 / 93 (93-94) | nunca | 95 / 95 % | — |
     | Nunca calla, también en HD | 2 (2-3) / ídem | cese a los 0.5 s | ~0 % | 265 / 2648 |
     | 1 de cada 11, también en HD | 5 / 5 | 8.6 s, y cese a los 10.2 s | 8.5 / 0.9 % | 34 / 347 |

   - **El Cliente que cumple no llega al tope en 24 h:** 0 de 2000 corridas de 24 h, con Pfa de 10⁻⁴ por VS1 (la cota del detector) y suponiendo que toda falsa alarma arruina la extensión. n máximo: 2. Con ese supuesto pesimista hay 58 saltos por día (31-85). Con Pfa 10 veces mayor, 3 de 2000 llegan al tope.
   - **Lo que queda:** un Cliente que falla menos de 1 de cada 30 VS1 no llega al tope, porque cada racha de 30 limpias baja n: salta hasta ~12 veces por minuto sin fin. Se ve por la cuenta de eventos `extension_fallida`. La simulación supone que siempre hay un destino confirmado; si no lo hay, vale R13-3, y n, la espera y el estado de FD deshabilitado se conservan.

**Evacuación con el cambio de modo (R9-8; recalculada en la v10 como R10-7; en la v12, con latencia de proceso, R12-2; rehecha en la v14 con la opción S).**

**(v12) Latencia de proceso L_p.** Es el tiempo desde la última muestra de la captura hasta que el Formato A está listo para el modulador del DL siguiente. Incluye el vaciado de los buffers de RX del driver, la PSD y la CNN (< 1 ms, `IA/README.md`), el mensaje a la Capa 4 y el armado del DL en la Capa 5. **Requisito: L_p ≤ 4.40 ms** en el p99. Con la captura terminando lo más tarde posible (0.1 ms antes del primer DL después del silencio), la holgura exacta es **4.4066 ms** [C `ESQ/ia18/evac18.py`, `ESQ/ia18/logs/evac18.txt`]. **(§30-5)** Pasarla por hasta un ciclo ya no rompe los 300 ms en ninguna fila: con 4.41 ms el peor caso sube a 298.5 ms. Los límites para quedar < 300 ms son **8.71 ms con N = 4 y HD** (lo fija la fila 7) y **6.69 ms con N = 6** (lo fija la 2.ª extra). El requisito se mantiene en 4.40 ms porque es el que da las cifras de la tabla. L_p acota el tamaño de los buffers de RX y TX del flowgraph. Se mide en la migración a GNU Radio (criterio 12 y Prueba 18). Cada ciclo más de L_p suma 4.31 ms a todas las filas.

**Convención** (la del verificador, `verif14/misc/t14v.py`): evacuación = 70·P + k·P + 20 ciclos + 10 ms, con k la trama del DL que lleva el 1.er Formato A (siempre par), contada desde la VS1 j. La captura se pone lo más tarde que permite el silencio, que es el peor caso para k [C `ESQ/ia15/t15.py`, `ESQ/ia15/logs/t15.txt`].

**(v16, corregida en §30-5) Tabla única de evacuación.** Reemplaza a todas las anteriores, incluida la de la v8 ("Por qué N = 1"). Condiciones: VS1 con los dos TX silenciados, FD N = 4 salvo donde se indica, VS1 HD de 2 ciclos, L_p ≤ 4.40 ms.

| # | Caso | Formato A en | **Evacuación** |
|---|---|---|---|
| 1 | FD nominal, o HD nominal: VS1 en j, A en emergencia | DL j+6 | **259.8 ms** |
| 2 | FD, confirmación R12-3 (extras desde el DL j+6): D1 con la 1.ª extra, 10 DL omitidos | DL j+16 | **281.3 ms** |
| 3 | FD, confirmación: D1 con la 2.ª extra, 12 DL omitidos | DL j+18 | **285.6 ms** |
| 4 | HD, confirmación: D1 con la 1.ª / 2.ª extra | ≤ DL j+12 / ≤ j+14 | **≤ 272.7 / ≤ 277.0 ms** |
| 5 | FD N = 4, extensión de R8-4 con éxito y A no libre (R15-4, sin extras): silencio hasta el DL j+8 / j+10 / j+12 | DL j+10 / j+12 / j+14 | **268.4 / 272.7 / 277.0 ms** |
| 6 | **FD N = 4 contaminada, extensión sin éxito: D1 directo** | DL j+14 | **277.0 ms** |
| 7 | Captura de X con el TX deshabilitado (R11-4, ≤ 8 ciclos) en curso cuando aparece el primario | — | **≤ 294.2 ms (PEOR CASO)** |
| 8 | Variante FD N = 6, nominal | DL j+8 | **264.1 ms** |
| 9 | Variante N = 6, confirmación: 1.ª / 2.ª extra, 12 / 14 DL omitidos | ≤ DL j+20 / ≤ j+22 | **≤ 289.9 / ≤ 294.2 ms (PEOR CASO)** |
| 10 | Variante N = 6, extensión con éxito y A no libre: silencio hasta el DL j+10 / j+12 / j+14 | DL j+12 / j+14 / j+16 | **272.7 / 277.0 / 281.3 ms** |
| 11 | Variante N = 6, extensión sin éxito: D1 directo | ≤ DL j+16 | **≤ 281.3 ms** |
| 12 | Balizas del Targeted Rendezvous (R16-11): trama HD con VS1 cada 35 ciclos; con el canal no libre, el Gateway deja de emitir sin extras y sin pre-anuncio | — | **≤ 163.8 ms** (70P + 8.68 ms + L_p) |

- **El peor caso de todo el diseño es 294.2 ms (filas 7 y 9).** Queda 5.8 ms bajo el objetivo de 300 ms. Con N = 4 y sin una captura de R11-4 en curso, el máximo es 285.6 ms (fila 3).
- **Todas las filas suponen L_p ≤ 4.40 ms.** Con 4.41 ms las que usan toda la holgura pasan al DL par siguiente (+4.3 ms): el máximo queda en 298.5 ms, todavía dentro del objetivo.
- Esperar la VS1 FD siguiente en vez de extender (N = 2 VS1 contaminadas) daría ≈ 404 ms. No se usa.
- Origen de las cifras: `ESQ/ia18/evac18.py` [C], que reproduce las del verificador (`verif17/misc/evac17v.py`, `verif17/logs/evac.txt`).

- **Filas que la v14 elimina** (venían de R13-1): el modo "VS1 con el TX deshabilitado" (≤ 290.0 ms en estado estacionario), la VS1 de medición en el medio de ese modo (440.7 ms), la entrada FD → modo TX deshabilitado (307.2-324.4 ms) y la confirmación R12-3 dentro de ese modo (358.8 ms; en 8 ciclos entraban 2 capturas, no 3). Con S ninguna VS1 deja de juzgar a A, así que ninguno de esos caminos existe.
- **Máximo de DL omitidos de R8-4 (R14-5):** 8 tramas para la extensión por contaminación (sin cambio) y **12 tramas para las extras de confirmación** (**(v15, R15-4)** 14 en la variante N = 6; dentro de una extensión ya no hay extras) (la v13 omitía 10-12 sin decirlo). El timeout del Cliente (24 tramas, sin contar las de la VS1) no se alcanza: 12 < 24. [S] Con 12 DL omitidos algunas RTX pueden vencer VIDA_HARQ = 38 tramas y salir como transmisión nueva. La Prueba 18 verifica que no queda estado HARQ colgado.
- **(§30-5) Retiradas** la regla de R12-2 (VS1 HD marcada tras la extensión) y la VS1 HD repetida después de una extensión sin éxito: D1 sale directo de la extensión fallida.
- **(v12) Captura de R11-4 y VS1 de A.** No se programa una captura con el TX deshabilitado durante una extensión ni en las tramas j..j+22 de una evacuación.
- Las VS2 no entran en el cálculo: no se solapan con una VS1, y la separación de R10-4 solo restringe D0 contra D0.

**UL en una VS2 de FD (R8-5, aplica R7-6 a la D0).** La D0 (subtipo 00) da el ciclo de inicio c_i y la duración d en ciclos, y se ejecuta al inicio del DL 2c_i, como el Formato A.

- El Gateway no transmite los DL 2c_i .. 2(c_i+d)−1.
- El Cliente no transmite los UL **2c_i−1 .. 2(c_i+d)−1**. El UL 2c_i−1 se solaparía con el DL 2c_i, y el UL 2(c_i+d)−1 se mete en la VS2 con su primera mitad. Este rango es el mínimo.
- **Margen por la confirmación:** el `ConfirmadorControl` acepta las dos recepciones de la D0 con ±1 ciclo, así que el Cliente puede ubicar c_i un ciclo antes o después. Por eso calla además un ciclo a cada lado: **UL 2c_i−3 .. 2(c_i+d)+1**. Cuesta 4 tramas UL por VS2, y a cambio ninguna lectura de una VS2 se contamina por esa ambigüedad. Vuelve a transmitir en el UL 2(c_i+d)+2.
- **(v10, v11)** Una captura VS2 marcada por el detector va a la CNN bloqueada por la regla (b) de R11-1 y no se re-intenta en la misma VS2. Ya no se descarta.
- Las tramas DL de una VS2 no cuentan para N_conf ni para el timeout.
- El `PlanificadorControl` no programa una VS2 que se solape con una VS1 del calendario.
- **(v9, R9-2) En FD, d ≤ 2 ciclos.** Una VS2 que necesite más se parte en varias D0. Así la vida HARQ queda acotada (§6.4).
- **(v10, R10-4) En FD, G ≥ 12 ciclos libres entre D0 sucesivas** (del fin de una VS2 al inicio de la siguiente). Con varias VS2 más juntas la vida llegaba a 39-40 tramas (§6.4).

**(v10, R10-1 y R10-2; reglas de uso reemplazadas en la v11 por R11-1 y generalizadas en la v12 por R12-1, R12-3 y R12-4) Detector de contaminación por UL en las capturas de sensado.** El detector de energía de la v9 confundía un primario con contaminación (`verif10/det/det10_resumen.txt`). La v10 lo cambió por el detector por CP, la v11 corrigió cómo se usa la marca y la v12 extiende la máscara a toda emisión propia.

**(v12) Regla de uso de las capturas: tres reglas.** La CNN no es monótona entre canales: con contenido fuerte en un canal, un vecino con un primario débil se lee libre (B1 de las rondas 11 y 12). Por eso ninguna regla depende de la Pd del detector.

- **(a) Máscara de emisión propia (R12-1; reemplaza la máscara de A de R11-1 y la exclusión por alias de R10-3).**
  - **Posiciones de emisión propia** de una captura: toda imagen **f_A + m·18.432 MHz** (m entero) cuya zona de ±3.2 MHz toque la banda de la captura [LO − 9.216, LO + 9.216] MHz. Con m = 0 es A directo, entero o parcial. Con m ≠ 0 es el alias Δ_a (§9.2, alias), y también la parte plegada de un A parcial en el borde. **"A visible"** quiere decir que alguna de estas zonas toca la captura (fracción visible > 0). Un A en ±9 MHz con fracción visible 0.43 cuenta: sin máscara, un vecino débil sale libre en 15/32 (verificador).
  - Para decidir o confirmar cualquier canal X ≠ A, los bins de cada posición ±3.2 MHz se fijan a **0 dB sobre el piso** antes de `escalar_entrada` y la CNN. El resguardo de 3.2 MHz es la ventana de decisión de A (±2.8 MHz, `MEDIA_VENTANA_CANAL_MHZ`) más dos guardas de 0.2 MHz.
  - **A directo (m = 0) se tapa siempre.** Lleva el UL remoto, la fuga propia y la remota. **Las imágenes con m ≠ 0 se tapan mientras MT-09 no muestre el alias de ese Δ bajo el piso calibrado.** Hoy MT-09 no está medido, así que se tapan siempre.
  - **(v13, R13-4) Exclusión por tramo.** Un X con **algún tramo de agregación** (`mascara_tramos`, tramos de 192 kHz) que contenga un bin tapado no se libera ni se confirma con esa captura. Sí puede quedar ocupado. La v12 lo definía por bin (±2.8 MHz), y con el adyacente k = ±1 las dos definiciones dan distinto: la zona de A llega a 2.83 MHz del centro de X y entra en su último tramo. Por tramo es lo más conservador y es lo que la CNN agrega. Efecto: el adyacente queda excluido en la VS1 centrada en X con A en +6 y en la VS2 con X en +3 y A en −3 (verificador, `verif13/misc/excl13.txt`); se decide con la VS1 de A (geometría "VS1 vecino") y con la VS2 del otro lado, que no lo excluyen. Para \|k\| ≥ 2 la cuenta no cambia: 48 de 74, igual por bin y por tramo, en las 5 geometrías.
  - A se evalúa **solo en la VS1** (R8-6), sin la máscara de (a). **(v14)** En la VS1 los dos TX están silenciados y la regla (d) es la guarda de L_DC (R14-1 y R14-4).
- **(b) Bloqueo.** Una captura marcada (por el detector o por los timestamps, regla (c)), o una VS1 con A no libre (p_A ≥ `UMBRAL_LIBRE`), **no libera ni confirma ningún canal**. Sí puede marcar canales ocupados. Ninguna captura se descarta: toda captura pasa por la CNN.
- **(c) Marca por timestamps del TX propio (R12-4).** El Gateway conoce el timestamp de cada ráfaga que entrega al TX. Si alguna muestra propia, corrida por la latencia fija del camino TX (calibrada, §14 MT-09), cae a menos de 100 µs de la captura, la captura queda marcada aunque el detector no la vea. Ver "Colocación" abajo.
- **(d) (v14, R14-1 y R14-4; reemplaza R13-1 entero) VS1 con los dos TX silenciados y guarda de L_DC.**
  1. **Silencio de los dos TX en toda VS1 (opción S).** **(v15, R15-5)** Cada nodo silencia su TX al empezar el silencio común de esa captura: después de la última trama que transmite y de la última que recibe antes de ella. El Cliente conoce la VS1 por el calendario de `fase_vs1` (FD, y HD desde R14-3). Cada extra de confirmación tiene su propio silencio; en las extras HD el Gateway transmite el DL j+4, recibe el UL j+5 y recién después empieza su T_off. La captura empieza ≥ 100 µs después de que termina el T_off del Cliente y termina ≥ 100 µs antes de que empiece el T_on del Gateway (y el del Cliente). Los dos T_on terminan antes de la primera trama que cada nodo **transmite o recibe** después del silencio (**(v16, R16-13)**; el Gateway transmite antes de recibir). **"Silenciar"** es el mecanismo que elija MT-09 entre (i) atenuación máxima del TX del AD9361 con la muestra en ceros, (ii) apagado de la cadena TX del AD9361 sin apagar su sintetizador, y (iii) `bladerf_enable_module(TX, false)`. Se elige el de menor T_off + T_on que deje la fuga residual en RX2 dentro del criterio de §14. Con (iii) el LO de TX también deja de emitir, pero probablemente es el más lento. El cambio de estado se ordena con timestamps de muestra, igual que las ráfagas (R12-4).
  2. **Presupuesto** [C `ESQ/ia15/t15.py`, `logs/t15.txt`]: T_off(Cliente) + max(T_on) ≤ silencio − 4.17 ms − 2·0.1 ms.

     | Modo y largo de la VS1 | Silencio común | Presupuesto T_off + T_on | Costo de la VS1 |
     |---|---|---|---|
     | FD, N = 4 tramas (la de hoy) | 5.418 ms | **1.048 ms** | 4/70 = 5.7 % (sin cambio) |
     | FD, N = 6 tramas (variante) | 9.725 ms | 5.355 ms | 6/70 = 8.6 % |
     | HD, 1 ciclo (la de la v13) | 4.377 ms | 0.007 ms: **no entra** | 1/35 = 2.9 % |
     | **HD, 2 ciclos (v14)** | 8.683 ms | **4.313 ms** | 2/35 = 5.7 % |

     - **HD:** se omiten los DL de los ciclos c y c + 1, y el Cliente calla los UL c y c + 1 (por "UL k solo tras DL k" y por el silencio). La tabla de goodput HD de §8 baja un 3.0 % (de 9.59 a 9.31 Mbit/s en MCS 9).
     - **FD:** N = 4 si MT-09 da T_off + T_on ≤ 1.048 ms. Si no, la variante N = 6 (hasta 5.355 ms), con 2 consecuencias: (1) sin pérdidas vencen hasta 10 ACK por VS1 con una VS2 cerca (RTX redundantes que la deduplicación elimina), y la vida queda en 36 tramas ≤ 38 con D_max = 4 [V `ESQ/ia15/vida15.py`, `logs/vida_nv6_dm4.txt`]; (2) la evacuación llega a 294.2 ms en la 2.ª extra de la confirmación y a 281.3 ms con la extensión fallida (tabla única, filas 8 a 11).
     - Si ningún mecanismo deja T_off + T_on ≤ 4.313 ms, la opción S se reabre.
  3. **Ninguna VS1 deja de juzgar a A.** A se lee con la CNN sin máscara, igual que en el entrenamiento.
  4. **Guarda de L_DC (R14-4), de una sola dirección.** Se mide L_DC = 10·log10(Σ_{\|f\| ≤ 0.2 MHz}(PSD − piso) / Σ_todos piso) en cada VS1 (estimador de la v13, error < 0.1 dB). **Con L_DC > 20 dB, A cuenta como no libre en esa VS1**: entra a R12-3 como p_A en [0.20, 0.95), o como emergencia si la CNN da ≥ 0.95. Nunca hace que A cuente como libre. Con S, sobre 20 dB solo puede haber:
     - un primario fuerte en A: un ISDB-Tb da L_DC ≈ SNR − 16.3 dB y un NTSC ≈ SNR − 27.8 dB, así que pasan 20 dB recién con ≳ +37 y ≳ +48 dB, donde la CNN ya da emergencia en 60/60;
     - un TX que no se silenció (el Cliente sin la cabecera con `fase_vs1`, un error de implementación o un mecanismo que no cumple MT-09).

     En los dos casos "no libre" es la lectura segura.
  5. **Qué cambia de la v13:** se retiran la máscara de ±0.5 MHz, los umbrales 30 / 45 dB, el modo HD con VS1 con el TX deshabilitado, la VS1 de medición (1 de cada 10) y "MT-09 reemplaza los umbrales". El único umbral que queda es el de la guarda (20 dB), y MT-09 no lo cambia: MT-09 verifica que la fuga residual queda 10 dB por debajo (§14).


**(v12, R12-3) Qué hace el `CognitiveEngine` con A según `clasificar_estado`.** La v11 no definía la acción para p_A en [0.20, 0.65): con un NTSC de −4 dB en A, la VS1 quedaba bloqueada en 25-30/60 sin disparar D1, y por tiempo indefinido (verificador). Regla de la v12, con el umbral por geometría de VS1:

| p_A en la VS1 | Estado (`clasificar_estado`) | Acción |
|---|---|---|
| < 0.20 | libre | Nada. La captura puede liberar y confirmar otros canales (si no está marcada) |
| 0.20 a 0.95 | ocupado o sospechoso | La captura queda bloqueada por (b). **(v13, R13-2)** Se piden **2 VS1 extra por la extensión de R8-4** (el Cliente calla por la regla "UL k solo tras DL k" en los DL omitidos; con el calendario fijo una VS1 adelantada saldría contaminada). **(v14, R14-5)** En HD el Gateway sigue omitiendo DL desde el DL j+6. En las extras el Gateway está silenciado y el Cliente no (no las conoce de antemano): su fuga la cubre la guarda de (d). Máximo de DL omitidos: 12 tramas. **D1 si A no se lee libre en 2 de esas 3 VS1**, o en **4 de las últimas 10 VS1** |
| ≥ 0.95 | emergencia | D1 inmediato (Formato A) |

- **(v15, R15-4)** Si la VS1 con A no libre es la de una extensión de R8-4 (válida, sin marca), D1 sale sin extras: ≤ 277.0 ms con N = 4 y ≤ 281.3 ms con la variante N = 6.
- No queda ningún estado indefinido: cada VS1 con A no libre termina en D1 con la 1.ª o la 2.ª extra (**(v14)** FD: 281.3 / 285.6 ms; HD: ≤ 272.7 / ≤ 277.0 ms; tabla de evacuación), o en una VS1 con A libre, que vuelve a permitir confirmar destinos. La ventana de 10 VS1 atrapa un A que alterna.
- **(v13, R13-2) Una captura marcada nunca cuenta como libre.** Dentro de una confirmación abierta, una VS1 extra marcada cuenta como **no libre** (si el Cliente ignora la extensión, D1 sale con la 1.ª extra). Fuera de una confirmación, una VS1 marcada sigue R8-4 (extensión; si falla, **(§30-5)** D1 directo). **(v14)** Ninguna VS1 deja de juzgar a A (se retira el paso 4 de R13-1). Con L_DC > 20 dB, A cuenta como no libre (R14-4).
- **(v13, R13-3) D1 sin destino confirmado.** Si al disparar D1 no hay ningún destino en Top 4 con confirmación vigente (la confirmación vence a los 30 s), el Gateway **deja de transmitir en A** (TX deshabilitado) dentro del presupuesto de evacuación, y pasa a Targeted Rendezvous sobre la lista de respaldo; si tampoco hay lista, al arranque (que tiene la captura con el TX deshabilitado para confirmar canales). Nunca se queda en A esperando un destino. **Cuántos destinos hay:** hasta MT-09, por la exclusión del alias, solo son decidibles **12-15 de los 36 canales** por cada A (media 13.8; para A = 30: 16, 19, 22, 25, 28, 29, 31, 32, 35, 38, 41, 44, 47 y 50; verificador `verif13/misc/excl13.txt`). Con esa lista corta y la confirmación de 30 s, quedarse sin destino confirmado es un caso real, no teórico.
  - **(v16, R16-5 a R16-11; reemplaza el punto de R15-1 entero) Targeted Rendezvous** (coherente con `README.md` §7.4). Tres fases y un respaldo de vivacidad. No necesita reloj común ni alineación de fase.
    - **Constantes.**

      | Símbolo | Definición | Con T_retune = 3.6 ms y T_off + T_on = 4.313 ms |
      |---|---|---|
      | t_c | tiempo del Gateway por canal visitado: máx(T_off + T_on + T_retune, 8.0 ms) + 4.17 + L_p + 20 ms de balizas. **(§30-6)** El 8.0 es la espera por la exclusión respecto del X anterior, con T_off del Cliente de 4.313 ms | 36.6 ms |
      | L_G | canal de arranque ∪ **todos** los canales de los Top 4 enviados en los 10 s anteriores a t_DL, sin tope | 5 a 36 canales, todos de la lista autorizada (§30-4) |
      | C_G | vuelta del Gateway = \|L_G\| · t_c | 329 ms con 9 canales |
      | D_C | escucha del Cliente por canal = máx(600 ms, (n + 2)·t_c + 20 ms + T_retune), con n = canales distintos de los Top 4 que **él** recibió en esos 10 s, más el de arranque | 600 ms hasta n = 13; 719 ms con 17; 1158 ms con 29 |

      - t_DL es el instante del último DL en A. Las dos listas quedan congeladas ahí.
      - T_retune, T_off y T_on entran como constantes de configuración iguales en los dos nodos (valores de MT-09 y Prueba 4a-0).
      - El "+ 2" de D_C cubre hasta 2 canales que el Gateway envió y el Cliente no recibió.
      - Frecuencia de cambio de Top 4: con 1 versión nueva cada 5 s, n ≤ 13.
    - **Condición de encuentro (una sola pasada): D_C − T_retune ≥ C_G + 20 ms.** Mientras el Cliente escucha un canal, el Gateway pasa por él al menos una vez con una ráfaga completa de 20 ms. La v15 pedía 2 pasadas, que no hacen falta para garantizar el encuentro.
      - Con D_C = 600 ms y 9 canales, la condición se cumple hasta **T_retune ≈ 28 ms** (C_G = 547.9 ms, 595.9 ≤ 600). Con 3.6 ms sobra (352 ≤ 600).
      - La fase 1 pide más: con 20 ms de escucha por canal, el Cliente alcanza a oír un DL solo si **T_retune ≲ 13.6 ms** (20 − 4.31 − 2.08).
    - **Fase 1, Top 4 (rápida).**
      - **Gateway.** Con el TX ya silenciado, recorre su Top 4 en orden. Por cada canal X re-sintoniza los LO de RX y de TX, hace una captura de geometría VS1 de 4.17 ms y la lee con la CNN. Si X sale libre (p_X < 0.20, sin marca, L_DC ≤ 20 dB), emite balizas en X. Deja X si no recibe ningún UL a los **300 ms** y pasa a la fase 2.
      - **Cliente.** Al vencer su timeout silencia su TX y recorre su Top 4 en orden, 20 ms por canal. Después de K = 3 pasadas (240 ms) sin baliza pasa a la fase 3.
    - **Fase 2, canal de arranque.** El Gateway lo confirma y, si está libre, emite balizas ahí 600 ms. Si no recibe UL, pasa a la fase 3.
    - **Fase 3, recorrido común.** El Cliente es lento: recorre canal de arranque + su Top 4 (5 canales), D_C por canal. El Gateway es rápido: recorre L_G; en cada canal confirma y, si está libre, emite 20 ms de balizas. El encuentro está garantizado si algún canal de L_C ∩ L_G está libre y es audible. L_C ⊆ L_G mientras la copia de Top 4 del Cliente tenga menos de 10 s, porque L_G ya no tiene tope.
    - **Respaldo de vivacidad (R16-8).** Tras **N = 2 vueltas** del Cliente sin encuentro, los dos pasan a una **lista fija**.
      - **(§30-4) La lista fija es un parámetro de configuración**, idéntico en los dos nodos, en orden ascendente y limitado a canales autorizados. Por defecto: **14-36 y 38-50 (36 canales)**. El 37 (sin atribuir) y el 51 (reservado) quedan fuera hasta la respuesta del MTC (§14). El Top 4 y L_G solo contienen canales de esa lista. El largo, n_F, entra en D_F: si la lista cambia, cambia en los dos nodos.
      - El Cliente cambia al terminar su 2.ª vuelta de la fase 3. El Gateway cambia a los 292 ms + 2·5·D_C de t_DL, con D_C calculado sobre su propia L_G (≈ 6.3 s).
      - El Gateway confirma cada canal igual que en la fase 3. El Cliente escucha D_F = (n_F + 2)·t_c + 20 ms + T_retune ≈ **1.41 s** por canal con n_F = 36. La vuelta del Gateway dura ≤ 1.32 s.
      - No hace falta que cambien a la vez: el que cambia primero ya está recorriendo, y la condición de encuentro se cumple desde que cambia el segundo.
      - Se repite sin plazo. Cubre los casos en que L_C ∩ L_G no tiene ningún canal libre y audible.
      - **Por qué N = 2** (cifras de la v16, con la lista de 38 canales)**:** con N = 1, 9 a 11 de 3000 casos que tenían un canal común pasan a la lista fija por pérdidas sueltas (máximo 92 s); con N = 2, 1 de 3000. Con N = 5, los casos sin canal común tardan el doble (mediana 18.1 s contra 9.1 s). Cifras con Pfa 5 % y 30 % de DL y UL perdidos.
    - **Encuentro parcial (R16-9).** El Cliente habilita su TX recién al decodificar un DL, y responde en el primer UL cuyo DL decodificó con T_on ya completo. Si el DL del ciclo siguiente no llega (los ciclos de VS1 anunciados por `fase_vs1` no cuentan), **vuelve a silenciar su TX y sigue el recorrido donde estaba**: mismo canal, misma fase y tiempo restante de escucha. No reinicia la fase 1.
      - **(§30-3) Cuándo el Cliente da el enlace por hecho:** al completar **6 ciclos seguidos** con el DL decodificado y el UL enviado (los ciclos de VS1 no cuentan ni cortan la racha). Una ráfaga de 20 ms trae 5 DL como máximo, así que un 6.º DL en la fase 3 prueba que el Gateway recibió un UL y se quedó. Hasta ahí vale la regla de arriba: un solo DL perdido silencia el TX. Desde ahí vale el timeout normal de 12 ciclos; si vence, empieza un Targeted Rendezvous nuevo desde la fase 1.
      - **(§30-3) Qué hace el Gateway:** con el **1.er UL** recibido deja de recorrer y sigue emitiendo en ese canal (enlace provisional). Con **2 UL en ciclos seguidos** (sin contar los de VS1) el encuentro está hecho. Con **12 ciclos sin UL** (sin contar los de VS1) deja de emitir y empieza un recorrido nuevo desde la fase 1, con L_G = canal de arranque + Top 4 vigente y t_DL = ese instante. Es el comportamiento que supuso el verificador, sin cambios.
      - Con 2 ciclos en vez de 6 en el Cliente, las pérdidas del 30 % le hacen dar por hecho un enlace que el Gateway todavía no tiene en ~1800 de ~47 000 casos; con 6, en 1 [V `ESQ/ia18/logs/tr18_12.txt` y `tr18_14.txt`].
    - **Balizas (R16-11).** Son la trama HD completa: DL con cabecera en cada ciclo y **VS1 de 2 ciclos cada 35 ciclos**, con `fase_vs1` en la cabecera.
      - Si esa VS1 lee el canal no libre, vale D1: como no hay destino, el Gateway deja de emitir (R13-3) y sigue el recorrido. No usa extras de confirmación, porque no hay enlace que proteger.
      - Ninguna emisión dura más de 300 ms sin una VS1 que juzgue el canal. La fila 12 de la tabla de evacuación da ≤ 163.8 ms.
      - Las ráfagas de 20 ms de la fase 3 terminan antes de la primera VS1 y llevan su propia confirmación previa.
    - **Exclusión respecto de A (R16-10, §30-1).** Mientras el Cliente puede seguir en A con el TX habilitado, toda confirmación aplica R12-1 y la exclusión por tramo respecto de A. Un X excluido se captura cuando vence. El límite es siempre **t_DL + (12 + ciclos excluidos del timeout) ciclos + T_off del Cliente**, que el Gateway calcula con sus propias VS1, VS2 y D0. En HD, con la VS1 de 2 ciclos en la ventana, es **(14 + d) ciclos + T_off**, con d = ciclos de las D0 que cayeron en la ventana. No hay valores fijos. **(§30-14) El timeout del Cliente vence al inicio del 12.º DL esperado** (sin contar los excluidos), y ahí empieza T_off. Si venciera al final de ese DL, el Cliente silenciaría 2.08 ms más tarde que este límite y podría solapar la captura.

      | Qué cayó en la ventana del timeout | El Cliente silencia su TX en |
      |---|---|
      | Nada (FD, T_off 1.05 ms) | 52.7 ms |
      | 1 VS1 FD con N = 4 | 61.3 ms |
      | 1 VS1 FD con N = 6, o N = 4 más una VS2 | 70.0 ms |
      | HD, 1 VS1 y D0 de d = 0 / 1 / 2 (T_off 4.313 ms) | 64.6 / 68.9 / 73.2 ms |
      | HD, 1 VS1 y D0 de **d = 3 / 4 / 8 / 16** | **77.5 / 81.8 / 99.1 / 133.5 ms** |

      Los 75 y 99.1 ms fijos de la primera redacción quedaban cortos con d = 3, 4 y 16.
    - **Exclusión respecto de todo X cuyo límite no venció (§30-6).** Un Cliente que oyó una ráfaga en X puede tener ahí el TX habilitado cuando el Gateway ya captura el canal siguiente. El Gateway aplica a cada canal que captura las mismas reglas (R12-1 y exclusión por tramo), con X en el lugar de A, para **todo X en que emitió y cuyo límite no venció** (puede haber más de uno). El límite de cada X es:
      - ráfaga de 20 ms sin ningún UL: **último DL en X + 1 ciclo + duración del DL + 0.1 ms + T_off**. Por eso t_c es 36.6 ms y no 36.5;
      - estancia de 300 o 600 ms, o un enlace provisional que venció: **último DL en X + 14 ciclos + T_off**, porque el Cliente pudo haber dado el enlace por hecho.
      - Sin esto, la captura del canal siguiente empezaba ~0.02 ms antes de que el Cliente silenciara (verificador, 24.65 contra 24.67 ms con T_off de 1.05 ms).
    - Si ningún canal está libre, nadie transmite, y los dos siguen recorriendo. Es lo que pide la regulación.
    - **Al encontrarse:** el Gateway, al recibir el UL, deja de recorrer y sigue en ese canal con la secuencia de arranque (HD, M = 20, Ĥ_SI).
    - **Tiempos de reconexión (TTR) desde t_DL** [V `ESQ/ia18/tr18.py`, `ESQ/ia18/logs/tr18_1..15.txt`, 4000 casos por escenario, semillas nuevas; incluye §30-1, 3, 4 y 6]. Condición de referencia: **T_retune = 3.6 ms, T_off + T_on = 4.313 ms**, d de 0 a 8 ciclos, Pfa 0 y sin pérdidas. **Esta es la tabla única de TTR; §0.2k, §12.3 y la Prueba 18 la citan.**

      | Caso | TTR máximo (referencia) | T_retune = 10 ms | Pfa 5 %, 30 % de DL y UL perdidos: p99 / **máximo observado** | Exigido en la Prueba 18 (sin pérdidas, referencia) |
      |---|---|---|---|---|
      | T1. Destino en el Top 4 del Cliente y oído, con o sin canal de arranque libre | **222 ms** (257 ms con d = 16) | 258 ms | 1.7 / 3.5 s (arranque ocupado: 3.1 / 8.9 s; un solo canal libre del Top 4: 3.2 / 6.1 s) | ≤ 230 ms; ≤ 265 ms con d = 16 |
      | T2. (a) El Cliente no oye X, o (b) Top 4 desactualizado; arranque libre | **540 ms** (575 ms con d = 16) | 559 ms | 3.6 / 12.2 s | ≤ 560 ms; ≤ 595 ms con d = 16 |
      | T3. (a) o (b), más (c) arranque ocupado, con un canal común audible | **3.00 s** | 3.04 s | 10.2 / 18.6 s | ≤ 3.1 s |
      | T4. T3 con L_G de 13 / 17 / 29 canales | **3.12 / 3.63 / 5.63 s** | — | — | ≤ 292 ms + 5·D_C |
      | T5. Sin ningún canal común libre y audible en L_C ∩ L_G (lista fija) | **12.7 s** (mediana 8.9 s) | 15.1 s | 19.3 / 26.8 s | ≤ timeout + 240 ms + 10·D_C + p·D_F (timeout ≤ 94.7 ms con d ≤ 8) |
      | T6. **Peor caso: un solo canal libre, el 50, el último de la lista fija** | **56.1 s** (61.8 s con L_G de 29) | 64.6 s | 158 / 260 s (verificador: 288 s con su modelo y la lista hasta el 51) | ≤ 58 s |
      | Ningún canal libre | sin reconexión y sin emisión | ídem | ídem | nadie emite |

      - **(§30-18) El TTR termina cuando el Gateway recibe el 2.º UL en ciclos seguidos** (encuentro hecho, §30-3). Hasta que los dos nodos dan el enlace por hecho pasan ~17 ms más sin pérdidas (4 ciclos: el Cliente pide 6 seguidos). Con 30 % de pérdidas ese tramo pesa: la mediana de T1 pasa de 0.24 a 0.77 s (verificador).
      - p es la posición (1 a 36) del primer canal común libre y audible en la lista fija. La fórmula anterior de T5 ("una vuelta de la lista fija") era corta: el que tarda es el Cliente, que avanza un canal cada D_F.
      - **(§30-10) Con pérdidas o Pfa > 0 no hay cota de TTR.** Esas columnas son p99 y **máximos observados** en la simulación, no garantías: con más casos pueden salir mayores.
      - T1 y T2 suben respecto de la primera redacción (189 y 441 ms) porque el modelo ahora aplica la exclusión real por geometría a cada canal (respecto de A y de todo X cuyo límite no venció), usa d de hasta 8 ciclos y exige 2 UL seguidos.
      - **0 casos sin encuentro** en las 15 condiciones corridas, siempre que existiera un canal libre y audible en la lista.
      - Con las reglas de la v15 (D_C fijo en 600 ms, sin respaldo) y L_G de 29 canales, la simulación de la v16 daba TTR de hasta 114 s y **nunca** se encontraban los casos T5 y T6.
      - **T_retune de 28 ms** (límite de la condición de una pasada): la fase 1 deja de servir (T1 sube a 613 ms con arranque libre y a 3.6 s con arranque ocupado) y T6 llega a 91 s.
      - **Pfa de la captura de confirmación de 18 %** (la de los umbrales actuales en VS1), sin pérdidas: T1 tiene p99 de 0.36 s y máximo observado de 0.74 s (arranque ocupado: 2.9 y 5.9 s); T3, máximo observado de 6.3 s; T6, 158 s. De ahí el pedido a IA de Pfa ≤ 5 % (§12.3).
      - **No simulado:** la lectura de la CNN dentro del recorrido (entra como Pfa independiente por captura), un primario que aparece durante una baliza, y la diferencia de relojes entre nodos durante una vuelta de la lista fija (con ±25 ppm son ~1.5 ms por minuto).
- En una extensión de R8-4 no hay confirmación: si una captura limpia da p_A ≥ 0.20 (R15-4), o si la extensión falla (§30-5), dispara D1 sin extras.
- [V `ESQ/ia13/pa13.py` y `ESQ/ia13/regla_b13.py`, 300 VS1 por punto con los dos ONNX, logs `ESQ/ia13/logs/pa_*.txt` y `regla_b13.txt`; VS1 = 35 ciclos, VS1 extra = 1 ciclo; fuga de 30 dB. **(v13)** Con las extras por la extensión (+4 y +1 ciclos) los tiempos suben a 17.2 ms en la mediana; la tabla de (d) más abajo ya los usa] Tiempo desde la 1.ª VS1 con el primario hasta D1:

  | Primario en A | `modelos_v3`: fracción libre / ocupado-sospechoso / emergencia por VS1 | D1 (`modelos_v3`) | `modelos_v3b_ens`: libre / oc.-sosp. / emerg. | D1 (`modelos_v3b_ens`) |
  |---|---|---|---|---|
  | Nada (fuga de 30 dB) | 1.00 / 0 / 0 | nunca en 10 s | 1.00 / 0 / 0 | nunca en 10 s |
  | ISDB-Tb −8 dB | 0.003 / 0.85 / 0.15 | mediana 4.3 ms, p99 4.3 ms | 0 / 0.86 / 0.14 | p99 4.3 ms |
  | ISDB-Tb −6 / −4 dB | 0 / ≤ 0.10 / ≥ 0.90 | p99 4.3 ms | 0 / ≤ 0.24 / ≥ 0.76 | p99 4.3 ms |
  | NTSC 0 dB | 0.04 / 0.96 / 0 | mediana 4.3 ms, p99 155 ms | 0 / 0.93 / 0.07 | p99 4.3 ms |
  | NTSC −4 dB | **0.41** / 0.59 / 0 | mediana 155 ms, **p99 1.07 s** | 0 / 0.91 / 0.09 | p99 4.3 ms |
  | NTSC −6 dB | **0.93** / 0.07 / 0 | 47 % en 10 s | 0 / 0.87 / 0.13 | p99 4.3 ms |
  | NTSC −8 dB | **0.997** / 0.003 / 0 | 0.1 % en 10 s | 0.02 / 0.92 / 0.06 | p99 155 ms |

  - Sin primario no hay D1 espurio. Con todo lo que el modelo ve, la regla decide en ≤ 2 ciclos (≤ 8.6 ms) en la mediana.
  - **Límite que la regla no puede arreglar:** con `modelos_v3`, un NTSC de −6 a −8 dB **en A** se lee libre en 93-99.7 % de las VS1. Es la Pd del modelo sobre el canal activo, no la regla. Pasa al pedido a IA (§12.3). El ensamble lo ve, con fracción libre ≤ 0.02.

**Evidencia de (d) (v14, R14-1 y R14-4)** [V `ESQ/ia15/pa15.py`, VS1 de 4.17 ms con el LO en el centro de A, los dos ONNX del repo en solo lectura (`~/envs/IA`), generadores y modelos de ruido de fase de `verif14/ia/g14v.py`: Wiener 0.5° y 2° con −140 dBc/Hz, y los tres perfiles de PLL del verificador (`pll`, meseta −100 dBc/Hz hasta 150 kHz, 0.23° rms; `plld`, 0.14°; `plld2`, −109 dBc/Hz, ~0.19°, dos LO no correlados). Logs en `ESQ/ia15/logs/`: `fuga_*.txt`, `prim.txt` y `mix_*.txt`]:

- **Sin primario, con la fuga residual que deje el silencio** (150 VS1 por punto). Fracción de VS1 con A no libre, `modelos_v3` / ensamble:

  | Fuga residual en DC | Wiener 0.5° y 2° | `plld` y `plld2` | `pll` (el más pesimista de los simulados) |
  |---|---|---|---|
  | 5, 10, 15, 20 dB | 0 / 0 | 0 / 0 | 0 / 0 |
  | 25 dB | 0 / 0 | 0 / 0 | 0 / **0.47** |
  | 30 dB | 0 / 0 | 0 / 0 | 0.08 / **0.39** |

  Con ≤ 20 dB: 0 de 3000 VS1 por ONNX (4 niveles × 5 modelos × 150; cota 95 % 1.0·10⁻³ por VS1). El perfil `pll` es el más pesimista de los simulados, no un peor caso garantizado: por eso MT-09 exige 10 dB de margen bajo la guarda (§14).
- **Un primario débil con fuga residual** (100 VS1 por punto, `pll` y `plld2`). Fracción no libre, `modelos_v3` / ensamble:

  | Primario en A | Sin fuga | 10 dB | 20 dB | 30 dB | 45 dB |
  |---|---|---|---|---|---|
  | ISDB-Tb −8 dB | 1.00 / 0.99 | 1.00 / 0.99 | 0.98-1.00 / 0.99 | 0.99-1.00 / 0.94-1.00 | 1.00 / 1.00 |
  | ISDB-Tb −6, −4 dB | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 0.99-1.00 | 1.00 / 0.99-1.00 |
  | NTSC −8 dB | 0.00 / 1.00 | 0.00-0.02 / 1.00 | 0.03-0.29 / 1.00 | 0.67-1.00 / 1.00 | 1.00 / **0.05**-1.00 |
  | NTSC −6 dB | 0.61 / 1.00 | 0.56-0.63 / 1.00 | 0.66-0.98 / 1.00 | 1.00 / 1.00 | 1.00 / 0.96-1.00 |
  | NTSC −4 dB | 0.97 / 1.00 | 0.98-0.99 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 |

  - Hasta 20 dB la fuga no baja la detección de ningún primario, con ninguno de los dos modelos (la diferencia de 0.98 contra 1.00 es de 2 VS1 en 100).
  - A 45 dB el ensamble pierde un NTSC de −8 dB (1.00 → 0.05 con `plld2`), y la p_A media del ensamble cae de 0.95 a 0.18-0.56 en varios casos. La CNN no es monótona frente a un tono fuerte en DC.
  - Por eso la guarda está en 20 dB, y por eso la opción S saca la fuga del aire en lugar de corregirla.
  - El NTSC débil con `modelos_v3` es la limitación de Pd ya conocida (pedido a IA, §12.3), no un efecto de la fuga.
- **Primario fuerte en A, sin fuga** (60 VS1 por punto): ISDB-Tb y NTSC de +30, +55, +62, +65 y +70 dB dan 60/60 no libres y 60/60 de emergencia con los dos ONNX (D1 en la misma VS1). L_DC del ISDB-Tb: 13.7 / 38.5 / 45.7 / 48.9 / 53.7 dB (SNR − 16.3 dB, igual que el verificador); del NTSC: 2.2 / 27.2 / 34.2 / 37.1 / 42.1 dB. Desde +55 dB los dos pasan la guarda, que también da "no libre". **Es el caso del bloqueante B1: ahora A se juzga siempre, y sale no libre por las dos vías.**
- **Primario débil sin fuga** (la Pd de A con S, sin máscara): ISDB-Tb −8 / −6 / −4 / 0 dB, 0.97-0.98 / 1 / 1 / 1 no libre. Es la Pd sin el hueco de ±0.5 MHz de la v13, que la corría unos 2 dB.
- **Corrección de la v13.** La v13 decía "sin primario, 0 D1 en 10 s en todo el rango" y que los umbrales salían "del modelo de fuga más pesimista que se simuló (Wiener 2°)". Las dos frases eran falsas: con el perfil de PLL `plld2`, la máscara de ±0.5 MHz da A no libre en el 69-100 % de las VS1 a 43-44.9 dB sin primario, con D1 en el 69-100 % de las corridas de 10 s, y Wiener 2° no era el más pesimista (verificador, `verif14/logs/d1sim.txt` y `pa14v_nada.txt`). Las dos frases se retiran junto con R13-1.

**Evidencia de (a) generalizada** [V `ESQ/ia13/ia13.py <escenario> 60` (copia de `verif12/ia/ia_v12.py` con la máscara de todas las posiciones y la exclusión), con los dos ONNX del repo en solo lectura, `~/envs/IA`, los generadores de `verif12/det/g12.py` y el umbral de libre del repo, 0.20. Logs en `ESQ/ia13/logs/`]. Se cuentan capturas que declaran libre a X sobre 60:

Formato: `modelos_v3` / `modelos_v3b_ens`, "crudo → con R12-1 y (b)". "Excluido" = X tiene un bin tapado en su ventana y no se libera (cuenta 0 por regla); entre paréntesis, lo que daría la máscara sin la exclusión.

| Escenario (A = activo; posiciones tapadas respecto del LO) | X con ISDB-Tb −8 dB | X con ISDB-Tb −6 dB | X con NTSC −8 dB | X sin primario: sigue libre |
|---|---|---|---|---|
| Re-sintonizada en X, k = 2, alias de 60 dB (−6.43 MHz) | 1 / 5 → **0 / 0** | 0 / 0 → 0 / 0 | 60 / 30 → **0 / 0** | 0 / 0 |
| Ídem, alias de 70 dB | 56 / 60 → **0 / 0** | 32 / 53 → **0 / 0** | 58 / 60 → **0 / 0** | 0 / 0 |
| Ídem, alias de 70 dB + UL de 25 dB | 18 / 60 → **0 / 0** | 0 / 48 → 0 / 0 | 57 / 60 → **0 / 0** | 0 / 0 |
| k = 4, alias de 60 dB (+5.57 MHz): **excluido** | 2 / 5 → 0 / 0 | 0 / 0 → 0 / 0 | 60 / 3 → 0 / 0 (sin exclusión: 9 / 0) | excluido |
| k = 4, alias de 70 dB: excluido | 33 / 60 → 0 / 0 | 4 / 51 → 0 / 0 | 59 / 60 → 0 / 0 | excluido |
| k = 5, alias de 60 dB (−6.86 MHz) | 1 / 4 → 0 / 0 | 0 / 0 → 0 / 0 | 60 / 11 → 10 / 0 | 0 / 0 |
| k = 5, alias de 70 dB | 55 / 60 → **0 / 0** | 27 / 54 → 0 / 0 | 60 / 60 → **0 / 0** | 0 / 0 |
| k = 8, alias de 60 dB (−7.30 MHz) | 2 / 3 → 0 / 0 | 0 / 0 → 0 / 0 | 60 / 7 → 13 / 0 | 0 / 6 |
| k = 8, alias de 70 dB | 57 / 60 → **0 / 0** | 19 / 51 → 0 / 0 | 60 / 60 → **0 / 0** | 0 / 0 |
| k = 11, alias de 70 dB (−7.73 MHz) | 54 / 60 → **0 / 0** | 12 / 53 → 0 / 0 | 60 / 60 → **0 / 0** | 0 / 1 |
| VS2 con A a +21 MHz, alias de 60 dB (+2.57 MHz; X a −3): **excluido** | 20 / 29 → 0 / 0 | 0 / 0 → 0 / 0 | 47 / 9 → 0 / 0 (sin exclusión: 3 / 0) | excluido |
| Ídem, alias de 70 dB: excluido | 11 / 39 → 0 / 0 | 5 / 20 → 0 / 0 | 18 / 28 → 0 / 0 | excluido |
| Ídem, alias de 70 dB + UL de 25 dB: excluido | 24 / 42 → 0 / 0 | 7 / 27 → 0 / 0 | 29 / 5 → 0 / 0 | excluido |
| VS2 con A parcial en +9 MHz (fracción 0.43; tapa +9.0 y la parte plegada en −9.43), fuga de 60 dB | 11 / 26 → **0 / 0** | 0 / 2 → 0 / 0 | 45 / 7 → **0 / 0** | 3 / 2 |
| Ídem, fuga de 70 dB + UL de 25 dB | 29 / 44 → **0 / 0** | 6 / 20 → 0 / 0 | 32 / 6 → **0 / 0** | 0 / 0 |
| VS1, UL de 25 dB en A | 8 / 58 → **0 / 0** | 0 / 6 → 0 / 0 | 12 / 1 → 0 / 0 | 0 / 0 (A no libre) |
| VS1, ISDB-Tb de 30 dB en A + UL de 25 dB (el detector no marca) | 33 / 60 → **0 / 0** | 1 / 13 → 0 / 0 | 37 / 0 → 0 / 0 | 0 / 0 (A no libre) |
| VS2, fuga de 60 dB + UL de 25 dB en A (+3) | 32 / 9 → 0 / 0 | 2 / 0 → 0 / 0 | 56 / 1 → 0 / 0 | 0 / 0 (marcada) |
| VS2, fuga de 70 dB en A | 10 / 42 → 0 / 0 | 1 / 12 → 0 / 0 | 19 / 33 → 0 / 0 | 0 / 0 |
| **Referencias sin emisión propia fuerte:** VS1 | 1 / 1 → 0 / 1 | 0 / 0 | 8 / 34 → 6 / 33 | 60 / 60 |
| VS2 | 8 / 20 → 3 / 3 | 0 / 0 | 45 / 17 → 55 / 18 | 60 / 60 |
| Re-sintonizada, k = 2, alias de 30 dB | 0 / 0 | 0 / 0 | 54 / 1 → 60 / 1 | 60 / 60 |

- **Con R12-1 y (b), un X con ISDB-Tb de −8 o −6 dB sale libre en 0/60 en todos los escenarios con emisión propia**, con los dos modelos. Con la regla de la v11 (solo A directo) los casos de alias daban lo mismo que el crudo: 56/60 y 60/60 con k = 2 y 70 dB, 55/60 y 60/60 con k = 5, 54/60 y 60/60 con k = 11.
- **NTSC de −8 dB:** con emisión propia, 0-13/60 con `modelos_v3` y 0/60 con el ensamble. Es menos que la referencia sin emisión del mismo modelo (6-60/60 según la geometría): el límite es la Pd de `modelos_v3` con NTSC débil, no la regla (pedido a IA, §12.3).
- **La exclusión hace falta:** con k = 4 y con A a +21 MHz, tapar sin excluir deja a X libre con NTSC −8 dB en 9/60 y 3/60 (`modelos_v3`), porque la zona tapada se come el borde de su ventana.
- **Costo:** con un alias de 60-70 dB tapado a 6.4-7.7 MHz de X, X sin primario sigue libre solo en 0-6/60 (el derrame fuera de ±3.2 MHz lo hace ver ocupado). Esos canales esperan a MT-09, a la captura con el TX deshabilitado o a un salto. A los 30 dB del escenario de referencia no hay costo (60/60).

**Detector (sobre la captura de RX2 a 18.432 MSPS).** Usa la periodicidad del OFDM propio: el CP (128 muestras) repite el final del símbolo 512 muestras después, con período de símbolo de 640 muestras a 6.144 MSPS. El piso, un primario ISDB-Tb (CP de 1024 sobre FFT de 8192 a 8.127 MSPS, en todos los modos y GI), un NTSC, un LTE, una TV adyacente o la fuga no tienen esa estructura.

1. z(t) = captura·e^{−j2πΔt}, con Δ = f_activo − f_LO_RX.
2. FIR paso bajo de 301 coeficientes con corte en 2.9 MHz (`firwin(301, 2.9e6, fs=18.432e6)`) y diezmado ×3, a 6.144 MSPS: y[n].
3. **(v11) Se resta la media móvil de NDC = 16 muestras** (2.6 µs). Saca la fuga del TX, que con el corrimiento por Δ cae en DC.
4. p[n] = y[n]·y*[n+512].
5. **(v11) e[n] = (|y[n]|² + |y[n+512]|²)/2.**
6. Se pliegan p y e con período 640: P[m] = Σ_k p[m + 640k] y E[m] = Σ_k e[m + 640k]. Se suman 128 muestras circulares: S[m] = Σ_{i=0..127} P[(m+i) mod 640] y Es[m] igual con E.
7. **M = max_m |S[m] − media(S)| / media(Es)**. La captura queda **marcada si M > ETA = 0.30**.

No usa piso calibrado ni bloques, y no depende de la potencia absoluta.

**(v12, R12-4; reemplaza la colocación de la v11) Colocación de la captura respecto del TX propio y del UL remoto.**

- **(v14)** En la VS1, además, la captura empieza después del T_off del Cliente y termina antes del T_on más largo (presupuestos en (d)). El centrado de abajo vale para lo que sobra del silencio.
- **Márgenes:** la captura empieza **≥ 100 µs después** del último símbolo propio y del último UL esperado, y termina **≥ 100 µs antes** del siguiente, medido en timestamps de RX y TX. Cuando el silencio sobra, la captura se centra: VS1 FD, (5.418 − 4.17)/2 = **624 µs** por lado; VS1 HD, 4.377 ms de silencio, **103.3 µs** por lado; VS2 con d = 2, 3 capturas de 1 ms con T_retune de 1 ms en 8.68 ms.
- **Presupuesto de error** contra el que se dimensionan los 100 µs: los timestamps de TX y RX salen del mismo reloj del AD9361 y se cuentan en muestras (54 ns a 18.432 MSPS); la latencia del camino TX es fija y se calibra en MT-09; la llegada del UL remoto se corre por la propagación (≤ 13.3 µs a 4 km, ~0 en el banco) y por el error de sincronismo del Cliente, que tiene que quedar dentro del CP (≤ 20.8 µs) para que el UL decodifique. **Peor error ≈ 35 µs**, contra 100 µs de margen. La holgura de la VS1 HD (7 µs de silencio sin usar con 100 µs de cada lado) no es error de colocación: son muestras exactas.
- **El DL propio siempre marca (regla (c)).** Con el detector solo, un DL propio de 50 dB que entra hasta 108 µs en la captura no marca (0/200), y A se lee ≥ 0.65 en 60/60: una evacuación espuria (verificador, escenarios `vs1_dl1000` y `vs1_dl2000`). La regla (c) lo marca por timestamps antes de la CNN, así que esa VS1 va a la extensión de R8-4 en lugar de a D1. Para que un DL propio entre sin marca haría falta un error de la latencia del camino TX > 100 µs, que MT-09 descarta. Se retira la frase de la v11 sobre "un error de colocación de hasta ~200 µs".

**Validez en Δ (R10-2, sin cambios).** A 18.432 MSPS, correr la captura por Δ o por Δ_a = ((Δ + 9.216) mod 18.432) − 9.216 MHz da las mismas muestras. El detector aplica a todo Δ, y no existe la categoría "sin verificación de UL".

**Desempeño (v12, cifras del verificador)** [`verif12/det/logs/pfa.txt`, `ady_2000.txt`, `pd.txt`, `uldl.txt`; mis corridas de la v11 en `ESQ/det12/logs/`]:

- **Falsas alarmas, como tasa** (cota superior Clopper-Pearson al 95 %, una cola):

  | Geometría y entorno | Marcadas / capturas | Tasa | Cota 95 % |
  |---|---|---|---|
  | VS1, toda la grilla (incluida TV adyacente) | 0 / 17 600 | 0 | 1.7·10⁻⁴ |
  | VS2 sin TV adyacente | 0 / 70 000 | 0 | 4.3·10⁻⁵ |
  | VS2 con TV adyacente de 30-60 dB con multitrayecto (Δ = ±3, −15, +21) | 5 / 18 000 (3/12 000 en `ady_2000.txt`) | 2.8·10⁻⁴ | 5.8·10⁻⁴ |
  | Total | 5 / 105 600 | 4.7·10⁻⁵ | 1.0·10⁻⁴ |

  Una falsa alarma cuesta eficiencia, no seguridad: en la VS2 se pierde esa VS2, y en la VS1 se pasa a la extensión de R8-4. La señal del grillado: ISDB-Tb (modo 3 con los cuatro GI de −8 a +50 dB, modos 1 y 2 a 30 dB, en todos los canales de la captura); NTSC de −8 a +60 dB; LTE de 5 y 10 MHz; TV adyacente de 30 a 60 dB; piso +1 a +3 dB; fuga de 45 a 70 dB (0.5°) y de 60 dB (2°); imagen IQ.
- **Detección:**

  | UL en A | VS1 | VS2 |
  |---|---|---|
  | 25, 10, 5 dB | 200/200 | 200/200 |
  | 0 dB | 200/200 | **180-187/200** (la v11 decía 200/200) |
  | −3 dB | 0/200 | 0/200 (0-2/200 en mis corridas) |
  | 25 dB + TV adyacente de 60 dB | 187-200/200 | 187-200/200 |
  | 25 dB + fuga de 60 dB | 200/200 | 200/200 |
  | 25 dB + fuga de 70 dB | 175/200 | **0/200** |
  | 10 dB + fuga de 60 o 70 dB | 0/200 | 0/200 |
  | 25 dB + ISDB-Tb o NTSC de 30 dB en A | 0/200 | 0/200 |
  | Otro par TVWS con la misma numerología en A, 0 y 10 dB | 199-200/200 (bloqueo: conservador) | 199-200/200 |

  Las fallas (fuga de 70 dB, primario en A, UL ≤ 0 dB) quedan cubiertas por (a) y (b), no por la Pd. Un UL no detectado en una VS1 hace que A se lea no libre: cuesta una confirmación o una evacuación espuria (R12-3).
- **(v11) Riesgo a medir:** en 4a-4 RX2 queda en la antena de sensado (`brief_pruebas_banco_cableado_fullduplex.md`) y el UL que le llega por acoplamiento no está medido. Puede estar cerca de 0 dB, donde la Pd en VS2 es 90-94 %. MT-12 mide el nivel del UL remoto en RX2 del Gateway en 4a-4 (§14). Como (a) y (b) no dependen de la Pd, el riesgo es de eficiencia.
- [S] El filtro analógico del AD9361 no está modelado. MT-09 mide la banda útil y el alias (§14).

**Qué hace el Gateway con una captura marcada:** en la VS1 (FD o HD), R8-4 (extensión y, si falla, **(§30-5)** D1 directo), y la captura entra a la CNN bloqueada por (b); A no se juzga con ella.  En la VS2, entra bloqueada por (b) y no se reintenta en esa VS2.

**Por qué se revisa la regla en FD y no en HD.**

| | "UL k+1 solo tras DL k" (v6) | "UL en todas las tramas + calendario" (v7) |
|---|---|---|
| Hueco propio del Cliente cuando se pierden DL | **Tantas tramas como DL perdidos seguidos**, justo cuando el enlace se degrada. Es el caso del bloqueante: con la CPE congelada, el control DL del Cliente cae de 29.7 a 2.8 dB en ~25 tramas (verificador) | Solo VS1 (4 tramas), salto (1.5 tramas) y enlace caído (≥ 24 tramas, con la red del tono) |
| VS1 | Implícita (el Gateway omite el DL) | **(v8)** Regla determinista sobre `fase_vs1` de cada cabecera DL; respaldo a la regla de la v6 sin contador confirmado; extensión de hasta 8 tramas y N = 1 VS1 contaminada |
| "El Cliente nunca transmite si el Gateway no está" | Sí | **(v8)** Casi: a lo sumo 4 tramas DL después de la última cabecera (R8-3). En el banco no importa igual: el FD es solo de banco y por cable (§0.1) |
| Presupuesto de reacción RX→TX | 2.987 ms (MT-14) | Con contador confirmado no hace falta; **(v8)** en la regla de respaldo vuelve a regir el de la v6 (2.987 ms), más T_ack ≤ 3.265 ms (§6.2) |
| Portadores de ACK | Se pierden con cada DL perdido | Siempre existen (menos NACK por vencimiento) |
| Vida HARQ FD, 2.ª perdida [V `ESQ/vida_v8.py`] | 25 tramas (un extra), 25 / 26 (dos extra, DL / UL), D_max 5 | **(v8)** 23 / 23 tramas (uno o dos extra mixtos), D_max 4; **(v9)** 32 tramas con una VS2 de d ≤ 2: VIDA_HARQ 38 tramas |

En HD (campo y 4a-3) se mantiene "UL k solo tras DL k": en campo esa regla tiene un motivo regulatorio (el Cliente no emite si el Gateway no está) y en HD no hay SIC, así que un slot propio omitido no degrada la recepción.

**Silencio común de la VS1 FD** (Gateway omite N tramas DL desde la trama j; con el calendario, el Cliente omite las UL j+1..j+N) [C]:

| N | Silencio = 13230·(N−1) − 6400 muestras |
|---|---|
| 3 | 20 060 = 3.265 ms, **menos que 4.17 ms** |
| 4 | **33 290 = 5.418 ms** (99 870 muestras a 18.432 MSPS) |

(El silencio va del fin del último UL transmitido, (j+1)·13230 + 6400, al inicio del DL j+N.) Se eligen **4 tramas** (2 ciclos, desde una trama par): 3 tramas no alcanzan y además desalinean la VS1 del ciclo de control. La VS1 cada 70 tramas cuesta 4/70 = 5.7 %.

**Fuga del TX propio durante la VS1.** **(v14) Reemplazado por R14-1:** durante el silencio común de la VS1 los dos TX están silenciados y no hay fuga en el aire; lo que quede (residual) lo acota MT-09 y lo cubre la guarda de §9.2 (d). Texto de la v13: el TX queda habilitado sin tramas, y su fuga de portadora (−32 dBc respecto de la potencia TX, típica) llega a RX2 por el aislamiento intra-chip. En la VS1 el LO de RX está en el centro del canal activo, igual que el LO de TX, así que la fuga cae en el DC de la captura, zona que `agrupar_por_canal` ya excluye [S: MT-09 la mide con el TX habilitado sin tramas; **MT-12** el aislamiento hacia RX2 (la v9 decía MT-11, que mide hacia RX1)].

**Fuga del TX propio en capturas con el LO de RX corrido (R7-5, ampliado en la v8 como R8-6).** En la VS2 el LO de RX se mueve al borde entre dos canales, pero el LO de TX se queda en el centro del canal activo. Lo mismo pasa con las capturas re-sintonizadas en geometría VS1 que pide `cola_confirmacion_vs1()` sobre un canal que no es el activo: el LO de RX va al centro de ese canal y el activo, si es adyacente, queda en la captura con el 96 % de su ancho visible, sobre `FRACCION_DECISION` = 0.9 (verificador). En los dos casos la fuga cae **dentro del canal activo, no en el DC**, y la CNN puede marcarlo ocupado y disparar un Formato A espurio.

| Opción | Efecto en el enlace | Efecto en el sensado |
|---|---|---|
| Deshabilitar el TX en la captura | Invalida Ĥ_SI y el tono (§9.3 paso 5): re-estimación de ≈ 86 ms en HD después de cada captura (VS2 nivel 2 cada ~1-2 s: 4-9 % del tiempo en HD) y un corte del tono sincronizado a la muestra, que es justo lo que la ronda 6 evitó | Sin fuga |
| Mover el LO de TX fuera de la captura | Re-sintonía del PLL de TX con fase nueva: Ĥ_SI y tono inválidos igual que arriba, más un T_retune sin medir | Sin fuga |
| Excluir solo el tramo de la fuga | Ninguno | El canal activo se decide igual con el resto de sus tramos, pero depende de que la fuga no se ensanche (ruido de fase, MT-09) |
| **Descartar el canal activo de toda captura con LO de RX ≠ LO de TX (la elegida)** | **Ninguno**: el TX sigue habilitado y la SIC no se toca | El canal activo se evalúa solo en la VS1 (cada 150 ms, más seguido que cualquier otra captura), donde la fuga cae en el DC ya excluido. Una lectura del canal activo con el LO corrido nunca lo libera ni lo ocupa |

Es la opción robusta porque no agrega estado a la SIC y porque, para el canal activo, esas capturas no aportan nada que la VS1 no cubra con más frecuencia. Por eso mismo la VS1 tiene que ser confiable (B1, R8-1 a R8-4).

**Alias de la fuga (v8, generalizado en la v9 como R9-4; acotado en la v10 como R10-3).** Sea Δ = f_TX − f_LO_RX. Si \|Δ\| > 9.216 MHz, la fuga del TX queda fuera de la banda de la captura. La parte que pase el filtro del AD9361 aparece en

  Δ_a = ((Δ + 9.216) mod 18.432) − 9.216 MHz,

dentro de la captura, **en otro canal**. Ejemplos: con Δ = ±12-15 MHz, Δ_a = ∓6.4..∓3.4 MHz; con Δ = 20 MHz, Δ_a = +1.6 MHz. MT-09 (§14) mide el alias para Δ hasta ±30 MHz.

**(v12, R12-1; reemplaza la exclusión de R10-3 y las cuentas 22/74 de la v11) El alias es una posición de emisión propia y se tapa igual que A.** La regla está en §9.2, "Regla de uso", punto (a). Lo que cambia respecto de la v11:

- Mientras MT-09 no muestre el alias bajo el piso calibrado para ese Δ, **toda imagen f_A + m·18.432 MHz que caiga en la captura se tapa ±3.2 MHz** a 0 dB sobre el piso, igual que A directo. Se retira la exclusión estrecha de la v10 (el tramo del alias y sus dos vecinos): la fuga de 70 dB derrama más allá de ±0.3 MHz, y con el alias junto a X, X sale libre con un primario de −8 dB en 57-60/60 con k = 2 (verificador, `verif12/ia/resumen.txt`).
- **Un canal X cuya ventana de decisión (centro ± 2.8 MHz) contiene un bin tapado no se libera ni se confirma con esa captura.** Sí puede quedar ocupado. Es la misma regla de la v9 ("tramo excluido no libera"), ahora con la zona tapada.
- **(v12) Cuántas distancias.** Con la zona de ±3.2 MHz y la ventana de ±2.8 MHz, X queda sin decidir si el alias cae a menos de 6.0 MHz de su centro: **48 de 74** distancias (\|k\| ≡ 0 o 1 mód 3 desde 3: 3, 4, 6, 7, …, 36, 37), **iguales en las 5 geometrías** [C `ESQ/ia13/alias13.py`, sobre la rejilla de bins y tramos de `nucleo`; la distancia más chica al borde de la condición es 0.43 MHz, así que la cuantización a 48 kHz no cambia la cuenta]. La v11 contaba 22-24/74 según la geometría (24 con la VS1 centrada en X o la VS2 con X a la derecha, por k = −21/+22 y −22/+21; `verif12/misc/alias12.txt`), pero eso valía para la exclusión estrecha, que se retira.
- **Costo y salida.** Es el supuesto conservador hasta MT-09, que es previa a 4a-3 y 4a-4. Hasta entonces, esos canales se confirman solo con la captura con el TX deshabilitado (abajo) o después de un salto que cambie k. Con MT-09 medido, los Δ con el alias bajo el piso no tapan nada. El filtro de diezmado del AD9361 debería atenuar mucho un alias a 18 MHz, pero no se supone.
- La zona DC, la banda de transición y los tramos fuera de la captura no cuentan como zona tapada (siguen con la regla de `FRACCION_DECISION`).

**(v10) La posición del alias respecto del canal objetivo no depende del LO de RX.** Sea X el canal a confirmar y A el activo, con f_A = f_X + 6k MHz. En cualquier captura que contenga a X, el alias de la fuga cae en f_X + 6k − m·18.432 MHz, sea el LO de RX el centro de X (VS1 re-sintonizada), el borde de X (VS2, a cualquier lado) o el centro de un vecino de X. Mover el LO de RX corre por igual a X y al alias. [C `ESQ/alias10.py` y `ESQ/ia13/alias13.py`: cinco geometrías por canal, \|k\| ≤ 37.]

| k (canales de X al activo) | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| Alias de la fuga respecto del centro de X: 6k − m·18.432 MHz | (A directo, adyacente) | −6.43 | **−0.43** | **+5.57** | −6.86 | **−0.86** | **+5.14** | −7.30 |
| (v12) ¿La zona tapada (±3.2 MHz) entra en la ventana de X (±2.8 MHz)? Igual en las 5 geometrías | No (toca solo la guarda) | No | **Sí** | **Sí** (0.43 MHz) | No | **Sí** | **Sí** (0.86 MHz) | No |

**(v11, R11-4; reemplaza la versión de la v10) Captura que confirma un canal tocado por el alias: con el TX del Gateway deshabilitado, solo en HD o en el arranque.**

- **Excepción explícita a "el TX nunca se deshabilita en operación"** (decisión de la ronda 6, §9.3 paso 5). Es la única. **(v14)** Ya no es la única: la VS1 también se hace con los dos TX silenciados (R14-1). Las dos cumplen la regla reformulada: ningún TX cambia de estado mientras su nodo recibe una trama deseada. No se usa nunca en FD. Si hace falta a demanda, el Gateway pasa antes a **HD planificado** (`modo` = 0, 2 concordantes) y vuelve a FD con la secuencia normal (M = 20 slots de estimación).
- **Cuándo:** (1) en el **arranque**, antes de que ningún nodo habilite el TX (el Cliente habilita su TX recién con su primera cabecera DL válida); (2) en **HD planificado**. Se retira el caso "al volver de un enlace caído" de la v10: ahí el Cliente tiene el TX habilitado (abajo).
- **Fuga del TX remoto (corrige la v10).** El Cliente, con el TX habilitado sin tramas, tiene su propia fuga de portadora (−32 dBc típica) en f_A, que llega al Gateway por el enlace y cae, por alias, en la misma posición que la fuga propia. En HD el Cliente calla los UL de los DL omitidos, pero su TX sigue habilitado. Por eso la captura de (2) **solo limpia el alias si la fuga remota en esa posición queda bajo el piso**. Lo mide MT-12 (§14): nivel de la fuga del Cliente en RX2 del Gateway, a través del enlace, en f_A y en el tramo del alias. Por la atenuación del enlace (72-87 dB en el banco) se espera muy por debajo de la propia, pero no se supone. Si queda sobre el piso, los canales tocados por el alias se confirman solo con (1) o después de un salto, que cambia k.
- **Secuencia (el Gateway sensa; HD planificado).** El Gateway anuncia la ventana con una D0 de d ciclos (el Cliente no cuenta esos ciclos para su timeout) y además la ventana entera cabe holgada en el timeout, por si la D0 se pierde:
  1. después del último UL del ciclo c − 1, deshabilita el módulo TX (T_off) y marca Ĥ_SI y el tono como inválidos;
  2. re-sintoniza el LO de RX al canal X (T_retune) y captura 4.17 ms en geometría VS1 de X, con el margen de colocación de §9.2;
  3. vuelve el LO de RX a A (T_retune), habilita el TX (T_on) y espera que se asiente;
  4. retoma el DL en el primer ciclo libre.

  **Cota:** desde el último DL hasta el siguiente, **≤ 8 ciclos (34.5 ms)**, contra el timeout de enlace caído del Cliente de 12 ciclos = 24 tramas = 51.7 ms: deja 4 ciclos (17.2 ms) de margen aunque se pierda la D0. **(v12)** La cota exacta, desde el fin del UL c − 1 hasta el DL c + 7 (30.22 ms) menos 2 T_retune de 1 ms, 4.17 ms de captura y 0.2 ms de márgenes, es **T_off + T_on ≤ 23.85 ms** (verificador, `verif12/misc/tiempos12.txt`). **Se mantiene el criterio de 19.5 ms**: los 4.35 ms de diferencia son la reserva para un T_retune mayor que 1 ms (sin medir; alcanza para T_retune ≤ 3.1 ms por re-sintonía) y para la alineación al ciclo. MT-09 mide T_off, T_on y T_retune. Si no entran, esta captura no se habilita y queda solo la del arranque.
- **(v12, corregido en §30-5 y 8) Relación con la VS1 HD de A.** Mientras dura la captura no hay VS1 HD de A: si un primario aparece en A al empezar, la evacuación queda en **≤ 294.2 ms** con L_p ≤ 4.40 ms (tabla única, fila 7). Por eso no se programa durante una extensión ni durante una evacuación.
- **Ningún canal queda imposible de liberar:** la captura del arranque siempre está limpia. Durante la operación, la de HD planificado vale si MT-12 deja la fuga remota bajo el piso, y un salto cambia qué canales toca el alias.
- **Con MT-09 medido** (parte de 4a-0, previa a 4a-3 y 4a-4), los Δ con el alias bajo el piso dejan de excluir, y esta captura no hace falta para ellos. El filtro de diezmado del AD9361 debería atenuar mucho un alias a 18 MHz, pero no se supone: se mide.
- Prueba exigida: Prueba 18, caso "captura con el TX deshabilitado"; criterio 12, deshabilitación planificada frente a falla.

**Requisito para el módulo IA (otro chat; este agente no modifica `IA/`):** en §12.3. [S: nivel, ancho y alias de la fuga en RX2 con el TX habilitado sin tramas y deshabilitado, MT-09 y MT-12.]

### 9.3 SIC [V `ESQ/sim_fd6.py`, `ESQ/sirhi7.py`, `ESQ/prof6.py`]

**Algoritmo (sin cambios de la v5, salvo el paso 5):**

1. **Estimación de Ĥ_SI sobre todos los bins propios conocidos** (datos, pilotos, preámbulo y control propios), con suavizado en el dominio del retardo (17 taps, −4..12) y promedio sobre **M = 20 tramas** (43.1 ms; el canal de SI por cable es estático).
2. **SIC adaptativa por ρ.**
   - **(v15, R15-3; corregido en la v16, R16-3 y R16-14) Reemplazado.** Hay dos modos: "apagada" y "CPE por símbolo con rampa".
     - **Recta de CPE y rampa.** La fase se ajusta con una recta sobre el **instante real del centro de cada símbolo**, en muestras, y se interpola dentro del símbolo. No vale usar el índice de símbolo: el UL lleva una guarda interna de 430 muestras entre los símbolos 9 y 10. El mismo eje de tiempo se usa para el ω grueso del punto 1 de R9-1.
     - **Elección.** Después de cada VS1 se calcula el SINR en los pilotos del deseado con los dos modos, sobre las mismas muestras de la ventana de decisión (M = 20 tramas). **Cambia solo si el otro modo gana por ≥ 2 dB.**
     - **Por qué 2 dB** [V `ESQ/ia17/hist17.py`, `logs/hist17.txt`; 8 a 40 ventanas por punto, dos lados, CFO de 3 a 1000 Hz]:

       | Regla | Cambios por cruce en el barrido lento (máx) | Cambios en 1000 VS1 con SIR_in fijo en el peor punto del cruce |
       |---|---|---|
       | 1 dB (v15) | 1.00-1.10 (3) | 346 |
       | 1 dB, promedio de 2 ventanas | 1.00-1.01 (3) | 127 |
       | **2 dB (elegida)** | **1.00 (1)** | **80** (1 cada 12 VS1, ~1.9 s) |
       | 2 dB y promedio de 2 ventanas | 1.00 (1) | 10 |

       Se elige 2 dB sola porque ya da un solo cambio por cruce sin agregar memoria. Los cambios que quedan están en el cruce, donde los dos modos dan el mismo SINR medio dentro de 1 dB, así que no cuestan nada medible. La última fila queda como referencia por si MT-11 muestra un CFO ≥ 100 Hz y los cambios molestan.
     - **Dónde está el cruce:** SIR_in +27 a +28 dB con 3-30 Hz, +26 con 100 Hz y +25 con 300-1000 Hz.
     - **Caso de 25.8 dB.** Alrededor del cruce los dos modos dan 24-27 dB de SINR de datos (la SIC apagada da 25.8 dB a SIR_in +26). La OLLA lo cubre: **se sube a MCS9 solo con SINR ≥ 27.6 dB** (umbral 25.6 + 2 dB), así que ahí no se entra a MCS9 en ninguno de los dos modos. Un enlace que ya venía en MCS9 lo mantiene hasta 24.6 dB, y Δ_OLLA lo baja por los NACK si no alcanza.
     - ρ se calcula después de desrotar la CPE por símbolo y queda solo como diagnóstico. Se retiran los umbrales 10 / 30 dB y el modo "CPE por trama". La tabla y las notas que siguen quedan como historia.
   - ρ es la SNR de estimación de la SI en la primera pasada (sin CPE, insesgada): ρ = (Σ|ĥ_l|² − L·σ̂²_tap) / (L·σ̂²_tap), calculada en línea a partir del residuo del ajuste.
   - Con la trama de CP 1/4 [V `ESQ/logs6/sirhi_*.txt`]: SIR_in +40 → 1.4-2.8 dB; +30 → **10.0-11.0** (v6 decía 10.2-10.8; el verificador midió 10.0-10.5 en el Gateway y 10.2-11.0 en el Cliente); +20 → 20.1-20.3; +10 → 30.1; 0 → 39.9; −10 → 48.2; ≤ −20 → 52-53 dB (satura).

   | ρ (con histéresis ±2 dB) | Modo |
   |---|---|
   | < 10 dB (apaga en < 8, enciende en > 12) | SIC apagada |
   | 10-30 dB (frontera de subida 32, de bajada 28) | CPE de la SI una por trama |
   | ≥ 30 dB | CPE por símbolo (2 pasadas + ajuste lineal por trama) |

   - **Periodo de decisión:** el modo solo cambia en la trama siguiente a cada VS1 (cada 70 tramas, ~151 ms), con el ρ de la ventana de M = 20 tramas.
   - Los umbrales 10 / 30 dB dependen de M = 20 y del número de observaciones por trama (~454 × 20). Con la trama de CP 1/4, ρ en SIR_in +30 y +10 queda a 0-1 dB de los umbrales (10.0-11.0 y 30.1): en esos dos puntos el modo lo decide la histéresis y el modo previo. Por eso el criterio 11 de la Prueba 17 barre esos puntos.
   - **Caso del Gateway en "off" (verificador, `verif7/sim/logs/sirhi_gw_39.txt`):** en SIR_in +30, una de tres corridas dio ρ = 10.0 y, como el simulador **no implementa la histéresis**, quedó con la SIC apagada: 29.6 dB en vez de ~36 (media de las tres, 33.2 dB). No viola el criterio 3 (es igual a sin SIC), pero pierde ~6 dB. Con la histéresis de la tabla no pasa: al bajar desde "CPE por símbolo" el modo solo se apaga con ρ < 8 dB, y al subir desde "apagada" se enciende con ρ > 12. Es la razón por la que la Prueba 17 debe implementar la histéresis (criterio 11) y no copiar el umbral seco del simulador.
   - Cerca de ρ ≈ 10 dB (SIR_in ≈ +30 dB) el modo no es óptimo: en el Cliente, SIR_in +30 con CPE por trama da 33.7 dB (Gateway 36.0), contra 29.5 sin SIC [V]. Se acepta porque en ese punto el SINR ya es ≥ 30 dB.
3. **Reconstrucción en el tiempo:** ŝ = conv(x_propio, ĥ_SI)·e^{j·CPE(n)} + **tono propio de dos componentes**:
   - a·e^{j·CPE(n)}: fuga de portadora del TX propio, que pasa por el canal de SI y sigue la fase relativa LO TX/LO RX.
   - b: componente **estática del lado RX** (auto-mezcla del LO de RX y DC residual del ADC), que no sigue la CPE.
   - a y b se estiman por LS conjunto sobre el bin DC de las M tramas.
   - Con un DC estático de −20 dB respecto del deseado, el modelo de una componente baja el SINR del control DL del Cliente de 11.3 a 9.8 dB; el de dos componentes lo devuelve a 11.2 dB (SIR_in −30, CFO 0.12, M = 20) [V `ESQ/tono6.py`, `ESQ/logs6/tono_*.txt`; tabla en §9.5].
   - **Estado del seguimiento de DC del AD9361** (RF DC / BB DC tracking): se fija y se registra en MT-09 y MT-21 (§14).
4. **Orden:** la resta se hace antes de desrotar el CFO del deseado.
5. **TX siempre habilitado, slot vacío y seguimiento del tono (decisiones de las rondas 6 y 7).**
   - **En operación el TX nunca se deshabilita** (ronda 6). **(v14, R14-1 y R14-2) Reformulado:** ningún TX cambia de estado mientras su nodo recibe una trama deseada. La VS1 se hace con los dos TX silenciados dentro del silencio común. **(v16, R16-1 y R16-2)** Al volver se reinicia la CPE y se re-estima el tono a con las tramas propias con señal desde T_on. **Ĥ_SI se re-estima con una ventana creciente:** la trama n desde T_on usa las n tramas propias con señal que haya, hasta M = 20; después la ventana desliza. Cada trama se cancela con la Ĥ_SI de su propia ventana (incluida ella misma), sin costo de aire. Con la ventana completa el SINR de datos queda a ≤ 1 dB del de antes del silencio; con una sola trama, el Cliente pierde hasta 2.0 dB a SIR_in −10 dB y 5.6 dB a +10 dB (criterio 14). **Desde la v7 (R7-1), en FD tampoco manda tramas en ceros fuera de las VS1, VS2 y el enlace caído**: un slot sin datos sale como slot vacío (§9.2). La fuga de portadora existe todo el tiempo, y el tono (a y b) se reconstruye en **todas** las muestras. La parte de datos, conv(x_propio, ĥ_SI), solo existe donde hay señal propia.
   - **Defecto de la v6 (E18, bloqueante de la 7.ª verificación).** En los huecos propios la v6 reconstruía el tono con la **última CPE estimada**, congelada. La fase relativa LO TX/LO RX sigue girando (CFO de la SI de 3 Hz más el ruido de fase), así que el error crece con el largo del hueco. El verificador lo midió con el propio en ceros desde la trama 19, SIR_in −24, CFO 0.12: el control DL del Cliente cae de 29.7 a 2.8 dB en ~25 tramas y falla desde la trama 47 (114/160), peor que no restar el tono (`verif7/sim/hdfase.py`, `verif7/sim/logs/hdfase19_*`). Con la regla de la v6 ("UL k+1 solo tras DL k") esos huecos aparecían justo cuando se pierden DL.
   - **Red de seguridad (R7-3): tono seguido por el bin DC.** En toda trama propia sin señal, el tono se **mide** en vez de extrapolarse: el bin DC (#256) es nulo en la señal propia y en la deseada, así que en la ventana FFT de cada símbolo propio ese bin contiene el tono (a·e^{j·CPE} + b) más ruido y la ICI del deseado. El estimador es la media de ese bin en los **últimos 20 símbolos** (≈ 2.1 ms; promedia la ICI de los bins de control vecinos, que llevan bits aleatorios), y ese valor se resta en todo el intervalo del símbolo. **Se activa desde la primera trama propia sin señal** y se desactiva en la primera trama con señal propia, donde vuelve la estimación normal (Ĥ_SI, CPE y tono por LS).
   - **Desde cuántas tramas.** Probé activarla desde la 1.ª, 2.ª, 3.ª y 5.ª trama del hueco (SIR_in −24, CFO 0.12, hueco de 42 tramas, 320 palabras; [V `ESQ/hueco7.py <lado> largo -24 dc 8 <act>`, `ESQ/logs7/largo_*_-24_dc_act*.txt`]). Todas dan 320/320, pero mientras la red no está activa el tono usa la CPE congelada y el SINR del control cae: en el Cliente, con activación en la 5.ª trama, las tramas 20-23 bajan a 28.7 / 23.7 / 20.4 / 21.7 dB contra ~35 dB con la red activa. **Se elige la 1.ª trama**: no tiene costo (el bin DC se lee igual) y no deja ninguna trama con tono extrapolado. El verificador confirmó la red con huecos de hasta 231 tramas (`verif8/logs/largo250_*`: 690/690, 32.9-40.1 dB).
   - **Evidencia: hueco propio de 42 tramas** (v7: media simple, CFO de la SI 3 Hz, ADC por RMS global; con la v8 ver la tabla de la pendiente abajo) (propio sin tramas desde la 19 hasta el final; deseado transmitiendo; CFO 0.12; SNR 39; M = 20) [V `ESQ/hueco7.py`, `ESQ/sim_fd6.py` con `seguir_dc=True`; logs `ESQ/logs7/largo_<lado>_<SIR>_<modo>.txt`]:

     | Lado | SIR_in | Tono restado con la CPE congelada (v6) | Tono sin restar | **Tono seguido por el bin DC (v7)** |
     |---|---|---|---|---|
     | Gateway | −24 | 320/320; control de 31.9 a 8.3 dB | 320/320, 11.7 dB | **600/600, 39.5 dB** (39.3-39.7 en todo el hueco) |
     | Gateway | −27 | 320/320; de 29.8 a 5.3 dB | 320/320, 8.7 dB | **600/600, 37.7 dB** |
     | Cliente | −24 | **226/320**; de 28.9 a −0.7 dB, falla desde la trama 46 | 320/320, 2.6 dB | **600/600, 35.0 dB** (34.7-35.5) |
     | Cliente | −27 | **154/320**; de 25.7 a −3.7 dB, falla desde la trama 38 | **1/320**, −0.4 dB | **600/600, 32.6 dB** (32.4-33.6) |

     En el hueco no hay SI de datos, así que con el tono bien restado el control queda por encima del de las tramas con SI (14.3-17.4 dB, §9.5). Mis cifras de la CPE congelada reproducen las del verificador (Cliente −24: 28.9 → 2.8 dB hacia la trama 44, contra 29.7 → 2.8).
   - **(v8, R8-7; reemplazado en la v9 por R9-1, abajo) Estimador con pendiente de fase.** La media simple de los últimos 20 símbolos (v7) supone que la fase del tono no gira dentro de la ventana (2.1 ms). El tono gira con el CFO de la SI (frecuencia relativa LO TX / LO RX de la misma placa), que el modelo fijaba en 3 Hz **sin medirlo**. El verificador mostró que con 10 / 30 / 100 Hz el control del Cliente a −27 cae a 23.3 / 14.0 / 4.2 dB (`verif8/logs/sicfo_cli_*`). Estimador propuesto, por símbolo propio sin señal, con las medidas z_m del bin DC de los últimos k_dc = 20 símbolos (tiempos t_m, centro de la ventana FFT):
     1. ω̂ = arg(Σ z_m·z*_{m−1}) / 640, sobre los pares separados exactamente un símbolo (640 muestras; se saltea el par que cruza la guarda interna del UL FD).
     2. ẑ(t_n) = media de z_m·e^{jω̂(t_n − t_m)} (cada medida rotada al instante actual).
     3. En el intervalo del símbolo, tono(t) = ẑ(t_n)·e^{jω̂(t − t_n)} (rampa de fase, no un valor constante).

     El rango sin ambigüedad es ±4.8 kHz. [V `ESQ/sim_fd6.py` con `dc_est="pend"`, `ESQ/hueco8p.py <lado> largo <SIR> dc 15 <Hz> <k> <est>`, logs `ESQ/logs8/cfo_*.txt`; hueco de 42 tramas, CFO del deseado 0.12, 600 palabras por punto, ADC con fondo de escala fijo]:

     | CFO de la SI | Gateway −27, media (v7) | **Gateway −27, pendiente** | Cliente −27, media (v7) | **Cliente −27, pendiente** | Cliente −24, pendiente |
     |---|---|---|---|---|---|
     | 3 Hz | 600/600, 35.7 dB | **600/600, 35.3 dB** | 600/600, 31.9 dB | **600/600, 30.8 dB** | 600/600, 30.6 dB |
     | 10 Hz | 600/600, 31.1 dB | **600/600, 35.4 dB** | 600/600, 23.2 dB | **600/600, 30.4 dB** | — |
     | 30 Hz | 600/600, 22.9 dB | **600/600, 35.3 dB** | 600/600, 14.0 dB | **600/600, 30.8 dB** | 600/600, 30.4 dB |
     | 100 Hz | 600/600, 13.3 dB | **600/600, 35.0 dB** | 600/600, **4.2 dB** | **600/600, 29.9 dB** | 600/600, 29.9 dB |

     - Con la pendiente el control queda plano en el CFO de la SI (Gateway 35.0-35.4 dB, Cliente 29.9-30.8 dB). ~~A 3 Hz cuesta ~1 dB en el Cliente frente a la media simple~~ **(v9) Incorrecto:** eso valía solo a −27 dB y ε 0.12; a −10 dB costaba 18.6 dB (R9-1).
     - El k_dc adaptativo que sugirió el verificador (k_dc = 8 a 30 Hz da 22.2 dB) queda por debajo: con la pendiente, k_dc = 8 a 30 Hz da 31.9 dB (Cliente) y 35.8 dB (Gateway), apenas distinto de k_dc = 20, así que se fija **k_dc = 20** y no se adapta.
     - Mis cifras de la media simple reproducen las del verificador (Cliente 23.2 / 14.0 / 4.2 contra 23.3 / 14.0 / 4.2 dB).
     - (v8) Hasta medir el CFO de la SI (MT-11, §14), la pendiente era la propuesta. **(v9)** Reemplazada por R9-1, que no depende de ese valor.
   - **(v9, R9-1) ω de largo plazo desde la CPE de la SI (reemplaza la pendiente corta de R8-7).** El verificador mostró que la pendiente de la v8 **empeoraba casos que la v7 había validado**: Cliente a SIR_in −10 dB con CFO de la SI 3 Hz, de 40.8 a 22.2 dB; ε 0.25, de 26.7 a 21.2 dB; ε 0.5, de 20.7 a 13.6 dB; el Gateway perdía 6-11 dB (`verif9/logs/debil*`, `eps3_*`). La causa es que ω̂ salía de pares de un solo símbolo dentro de los mismos 20 símbolos. Con el tono fuerte, su ruido de fase es grande frente al tono, y con el ICI del deseado (ε alto) peor (`verif9/misc/dcnet9.py`). Estimador nuevo:
     1. **ω de la CPE de la SI.** Al empezar el hueco se toma la CPE de la SI de las **últimas W_CPE = 20 tramas propias con señal**: un valor por símbolo, estimado con todas las subportadoras de la SI, que ya calcula la SIC.
        - Grueso: la pendiente media dentro de cada trama.
        - Fino: el avance de fase entre tramas propias consecutivas, desenvuelto contra el grueso, por mínimos cuadrados en el tiempo.
        - El CFO de la SI es una propiedad estable de la placa (LO TX y LO RX del mismo AD9361, MT-11), así que 43 ms de historia alcanzan, y la estimación no depende del TNR del bin DC.
        - Se recalcula al inicio de cada hueco.
     2. **Componente estática b.** El ajuste de dos componentes con SI (tono = a·e^{jφ_CPE} + b, §9.3) ya da b, el DC estático del lado RX que no gira. Se resta de cada medida del bin DC **antes** de rotar y se suma después.
     3. ẑ(t_n) = media de (z_m − b)·e^{jω(t_n − t_m)} en los últimos k_dc = 20 símbolos, y tono(t) = ẑ(t_n)·e^{jω(t − t_n)} + b dentro del símbolo.
     4. **Sin CPE previa** (por ejemplo, un hueco que empieza antes de tener 1 trama propia con señal, lo que no pasa después de la secuencia de arranque): ω = arg(Σ z_m·z*_{m−1})/640 sobre **todos** los pares del hueco desde su inicio, no solo los de la ventana (el `dcnet9b.py` del verificador: residuo de −4.8 a −13.5 dB re ruido del bin en todo TNR y CFO). **(v10)** Se usa solo en la 1.ª trama tras un reinicio de la CPE (punto 7).
     7. **(v12, R12-5; reemplaza R11-3) El control del bin DC se entrega solo con W ≥ 2.** Evidencia por realización, con ε hasta 0.25 y DC del RX de −20 dB (verificador `verif11/sim/logs/w*` y `verif12/sim/`, 640 palabras por punto; mías `ESQ/logs11/w*_e25.txt`, 160 palabras). Siempre 0 fallos de decodificación:

        | W (tramas de historia de CPE) | Peor mínimo por realización, Cliente | Uso del control de esa trama | Piso exigido |
        |---|---|---|---|
        | 0 (1.ª trama tras el reinicio) | 8.5 dB (SIR_in −10 dB, 3 Hz, ε 0.25) | **No se entrega**: borrado | — (la prueba verifica que se descarta) |
        | 1 (2.ª trama) | 20.1 dB a 100 Hz, pero **13.0 dB a 300 Hz y 6.3 dB a 1000 Hz** (verificador, `verif12/sim/`) | **(v12) No se entrega**: borrado | — (la prueba verifica que se descarta) |
        | 2, 3, 5, 20 | **26.5 dB** en el peor punto (W = 2, SIR_in −27 dB, 1000 Hz, ε 0.25, DC del RX −20 dB; verificador `verif12/sim/logs/w2_*`); 28.4-29.9 dB en los demás | Se entrega | **0 fallos y ≥ 25 dB** en toda la grilla del criterio 12 (CFO de la SI 3, 30, 100, 300 y 1000 Hz) |

        - **Por qué se borran W = 0 y W = 1:** con W = 1 la CPE se extrapola desde una sola trama y el error crece con el CFO de la SI: a 1000 Hz no deja margen. Una regla sola ("W ≥ 2 o nada") evita un piso intermedio que depende del CFO, que MT-11 todavía no midió.
        - **Costo:** dos palabras de control por re-sintonía del LO de RX (VS2, captura re-sintonizada, salto, vuelta de enlace caído). El `ConfirmadorControl` pide dos recepciones concordantes y el Formato A se repite 20 veces, así que perder 2 de 20 no cambia ninguna latencia de §9.2. Durante una evacuación no hay re-sintonías del LO de RX (la VS1 no re-sintoniza y las VS2 no se solapan con la VS1, R10-4), así que el Formato A no pierde ninguna repetición. **(v15, R15-2)** Sí la pierde en la vuelta del TX después de una VS1: el Cliente borra las palabras de los DL j+4..j+6 (3, no 2), y con ellas la repetición del Formato A del DL j+6 de una evacuación nominal. No cambia ninguna latencia: quedan 19 repeticiones y el `ConfirmadorControl` pide 2. Los datos no dependen de W: la SIC de datos usa la CPE de la trama actual.
        - Con b desconocida el Cliente cae a 16-20 dB con cualquier W (`ESQ/logs10/m3/w*_bdesc`). Por eso b **no es opcional**: sale del ajuste de dos componentes (§9.3) y MT-09 verifica que es estable con el seguimiento de DC congelado. Si MT-09 no la ve estable, R9-1 se reabre.

     Precisión: con CFO de la SI 30 Hz, el ω de la CPE sale en 29.9992 Hz. Rango: el grueso no tiene ambigüedad hasta ±4.8 kHz en CPE por símbolo. En CPE por trama, el fino sin grueso tolera ±230 Hz (una trama propia por cada 13230 muestras; ±115 Hz en la fase HD, una cada 26460).

     Evidencia [V `ESQ/sim_fd6.py` con `dc_est="hib"` (y `"cpe"`, `"larga"` para comparar), `ESQ/hueco9p.py <lado> largo <SIR> dc 15 <Hz> 20 hib 60 <ε>`, logs `ESQ/logs9/hib_<lado>_<SIR>_<ε>_<Hz>.txt`]. Condiciones: hueco propio de 42 tramas (19 a 60), 600 palabras por punto, ADC con fondo de escala fijo, ruido de fase 0.13°. SINR de control medio del hueco; en todos los puntos 600/600 y 0 falsas. Cada celda es el rango sobre CFO de la SI 3 / 30 / 100 Hz:

     | SIR_in | Cliente, ε 0.12 | Cliente, ε 0.25 | Cliente, ε 0.5 | Gateway, ε 0.12 | Gateway, ε 0.25 | Gateway, ε 0.5 |
     |---|---|---|---|---|---|---|
     | −27 dB | 36.2-36.3 | 33.5-33.8 | 25.9-26.0 | 36.6-36.7 | 36.5 | 36.0-36.2 |
     | −24 dB | 38.1 | 34.6-34.8 | 26.0-26.4 | 38.6-38.7 | 38.4 | 37.9-38.0 |
     | −10 dB | 41.1-41.2 | 35.7-36.0 | 25.9-26.2 | 42.2 | 41.6-41.7 | 40.6-40.9 |
     | 0 dB | 41.3-41.4 | 35.7-36.0 | 26.4-26.5 | 42.3-42.4 | 41.8-41.9 | 40.9-41.0 |
     | +10 dB | 41.2-41.4 | 35.8-36.1 | 26.1-26.5 | 42.3-42.4 | 41.8-41.9 | 40.7-40.9 |

     - **Mínimo por trama** en todo el barrido: **25.1 dB** (Cliente, ε 0.5). Con ε ≤ 0.25 el mínimo es **32.9 dB**.
     - **Contra la media simple de la v7** en sus casos validados (CFO de la SI 3 Hz, ε 0.12): el Cliente a −10 / 0 dB da 41.1 / 41.3 dB, contra 40.6 / 41.3 con la media (`ESQ/logs9/ref_media_*`; verificador 40.8 / 41.2). A ε 0.25 da 33.5 contra 26.7. El estimador nuevo nunca queda debajo de la media, porque con ω exacto la media rotada es la media simple sin el error de rotación.
     - **Contra la pendiente de la v8** en los casos del verificador: Cliente −10 dB / 3 Hz, 22.2 → 41.1; ε 0.25, 21.2 → 33.5; ε 0.5, 13.6 → 25.9; −10 dB, ε 0.25, 30 Hz, 13.7 → 35.8. Gateway −10 dB, 31.3 → 42.2.
     - **DC estático del RX de −20 dB** (`ESQ/logs9/dcrx_*`): Cliente 33.5-36.3 dB y Gateway 36.5-36.7 dB (ε 0.12 / 0.25, 3 y 100 Hz). Sin restar b (variante `cpe`), el Cliente cae a 23.8 dB a 30 Hz / ε 0.25. Con la media simple y ese DC, el Cliente a 100 Hz / ε 0.25 da **0/600** (`dcrxmedia_*`). Por eso b se resta.
     - **Combinado** (PN 1°, CFO de la SI 100 Hz, ε 0.25, hueco de 132 tramas; `ESQ/logs9/combo_*`): Cliente 1950/1950, 28.0 dB; Gateway 1950/1950, 29.0 dB (pendiente v8, verificador: 21.4 / 27.6).
     - **Fase HD de arranque** (modelo fiel, tono restado y re-estimado cada ciclo; `ESQ/logs9/hd1200_*`, `hd_*`): con CFO de la SI 3 Hz, **1200/1200** en los cuatro puntos. Gateway −24 / −27: 38.1 / 36.2 dB; Cliente: 34.9 / 33.9 dB. Con 30 Hz y 600 palabras: Gateway 38.0 / 36.3 y Cliente 34.8 / 34.0 dB (v8 con pendiente: Cliente 30.9 / 30.8).
     - Corrección de la v8: la frase "a 3 Hz cuesta ~1 dB en el Cliente frente a la media simple" valía solo a SIR_in −27 dB y ε 0.12. A SIR_in −10 dB la pendiente costaba 18.6 dB, y a ε 0.25 5.5 dB. Se retira junto con el estimador.
     - [S] El estimador supone que la fuga del TX gira con el mismo CFO que la SI. Es así por construcción: las dos atraviesan el LO de TX y el de RX. MT-11 mide ese CFO y MT-09 el DC estático (§14).
   - **(v8) Fondo de escala del ADC fijo.** El simulador de la v6/v7 fijaba el fondo de escala del ADC con el RMS de **toda la corrida**: con un hueco propio largo el RMS baja, el fondo de escala también, y las tramas FD con SI recortan. El verificador lo vio en el transitorio de arranque: las tramas FD anteriores al hueco bajaban de 14.3 a 10.1 dB y aparecían fallos (`verif8/logs/arranque_cli_-27_dc.txt`: 794/800). En hardware la ganancia RX es fija y el AGC está apagado (§14, MT-21), así que el fondo de escala es fijo. Ahora el simulador lo fija con la potencia del punto de operación FD (SI + deseado + ruido) [`ESQ/sim_fd6.py`, `ADC_FIJO = True`]. Con eso:
     - Las tramas FD antes de un hueco que empieza en la trama 30 vuelven a **14.1-14.6 dB**, con 800/800 en los dos lados a −27 (`ESQ/logs8/arranque_*_-27_pend.txt`).
     - El control FD sin huecos no cambia: 600/600, 14.3 dB en los dos lados a −27, Δ 0, CFO 0.12 (`ESQ/logs8/ctl_*_0_0.12_-27_adcfijo.txt`; v6: 14.3 dB).
   - **Con la regla R7-2 el hueco largo solo ocurre con el enlace caído** o en la regla de respaldo (R8-3) con DL perdidos. En los dos casos la red mantiene el control.
   - **Fase HD de arranque (R7-4).** Secuencia de arranque: (1) TX habilitado; (2) el enlace corre en **HD** (misma trama, 4a-3) mientras se estiman Ĥ_SI y el tono con M = 20 slots propios (en HD el RX también captura durante el slot propio, sin deseado), ≈ 86 ms; **en los slots RX de esta fase el tono propio se resta**, y se **re-estima cada ciclo** con el slot propio de ese ciclo (Ĥ_SI acumula los M slots; la CPE y el tono se actualizan con el último), con la red del bin DC (**(v9)** con el estimador de R9-1) en cada slot RX; (3) recién entonces se habilita FD, en el modo de SIC "CPE por símbolo"; **(§30-8)** la primera elección de modo por SINR medido (R16-14) se hace en la primera VS1. Parada: se vuelve a HD y después se deshabilita el TX. Cualquier deshabilitación del TX (o cambio de ganancia TX o del LO) invalida Ĥ_SI y el tono: se repite la secuencia de arranque. **(v15, R15-2 y R15-6)** Salvo el silencio planificado de la VS1: **(v16, R16-1 y R16-2)** Ĥ_SI se re-estima con la ventana creciente de 1 a 20 tramas propias con señal desde T_on, sin pasar por HD. **Control de profundidad:** el residuo en los pilotos del deseado, promediado en las tramas propias 20 a 23 desde T_on, se compara con la media de las 10 tramas anteriores al silencio, en el mismo modo de SIC y con la misma ganancia de RX. Si lo supera en **más de 3 dB**, se repite la secuencia de arranque (HD, M = 20). **(§30-2) Antes de volver a FD se reevalúa el gate de §9.6** con el SIR_in medido en esa fase HD (P_SI en los slots propios, P_deseada en los slots RX, misma ganancia de RX). Si cumple, vuelve a FD con el MCS que admite el gate y la referencia del control se toma de nuevo; si no cumple, **se queda en HD** hasta la próxima secuencia de arranque (salto o reconexión). Si entre las dos medidas cambió el modo de SIC, la ganancia de RX o la potencia del otro nodo, la comparación no vale: se omite y se guarda una referencia nueva.
   - **(v8, M3) Evidencia de la fase HD con un modelo fiel.** El modelo `hd` de la v7 solapaba el deseado con el slot propio (era FD en las tramas pares) y usaba el ADC con fondo de escala por RMS global: medía una SI que en HD no existe, y con 1200 palabras el verificador vio fallos de ~0.1-0.2 % (`verif8/logs/hdN_*`). El modelo nuevo (`hdfiel`) es el ciclo HD real: geometría `hd` (el slot UL empieza en la trama, como en HD), propio y deseado en tramas alternas sin solape, M = 40 tramas (20 slots propios), ADC fijo. El control se mide en los slots RX (sin señal propia, solo con el tono propio) [V `ESQ/hueco8p.py <lado> hdfiel <SIR> <modo> <n> [<Hz> 20 pend]`, `ESQ/logs8/hdfiel_*.txt`, CFO del deseado 0.12]:

     | Lado | SIR_in | Sin restar el tono | Restado, CPE del slot propio anterior | Restado + red con pendiente, CFO SI 3 Hz | Restado + red con pendiente, CFO SI 30 Hz |
     |---|---|---|---|---|---|
     | Gateway | −24 | 300/300, 11.7 dB | 600/600, 37.3 dB | **1200/1200, 36.8 dB** | 600/600, 36.8 dB |
     | Gateway | −27 | 300/300, 8.7 dB | 600/600, 35.2 dB | **1200/1200, 35.5 dB** | 600/600, 35.5 dB |
     | Cliente | −24 | 300/300, 2.6 dB | 600/600, 32.8 dB | **1200/1200, 30.9 dB** | 600/600, 30.9 dB |
     | Cliente | −27 | **1/300, −0.4 dB** | 600/600, 30.3 dB | **1200/1200, 30.8 dB** | 600/600, 30.7 dB |

     Con la media simple (v7) y 1200 palabras: Gateway 1200/1200 (37.8 / 35.9 dB) y Cliente 1200/1200 (34.0 / 32.5 dB) (`hdfiel_*_dc.txt`).
     - Sin restar el tono el control DL del Cliente no sirve (2.6 dB a −24, 1/300 a −27): R7-4 es necesaria. Restado, el slot RX de HD queda ~30-38 dB, porque en HD no hay SI de datos en el slot RX.
     - **Criterio, fijado con este resultado** (criterio 12): con el modelo fiel y el tono restado con la red del bin DC (**(v9)** R9-1), **0 fallos en ≥ 1200 palabras** por lado y por SIR_in (−24 y −27 dB), con CFO de la SI de 3 y 30 Hz (este último con ≥ 600). 0 en 1200 da ≥ 99.75 % con 95 % de confianza (Clopper-Pearson), y el SINR de control observado (≥ 29.9 dB) está ~20 dB sobre la zona donde aparecen fallos (§9.5: fallos esporádicos desde ~11 dB), así que la cota es alcanzable con margen y no depende de la semilla.
   - **Por qué no se deshabilita en las tramas omitidas (sensibilidad, ronda 6).** Si el TX se deshabilitara en el hueco de la VS1, la reconstrucción del tono tendría que cortarse en el mismo instante. El verificador midió, con CP 1/8, que un corte adelantado 64 muestras deja al Cliente en 312/320 palabras, y que no cortar deja 286/320 (`/tmp/claude-1000/s/890697729072/scratchpad/verif6/hc_-64.txt`, `h_cli_sc.txt`; el Gateway en `hg_*` y `h_gw_*`). Con CP 1/4 lo repetí [V `ESQ/borde6.py`, `ESQ/logs6/borde_*_deshab*.txt`, 320 palabras, SIR_in −27, CFO 0.12]:

     | Caso (tramas propias 30-33) | Gateway | Cliente |
     |---|---|---|
     | TX deshabilitado, corte exacto | 320/320 | 320/320 |
     | TX deshabilitado, corte 64 muestras antes | 320/320 | **315/320** (fallos en las tramas 30 y 34) |
     | TX deshabilitado, sin corte | 320/320 (control en el hueco 8.7 dB) | **286/320** (control en el hueco −0.5 dB) |
     | TX habilitado sin tramas, CPE congelada (v6) | 320/320 | 320/320 |
     | **TX habilitado sin tramas, red del bin DC (v7)** [`ESQ/logs7/borde_*_ceros_dc.txt`] | **320/320** | **320/320** |

     El Cliente es el más sensible porque su control DL está junto al DC (#255 y #257 son vecinos del #256), donde cae el tono mal restado. La regla elimina esa dependencia de un corte sincronizado a la muestra.
   - El error de la v4 que se corrigió en la v5 (B1) era esta misma omisión, pero en el simulador (§9.5).

**Profundidad** (deseado en SIR_in −40, sin ruido, CFO 0.12 subportadoras, M = 20, todos los bins) [V `ESQ/prof6.py`, `ESQ/logs6/prof_*.txt`]:

| Δ (muestras) | Datos (Gateway / Cliente) | Bins de control (Gateway / Cliente) |
|---|---|---|
| −120 | 39.3 / 39.3 dB | 25.5 / 26.3 dB |
| −64 | 39.3 / 39.3 dB | 27.5 / 24.6 dB |
| 0 | 39.3 / 39.3 dB | 29.0 / 24.7 dB |
| +4 | 39.3 / 39.3 dB | 29.0 / 24.8 dB |

- La profundidad es plana en Δ porque la SIC se hace en el tiempo.
- En los bins de control la profundidad es menor (24.6-29.0 dB) por el tono y la imagen; el control igual tiene 3 dB más de potencia y su propio piso medido (§9.5).
- **La profundidad de ~39.3 dB es un supuesto del modelo** (EVM TX propia de −40 dB, típica de la hoja). Se mide en banco (MT-21 y MT-31) [S].

### 9.4 Modelo de SINR del deseado

> Con la SIC activa: 1/SINR = 1/SNR + 1/E(modo, M) + 10^(−(SIR_in + G)/10).
>
> Con la SIC apagada: 1/SINR = 1/SNR + 10^(−SIR_in/10).

| Término | Qué es | Valor |
|---|---|---|
| SNR | SNR medido del deseado con la otra dirección apagada (incluye la EVM del deseado y el piso del hardware) | — |
| E | **Ruido de estimación de la SIC** (Ĥ_SI, CPE y tono estimados con el deseado actuando como ruido). Es del algoritmo, **no del hardware**. **[S]** como cifra de banco, a medir en MT-21 | Ajustado con CP 1/4 en la región de CPE por símbolo: **39.5 / 39.7 / 39.8 dB** (Gateway SNR 39 / Gateway SNR 60 / Cliente SNR 39) [V `ESQ/gate_v6.py`, `ESQ/logs6/gate_ajuste.txt`]. **El gate (§9.6) sigue usando E = 34.5 dB**, 5 dB por debajo del ajuste: margen elegido (criterio de robustez), porque E depende de PN, ADC e imagen reales |
| G | Profundidad de SIC | 39.3 dB [V del modelo, §9.3; S como cifra de banco] |

Contraste (Gateway, M = 20, Δ 0, CFO 0.12, 3 corridas por punto) [V `ESQ/logs6/sirhi_gw_39.txt`, `sirhi_gw_60.txt`; Cliente en `sirhi_cli_39.txt`]:

| SIR_in | ρ | Modo | SNR 39: con / sin SIC | SNR 60: con / sin SIC | Cliente, SNR 39: con / sin SIC |
|---|---|---|---|---|---|
| +40 | 2.8 | apagada | 36.7 / 36.7 | 39.9 / 39.9 | 36.6 / 36.6 |
| +30 | 10.8 | CPE por trama | 36.0 / 29.6 | 38.6 / 30.0 | 33.7 / 29.5 |
| +20 | 20.3 | CPE por trama | 36.0 / 20.0 | 38.7 / 20.0 | 35.7 / 20.0 |
| +10 | 30.1 | CPE por símbolo | 34.9 / 10.0 | 36.8 / 10.0 | 35.0 / 10.0 |
| 0 | 39.9 | CPE por símbolo | 33.3 / 0.0 | 34.5 / 0.0 | 33.3 / 0.0 |
| −10 | 48.2 | CPE por símbolo | 28.2 / −10.0 | 28.5 / −10.0 | 28.0 / −10.0 |
| −20 | 51.9 | CPE por símbolo | 19.1 / −20.0 | 19.1 / −20.0 | 19.0 / −20.0 |
| −30 | 52.6 | CPE por símbolo | 9.1 / −30.0 | 9.1 / −30.0 | 9.1 / −30.0 |
| −40 | 52.6 | CPE por símbolo | −0.9 / −40.0 | −0.9 / −40.0 | −0.8 / −40.0 |

- En todo el barrido, SINR(con SIC) ≥ SINR(sin SIC), con margen de 0 dB en +40 (SIC apagada).
- Con E = 39.5 y G = 39.3, el modelo reproduce la región de CPE por símbolo dentro de 0.4 dB (`ESQ/logs6/gate_ajuste.txt`).
- **Salvaguarda (v16, R16-12):** es la misma elección de modo de §9.3, paso 2: en cada VS1 se comparan los dos modos sobre las mismas muestras. No hay un umbral aparte. La v15 tenía acá uno de 0.5 dB, incompatible con la histéresis: con 2 dB, el modo en uso puede estar hasta 2 dB por debajo del otro sin que cambie.

### 9.5 Control in-band en FD

Formatos y métricas:

- Formato C (UL, decodificado en el Gateway) y Formato B (DL, decodificado en el Cliente), con CRC y SNR 39.
- |CFO| ≤ 0.12 subportadoras: ±1 ppm por nodo da 0.116 subportadoras a 695 MHz.
- Esquinas de Δ: **{−120, 0, +4}**. Con CP 1/4 la ventana deseada empieza 124 muestras dentro del CP; la SI propia (canal de 4 muestras) sigue siendo cíclica en la ventana para Δ ∈ [−120, +4] (con CP 1/8 era [−56, +4]).
- **0 fallos en ≥ 299 palabras** da ≥ 99 % con 95 % de confianza (Clopper-Pearson); 0 en 600 da ≥ 99.5 %.
- En ninguna corrida de esta sección hubo palabras aceptadas falsas (CRC correcto y contenido distinto): 0 en todas (campo `falsas` de los logs).

**Sin SIC** (320 palabras por punto) [V `ESQ/ctl6.py`, `ESQ/logs6/nosic_*.txt`]:

| Lado | Δ | CFO | SIR_in | Correctas | SINR de control |
|---|---|---|---|---|---|
| Gateway | −120 | 0 | −5 | 320/320 | 35.4 dB |
| Gateway | −120 | 0.12 | −5 | 320/320 | 10.8 dB |
| Gateway | +4 | 0 | −5 | 320/320 | 35.4 dB |
| Gateway | +4 | 0.12 | −5 | 320/320 | 7.9 dB |
| Gateway | 0 | 0.12 | −5 | 320/320 | 7.7 dB |
| Gateway | 0 | 0.12 | −10 | 138/320 | 2.7 dB |
| Gateway | +16 | 0.08 | −10 | 88/320 | 1.8 dB |
| Cliente | −120 | 0 | −5 | 320/320 | 35.4 dB |
| Cliente | −120 | 0.12 | −5 | 320/320 | 10.6 dB |
| Cliente | +4 | 0 | −5 | 320/320 | 35.5 dB |
| Cliente | +4 | 0.12 | −5 | 320/320 | 11.9 dB |
| Cliente | 0 | 0.12 | −5 | 320/320 | 12.1 dB |
| Cliente | 0 | 0.12 | −10 | 319/320 | 7.1 dB |
| Cliente | +16 | 0.08 | −10 | 256/320 | 5.1 dB |

- Con CFO 0 los bins de control propios son nulos exactos en la ventana deseada (35 dB); con CFO 0.12 la desrotación del deseado reparte la SI de los bins vecinos sobre el control. El control DL (Cliente) aísla mejor: #255 y #257 tienen vecino nulo (el DC).
- Gate del control sin SIC (canal de rescate): SIR_in ≥ −4 dB, 1 dB sobre el punto de −5 dB verificado (§9.6).
- Con Δ = +16 (ventana fuera del CP) el control cae; el TA (§9.7) debe mantener Δ ∈ [−120, +4].

**Con SIC**: M = 20, todos los bins, SIC adaptativa, tono de 2 componentes reconstruido en todo el intervalo, TX propio extendido una trama (M5); **600 palabras por punto, todas corridas con CP 1/4** [V `ESQ/ctl6.py`, `ESQ/logs6/ctl_<lado>_<Δ>_<CFO>_<SIR>.txt`]:

| Lado | SIR_in | CFO | Δ = −120 | Δ = 0 | Δ = +4 | SINR de control |
|---|---|---|---|---|---|---|
| Gateway | −24 | 0.12 | 600/600 | 600/600 | 600/600 | 17.2-17.3 dB |
| Gateway | −24 | 0 | 600/600 | 600/600 | 600/600 | 17.3-17.4 dB |
| Cliente | −24 | 0.12 | 600/600 | 600/600 | 600/600 | 17.2-17.3 dB |
| Cliente | −24 | 0 | 600/600 | 600/600 | 600/600 | 17.2-17.4 dB |
| Gateway | −27 | 0.12 | 600/600 | 600/600 | 600/600 | 14.3-14.4 dB |
| Gateway | −27 | 0 | 600/600 | 600/600 | 600/600 | 14.3-14.4 dB |
| Cliente | −27 | 0.12 | 600/600 | 600/600 | 600/600 | 14.3 dB |
| Cliente | −27 | 0 | 600/600 | 600/600 | 600/600 | 14.3 dB |
| Gateway | −30 | 0.12 | 600/600 | 600/600 | 600/600 | 11.3-11.4 dB |
| Cliente | −30 | 0.12 | **599/600** | 600/600 | **599/600** | 11.3 dB |
| Gateway / Cliente | −30 | 0 | | 600/600 / 600/600 | | 11.3 dB |
| Gateway | −33 | 0.12 | 597/600 | 596/600 | 597/600 | 8.3 dB |
| Cliente | −33 | 0.12 | 600/600 | 597/600 | 596/600 | 8.3 dB |
| Gateway / Cliente | −33 | 0 | | 595/600 / 598/600 | | 8.3 dB |

**Piso medido del control con SIC: −27 dB** (igual que en la v5 con CP 1/8). Es 0 fallos en 600 en todas las esquinas, los dos lados y CFO 0 / 0.12. En −30 dB aparecen fallos esporádicos (Cliente, Δ −120 y +4) y en −33 dB fallan casi todas las esquinas de los dos lados. Los fallos se reparten entre tramas (`tramas_fallidas` de los logs): no hay efecto de borde.

**Gate de control elegido: −24 dB**, es decir, **3 dB de margen elegido** sobre el piso medido, no un límite medido. Cubre la diferencia entre E y G del modelo y los del hardware (§9.4, [S]) y el hecho de que 600 palabras solo demuestran ≥ 99.5 %.

**Qué pasaba en la v4 (B1, corregido en la v5).** Los errores del Cliente con CFO 0.12 en −27 dB **los causaba un defecto del simulador**: la fuga de portadora y la EVM se generaban en todo el intervalo, pero la SI y el tono solo se reconstruían para f < F, y la última trama deseada se extendía más allá de F·P_S. **La causa era el defecto; la cercanía al DC explica por qué solo lo sufría el Cliente:** la fuga sin restar cae en el bin DC y, con CFO 0.12, la desrotación del deseado la reparte sobre #255/#257, que son los vecinos del DC en el control DL; el control UL (#252/#253/#259) está más lejos. Con el defecto corregido (v5) y con la extensión del TX propio (M5, v6), los dos lados dan el mismo SINR de control. La misma asimetría reaparece si hay un residuo de DC que el modelo de tono no resta: con un DC estático de −20 dB y tono de una componente, **el Cliente pierde 1.5 dB y el Gateway 0.2-0.3 dB** (verificador con CP 1/8: 11.5 → 10.0 frente a 11.6 → 11.4, `verif6/t_*_base.txt` y `t_*_dc_base.txt`; mío con CP 1/4: 11.3 → 9.8 frente a 11.3 → 11.0, tabla siguiente).

**Variantes del tono** (CFO 0.12, SIR_in −30, 120 palabras por lado) [V `ESQ/tono6.py`, `ESQ/logs6/tono_*.txt`]:

| Variante | Gateway | Cliente |
|---|---|---|
| 1 componente | 120/120, 11.3 dB | 120/120, 11.3 dB |
| 2 componentes (la propuesta) | 120/120, 11.3 dB | 120/120, 11.4 dB |
| Tono estimado en una trama sin deseado | 120/120, 11.3 dB | 120/120, 11.3 dB |
| DC estático de −20 dB, 1 componente | 120/120, 11.0 dB | 120/120, **9.8 dB** |
| DC estático de −20 dB, 2 componentes | 119/120, 11.3 dB | 120/120, 11.2 dB |

El fallo del Gateway con DC y 2 componentes es uno en 120 a SIR_in −30, 3 dB por debajo del piso medido; se reporta, no cambia la elección. El modelo de 2 componentes solo importa si existe un DC estático del lado RX, y se mantiene porque en hardware ese DC depende del estado del seguimiento de DC del AD9361 (MT-09).

**Bordes de la VS1 con el TX habilitado en ceros** (TX propio en ceros en las tramas 30-33 de 60, deseado transmitiendo, SIR_in −27, CFO 0.12, 320 palabras) [V `ESQ/borde6.py`, `ESQ/logs6/borde_*_no.txt`, `borde_*_ceros.txt`]:

| Lado | Sin hueco | Con hueco en ceros | SINR de datos, trama más afectada / tramas lejanas |
|---|---|---|---|
| Gateway | 320/320, control 14.1-14.6 dB | 320/320 | 12.1 / 12.2 dB (las tramas del hueco suben a 34 dB: no hay SI) |
| Cliente | 320/320, control 14.2-14.7 dB | 320/320 | 12.4 / 12.4 dB |

La reconstrucción del tono en el hueco, con la última CPE, no degrada ninguna trama vecina: la peor trama queda a 0.1 dB de las lejanas. **(v7)** Con la red de seguridad (tono seguido por el bin DC desde la primera trama del hueco, §9.3 paso 5) el hueco de 4 tramas da lo mismo: 320/320 en los dos lados, peor trama de datos 12.1 dB (Gateway, lejanas 12.25) y 12.3 dB (Cliente, lejanas 12.37) [V `ESQ/borde6.py <lado> ceros_dc`, `ESQ/logs7/borde_*_ceros_dc.txt`]. Este caso (4 tramas) era seguro también sin la red; lo que la v6 no cubría eran los huecos largos (§9.3 paso 5).

### 9.6 Gate de FD

**Medición de SIR_in** (P_deseada − P_SI en el puerto RX):

- Ganancias TX/RX con MT-05.
- Aislamiento intra-placa I con MT-11.
- Verificación directa en MT-21, que debe incluir #252/#253/#259.
- Con ganancias TX iguales en los dos nodos: SIR_in = I − A, con A = atenuación del cable (≈ 19-20 dB).

**SNR**: el medido con la otra dirección apagada (MT-17).

**Pisos** [C `ESQ/gate_v6.py`, `ESQ/logs6/gate_ajuste.txt`], con el modelo §9.4 (E = 34.5 dB, conservador; G = 39.3 dB) y el gate de control de §9.5 (−24 dB: piso medido de −27 dB más 3 dB de margen elegido):

| MCS | Piso de datos, SNR 39 | Piso de datos, SNR 28.07 | Gate efectivo = max(datos, −24), SNR 39 | Aislamiento mínimo con A = 20 dB: I ≥ A + gate |
|---|---|---|---|---|
| 0 | −35.0 | −35.0 | −24 | −4.0 dB |
| 1 | −32.0 | −32.0 | −24 | −4.0 dB |
| 2 | −29.4 | −29.3 | −24 | −4.0 dB |
| 3 | −26.4 | −26.2 | −24 | −4.0 dB |
| 4 | −23.0 | −22.7 | −23.0 | −3.0 dB |
| 5 | −18.7 | −17.9 | −18.7 | +1.3 dB |
| 6 | −17.2 | −16.0 | −17.2 | +2.8 dB |
| 7 | −15.8 | −14.0 | −15.8 | +4.2 dB |
| 8 | −11.1 | +1.6 | −11.1 | +8.9 dB |
| 9 | −8.8 | no alcanzable (techo con SIC: 27.2 dB) | −8.8 | +11.2 dB |

- El piso de datos exige SINR_modelo − 3 dB ≥ umbral_sel(m).
- El gate de control (−24 dB) domina para MCS0-3. Sin él, el gate admitiría MCS0 hasta −35.0 dB, por debajo del piso medido del control.
- Con el piso medido en vez del margen (−27 dB), MCS0-2 quedarían en I ≥ −7.0 dB y MCS3 en **I ≥ −6.4 dB**, porque ahí domina su piso de datos (−26.4 dB) (`ESQ/logs6/gate_ctl27.txt`).
- Respecto de la v5 las cotas suben 0.4 dB (G pasó de 39.7 a 39.3 dB con la trama de CP 1/4).
- **Canal de rescate sin SIC:** SIR_in ≥ −4 dB, o sea I ≥ A − 4 = 16 dB. Si no se cumple, FD solo con la SIC verificada en cada VS1: **(v16, R16-12)** modo "CPE por símbolo con rampa" elegido por SINR medido (R15-3, R16-14) y control de profundidad sin disparo (R16-1). Ya no se usa ρ.
- Las cotas negativas de I (MCS0-4) se cumplen con cualquier aislamiento físico, porque I ≥ 0 dB siempre.
- Con A = 20 dB, el límite real en MCS bajos pasa a ser la saturación del RX por la SI (MT-05; límite de +2.5 dBm en el puerto, `ESQUEMA_POR_CABLE` §5). Esto reemplaza al criterio 0 de 4a-4 (§0.3).

### 9.7 Timing advance y deriva

TA = Δ_loop + 2·τ_cable − τ_SI.

- Δ_loop es el desfase entre los timestamps TX y RX del propio bladeRF en loopback. Agregarlo a MT-14(b).
- Objetivo: Δ ∈ [−120, +4] (§9.5), apuntando al centro con margen de ±16 muestras.
- Deriva entre nodos (§1.2): ≈ 0.053 muestras por ciclo con ±1 ppm por nodo. El Cliente toma su tiempo TX del preámbulo DL recibido en cada trama (o de la referencia común de MT-16), así que Δ no deriva más de una fracción de muestra entre correcciones.

---
## 10. Bug de `decode_ccsds_27_fb`: texto propuesto (no aplicado)

**Hecho** [V por la revisión]:

- El bloque falla de forma **permanente** a partir de **2²³ = 8 388 608 símbolos blandos** acumulados en la misma instancia, hasta que se recrea el `top_block`.
- Causa probable: desborde de la métrica int32.
- Mis corridas: primer frame erróneo en ~8.52 M símbolos con ruido y ~9.41 M sin ruido (`ESQ/bug_ccsds2.py`). La nueva Prueba 05 debe cruzar 2²³ con y sin ruido.

Equivalencias [C]:

- 2²³ símbolos ≈ 350 frames de 1500 B a tasa 1/2.
- En tiempo, al MCS0 (CP 1/4, la única numerología): **≈ 5.1 s en HD** (un slot por ciclo y por dirección) y **≈ 2.5 s en FD** (dos tramas por ciclo y por dirección; 2²³ / 7150 ≈ 1173 slots × 2.153 ms = 2.53 s). MCS0 todavía **no existe en el repo**; hoy la Prueba 05 usa BPSK 1/2 sin la trama de slot.

**Regla de doc canónico.** Las cifras del bug viven **solo** en el README de la Prueba 05; (b) y (c) enlazan.

**(a) `TRANSMISION/pruebas/fase1_unitarias/prueba05_fec_roundtrip/README.md`**, nueva subsección después de "Arnés de pruebas: `top_block` persistente":

> ### Límite de 2²³ símbolos de `decode_ccsds_27_fb` (hallazgo 13/12/2026)
> El bloque falla de forma permanente a partir de 2²³ = 8 388 608 símbolos blandos acumulados en la
> misma instancia (≈ 350 frames de 1500 B a tasa 1/2; ≈ 5.1 s de una dirección en TDD al MCS0, ≈ 2.5 s
> en el full-duplex del banco), probablemente por desborde de la métrica
> int32; solo se recupera recreando el `top_block`. El arnés persistente de esta prueba no cruza ese
> umbral (por eso la prueba pasó), pero un flowgraph en streaming sí. Además decodifica a ~6 Mbit/s
> (insuficiente para MCS ≥ 7) y su peor desempeño en tasa 3/4 se atribuye probablemente a su retención
> fija de 32 bits. Reemplazo: `fec.cc_decoder` (mismo código K=7 133/171, CC_TERMINATED, polys
> [109, 79] en la convención de GR, ~100 Mbit/s en el i7 de desarrollo).

Y en "Patrón elegido" (línea 168), el patrón pasa de (1,1,1,0,1,0) a **(1,1,1,0,0,1)** (802.11, dfree 5 contra 4; +0.45-0.50 dB), y se agregan 2/3 (1,1,1,0) y 5/6 (1,1,1,0,0,1,1,0,0,1).

**(b) `TRANSMISION/pruebas/README.md`**, nota en la fila de la Prueba 5:

> "Aprobada con el arnés persistente. `decode_ccsds_27_fb` tiene un límite por instancia que impide
> usarlo en streaming; ver el README de la prueba. Migrar a `fec.cc_decoder` antes de cualquier
> flowgraph de streaming."

**(c) `claudedocs/riesgos_arquitectura_transmision.md`, Problema 3**, párrafo final:

> **Implementación (13/12/2026).** La decisión de código (convolucional K=7) se mantiene. Cambian
> tres cosas de implementación: el decodificador pasa de `decode_ccsds_27_fb` a `fec.cc_decoder` (el
> primero tiene un límite de símbolos por instancia y no alcanza la velocidad de los MCS altos; detalle
> en el README de la Prueba 05); el patrón de perforado 3/4 pasa al de 802.11 (1,1,1,0,0,1); y se
> agregan las tasas 2/3 y 5/6 para la tabla MCS 0-9 (`arquitectura_enlace_datos.md` §4.1).

---

## 11. Coherencia con los tiempos en ciclos [C]

`CICLO_TDD_MS` = 26460 / 6144 = **4.306640625 ms**, el mismo en campo, 4a-3 y 4a-4 (en FD, 1 ciclo = 2 tramas).

| Elemento | Valor |
|---|---|
| t_hop máximo (255 ciclos) | 1.098 s |
| A × 20 | 86.13 ms |
| D1 × 4 | 17.23 ms |
| Timeout de 12 ciclos | 51.68 ms |
| VIDA del `ConfirmadorControl` (64 ciclos) | 275.6 ms |
| VS1 cada 35 ciclos | 150.7 ms (en FD, 4 tramas = 2 ciclos) |
| Vida HARQ (**(v9)** 19 ciclos, §6.4) | 81.8 ms (v6-v8: 15 ciclos, 64.6 ms) |
| Evacuación ~250 ms | ~58 ciclos |

- **(v16, R16-12)** El Targeted Rendezvous cambia: tres fases, recorrido común y lista fija de respaldo (§9.2 (d)). La D0 y el Formato C no cambian (el Formato C cambia solo la definición del SNR).
- El `PlanificadorControl` salta los 2 ciclos de la VS1 FD.
- **(v7)** Timeout de enlace caído en FD: 12 ciclos = **24 tramas** sin DL válido fuera de VS1/VS2 (§9.2).
- La Prueba 16 no cambia de numerología (sigue en 20 símbolos con CP 1/4); cambia la rejilla (§12.3).

---

## 12. Formatos in-band y lista de migración

La cabecera PHY v2 (§4) y la MAC v2 (§5) ya son incompatibles con v1. **La migración es conjunta**: PHY, MAC, rejilla de control (D-A) y Formatos B/D1 cambian juntos, y no se garantiza que un nodo viejo y uno nuevo convivan. Los layouts siguientes minimizan el movimiento de bits, pero eso **no** es una garantía de compatibilidad.

### 12.1 Formato B (Flag 01)

**Hoy** (`SDR/inband_control.py:103-104`, README §7.2):

| Bits | Campo |
|---|---|
| 0-1 | flag |
| 2-3 | rank |
| 4-9 | channel |
| 10-11 | Mod_Scheme (0 BPSK, 1 QPSK, 2 16QAM; 3 reservado; sin tasa) |
| 12 | Power |
| 13 | Quiet |
| 14-15 | reservados |

**Propuesta:** ningún bit se mueve. Los bits 10-11 pasan a `mcs_ini`:

| mcs_ini | MCS |
|---|---|
| 0 | MCS0 (BPSK 1/2) |
| 1 | MCS1 (QPSK 1/2) |
| 2 | MCS3 (16QAM 1/2) |
| 3 | MCS4 (16QAM 3/4) |

- Arranque conservador en el canal de respaldo; después sube la OLLA.
- **No es compatible, y el mecanismo es semántico, no un rechazo:**
  - El RX viejo (Cliente: `campos()` y `ConfirmadorControl`) **no rechaza** `mod` = 3: lo decodifica, lo confirma y lo entrega a la capa superior como un valor fuera de su tabla (0 BPSK, 1 QPSK, 2 16QAM). Qué hace con él no está definido.
  - Los valores 0-2 llegan como la modulación de hoy, pero sin la tasa 1/2 que ahora implican.
  - `actualizar_respaldo` (`:434-435`, valida mod en 0-2) está en el `PlanificadorControl`, del lado **TX (Gateway)**: un Gateway viejo no puede **emitir** `mcs_ini` = 3, pero eso no protege al Cliente.
  - Conclusión: la migración es conjunta (§12, encabezado).

### 12.2 Formato D1 (Flag 11, subtipo 01)

**Hoy:**

| Bits | Campo |
|---|---|
| 4-5 | mod |
| 6 | tasa_34 |
| 7-11 | atenuación |
| 12-15 | reservados |

**Propuesta:**

| Bits | Campo |
|---|---|
| 4-6 | reservados (el TX los pone en 0; **el RX nuevo los ignora**, no exige 0) |
| 7-11 | atenuación (sin cambio) |
| 12-15 | MCS |

Un RX nuevo que reciba MCS 10-15 en D1 descarta la palabra después de la confirmación, sin aplicar ni la atenuación ni el MCS, y la cuenta como `d1_invalido`.

### 12.3 Archivos y pruebas a migrar (lista exacta)

**D-A: control UL en #252/#253/#259 (decisión 1 de la ronda 6).** Cambios exactos:

| Archivo | Dónde | Cambio |
|---|---|---|
| `CLAUDE.md` | Línea 11 ("Channel-hop signaling is in-band only (OFDM subcarriers #254/255/257 of the data channel itself; #256 is DC and stays null)") | "…in-band only: downlink control on OFDM subcarriers #254/#255/#257 and uplink control on #252/#253/#259 of the data channel itself, each direction nulling the other's set (common grid, same frame in field and bench); #256 is DC and stays null…" |
| `CLAUDE.md` | Fila TRANSMISION de la tabla de estado (línea 24: "DC = #256 nulo, control en #254/#255/#257 a +3 dB") | "DC = #256 nulo; control DL en #254/#255/#257 y UL en #252/#253/#259, a +3 dB, rejilla común (pool 454)" |
| `.claude/agents/tvws-transmision-proposer.md` | Línea 32 (regla de dominio) | Misma redacción que `CLAUDE.md`: DL #254/255/257, UL #252/253/259, #256 = DC nulo. (Archivo de configuración de agentes: lo edita una persona, no un agente.) |
| `README.md` | Línea 65 (diagrama, "Subportadoras OFDM #254–257") | "Subportadoras OFDM #252–259 (DL #254/255/257, UL #252/253/259)" |
| `README.md` | Línea 136 (§2, capa de control: "sobre las subportadoras OFDM #254, #255 y #257") | "DL en #254/#255/#257 y UL en #252/#253/#259; cada dirección deja nulo el conjunto de la otra" |
| `README.md` | Línea 196 (tabla de canales, "Subportadoras OFDM #254–257") | "#254/#255/#257 (DL) y #252/#253/#259 (UL)" |
| `README.md` | §5.1, línea 302-305: "Subportadoras de datos 399 / 400" y "Subportadoras de control 3 útiles (#254, #255, #257)" | "397 (offsets 0-5) / 398 (offsets 6-7), pool de 454" y "3 por dirección: DL #254/#255/#257, UL #252/#253/#259, a +3 dB; el conjunto de la otra dirección va nulo; #256 = DC, nulo" |
| `README.md` | §5.2, líneas 314-331 (mapa del vector IFFT y convención de índices) | Mapa con #252/#253/#259 (UL) y #254/#255/#257 (DL); párrafo de imagen IQ: además de #255↔#257 y #254↔#258, la imagen del dato #260 cae sobre el control UL #252 y #253↔#259 queda dentro del control UL |
| `README.md` | Línea 357 (hueco del peine "(#254-257)") | El hueco que ignora el peine pasa a ser el DC más los seis bins de control (#252, #253, #254, #255, #256, #257, #259); el #258 sigue en el pool. La lista exacta sale de `POOL` de `ofdm_symbol.py` |
| `README.md` | §5.4, línea 397 (n = 1..11 "en #254/#255/#257") | "en el conjunto de control de la dirección del slot" |
| `README.md` | Líneas 425 y 450 (diagramas de cadena TX/RX) | Control "por dirección" en vez de los tres índices fijos |
| `README.md` | §7, línea 489 | Igual que la línea 136 |
| `README.md` | §7.6 (decodificación y confirmación) | El RX extrae el conjunto de la dirección opuesta a la propia |
| `README.md` | Línea 729 (tabla de latencias, "Subportadoras #254, #255, #257") | "#254/#255/#257 (DL), #252/#253/#259 (UL)" |
| `README.md` | Línea 501 (t_hop "en ciclos TDD de ~4.307 ms") | "de 4.306640625 ms (26460 muestras)" |
| `SDR/inband_control.py` | Docstring, líneas 6-7 | Control por dirección |
| `SDR/inband_control.py` | `InbandSymbolBuffer`, línea 227 (docstring "CONTROL_IDX #254, #255, #257") | "CONTROL_IDX[direccion]" |
| `SDR/inband_control.py` | `CONTROL_IDX`, línea 476 | `CONTROL_IDX = {"DL": (254, 255, 257), "UL": (252, 253, 259)}` |
| `SDR/inband_control.py` | `InbandControlTx.inject`, líneas 484-497 | Firma `inject(frame, word, symbol_index, direccion)`; escribe los 3 bits en `CONTROL_IDX[direccion]` y **pone en 0** `CONTROL_IDX[otra(direccion)]` |
| `SDR/inband_control.py` | `InbandControlRx.extract`, líneas 510-514 | Firma `extract(frame_ecualizado, direccion)`; lee `CONTROL_IDX[direccion]` (la dirección del slot recibido) |
| `SDR/inband_control.py` | Línea 54, `CICLO_TDD_MS = 4.307` | `CICLO_MUESTRAS = 26460`; `CICLO_TDD_MS = CICLO_MUESTRAS / 6144` (4.306640625) |

**(v7) Requisitos para el chat de IA** (este agente no toca `IA/`; se dejan como pedido, no como cambio):

| Archivo | Pedido |
|---|---|
| `IA/README.md`, línea 39 | El diagrama dice "subportadoras OFDM #254/256/257": el #256 es el DC nulo (error previo a D-A). Texto propuesto: "Control in-band: DL #254/#255/#257, UL #252/#253/#259 (#256 = DC, nulo)" |
| `IA/inferencia.py` (`SpectralOccupancyMap`) o el `CognitiveEngine` que le entrega las capturas | **(v8, R8-6; la regla de alias de esta fila está reemplazada por R9-4 y R10-3, ver la tabla de la v10)** En **toda captura cuyo LO de RX difiera del LO de TX** (VS2 y capturas re-sintonizadas en geometría VS1 de `cola_confirmacion_vs1()` sobre otro canal), ignorar la lectura del canal en el que el nodo transmite, también como `evidencia_parcial`. Además, si \|f_TX − f_LO_RX\| cae entre 9.216 y 18.432 MHz, excluir el tramo donde cae el alias de la fuga (f_TX − f_LO_RX ∓ 18.432 MHz) y sus dos vecinos, salvo que MT-09 muestre el alias bajo el piso calibrado. Si MT-09 muestra una falda > 3 MHz, extender a los tramos vecinos que toque (§9.2) |

**Resto de `SDR/inband_control.py`**

- Línea 50: comentario del ciclo. Línea 70: lo usa `ms_a_ciclos` (sin cambio de lógica).
- `build_format_b` (líneas 96-106): `mod` → `mcs_ini` (0-3).
- `build_format_d_ajuste_ul` (líneas 168-180): firma `(mcs, atenuacion_db)`, valida MCS 0-9; MCS en los bits 12-15, bits 4-6 en 0.
- `campos()` (líneas 256-274): B con `mcs_ini`; D1 con `mcs = (p >> 12) & 0xF` y `atenuacion`, sin `mod` ni `tasa_34`; los bits 4-6 se ignoran.
- `ConfirmadorControl._clave` (claves de B y D1 con `mod` y `tasa_34`): usar `mcs_ini` y `mcs`.
- `PlanificadorControl`: `programar_ajuste_ul` (línea 430) con firma `(mcs, atenuacion_db)`; `actualizar_respaldo` (líneas 434-435) valida `mcs_ini` en 0-3, no `mod` en 0-2; en FD se ejecuta una vez por ciclo y salta los ciclos de la VS1 FD.

**`SDR/test_inband_control.py`**

- Línea 87: B con `mod`. Líneas 127-146: B y D1 con `mod`, `r["mod"]`. Líneas 244-254: `test_format_d_ajuste_ul`.
- Línea 86 `test_ofdm_round_trip` y líneas 98-107 `test_indices_coinciden_con_ofdm_symbol`: por dirección; agregar que el conjunto de la otra dirección queda en 0.
- Casos nuevos: `mcs_ini` = 3, D1 con bits 4-6 ≠ 0 (aceptado), D1 con MCS reservado, `inject` DL/UL, `CICLO_TDD_MS` = 26460/6144.

**PHY**

- `prueba05_fec_roundtrip/ccsds_fec.py`: línea 154 (patrón 3/4); agregar 2/3 y 5/6; decodificador `cc_decoder`.
- `test_puncturing_r34.py`. README de la Prueba 05, sección "Patrón elegido" (§10 a).
- `prueba06_mod_demod_roundtrip/constelaciones.py`: Gray normalizado, 64QAM y 256QAM.
- `prueba10_ofdm_tx/ofdm_symbol.py`: `CONTROL_IDX` (línea 50) por dirección, `CAMPO_CONTROL` (línea 49) y `DATOS_IDX` (línea 55) con pool de 454; docstrings de las líneas 3, 13 y 28; `armar_simbolo` (líneas 106-131) recibe la dirección. **`CP_LEN` y `N_SIMBOLOS_SLOT` no cambian** (D-B rechazada).
- `prueba10_ofdm_tx/test_ofdm_tx.py`: línea 76 (mensaje del caso de control) y líneas 155-166 y 216 (`test_pilotos_mas_datos_suman_457` → 454; control por dirección). `prueba10_ofdm_tx/README.md`.
- `prueba11_rx_completo/rx_chain.py`: líneas 34-43 (`CONTROL_IDX` por dirección) y su README. `prueba11_rx_completo/test_rx_completo.py`: línea 61 (desempaqueta `mod_scheme` de `frame_mac_a_payload`).
- `prueba13_canal_sintetico/canal_sintetico.py`: líneas 25 (importa `MOD_BPSK`), 39 (`encapsular(..., MOD_BPSK)`) y 51 (desempaqueta `mod_scheme_rx`); `test_canal_sintetico.py`: línea 43.
- `prueba16_trama_slot/trama_slot.py`: `IDX_PREAMBULO` (líneas 72-73) sin los seis bins de control; control por dirección (líneas 43 y 262-263); cabecera v2 con repetición cíclica; estimador nuevo (taps −8..135); `snr_residuo` en lugar de `errores_piloto_loo` / `FACTOR_LOO`; test de 25 casos por dirección.
  - **(v7) Guarda interna del UL FD.** `slot_a_tiempo` (líneas 192-193) recibe el modo y, para el UL en FD, inserta **430 muestras de ceros entre n = 9 y n = 10** (el slot UL FD mide 13230 muestras, como la trama). `demodular_slot` (líneas 298-350) suma 430 al inicio de ventana de n ≥ 10 (línea 321) y al control de largo (línea 312). El DL FD y los dos sentidos en HD no cambian (la guarda va después de n = 19). Casos nuevos en `test_trama_slot.py`: UL FD con la guarda interna, con CFO y multitrayecto; y que un UL FD demodulado sin la guarda falla (la prueba detecta el desfase).
  - **(v7, v8) Slot vacío:** `armar_slot` acepta `frames_mac = []` y arma el slot completo con N_frames = 0 y relleno **PRBS-15** (§9.2); `demodular_slot` devuelve la cabecera y el control y no decodifica datos. **Caso explícito nuevo en `test_trama_slot.py` (M9):** slot vacío DL y UL, en HD y en el UL FD con la guarda interna, con CFO y multitrayecto: cabecera con N_frames = 0 y `fase_vs1` recuperados, palabra de control correcta, ningún frame entregado, y PAPR del slot (p99.9 de la potencia instantánea, sobremuestreo ×4) ≤ 11 dB.
  - **(v8) Cabecera de 87 bits (en la v9, 88 bits con `modo` y blanqueo: tabla de la ronda 9 abajo):** `codificar_cabecera` / `decodificar_cabecera` (líneas 112-144) con `fase_vs1` y como vector de bits; repetición 2 × 186 + 25.
  - Docstrings: `README.md` de la Prueba 16, línea 21 ("Mensaje de control en #254/#255/#257" → "en el conjunto de control de la dirección del slot") y `test_trama_slot.py`, línea 9 ("control en #254/#255/#257" → "control DL en #254/#255/#257 y UL en #252/#253/#259").

**MAC (migración atómica, §5.3)**

- `prueba04_mac_encap_decap/mac_frame.py`: docstring de la línea 19 y `README.md` de la Prueba 04, línea 18 (los dos dicen que el control va en "#254/255/257": por dirección); `encapsular` (líneas 78-90); `decapsular` (líneas 93-111, validación de `tipo` y de los bits 4-7); `fragmentar` (líneas 114-140, criterio por capacidad, frag_idx); `reensamblar` (línea 143 en adelante, por frag_idx); constantes `MOD_*` → `TIPO_*`.
- `test_mac_frame.py` (Prueba 04).
- `prueba08_tun0_tuntap_mac/verificar_frames.py` (líneas 54-55), `flowgraph_prueba08.py` (líneas 25-29) y `mac_encap_block.py` (líneas 23-38).
- `prueba09_mac_fec_mod_stream/cadena.py`: líneas 8 y 22 (importa `MOD_BPSK`) y 27-33.
- `prueba12_txrx_loopback_tun0/loopback_block.py` (líneas 43-50, 68-76) y `flowgraph_prueba12.py`.
- `prueba14_paquete_grande/test_prueba14.py` (líneas 123-167).
- `prueba15_throughput_sostenido/benchmark_throughput.py` y su README: throughput con el decodificador nuevo y las capacidades de §5.2.

**Docs**

- `README.md`: además de las líneas de D-A de la tabla anterior: §5.4 (cabecera v2), §7.2 (B), §7.3 (SNR por residuo), §7.4b (D1), §7.5, línea 185 y línea 717.
- `claudedocs/arquitectura_enlace_datos.md`: §1 (líneas 54-55); §2.1 y §2.4; §2.5 (línea 168, VS1 HD; agregar la VS1 FD de 4 tramas); §4.1 (tabla MCS); §4.3; §7 (throughput y latencias, líneas 366-368, con el ciclo de 26460 muestras); §8 (MT-31 abierta).
- `claudedocs/arquitectura_transmision_datos.md`: capa del control in-band (línea 190, índices por dirección); ejecutor del salto (línea 198: vaciado de la FIFO de ACK y del HARQ).
- `claudedocs/riesgos_arquitectura_transmision.md`: Problema 3 (§10 c); línea 400 (ciclo 4.307 → 26460 muestras); revisión del 10/12, ítem 1 (control en #254/#255/#257 en las dos direcciones → rejilla común, D-A cerrada el 14/12/2026 con su motivo); SNR LOO inválido (Problemas 8 y 9). El ítem 15 no cambia (D-B rechazada). **(v7)** Además:
  - Línea 13 (tabla de estado, Problema 2: "control en #254/#255/#257") → "control DL en #254/#255/#257 y UL en #252/#253/#259"; falta medir la fuga sobre los seis bins (MT-09).
  - Línea 102 (decisión del 10/12: "control en #254/#255/#257") → agregar la rejilla común por dirección (D-A, 14/12/2026).
  - Líneas 109-110 (imagen IQ): agregar los pares del control UL: **#253↔#259** (los dos son control UL) y **#260 → #252** (la imagen del dato #260 cae sobre el control UL #252; la imagen TX no está publicada, MT-31). El +3 dB y la referencia en n = 12..19 lo mitigan igual que en el DL.
  - Línea 534 (ítem 1 de la tabla de la revisión) y línea 545 (ítem 12, "Documentada (#255↔#257)") → "#255↔#257 y #254↔#258 (DL); #253↔#259 y #260→#252 (UL)".
  - Problema 1 (TDD de campo): una línea que diga que el FD del banco usa "UL en todas las tramas" (R7-2) y no la regla "UL solo tras DL", que sigue siendo la de campo (línea 275).
- `SPECS EQUIPOS/SDR_ENLACE`: agregar EVM TX −40 dB / RX −42 dB (típicos, 800 MHz, referencias 19.2/30.72 MHz, AD9361 Rev. G Tabla 1), aclarar que la Tabla 1 no publica imagen TX, y agregar IRR RX ≈ −54 dB (calculada a partir de 0.2 % / 0.2°).
- `claudedocs/protocolo_mediciones.md`:
  - MT-02: el procedimiento usa `ccsds_fec.py` y los criterios son ≥ 5.6 Mbit/s (TDD) y ≥ 11.5 Mbit/s (FD); los dos quedan obsoletos. Cambiar a `fec.cc_decoder` (§2.2) y a **≥ 11.1 Mbit/s** en TDD (MCS9: 7150 × 8 × 5/6 = 47 667 bits de información por ciclo de 4.306640625 ms, en la dirección que decodifica el nodo) y **≥ 22.2 Mbit/s por dirección** en FD (2 tramas por ciclo), o el máximo MCS que se habilite en el Orange Pi 5.
  - MT-09 (fila de la tabla, línea 191: "Subportadoras de control #254/255/257 junto al DC #256" → los seis bins; cuerpo, líneas 482, 509 y 510: "#254, #255 y #257" → los seis bins, y el criterio del plan B sobre los seis): medir el ancho de la fuga DC sobre **los seis** bins de control (#252, #253, #254, #255, #257, #259), registrando el estado del seguimiento de DC del AD9361 (RF/BB DC tracking) y la componente estática b del lado RX (§9.3, paso 3); medir también la fuga con el TX habilitado mandando ceros (§9.2 y §9.3, paso 5).
  - MT-17: pasar a MCS 0-9 (§2.1) y al SNR por residuo (§3).
  - MT-14 (fila de la tabla, línea 196, y texto, líneas 657 y 678): agregar Δ_loop en (b). **(v8)** En FD con contador confirmado el UL no depende del DL anterior (R7-2); en la regla de respaldo (R8-3) sí, con p99 < 2.98 ms ("UL k+1 solo tras DL k"). El umbral de 0.83 ms de la v6 queda retirado. La fila 196 ("regla 'UL solo tras DL' (también por trama en full-duplex)") pasa a "(en full-duplex, solo en la regla de respaldo sin contador de VS1)". El criterio de HD (p99 < 2.08 ms) no cambia.
  - MT-21 (línea 830, "control in-band (#254/255/257)" → los dos conjuntos): agregar #252/#253/#259; medir ρ, G y E; registrar el estado del seguimiento de DC; **(v7)** medir el control remoto durante un hueco propio largo (enlace caído simulado) con la red de seguridad del tono (§9.3 paso 5).
  - **(v7)** MT-09 también en la **geometría VS2** (LO de RX corrido ±3 MHz respecto del canal activo, TX habilitado en ceros en el canal activo): nivel de la fuga en RX2 respecto del piso calibrado, en el tramo de 192 kHz del centro del canal activo y en los dos vecinos (§9.2).
  - Nueva MT-31 (§14).
- `TRANSMISION/pruebas/README.md`: Prueba 5 (§10 b), Pruebas 17 y 18, lista de migraciones; **(v7)** línea 59 ("#256 nulo, control en #254/#255/#257") → "#256 nulo; control DL en #254/#255/#257 y UL en #252/#253/#259 (rejilla común, 14/12/2026)".
- `TRANSMISION/ESQUEMA_POR_CABLE/README.md`: los ocho reemplazos de §0.3 (líneas 64, 66-69, 70-75, 77-82, 88, 133, 140, 374; las líneas 88 y 140 son el criterio 0 de la v6).
- `claudedocs/brief_pruebas_banco_cableado_fullduplex.md`: gate §9.6, SIC adaptativa, trama FD de 13230 muestras con guarda común, VS1 de 4 tramas, TX siempre habilitado en operación; **(v7)** línea 69 (pregunta 1: "Formatos A/B/C, subportadoras #254/255/257") → "A/B en #254/#255/#257 (DL) y C en #252/#253/#259 (UL)"; slot vacío en lugar de tramas en ceros, UL en todas las tramas con calendario de VS1, red de seguridad del tono.
- `claudedocs/arquitectura_enlace_datos.md` §2.5, línea 159 ("Regla de MAC 'UL solo tras DL'"): agregar que en el FD del banco no rige (R7-2) y por qué (hueco propio largo con SIC).
- `claudedocs/arquitectura_transmision_datos.md`, línea 198: además del vaciado de FIFO y HARQ, "`t_hop` en ciclos TDD de ~4.307 ms" → "de 4.306640625 ms (26460 muestras)"; y en FD, el UL 2c−1 no se transmite y la SIC se re-estima tras el salto (§9.1).

**(v8) Referencias agregadas por la octava verificación** (M7; texto de reemplazo):

| Archivo | Dónde | Cambio |
|---|---|---|
| `README.md` | Línea 140 (`InbandControlTX`: "`work()` únicamente escribe los 3 bits que tocan en #254/#255/#257") | "…escribe los 3 bits en el conjunto de control de su dirección (DL #254/#255/#257, UL #252/#253/#259) y deja nulo el de la otra" |
| `README.md` | Línea 186 (regla "UL solo tras DL") | Agregar: "En el full-duplex del banco (4a-4) el Cliente transmite el UL de todas las tramas mientras tenga el contador de VS1 de la cabecera confirmado, y usa esta regla como respaldo (`ESQUEMA_POR_CABLE`)" |
| `claudedocs/arquitectura_enlace_datos.md` | Línea 409 (§8, ítem 13: "pone control en −24, −12 y +12 kHz") | "pone el control DL en −24, −12 y +12 kHz y el UL en −48, −36 y +36 kHz (#252, #253, #259). Si la fuga ocupa más de ±1 subportadora afecta primero al DL; si ocupa más de ±3, también al UL" |
| `claudedocs/protocolo_mediciones.md` | Línea 196 (fila MT-14) y líneas 657 y 678 (texto) | Ver MT-14 en la lista de abajo |
| `claudedocs/arquitectura_transmision_datos.md` | Línea 198 (ejecutor del salto) | Además del 4.307 → 26460 muestras y del vaciado de FIFO y HARQ (v7): "Formato D: silencio programado (el Cliente no transmite ni cuenta esos ciclos para su timeout)" → agregar "en FD, el Cliente calla los UL 2c_i−3 .. 2(c_i+d)+1 (§9.2 de la especificación) y la D0 no mueve el calendario de VS1, que sale del campo `fase_vs1` de la cabecera". "Aplica la regla de MAC 'UL solo tras DL'" → agregar "(en FD del banco, solo como respaldo sin contador confirmado)". En FD, el UL 2c−1 no se transmite en un salto y la SIC se re-estima |
| `LINK_BUDGET/app.py` | Línea 329 | **No cambia** (tabla de excepciones de abajo): 90-110 dB de IBFD de campo |

**(v9) Cambios agregados por la ronda 9** (texto de reemplazo; no aplicados):

| Archivo | Dónde | Cambio |
|---|---|---|
| `TRANSMISION/pruebas/fase3_loopback_completo/prueba16_trama_slot/trama_slot.py` | `codificar_cabecera` / `decodificar_cabecera` (líneas 112-144, cabecera v1 de 9 B) | Cabecera v2 de **88 bits** como vector de bits (§4): campos de la tabla con `modo`; CRC-16/CCITT-FALSE bit a bit sobre los 72 bits (R9-7); código CCSDS 1/2 con 6 bits de cola (188 bits); repetición cíclica en 397 subportadoras; **XOR con `prbs9(397, 0x0B5)`** (R9-6). En el RX, cambio de signo de las LLR antes del MRC. `demodular_slot` (líneas 298-350) recibe las LLR de n = 1 y las des-blanquea antes de combinar |
| `claudedocs/protocolo_mediciones.md` | MT-09 (fila de la tabla, línea 191, y cuerpo, líneas 482-510) | Además de lo de la v7/v8 (seis bins de control, geometría VS2), **(v9)**: (a) **alias de la fuga** con el TX habilitado en ceros y el LO de RX corrido Δ = f_TX − f_LO_RX en ±12, ±15, ±20, ±25 y ±30 MHz, con el nivel en el tramo de Δ_a = ((Δ + 9.216) mod 18.432) − 9.216 MHz respecto del piso calibrado (R9-4): la lista de Δ con alias bajo el piso es la que libera la exclusión en IA; (b) **estado del seguimiento de DC del AD9361 congelado** tras la calibración de arranque (RF y BB DC tracking), con el DC estático residual que resulta (dimensiona b, R9-1); (c) **piso con el TX en ceros** en la geometría de cada captura (VS1, VS2 adyacente y re-sintonizada), que es la referencia del detector de contaminación (R9-5); (d) **banda útil del filtro del AD9361 a 18.432 MSPS**, que confirma o corrige la cota \|Δ\| ≤ 6.4 MHz del detector. **(v11) La cota \|Δ\| ≤ 6.4 MHz y el piso con el TX en ceros como referencia del detector están reemplazados** (R10-2, R11-2): ver las filas de MT-09 de la v10 y la v11 |
| `claudedocs/protocolo_mediciones.md` | MT-11 (texto del aislamiento intra-placa) | **(v8, v9)** Agregar la **frecuencia relativa LO TX / LO RX de la misma placa** (CFO de la SI): tono CW por TX1, captura de 1 s en RX1, frecuencia por ajuste de fase lineal; canales 14, 33 y 51 y 3 temperaturas de placa. Agregar también la **estabilidad** de ese CFO en 1 s y entre capturas separadas 10 min, que es lo que justifica estimar ω con 20 tramas de historia (R9-1). Criterio: el resultado entra en la grilla del criterio 12 de la Prueba 17 |
| `claudedocs/protocolo_mediciones.md` | MT-21 (línea 830) | Además de los dos conjuntos de control (§12.3, v6) y el hueco largo (v7), **(v8, v9)**: correr con el **fondo de escala del ADC fijo** en el punto de operación FD (ganancia RX fija, AGC apagado) y registrar el SINR de control antes, durante y después de un hueco propio largo (±0.5 dB, criterio 12) |
| `IA/` (pedido al otro chat, no lo cambia este agente) | `SpectralOccupancyMap` / `CognitiveEngine` | **(v9, R9-4; reemplazado por la fila de la v10: el punto (3) ya no existe)** (1) Exclusión del alias en Δ_a = ((Δ + 9.216) mod 18.432) − 9.216 MHz para **todo** \|Δ\| > 9.216 MHz, salvo los Δ que MT-09 libere; (2) **una captura con algún tramo excluido de un canal no libera ni confirma ese canal** (sí puede ocuparlo); (3) una captura marcada "sin verificación de UL" (R9-5, \|Δ\| > 6.4 MHz) no libera ni confirma ningún canal; (4) **prueba en `IA/`**: capturas sintéticas con la fuga del TX en Δ = 0, ±3, ±12, ±15 y ±20 MHz, y un canal vecino libre cuyo tramo cae en Δ_a; se exige que ese canal nunca pase a libre ni salga de `pendiente_vs1` con esas capturas, y que sí pase con una VS1 limpia |
| `TRANSMISION/pruebas/README.md` | Lista de migraciones | Agregar R9-1 (estimador del bin DC), R9-3 (`modo` y concordancia), R9-5 (detector; **reemplazado por R10-1/R11-2, ver las filas de la v10 y la v11**), R9-6 (blanqueo) y el criterio 13 de la Prueba 17 |

**(v16) Cambios agregados por la ronda 16** (texto de reemplazo; no aplicados):

| Archivo | Dónde | Cambio |
|---|---|---|
| `README.md` | §7.4 Targeted Rendezvous | **(v16, R16-5 a R16-11, con las correcciones de §30; reemplaza la fila de la v15)**<br>• **Tres fases y un respaldo:** (1) Top 4, 300 ms de plazo para el Gateway en X; (2) canal de arranque, 600 ms; (3) recorrido común: el Cliente escucha D_C ≥ 600 ms por canal y el Gateway recorre todos los Top 4 de los últimos 10 s, confirmando cada canal antes de 20 ms de balizas; (4) tras 2 vueltas sin encuentro, lista fija de configuración, igual en los dos nodos y solo con canales autorizados (por defecto 14-36 y 38-50).<br>• **Encuentro:** el Gateway se queda con el 1.er UL y lo confirma con 2 seguidos; con 12 ciclos sin UL recorre de nuevo. El Cliente da el enlace por hecho a los 6 ciclos seguidos.<br>• **TTR máximo sin pérdidas** (T_retune 3.6 ms, T_off + T_on 4.313 ms): 222 ms con el destino oído; 540 ms si el Cliente no oye X o tiene un Top 4 viejo; 3.00 s si además el canal de arranque está ocupado; 12.7 s por lista fija; 56.1 s en el peor caso (solo el canal 50 libre). Con pérdidas no hay cota.<br>• La VS1 HD dura 8.7 ms (2 ciclos), también en las balizas |
| `IA/` (pedido al otro chat, no lo cambia este agente) | `recalibrar_umbral.py` / `SpectralOccupancyMap` | **(v16) (1) Pfa de las capturas de confirmación ≤ 5 %**, en geometría VS1, con el TX propio silenciado y con A (o su alias) enmascarado cuando corresponda, medida por captura y por canal, manteniendo la cota de ocupados declarados libres de ≤ 1 %. Motivo: con 18 % el p99 del TTR pasa de 0.20 a 0.36 s en el caso nominal, sin pérdidas, pero llega a 3-6 s en cuanto hay pérdidas o un solo canal libre (§9.2 (d); verificador: p99 de 1 a 5 s) |
| `IA/` (ídem) | Evaluación con fuga | **(v16) (2) Efecto de un tono CW de ~20 dB en el centro de A sobre la Pd de un primario débil en X** (−8 a −4 dB, ISDB-Tb y NTSC), en las geometrías donde X y A entran en la misma captura. Es el caso de un Cliente que no silenció su TX durante una captura de confirmación o en un encuentro parcial (MT-12). Se pide la curva Pd contra nivel del tono, de 0 a 30 dB, con los dos ONNX y con A enmascarado y sin enmascarar |
| `claudedocs/protocolo_mediciones.md` | MT-09b | **(v16, R16-1 y R16-2)** Además de \|ΔG\|, fase y retardo: el **residuo en los pilotos** antes del silencio y en cada una de las 20 tramas propias posteriores, con la ventana creciente. Fija el umbral del control de profundidad (hoy +3 dB sobre el residuo previo) |
| `claudedocs/protocolo_mediciones.md` | MT-11 | **(v16, R16-3 y R16-14)** El CFO de la SI entra en dos lugares: el error de la recta de CPE (criterio 14, hasta 1000 Hz) y el SIR_in en que se cruzan los dos modos de SIC. Se registra el SINR de los dos modos con SIR_in de +20 a +35 dB |
| `claudedocs/protocolo_mediciones.md` | MT-12 | **(v16)** Dos casos más de fuga del Cliente en RX2 del Gateway: (a) en A, entre t_DL y el vencimiento del timeout ((14 + d) ciclos + T_off; 133.5 ms con d = 16); (b) en X, en un encuentro parcial, entre el T_on del Cliente y su siguiente silencio, visto desde la captura del canal siguiente (§30-6). Nivel de L_DC y de la huella por tramo |
| `TRANSMISION/pruebas/README.md` | Lista de migraciones | Además de lo de la v15: ventana creciente de Ĥ_SI y control de profundidad contra el residuo previo (R16-1, R16-2); CPE sobre el tiempo real del símbolo (R16-3); Targeted Rendezvous con L_G sin tope, lista fija, encuentro parcial y VS1 en las balizas (R16-5 a R16-11); histéresis de la elección de modo (R16-14); **(§30)** D1 directo con la extensión fallida, espera de R11-5 en HD en el canal nuevo con n del par de nodos, FD deshabilitado hasta rearme manual al llegar al tope, cese con 3 eventos en HD, sin VS1 HD repetida; gate de §9.6 antes de volver a FD; exclusión (14 + d) ciclos + T_off y respecto de todo X cuyo límite no venció; lista fija en la configuración |

**(v15) Cambios agregados por la ronda 15** (texto de reemplazo; no aplicados):

| Archivo | Dónde | Cambio |
|---|---|---|
| `IA/` (pedido al otro chat, no lo cambia este agente) | `ChannelClassifier` / `CognitiveEngine` | **(v15)** Además de la fila de la v14, dos hallazgos del verificador (`verif15/logs/pa15v_*.txt`), sin primario salvo donde se indica.<br>**(1) No monotonía con un tono de DC de 20-45 dB.** El ensamble da A no libre en el 94-95 % con `pll95` a 25 dB y con `pll` a 30 dB, y en el 33 % con `pll95` a 30 dB. `modelos_v3` da 0 % hasta 25 dB y 98.5 % con `pll95` a 30 dB. Con 5-20 dB, los dos dan 0 %. Con S esos niveles solo aparecen si un TX no se silenció, y ahí la guarda ya da no libre, así que no cambia ninguna decisión del enlace. Se pide igual entender la causa (sensibilidad al tono angosto en la zona de DC), porque una CNN que reacciona a un tono que no es un primario puede reaccionar a un espurio de campo.<br>**(2) `modelos_v3` con NTSC de −8 / −6 dB en A:** 0 / 0.03 no libre en la VS1, contra 1.00 con el ensamble. Si se promueve un modelo para el enlace, que no sea uno que pierde el NTSC débil en la geometría VS1 (relacionado con `--prob_ntsc` de `IA/README.md`) |
| `claudedocs/protocolo_mediciones.md` | MT-09 | **(v15)** Además de la fila de la v14:<br>(a) T_off + T_on en el **p99.9** sobre ≥ 10⁴ conmutaciones, para el mecanismo elegido;<br>(b) **L_DC residual** de la VS1 con el DC estático y el seguimiento de DC congelado, como se usa en la VS1;<br>(c) **MT-09b (nuevo): continuidad de Ĥ_SI en décimas de dB.** Antes y después de cada uno de ≥ 100 silencios: \|ΔG\| de la SI (resolución 0.1 dB), cambio de fase y de retardo (resolución 1/8 de muestra). Con R15-2 no es un criterio de paso (Ĥ_SI se re-estima siempre). Sirve para saber cuánto pierde un nodo que no re-estime: sin re-estimar, +0.5 dB lleva el control a 9.0 / 11.4 dB a SIR_in −27 dB. Se registra también la profundidad antes y después de la re-estimación, para fijar el umbral del control de profundidad de R15-2 (hoy 3 dB) |
| `claudedocs/protocolo_mediciones.md` | MT-12 | **(v15)** (b) de la fila de la v14 con un caso concreto: **fuga del Cliente en RX2 del Gateway durante las extras**, cuando el Cliente no está silenciado. Estimación ~20 dB sobre el piso, sin medir. Si da > 20 dB, toda extra cuenta como no libre por la guarda y la confirmación (R12-3) se convierte en D1 directo. Es seguro, pero más saltos |
| `claudedocs/protocolo_mediciones.md` | MT-11 | **(v15, R15-3; reemplaza la fila de la v14)** El CFO de la SI ya no decide el modo de SIC: el modo se elige por el SINR medido. MT-11 lo mide igual porque fija el error de la rampa de CPE, que el criterio 14 cubre hasta 1000 Hz. La frase "≳ 30 Hz" de la v14 se retira: el modo por ρ ya fallaba desde ~20 Hz |
| `claudedocs/arquitectura_enlace_datos.md` | §2.5 | **(v15)** Sin cambio respecto de la v14 (VS1 HD de 2 ciclos = 8.683 ms de silencio común) |
| `README.md` | §7.4 Targeted Rendezvous | **(v15, R15-1; reemplazada en la v16, ver la fila de arriba)**<br>• **Tres fases:** (1) Top 4, como en la v14, con plazo de 300 ms para el Gateway en X; (2) canal de arranque, confirmado con el TX silenciado, 600 ms; (3) recorrido común sobre canal de arranque + Top 4: el Cliente escucha 600 ms por canal y el Gateway recorre en ≤ 270 ms, confirmando cada canal antes de emitir balizas de 20 ms.<br>• **TTR:** ≤ 212 ms con el destino oído; ≤ 0.4 s si el Cliente no oye X o tiene un Top 4 viejo; ≤ 3.0 s si además el canal de arranque está ocupado.<br>• La VS1 HD dura 8.7 ms (2 ciclos) |
| `TRANSMISION/pruebas/README.md` | Lista de migraciones | Además de lo de la v14, entran:<br>• Targeted Rendezvous en 3 fases (R15-1);<br>• re-estimación de Ĥ_SI y del tono con tramas con señal en T_on, con control de profundidad (R15-2);<br>• SIC de dos modos elegidos por SINR medido (R15-3);<br>• D1 directo en una extensión con A no libre y máximo de 14 DL en N = 6 (R15-4);<br>• silencio por captura (R15-5);<br>• fase candidata en HD (R15-6) |

**(v14) Cambios agregados por la ronda 14** (texto de reemplazo; no aplicados):

| Archivo | Dónde | Cambio |
|---|---|---|
| `IA/` (pedido al otro chat, no lo cambia este agente) | `ChannelClassifier` / `CognitiveEngine` | **(v14, R14-1 y R14-4; reemplaza el punto (2) de la fila de la v13.)** (2) **Lectura de A en la VS1:** A se lee sin máscara, en una captura tomada con los dos TX silenciados. El `CognitiveEngine` entrega L_DC con cada VS1. Con L_DC > 20 dB, A cuenta como no libre en esa VS1 (como p_A en [0.20, 0.95), o emergencia si p_A ≥ 0.95), y ninguna VS1 deja de juzgar a A. Se retiran la máscara de ±0.5 MHz y los umbrales 30 / 45 dB. (4) **Prueba exigida en `IA/`:** los casos del criterio 13 de la v14 (fuga residual 5-20 dB con los 5 modelos de ruido de fase, incluidos los perfiles de PLL; primario débil con fuga de 10-20 dB; primario fuerte de +30 a +70 dB), con `modelos_v3` y con cualquier candidato a promover. **Hallazgos para IA (no bloquean):** (i) **la CNN no es monótona frente a un tono fuerte en DC**: con 45 dB de fuga (`plld2`) el ensamble pasa de leer no libre un NTSC de −8 dB en 1.00 de las VS1 a 0.05, y a 30 dB con `pll` un ISDB-Tb de −8 dB baja de 0.99 a 0.94. Con S eso no ocurre en operación (fuga ≤ 20 dB y guarda), pero entrenar con tonos de 20-45 dB en DC con faldas de perfil de PLL (meseta −100 a −112 dBc/Hz hasta 150 kHz) lo haría robusto. (ii) Sin fuga, con perfil `pll`, una fuga residual de 25 dB ya da A no libre en el 47 % de las VS1 con el ensamble (0 % con `modelos_v3`): el ensamble es más sensible a un tono en DC. (iii) El pedido del hueco de ±0.5 MHz sobre la meseta del ISDB-Tb (fila de la v13) se retira junto con la máscara |
| `claudedocs/protocolo_mediciones.md` | MT-09 | **(v14, R14-1 y R14-2; reemplaza la fila de la v13 en lo que se contradice; criterios cuantitativos.)** Para cada mecanismo de silencio (atenuación máxima del TX con muestras en ceros; apagado de la cadena TX sin el sintetizador; `bladerf_enable_module`): (a) **T_off y T_on** desde el timestamp de la orden hasta que la salida queda dentro de 0.5 dB y 5° de su régimen (T_on) o la fuga cumple (c) (T_off), en p99.9 sobre ≥ 1000 conmutaciones. Criterio: **≤ 1.048 ms** para FD con N = 4, **≤ 4.313 ms** para HD (y para la variante FD N = 6, ≤ 5.355 ms). Se elige el mecanismo más rápido que cumpla (c). (b) **Continuidad de Ĥ_SI:** profundidad de SIC con la Ĥ_SI de antes del silencio, medida en las 20 tramas siguientes, a ≤ 1 dB de la de antes; se registra el cambio de la fuga de portadora a (dB y grados) al volver. (c) **Fuga residual en RX2 del Gateway con los dos TX silenciados**, en la geometría VS1, por canal (14-51) y por ganancia de TX de operación, durante 3 h: **L_DC ≤ 10 dB en el p99.9** (10 dB bajo la guarda de R14-4), y **huella: PSD media por tramo de 192 kHz en 0.2 ≤ \|f\| ≤ 2.8 MHz a ≤ 1 dB sobre el piso calibrado** (el de 50 Ω de `calibrar_piso.py`). (d) **Perfil de ruido de fase relativo TX/RX** (L(f) de 1 kHz a 10 MHz, con un tono CW por TX1 capturado en RX2): se compara con los modelos `pll` / `plld` / `plld2` de la evidencia y, si es peor que `pll`, se re-corre el criterio 13 con el perfil medido. (e) **Estado del seguimiento de DC del AD9361** (RF/BB DC tracking) a lo largo del silencio y al volver: si se re-converge al habilitar, se mide el tiempo y se suma a T_on. Lo de la v13 sobre la huella de la fuga con el TX habilitado en ceros queda para la VS2 (R12-1), no para la VS1 |
| `claudedocs/protocolo_mediciones.md` | MT-12 | **(v14)** Además de la fila de la v13: (a) **fuga del Cliente silenciado** en RX2 del Gateway, en DC de la VS1: L_DC ≤ 10 dB (mismo criterio que la propia); (b) **fuga del Cliente con el TX habilitado sin tramas** (el caso de un Cliente que no silencia), en la misma posición. Si queda ≤ 20 dB, un Cliente que no silencia no cuesta nada; si no, cada VS1 sin su silencio da A no libre por la guarda (una evacuación espuria, nunca una lectura libre). El verificador estimó que la remota con el TX propio apagado está limpia solo si queda bajo ~40 dB (con la máscara de la v13); con S el límite que importa es el de 20 dB de la guarda |
| `claudedocs/protocolo_mediciones.md` | MT-26 | **(v14)** En campo (HD, con PA) el silencio de la VS1 corta la entrada del PA sin apagar su polarización (clase A). MT-26 mide el asentamiento de la salida del PA desde la orden de T_on hasta 0.5 dB / 5° de régimen, y se suma a T_on: el total entra en 4.313 ms. No se conmuta la polarización del PA en la VS1. Se registra también el ruido de salida del PA sin entrada acoplado a la cadena de sensado (estimado [C]: con 30 dB de ganancia, ≥ 52 dB de aislamiento TX→RX y NF del PA ≤ 10 dB, ≥ 15 dB bajo el piso del RX; sin medir) |
| `claudedocs/arquitectura_enlace_datos.md` | §2.5 (ventanas de silencio) | **(v14)** La VS1 de campo (HD) dura **2 ciclos** (8.683 ms de silencio común) y se hace con los dos TX silenciados; costo 2/35 = 5.7 % del tiempo (antes 2.9 %). El Cliente conoce la VS1 HD por `fase_vs1` de la cabecera PHY. Con esto el problema de la fuga propia de ~46 dB con PA en la VS1 (estimación del verificador para HD de campo) desaparece |
| `claudedocs/riesgos_arquitectura_transmision.md` | Problema 1 / decisión de la ronda 6 | **(v14)** La regla "el TX nunca se deshabilita en operación" se reformula como "**ningún TX cambia de estado mientras su nodo recibe una trama deseada**". La VS1 es la excepción planificada, dentro del silencio común. La sensibilidad al instante de corte que motivó la regla (Cliente 315/320 con el corte adelantado 64 muestras) era con el deseado en el aire. En el silencio común no hay deseado, y la vuelta se valida en el criterio 14 |
| `README.md` | §7.4 Targeted Rendezvous | **(v14, R14-6)** Gateway: antes de emitir balizas en un canal de Top 4 lo confirma con una captura de geometría VS1 con el TX silenciado; si ninguno está libre, el canal de arranque con la misma confirmación; si tampoco, no emite y reintenta cada 1 s. Cliente: tras **K = 3** pasadas por Top 4 sin baliza va al canal de arranque, y nunca transmite sin haber recibido un DL |
| `TRANSMISION/pruebas/README.md` | Lista de migraciones | Además de lo de la v13: se retiran L_DC por niveles, la máscara de ±0.5 MHz y el modo de VS1 con el TX deshabilitado (R13-1). Entran: silencio de los dos TX en la VS1 y VS1 HD de 2 ciclos (R14-1), vuelta del TX con la re-estimación del tono (R14-2, criterio 14), `fase_vs1` real en HD (R14-3), guarda L_DC > 20 dB (R14-4), máximo de 12 DL por confirmación (R14-5), Targeted Rendezvous con confirmación y K = 3 (R14-6), L_p ≤ 4.40 ms |

**(v13) Cambios agregados por la ronda 13** (texto de reemplazo; no aplicados):

| Archivo | Dónde | Cambio |
|---|---|---|
| `IA/` (pedido al otro chat, no lo cambia este agente) | `ChannelClassifier` / `CognitiveEngine` | **(v13, R13-1, R13-2 y R13-4; amplía la fila de la v12.)** (1) **Exclusión por tramo:** un canal con algún tramo de `mascara_tramos` que contenga un bin tapado no se libera ni se confirma (reemplaza "bin dentro de ±2.8 MHz"). (2) **Lectura de A en la VS1:** el `CognitiveEngine` entrega L_DC con cada VS1 (§9.2 (d)); con L_DC ≤ 30 dB, A sin máscara; con 30 < L_DC ≤ 45 dB, bins de \|f\| ≤ 0.5 MHz a 0 dB sobre el piso antes de leer A; con L_DC > 45 dB, la VS1 no juzga a A. Los umbrales y el ancho son parámetros, que MT-09 reemplaza. (3) **Acción sobre A:** las VS1 extra de la confirmación son capturas de la extensión de R8-4; una marcada cuenta como no libre. (4) **Prueba exigida en `IA/`:** los casos de (d) del criterio 13 (fuga en DC de 30 a 70 dB con 3 modelos de ruido de fase y la fuga remota; 0 D1 en 10 s sin primario; Pd de A con y sin máscara), con `modelos_v3` y con cualquier candidato a promover. **Hallazgos para IA (no bloquean):** (i) `modelos_v3` lee libre un NTSC de −6/−8 dB **en A** en el 74-100 % de las VS1 (verificador, `verif13/ia/pa/ntsc-*.txt`); (ii) **entrenar con tonos y fugas de 45-70 dB en DC y en los vecinos, y con el piso elevado por ruido de fase** (meseta de +1 a +13 dB en todo el canal): hoy una fuga de 60 dB en DC se lee como primario (v3: p_A ≥ 0.95 en el 67-100 % de las VS1) y un hueco de ±0.5 MHz en la meseta del ISDB-Tb baja su detección a −8 dB del 100 % al 0-58 %; (iii) una TV adyacente de ≥ 50 dB con hombros de IM da p_A ≥ 0.95 en A (verificador, `verif13/ia/pa/adyI*.txt`): con R12-3 eso es D1 inmediato. Hay que decidir si los hombros de IM de un adyacente fuerte cuentan como ocupación de A (es potencia real en A) o no; mientras tanto, un A con adyacente fuerte no es utilizable |
| `claudedocs/protocolo_mediciones.md` | MT-09 | **(v13)** Además de lo de la v12, riesgos del verificador: (a) **imagen IQ del RX** (IRR de RX2 a 18.432 MSPS, en la VS1 y la VS2: la imagen de la fuga cae en −Δ); (b) **barrido de la captura completa con el TX habilitado en ceros en cada geometría** (VS1, VS2 a ±3 y ±9 MHz, re-sintonizada), para ver armónicos, espurios del PLL y el piso blanco de fase; (c) **nivel de la fuga propia y de la remota en RX2 en la VS1** (L_DC, §9.2 (d)), su huella espectral (dónde supera el piso en 3 dB), su deriva en 3 h y su variación con la atenuación de TX y con el canal. Con eso se reemplazan los umbrales 30 / 45 dB y el ancho de ±0.5 MHz de R13-1 |
| `claudedocs/protocolo_mediciones.md` | MT-12 | **(v13, corrige la v11)** La fuga del TX remoto en RX2 del Gateway se mide en f_A y en la zona tapada del alias (±3.2 MHz, R12-1) para **todas las \|k\| ≡ 0 o 1 mód 3, \|k\| ≥ 3** (las 48 de 74 distancias que excluye R12-1), no solo k = 3 y 6. También la fuga remota en DC de la VS1, para L_DC |
| `TRANSMISION/pruebas/README.md` | Lista de migraciones | Además de lo de la v12: L_DC y la regla (d) con el modo HD de VS1 con el TX deshabilitado (R13-1), extras por extensión y marcada = no libre (R13-2), D1 sin destino (R13-3), exclusión por tramo (R13-4), L_p ≤ 4.41 ms |

**(v12) Cambios agregados por la ronda 12** (texto de reemplazo; no aplicados):

| Archivo | Dónde | Cambio |
|---|---|---|
| `IA/` (pedido al otro chat, no lo cambia este agente) | `ChannelClassifier` / `SpectralOccupancyMap` / `CognitiveEngine` | **(v12; el punto (2) pasa a "por tramo" y el (4) se amplía en la fila de la v13)** **(v12, R12-1 y R12-3; reemplaza los puntos (1), (2) y (4) de la fila de la v11, y el punto (2) de la de la v10.)** (1) **Máscara de emisión propia:** el `CognitiveEngine` entrega con cada captura f_A, el LO de RX y, por cada Δ, si MT-09 dejó el alias bajo el piso. Para decidir o confirmar un canal X ≠ A, los bins de toda posición f_A + m·18.432 MHz que toque la captura (A directo, entero o parcial, siempre; las imágenes con m ≠ 0, mientras MT-09 no las descarte) se fijan a 0 dB sobre el piso, ±3.2 MHz, antes de `escalar_entrada`. Una pasada sin máscara solo para A, solo en la VS1. (2) **Exclusión:** un canal con un bin tapado dentro de su ventana de decisión (±2.8 MHz) no se libera ni se confirma con esa captura (48 de 74 distancias k, en todas las geometrías, hasta MT-09). (3) **Bloqueo:** una captura marcada (detector o timestamps) o una VS1 con p_A ≥ `UMBRAL_LIBRE` no libera ni confirma ningún canal. (4) **Acción sobre A** (en el `CognitiveEngine`): p_A ≥ 0.95 → D1; p_A en [0.20, 0.95) → 2 VS1 extra y D1 si A no es libre en 2 de 3, o en 4 de las últimas 10 VS1. (5) **Prueba exigida en `IA/`**, con `modelos_v3` y con cualquier candidato a promover: los casos de la tabla de §9.2 (`ESQ/ia13/ia13.py`), en particular la captura re-sintonizada con el alias de 70 dB a k = 2 (X con ISDB-Tb −8 dB: 56/60 y 60/60 libres crudo, 0/60 con la regla), k = 4 y VS2 con A en +21 (X excluido), y A parcial en ±9 MHz. Ningún caso puede dar más libres en X que la referencia sin emisión propia. **Hallazgos para IA (no bloquean esta especificación):** (i) `modelos_v3` declara libre un NTSC de −8 dB en X en 54-60/60 en la captura re-sintonizada aun sin fuga, y el ensamble en 33-39/60 en la VS1 (`verif12/ia/resumen.txt` y `ESQ/ia13/logs/vs1_base.txt`); (ii) `modelos_v3` lee libre un NTSC de −6 a −8 dB **en el canal activo** en 93-99.7 % de las VS1 (`ESQ/ia13/logs/pa_ntsc_*.txt`), y la regla R12-3 no puede compensarlo; (iii) un tono fuerte aislado en un vecino (fuga o alias de 60-70 dB) hace que un primario débil en X se lea libre: es la falta de monotonía de B1, que R12-1 tapa solo en las posiciones conocidas de emisión propia. Un tono ajeno en otra posición sigue siendo un riesgo del modelo. Conviene entrenar con tonos y alias fuertes en vecinos |
| `claudedocs/protocolo_mediciones.md` | MT-09 | **(v12)** Además de lo de la v11: (a) **latencia fija del camino TX** (timestamp entregado → muestra en el conector), para la regla (c) de timestamps; criterio: estable dentro de ±10 µs; (b) **nivel del alias por Δ** con el TX habilitado (decide qué imágenes dejan de taparse, R12-1); (c) T_retune, que fija la reserva del criterio T_off + T_on ≤ 19.5 ms (límite exacto 23.85 ms con T_retune 1 ms) |
| `TRANSMISION/pruebas/README.md` | Lista de migraciones | Además de lo de la v11: máscara de emisión propia y exclusión (R12-1), latencia de proceso L_p ≤ 4.40 ms (R14-6; la D1 con una VS1 HD marcada de R12-2 se retira, §30-5), acción sobre A (R12-3), marca por timestamps y colocación centrada (R12-4), control solo con W ≥ 2 (R12-5) |

**(v11) Cambios agregados por la ronda 11** (texto de reemplazo; no aplicados):

| Archivo | Dónde | Cambio |
|---|---|---|
| `IA/` (pedido al otro chat, no lo cambia este agente) | `ChannelClassifier` / `SpectralOccupancyMap` / `CognitiveEngine` | **(v11; los puntos (1), (2) y (4) están reemplazados por la fila de la v12)** **(v11, R11-1; reemplaza los puntos (1) y (4) de la fila de la v10.)** (1) **Máscara de A:** para decidir o confirmar un canal X ≠ A en una captura donde el canal activo A sea visible, los bins de f_A ± 3.2 MHz se fijan a 0 dB sobre el piso **antes** de `escalar_entrada` y de la CNN. Hace falta una pasada con máscara para los otros canales y una sin máscara para A, solo en la VS1. (2) **Bloqueo:** una captura en la que A se lee ocupado (VS1) o marcada por el detector no libera ni confirma ningún canal (sí los ocupa). Una captura marcada no se descarta. (3) **Captura `tx_deshabilitado`:** sin exclusión por fuga solo en el arranque, o en HD si MT-12 deja la fuga remota bajo el piso. (4) **Prueba exigida en `IA/`**, con `modelos_v3` y con cualquier candidato a promover (hoy `modelos_v3b_ens`): caso pareado **"primario en A + UL" con un vecino débil** (VS1, ISDB-Tb de 30 dB en A + UL de 25 dB, ISDB-Tb de −8 dB en X): X no pasa a libre ni sale de `pendiente_vs1` (referencia 0/60 con (a)+(b); 46/60 y 60/60 sin ellas, `ESQ/logs11/ia_*_vs1_evac30.txt`). Más: VS1 con UL de 25 dB en A; VS2 con fuga de 60 y 70 dB en A, con y sin UL. Ninguno puede dar más libres en X que la referencia sin nada en A. El script de referencia es `ESQ/ia12.py` |
| `claudedocs/protocolo_mediciones.md` | MT-09 | **(v11)** Además de lo de la v10: medir T_off y T_on del módulo TX con su asentamiento. Criterio: T_off + T_on ≤ 19.5 ms para habilitar la captura en HD planificado (§9.2) |
| `claudedocs/protocolo_mediciones.md` | MT-12 | **(v11)** Además de la fuga propia en RX2 (v10): (a) **fuga de portadora del TX remoto** (Cliente con el TX habilitado sin tramas) en RX2 del Gateway, a través del banco o del enlace, en f_A y en el tramo del alias para Δ = 18 y 36 MHz (k = 3 y 6; **(v13)** corregido en la fila de MT-12 de la v13: todas las \|k\| ≡ 0 o 1 mód 3, \|k\| ≥ 3, en la zona de ±3.2 MHz). Decide si la captura `tx_deshabilitado` en HD limpia el alias (R11-4); (b) **nivel del UL remoto en RX2 del Gateway en 4a-4**, con RX2 en la antena de sensado, en la VS1 y la VS2 (riesgo de Pd del detector, §9.2) |
| `TRANSMISION/pruebas/README.md` | Lista de migraciones | Además de lo de la v10: reglas (a) y (b) de R11-1 (lado transmisión: geometría y f_A que el `CognitiveEngine` entrega con cada captura), detector con NDC = 16 y e simétrica, colocación de la captura con 100 µs de margen, pisos del control por W, captura con el TX deshabilitado en HD, backoff de R11-5 (la espera se cumple en el canal nuevo, §30-5) |

**(v10) Cambios agregados por la ronda 10** (texto de reemplazo; no aplicados):

| Archivo | Dónde | Cambio |
|---|---|---|
| `IA/` (pedido al otro chat, no lo cambia este agente) | `SpectralOccupancyMap` / `CognitiveEngine` | **(v10; los puntos (1) y (4) están reemplazados por la fila de la v11)** **(v10, reemplaza el pedido R9-4 de la v9 y el R8-6 de la v8 en lo que se contradicen.)** (1) **Captura marcada por el detector de contaminación (R10-1): solo ocupado.** Pasa por la CNN, puede subir la ocupación de cualquier canal y nunca libera ni confirma un `pendiente_vs1`. No se descarta. (2) **Exclusión de la fuga (R10-3):** el tramo de Δ_a = ((Δ + 9.216) mod 18.432) − 9.216 MHz y sus dos vecinos, para \|Δ\| > 9.216 MHz, salvo los Δ que MT-09 libere. Hasta que MT-09 exista, se excluye para todo Δ. (3) **Un canal con algún tramo excluido no se libera ni se confirma con esa captura.** La zona DC y los tramos fuera de la banda útil por el borde (regla de `FRACCION_DECISION`) **no** son exclusión. (4) **Confirmación con el TX deshabilitado:** una captura marcada `tx_deshabilitado` no tiene exclusión por fuga y puede liberar y confirmar cualquier canal. El `CognitiveEngine` las pide en el arranque, tras un salto y al volver de un enlace caído, y a demanda pasado T_conf. (5) Se retira la categoría "sin verificación de UL" de la v9: no existe. (6) Se mantiene R8-6: el canal activo no se lee en capturas con el LO de RX ≠ LO de TX. (7) **Prueba en `IA/`:** canal X libre con la fuga en f_X + 6k para k = 3 y 6 (alias dentro de X) y para k = 2 y 4 (fuera); X no pasa a libre con las capturas de k = 3 y 6 en ninguna de las 5 geometrías (`ESQ/alias10.py`), sí con k = 2 y 4, y sí con una captura `tx_deshabilitado`. Una captura marcada con X libre no lo libera, y una marcada con un primario en X lo deja ocupado |
| `IA/inferencia.py` | Fila (v8, R8-6) de la tabla "(v7) Requisitos para el chat de IA" de arriba: "si \|f_TX − f_LO_RX\| cae entre 9.216 y 18.432 MHz, excluir el tramo donde cae el alias…" | **(v10)** Esa regla de alias es la estrecha de la v8, reemplazada por la general de R9-4 y acotada por R10-3 (fila anterior). Se deja en la tabla solo como historia; el pedido vigente es la fila anterior |
| `claudedocs/protocolo_mediciones.md` | MT-09 | **(v10)** Además de lo de la v9: (a) **fuga y alias con el módulo TX deshabilitado** (no en ceros), en la VS1 y con Δ = ±12, ±15, ±18, ±20, ±30 y ±36 MHz (los k = 3 y 6 de R10-3). Si con el TX deshabilitado la fuga del LO sigue sobre el piso, se pasa al camino de mover el LO de TX; (b) **tiempo de deshabilitar y habilitar el TX** hasta que el AD9361 vuelve a régimen; (c) **banda útil y atenuación del filtro de diezmado** en el alias (Δ_a para Δ = 18 y 36 MHz). El "piso con el TX en ceros como referencia del detector" de la v9 se retira: el detector de R10-1 no usa piso |
| `claudedocs/protocolo_mediciones.md` | MT-12 (aislamiento intra-placa TX1→RX2) | **(v10)** Agregar el **nivel de la fuga de portadora en RX2** con el TX habilitado sin tramas, en la VS1 y en la VS2 (el dato de la fuga que §9.2 atribuía a MT-11; es MT-12, que mide hacia RX2) |
| `TRANSMISION/pruebas/README.md` | Lista de migraciones | Además de lo de la v9: detector por CP de R10-1 (reemplaza R9-5), red del bin DC con la SIC apagada y reinicio de la CPE (R10-6), criterios 12 (por realización) y 13 (nuevo) de la Prueba 17, y casos de varias VS2, HD con d > 2, `fase_vs1` = 127 en HD, y vuelta a FD en la Prueba 18 (la VS1 HD en j+18 se retira, §30-5) |

**(v10) Salidas versionadas que faltaban en la lista de la v9** (`git ls-files TRANSMISION/pruebas`, solo lectura; la v9 listaba solo los `test_output.txt`):

| Archivo | ¿Se regenera? | Por qué |
|---|---|---|
| `fase1_unitarias/prueba02_tuntap_pdu_lectura/flowgraph_lectura_output.txt` | No | Lectura de `tun0` a PDU: no usa MAC, FEC ni trama |
| `fase1_unitarias/prueba03_tuntap_pdu_escritura/tcpdump_output.txt` | No | Escritura de PDU a `tun0`: ídem |
| `fase1_unitarias/prueba05_fec_roundtrip/test_puncturing_r34_output.txt` | Sí | Perforado 3/4 con el decodificador nuevo (`fec.cc_decoder`) y la corrección de `decode_ccsds_27_fb` (§10) |
| `fase2_integracion_por_pares/prueba08_tun0_tuntap_mac/frames_mac.txt` | Sí | Bytes de los frames con la MAC v2 (§5) |
| `fase2_integracion_por_pares/prueba08_tun0_tuntap_mac/verificacion_output.txt` | Sí | `verificar_frames.py` valida la MAC v2 |
| `fase2_integracion_por_pares/prueba09_mac_fec_mod_stream/simbolos_stream.txt` | Sí | Los símbolos dependen de los bytes de la MAC v2 y de `TIPO_*` |
| `fase2_integracion_por_pares/prueba09_mac_fec_mod_stream/verificacion_output.txt` | Sí | Ídem |
| `fase3_loopback_completo/prueba12_txrx_loopback_tun0/flowgraph_output.txt` | Sí | Loopback con MAC v2, trama nueva y cabecera de 88 bits |
| `fase3_loopback_completo/prueba12_txrx_loopback_tun0/payloads_entregados.txt` | Se re-corre; se regenera si cambia | Los payloads de IP no cambian, pero el orden y la fragmentación sí pueden |
| `fase3_loopback_completo/prueba15_throughput_sostenido/benchmark_output.txt` | Sí | Throughput con el decodificador nuevo y las capacidades de §5.2 |

**(v9) Salidas versionadas a regenerar con la migración.** Los `test_output.txt` en git son estos (`git ls-files`, solo lectura):

| Archivo | ¿Se regenera? | Por qué |
|---|---|---|
| `fase1_unitarias/prueba04_mac_encap_decap/test_output.txt` | Sí | MAC v2 (§5), `decapsular` valida |
| `fase1_unitarias/prueba05_fec_roundtrip/test_output.txt` | Sí | Corrección del bug de `decode_ccsds_27_fb` (§10) y `fec.cc_decoder` |
| `fase1_unitarias/prueba06_mod_demod_roundtrip/test_output.txt` | Sí | MCS 0-9 (64/256-QAM, §2.1) |
| `fase1_unitarias/prueba07_pdu_tagged_stream/test_output.txt` | Se re-corre; se regenera si cambia | Depende de los largos de frame MAC v2 |
| `fase2_integracion_por_pares/prueba10_ofdm_tx/test_output.txt` | Sí | Rejilla de 454, D-A, CP 1/4 |
| `fase2_integracion_por_pares/prueba11_rx_completo/test_output.txt` | Sí | Ídem, más la cabecera v2 de 88 bits blanqueada y el SNR por residuo |
| `fase3_loopback_completo/prueba13_canal_sintetico/test_output.txt` | Sí | Trama nueva |
| `fase3_loopback_completo/prueba14_paquete_grande/test_output.txt` | Sí | MAC v2 y fragmentación por capacidad |
| `fase4a_banco_cableado_fd/prueba4a1_aislamiento_intrachip/test_output.txt` | No | No usa la trama ni la MAC |

La Prueba 16 no tiene `test_output.txt` versionado: su resultado (25/25) va en el README y se actualiza con la cabecera nueva. Las Pruebas 17 y 18 son nuevas y versionan el suyo al crearse.

**(v7) Revisión por grep (solo lectura)** de `#25[2-9]`, `254/25`, `254–257`, `254-257`, `4.307` y `90-110` en `*.md` y `*.py` del repo (sin `venv/`, `.git/` ni datasets). Todas las apariciones están en esta lista o en la de D-A, salvo estas, que **no se cambian** y por qué:

| Aparición | Por qué no cambia |
|---|---|
| `README.md` líneas 182 y `brief_…` línea 93, `riesgos_…` líneas 25 y 33, Prueba 4a-1 (`README.md` líneas 9, 170 y 174; `calcular_aislamiento.py` líneas 87-89) | 90-110 dB como requisito del FD **de campo** con antenas (Problema 1): es correcto en ese contexto. Solo cambian los usos como gate del banco (§0.3) |
| `README.md` líneas 316-317, 330 y 357; `ofdm_symbol.py` líneas 3, 13, 28, 49-55; `rx_chain.py` línea 40; Prueba 10 `README.md` líneas 19, 48, 76, 102; Prueba 11 `README.md` línea 48; `inband_control.py` líneas 6, 50, 54, 227, 476, 511 | Ya están en la lista de D-A o de PHY (rangos de líneas) |
| `.claude/agents/tvws-transmision-proposer.md` línea 32 | Ya está en la lista de D-A; lo edita una persona |
| **(v8)** `LINK_BUDGET/app.py` línea 329 ("…frente a los 90-110 dB típicamente necesarios en IBFD") | Texto de la calculadora sobre el FD **de campo** (IBFD con antenas): correcto en ese contexto. No es un gate del banco |
| **`IA/README.md` línea 39** (diagrama: "Control in-band: subportadoras OFDM #254/256/257") | **Pendiente para el chat de IA** (este agente no toca `IA/`). Además de D-A, la línea tiene un error previo: el #256 es el DC nulo, no un bin de control. Texto propuesto: "Control in-band: DL #254/#255/#257, UL #252/#253/#259 (#256 = DC, nulo)" |

---
## 13. Pruebas

### 13.1 Prueba 17: canal FD sintético (fase 3, sin hardware)

**Montaje:**

- Dos cadenas completas con la rejilla común y la numerología de campo (CP 1/4, 20 símbolos), trama FD de 13230 muestras con guarda común y UL desde el símbolo 10 (§9.1).
- Deseado con SNR ajustable, ecos p16 o eco40.
- SI propia de 17 taps.
- Imperfecciones de TX: EVM −40 dB, PN 0.13°, imagen −50 dB, fuga −32 dBc con el TX habilitado todo el tiempo.
- DC estático del lado RX: 0 y −20 dB respecto del deseado (`dc_rx_db`).
- |CFO| ≤ 0.12 subportadoras.
- ADC de 12 bits.
- **El TX propio transmite al menos una trama más allá de la última trama deseada que se evalúa (M5).** Si la implementación no puede, las estadísticas excluyen la última trama deseada (f = F−1).

La referencia es `ESQ/sim_fd6.py` (`lado="gw"` y `"cli"`, `adapt=True`, `tono2=True`, todos los bins propios, `IDX_PRE` sin los bins de control). El simulador todavía no implementa la histéresis ni el periodo de decisión de §9.3: la Prueba 17 debe implementarlos y verificarlos.

**Barrido:**

- SIR_in ∈ {+40, +30, +20, +10, 0, −10, −20, −30, −40}.
- SNR ∈ {39, 28, 15}.
- Δ ∈ {−120, −64, 0, +4}.
- CFO ∈ {0, 0.12}.
- M = 20.

**Criterios de aprobación:**

1. **Profundidad de SIC** ≥ 36 dB para todo Δ ∈ [−120, +4] y |CFO| ≤ 0.12, con EVM −40 dB. Referencia: 39.3 dB [V `ESQ/logs6/prof_*.txt`].
2. **Modelo**: SINR de datos dentro de ±1.5 dB del modelo §9.4. G sale del criterio 1. E se calibra **en SIR_in = 0** de la misma corrida (CPE por símbolo). **(v16, R16-12)** El modo "CPE por trama" ya no existe, así que no hay una segunda calibración.
3. **Nunca peor que sin SIC, dentro de la histéresis (v16, R16-12)**: SINR(con la elección de R16-14) ≥ SINR(sin SIC) − **2.5 dB** en todos los puntos del barrido, **(§30-9) promediado en ≥ 8 VS1 seguidas** por punto, sin contar la primera elección después del arranque (2 dB de histéresis más 0.5 dB de error). Una ventana suelta no sirve como criterio: el verificador vio 2.84 dB a +29 dB. Referencia [V `ESQ/ia18/crit3.py`, `logs/crit3.txt`, 3000 VS1 por punto, incluso arrancando en el modo equivocado]: con 8 VS1 la pérdida máxima es 1.87 dB entre +22 y +29 dB; con 4, 2.15 dB; con 1, 4.0 dB. Fuera de la zona del cruce (SIR_in entre +22 y +29 dB) la tolerancia sigue siendo 0.5 dB.
4. **Control sin SIC**, en las dos direcciones (UL en el Gateway, DL en el Cliente): 0 fallos en ≥ 299 palabras por punto en SIR_in = −5 dB, para cada esquina de Δ ∈ {−120, +4} × CFO ∈ {0, 0.12}. Evidencia: 320/320 en las 8 esquinas (`ESQ/logs6/nosic_*_-5.txt`). Los puntos fuera de ese rango (Δ = +16, SIR_in −10) se reportan pero no se exigen.
5. **Control con SIC**, en las dos direcciones, con M = 20:
   - Se exige 0 fallos en ≥ 600 palabras por punto en SIR_in = **−27 dB** (piso medido de §9.5), en cada esquina de Δ ∈ {−120, 0, +4} × CFO ∈ {0, 0.12}. Evidencia [V, CP 1/4]: 600/600 en las 12 esquinas, `ESQ/logs6/ctl_gw_<Δ>_<CFO>_-27.txt` y `ESQ/logs6/ctl_cli_<Δ>_<CFO>_-27.txt`.
   - El gate operativo de −24 dB (−27 dB más 3 dB de margen elegido) también se verifica, con 0 fallos en ≥ 600 palabras en las mismas 12 esquinas. Evidencia [V, CP 1/4]: 600/600 en las 12, `ESQ/logs6/ctl_*_-24.txt`.
   - Se reportan sin exigirse −30 y −33 dB (`ESQ/logs6/ctl_*_-30.txt`, `ctl_*_-33.txt`).
6. **Ninguna palabra aceptada falsa**: 0 palabras con CRC correcto y contenido distinto del transmitido, en todo el barrido (en mis corridas: 0).
7. **PER con el gate**: con el gate §9.6 aplicado, PER de 1500 B ≤ 10 % al primer intento y ≤ 1 % tras HARQ.
8. **VS1 FD**: 4 tramas DL omitidas desde una trama par j y las UL j+1..j+4 del calendario de VS1. El Cliente no transmite durante el silencio. **(v8)** El calendario sale de `fase_vs1` (R8-1); los casos de calendario están en la Prueba 18 y aquí se corre uno de punta a punta: el Cliente aprende la fase de las cabeceras DL de la cadena completa (con SIC, SIR_in −24) y calla exactamente las UL j+1..j+4 en 10 VS1 seguidas. El silencio común dura 33 290 muestras a 6.144 MSPS = 99 870 muestras a 18.432 MSPS (5.418 ms), y debe ser ≥ 76 800 muestras a 18.432 MSPS (los 4.17 ms que requiere la captura VS1).
9. **Regla del UL en FD (v7, R7-2)**: si se borra el preámbulo del DL k (o de hasta 3 DL seguidos, **(v8)** con el contador confirmado: R8-3), el Cliente **transmite igual** el UL k+1 (slot vacío si no tiene datos); desde la 4.ª trama DL sin cabecera aplica la regla de respaldo (criterio 9a). Con 24 DL seguidos sin detectar fuera de VS1/VS2, el Cliente declara el enlace caído, deja el TX habilitado sin tramas (con la red del tono activa) y al volver a detectar DL pasa por la secuencia de arranque. En HD (4a-3) rige la regla de campo: sin DL k no hay UL k.
9a. **(v8) Respaldo sin contador (R8-3)**: borrando todas las cabeceras DL desde la trama k, el Cliente sigue con "UL en todas las tramas" hasta la k+3 y desde la 4.ª trama DL esperada sin cabecera pasa a "UL k+1 solo tras DL k"; con la primera cabecera válida vuelve.
9b. **Slot vacío (v7, R7-1)**: en FD ninguna trama propia fuera de las VS1, VS2 o del enlace caído sale en ceros: un slot sin datos lleva preámbulo, cabecera (N_frames = 0), pilotos, control y relleno conocido, y el RX remoto lo acepta sin entregar frames.
10. **Preámbulo y geometría**:
    - El preámbulo propio no tiene energía en los seis bins de control. Con SIR_in −10 dB, Δ 0, CFO 0 y sin SIC, el control deseado da 0 fallos en ≥ 299 palabras en los dos lados (referencia: 320/320, 30.7 dB; con el preámbulo de hoy, 174/320 y 186/320) [V `ESQ/logs6/pre_*.txt`].
    - La guarda de 430 muestras cae en el mismo intervalo absoluto en las dos direcciones: los inicios de símbolo propios y deseados coinciden (Δ = 0) en toda la trama.
11. **Adaptación de la SIC (reescrito en la v16, R16-12 y R16-14)**: dos modos, "apagada" y "CPE por símbolo con rampa". El modo se elige por el SINR medido en pilotos con los dos modos sobre las mismas muestras, con **2 dB de histéresis**, y solo cambia en la trama siguiente a una VS1.
    - **Estado inicial (M6):** la prueba arranca desde un estado convergido. FD se habilita después de la estimación en HD (§9.3, paso 5) en "CPE por símbolo con rampa"; el cambio que pueda ocurrir en la **primera** VS1 después de habilitar FD **no se cuenta**.
    - **Barrido lento:** SIR_in variando 1 dB por VS1 (~151 ms) entre +40 y −10 dB, ida y vuelta, con CFO de la SI de 3, 30, 100, 300 y 1000 Hz y en los dos lados. Exige **exactamente un cambio de modo por sentido**. Referencia: 1.00 en 400 cruces por punto (`ESQ/ia17/logs/hist17.txt`).
    - **Punto fijo cerca del cruce:** SIR_in fijo de +22 a +30 dB, en pasos de 1 dB, ≥ 100 VS1 por punto. Exige **≤ 15 cambios por cada 100 VS1** en el peor punto, y **0 cambios** (después del inicial) con SIR_in ≤ +22 o ≥ +29 dB. Referencia: ≤ 8 por 100 entre +24 y +27 dB, y 0 fuera. Con 1 dB de histéresis la prueba tiene que ver ~35 por 100.
    - **Independencia del CFO:** el modo elegido a SIR_in ≤ +20 dB es siempre "CPE por símbolo con rampa", y a ≥ +30 dB siempre "apagada", con cualquier CFO de la grilla. Con la regla por ρ de la v14 esto falla desde ~20 Hz.
    - **Referencia de SINR de datos** (media; Gateway / Cliente):

      | SIR_in | "CPE con rampa", 3 Hz | "CPE con rampa", 100 Hz | "CPE con rampa", 1000 Hz | "Apagada" |
      |---|---|---|---|---|
      | +20 | 34.0 / 34.2 | 34.0 / 34.2 | 30.7 / 31.4 | 20.0 / 20.0 |
      | +22 | 32.0 / 31.8 | 31.6 / 32.0 | 26.7 / 27.1 | 22.0 / 22.0 |
      | +24 | 30.2 / 31.0 | 28.4 / 28.9 | 25.6 / 24.7 | 23.9 / 23.9 |
      | +25 | 29.3 / 29.1 | 27.4 / 27.2 | 24.7 / 24.0 | 24.9 / 24.9 |
      | +26 | 28.2 / 27.7 | 25.9 / 26.4 | 24.4 / 24.1 | 25.8 / 25.9 |
      | +28 | 27.2 / 27.0 | 25.0 / 25.7 | 24.6 / 24.6 | 27.7 / 27.7 |
      | +30 | 26.4 / 26.4 | 25.3 / 25.3 | 25.1 / 25.1 | 29.6 / 29.6 |
      | +34 | 26.3 / 26.4 | 26.2 / 26.0 | 25.9 / 26.1 | 32.9 / 32.9 |
      | +40 | 26.5 / 26.5 | — | 26.5 / 26.5 | 36.6 / 36.7 |
    - **MCS:** con SINR < 27.6 dB la OLLA no sube a MCS9, en ninguno de los dos modos.
12. **Bordes de la VS1, huecos largos y TX siempre habilitado** (decisiones de las rondas 6 y 7):
    - **Requerido:** el TX propio omite las 4 tramas de la VS1 (TX habilitado, sin tramas; desde la v7 con la red del tono por el bin DC) y se reanuda, mientras el deseado sigue transmitiendo. En las tramas del deseado que se solapan con el hueco y con la reanudación, el control cumple el criterio 5 y el SINR de datos no queda más de 1 dB por debajo del de las tramas lejanas al hueco. Referencia: 320/320 en los dos lados, peor trama a 0.1 dB de las lejanas (`ESQ/logs6/borde_*_ceros.txt`).
    - **(v7) Requerido (hueco propio largo):** el TX propio queda sin tramas (habilitado) durante **≥ 30 tramas** seguidas (caso del enlace caído), mientras el deseado sigue, con SIR_in = **−24 y −27 dB**, CFO 0.12, en los dos lados. Con la red de seguridad del tono (bin DC desde la primera trama del hueco) se exige 0 fallos de control en ≥ 600 palabras y que el SINR de control de cada trama del hueco no baje del de las tramas con SI. Evidencia [V `ESQ/hueco7.py <lado> largo <SIR> dc 15 1`, `ESQ/logs7/largo_<lado>_<SIR>_dc.txt`, hueco de 42 tramas, de la 19 a la 60]: 600/600 en los 4 puntos; SINR de control 39.5 / 37.7 dB (Gateway, −24 / −27) y 35.0 / 32.6 dB (Cliente), estable de la primera a la última trama del hueco. Sin la red (CPE congelada, v6): Cliente 226/320 en −24 y 154/320 en −27, con el SINR de control cayendo de ~29 a −0.7 / −3.7 dB; sin restar el tono: Cliente 2.6 dB en −24 y 1/320 en −27.
    - **(v8, ampliado en la v9; métrica fijada en la v10) Requerido, CFO de la SI y señal débil (M2/M9, R9-1, R10-6):** el hueco propio largo (≥ 30 tramas, los dos lados) se corre en la grilla completa:
      - SIR_in **−27, −24, −10, 0 y +10 dB**;
      - ε **0.12 y 0.25**;
      - CFO de la SI **3, 30, 100, 300 y 1000 Hz** (1000 Hz confirmado por el verificador; 300 Hz agregado en la v12; y el valor de MT-11 cuando exista);
      - además, SIR_in −27 y −10 dB con un DC estático del RX de −20 dB (3 y 100 Hz).

      **Métrica (v10): por realización.** En cada realización se toma el SINR de control de la peor trama del hueco, y se exige que **el mínimo sobre todas las realizaciones sea ≥ 25 dB**, con 0 fallos en ≥ 600 palabras. **(v12, R12-5)** Esto vale para todas las tramas que entregan control, que son solo las de W ≥ 2. Las tramas W = 0 y W = 1 no entregan control (§9.3 paso 5, punto 7), así que no hay piso intermedio. No se usa la media sobre realizaciones (la v9 no lo decía, y la media escondía realizaciones de 18.5 dB con ε 0.5). Se reporta sin exigir ε 0.5 (verificador: mínimo por realización 18.5-20.3 dB, `verif10/sim/resumen_sim10.txt`) y el caso combinado (PN 1°, 100 Hz, ε 0.25). Evidencia: con ε ≤ 0.25, mínimo por realización 28.3-30.6 dB (verificador) y 32.9 dB por trama en mis corridas de la v9.
    - **(v10, R10-6) Requerido, tras un reinicio de la CPE:** se re-sintoniza el LO de RX (una VS2) en medio de la corrida y se verifica que la historia de CPE se reinicia: ninguna CPE de antes de la re-sintonía entra en el ω de después (se comprueba inyectando un salto de fase de la SI en la re-sintonía; sin reinicio el control debe fallar, y la prueba lo detecta). **(v12, R12-5)** El control de las **tramas W = 0 y W = 1** no se entrega a `ConfirmadorControl` (se verifica que se borran), y las de W ≥ 2 cumplen 0 fallos y **≥ 25 dB** por realización en toda la grilla de CFO (3-1000 Hz). Referencia con ε 0.25: W = 0, 8.5 dB; W = 1, 13.0 dB a 300 Hz y 6.3 dB a 1000 Hz; W = 2, 26.5 dB en el peor punto (1000 Hz, DC del RX −20 dB). Además, con un Formato A en curso y una re-sintonía inyectada, el Cliente sigue confirmando el salto (2 recepciones de 18 entregadas) y la evacuación no cambia.
    - **(v10, R10-6) Requerido, b con la SIC apagada:** con el modo forzado a "apagada", SIR_in +20 y +40 dB y DC del RX de −20 dB, el control de la otra dirección cumple 0 fallos y ≥ 25 dB por realización (referencia 38.1-40.8 dB, `ESQ/logs10/m3/off_*`). La misma corrida sin restar el bin DC tiene que dar < 25 dB en el Cliente (15.9 dB), y la prueba lo detecta.
    - **(v11, R11-4) Requerido, deshabilitación planificada frente a falla:**
      - **Planificada** (captura con el TX deshabilitado, §9.2): solo en HD. Al deshabilitar, Ĥ_SI y el tono se marcan inválidos **antes** de que el TX se apague. Ninguna palabra ni frame se decodifica con ellos. La vuelta a FD pasa por los M = 20 slots de estimación en HD, igual que tras un salto. Como en HD no hay SIC, la captura no cambia el control ni los datos de HD: 0 fallos en el control de los slots RX de HD antes y después.
      - **Falla** (el TX se deshabilita sin planificar, durante FD): lo de la v6, detección por el estado del módulo TX y caída a HD. La prueba distingue las dos: una deshabilitación planificada no cuenta como falla ni dispara el gate.
    - **(v7, v8, v9) Requerido (fase HD de arranque):** modelo HD fiel (propio y deseado en slots alternos, sin solape; ADC con fondo de escala fijo), con el tono restado en los slots RX y re-estimado cada ciclo con el estimador de R9-1. El control del deseado en los slots RX da **0 fallos en ≥ 1200 palabras** con SIR_in −24 y −27 dB en los dos lados, y 0 en ≥ 600 con CFO de la SI de 30 Hz. Evidencia v9: 1200/1200, 33.9-38.1 dB (§9.3 paso 5). El modelo de la v7, que solapaba el deseado con la SI, se retira como evidencia.
    - **(v8) Requerido (fondo de escala):** el ADC simulado usa un fondo de escala fijo (el del punto de operación FD); la prueba verifica que las tramas FD antes y después de un hueco largo tienen el mismo SINR de control (±0.5 dB) que sin hueco.
    - **Requerido (secuencia de arranque):** **(v15, R15-6)** exento el silencio planificado de la VS1, que sigue R15-2 (criterio 14). Con el TX recién habilitado, el nodo no decodifica en FD hasta completar M = 20 slots propios de estimación en HD; la prueba verifica que ninguna palabra de control ni ningún frame se decodifica con una Ĥ_SI o un tono estimados antes de la última habilitación del TX.
    - **(v8) Requerido (re-estimación tras cambio de LO, M9):** se cambia el LO (salto, o re-sintonía de prueba) con un salto de fase aleatorio de la SI y un canal de SI nuevo. El nodo no decodifica en FD con la Ĥ_SI ni el tono del LO anterior: pasa a HD, completa M = 20 slots propios y vuelve a FD en "CPE por símbolo". Después de volver, el control cumple el criterio 5 y el SINR de datos queda a ≤ 1 dB del de antes del cambio. Se verifica además que, si se omitiera la re-estimación, el control falla (la prueba detecta el error).
    - **Requerido (detección de deshabilitación):** si el TX se deshabilita durante la operación (caso de falla), la SIC lo detecta por el estado del módulo TX y el nodo vuelve a HD hasta repetir la estimación. Se reporta, sin exigir, la sensibilidad al corte del tono (TX deshabilitado con corte exacto, adelantado 64 muestras y sin corte; referencia en §9.3, paso 5).

13. **(v10, R10-1; reescrito en la v11, la v12, la v13 y la v14, R11-1, R12-1, R12-3, R12-4, R13-2..R13-4 y R14-1..R14-6) Detector de contaminación y reglas de uso.** Captura de RX2 a 18.432 MSPS sintética, con los generadores de `verif12/det/g12.py` y el detector de §9.2 (NDC = 16, e simétrica, ETA = 0.30). Geometrías: VS1 (Δ = 0, 4.17 ms) y VS2 con Δ = ±3, +9, −15 y +21 MHz (1 ms).
    - **(v12) Falsas alarmas como tasa (requerido).** Sin UL, en la grilla de `verif12/det/` (ISDB-Tb modo 3 con GI 1/4..1/32 de −8 a +50 dB, modos 1 y 2 a 30 dB, ISDB en todos los canales de la captura; NTSC de −8 a +60 dB; LTE de 5 y 10 MHz; piso +1 a +3 dB; fuga de 45 a 70 dB con 0.5° y de 60 dB con 2°; imagen IQ) **más la TV adyacente de 30 a 60 dB con multitrayecto**. Se exige, con la cota superior de Clopper-Pearson al 95 % (una cola):
      - **VS1: ≤ 1·10⁻⁴** (0 marcas en ≥ 30 000 capturas, o la cantidad que dé esa cota). Una falsa alarma en la VS1 lleva a la extensión de R8-4 y puede bajar a HD.
      - **VS2 sin TV adyacente: ≤ 1·10⁻⁴.**
      - **VS2 con TV adyacente de 30-60 dB con multitrayecto: ≤ 1·10⁻³.** Una falsa alarma en la VS2 solo pierde esa VS2.
      - Referencia (verificador): VS1 0/17 600 (cota 1.7·10⁻⁴: **hay que correr más capturas para mostrar la cota exigida**); VS2 sin adyacente 0/70 000 (4.3·10⁻⁵); VS2 con adyacente 5/18 000, de las cuales 3/12 000 en `ady_2000.txt` (2.8·10⁻⁴, cota 5.8·10⁻⁴). La v11 pedía "0 por punto", que no se cumple con TV adyacente.
    - **Detección (requerido):** ≥ 199/200 con un UL de 5, 10 y 25 dB, y con un UL de 25 dB más una fuga de 60 dB, en todas las geometrías (referencia: 200/200). Se reporta sin exigir: UL de 0 dB (VS1 200/200; **VS2 180-187/200**, la v11 decía 200/200), −3 dB (0/200), UL más TV adyacente, UL más fuga de 70 dB (VS2 0/200), UL más primario en A.
    - **(v12) DL propio en el borde (requerido):** un DL propio de 50 dB que entra L muestras en el final de la captura (L = 0 a 2000, ≤ 108 µs) **siempre queda marcado por la regla (c) de timestamps** (≥ 200 capturas por punto, 0 sin marcar), y por lo tanto la VS1 no dispara D1. Se reporta aparte el detector solo: 0/200 marcas hasta 108 µs y 200/200 a 217 µs. Además verifica que el planificador deja ≥ 100 µs de margen a cada lado (centrando la captura en la VS1 FD: 624 µs) y que una ráfaga inyectada con un error de 150 µs en la latencia del camino TX queda marcada.
    - **(v12) Regla (a) generalizada (requerido), con los ONNX del repo (`modelos_v3` y `modelos_v3b_ens`) y el umbral de libre del repo.** En cada caso, X no puede salir libre más veces que en la referencia sin emisión propia del mismo modelo y la misma geometría; con ISDB-Tb de −8 dB en X, **0/60**:
      - VS1: UL de 25 dB en A, con y sin un ISDB-Tb de 10 y 30 dB en A.
      - VS2 con A en +3: fuga de 60 y 70 dB, con y sin UL de 25 dB.
      - **Alias (nuevo):** captura re-sintonizada en X con A a k = 2, 5, 8 y 11 canales (alias a −6.43, −6.86, −7.30 y −7.73 MHz), con alias de 60 y 70 dB, con y sin UL de 25 dB; y k = 4 y VS2 con A en +21 (alias a +5.57 y +2.57 MHz), donde **X tiene que quedar excluido** (no se libera ni con X limpio). **(v13)** La exclusión se evalúa **por tramo** (`mascara_tramos`): con A adyacente, X queda excluido en la VS1 centrada en X con A en +6 y en la VS2 con X en +3 y A en −3, y no en la VS1 de A ni en la VS2 del otro lado; para \|k\| ≥ 2, 48 de 74 en las 5 geometrías (referencia `verif13/misc/excl13.txt`). La prueba también corre la máscara sin la exclusión y tiene que ver X libre con NTSC −8 dB en k = 4 (referencia 9/60 con `modelos_v3`), para mostrar que la exclusión hace falta.
      - **A parcial (nuevo):** VS2 con A en +9 (fracción 0.43), con la parte plegada tapada en −9.43 MHz; fuga de 60 dB y fuga de 70 dB + UL.
      - Referencia: tabla de §9.2 (`ESQ/ia13/logs/`).
    - **(v12) Acción sobre A (requerido, R12-3):** con secuencias de VS1 con p_A de los dos ONNX: sin primario en A no hay D1 en 10 s; con p_A ≥ 0.95, D1 en la misma VS1; con p_A en [0.20, 0.95), D1 a más tardar en la 3.ª de las VS1 de confirmación si 2 de 3 no son libres, o al juntar 4 no libres en 10; nunca un estado que bloquee confirmar destinos por más de 2 VS1 extra seguidas sin decidir. Referencia: `ESQ/ia13/logs/regla_b13.txt`. **(v13, R13-2)** Las extras van por la extensión de R8-4 (+4 y +1 ciclos) y una extra marcada cuenta como no libre: con un Cliente que ignora la extensión, D1 con la 1.ª extra. **(v14, R14-5)** En HD las extras van omitiendo DL desde el j+6, con el Cliente sin silenciar; su fuga de 25-45 dB en las extras da no libre por la guarda.
    - **(v14, R14-1 y R14-4; reemplaza el punto de R13-1) VS1 con los dos TX silenciados y guarda (requerido).** VS1 de 4.17 ms con el LO en el centro de A, con al menos 5 modelos de ruido de fase: Wiener 0.5° y 2° con −140 dBc/Hz, y los perfiles de PLL `pll`, `plld` y `plld2` de `verif14/ia/g14v.py`. Los modelos de PLL son obligatorios. Dos ONNX. Se exige:
      - **fuga residual de 5 a 20 dB sin primario** (**(v15, R15-7)**): con la **CNN sola**, 0 VS1 con A no libre en ≥ 3000 VS1 por ONNX (cota 95 % ≤ 1·10⁻³); **con la guarda**, 0 VS1 no libres solo con 5-15 dB. A 20 dB la guarda dispara en el 88-96 % por el error del estimador (verificador, `verif15/logs/pa15v_fuga.txt`), lo que es una lectura segura. Se requiere 0 D1 por emergencia;
      - **primario débil con fuga residual de 10 y 20 dB** (ISDB-Tb −8, −6 y −4 dB; NTSC −8, −6 y −4 dB): la fracción no libre no baja más de lo que da la estadística (≤ 3/100) respecto de la misma VS1 sin fuga;
      - **primario fuerte (lo que rompió la v13):** ISDB-Tb y NTSC en A de +30, +55, +62, +65 y +70 dB, sin fuga. **Toda VS1 juzga a A**, y A sale no libre en 60/60 con los dos ONNX, con D1 en la misma VS1. La guarda (L_DC > 20 dB) también da no libre desde +55 dB;
      - **guarda:** con fuga de 25, 30 y 45 dB (un TX que no se silenció), toda VS1 con L_DC > 20 dB cuenta como no libre, aunque la CNN dé p_A < 0.20. Se verifica con el NTSC de −8 dB y 45 dB de fuga (`plld2`), donde el ensamble solo da 0.05 no libre;
      - se reportan, sin exigir, las tablas de fuga residual de 25-30 dB (`pll`: 0.47 / 0.39 con el ensamble) y de primario con 30-45 dB de fuga;
      - referencia: `ESQ/ia15/logs/` (tablas de §9.2 (d)).
    - **(v13, R13-1) Retirado en la v14:** L_DC por niveles, la máscara de ±0.5 MHz, el modo HD con VS1 con el TX deshabilitado y el "piso calibrado con el TX en ceros". La prueba ya no los corre.
    - **(v13, R13-3) D1 sin destino confirmado (requerido):** con Top 4 vacío o con todas las confirmaciones de más de 30 s, un D1 deja el TX de A deshabilitado antes de 300 ms y pasa a Targeted Rendezvous (o al arranque sin lista). **(v14, R14-6)** Antes de la primera baliza en un canal X de Top 4, el Gateway lo confirma con una captura de geometría VS1 con el TX silenciado. Se verifica que no se emite ninguna baliza en un X con un ISDB-Tb de −6 dB, y que con los 4 ocupados se pasa al canal de arranque con la misma confirmación. El Cliente, después de K = 3 pasadas por Top 4 sin baliza, va al canal de arranque, y no transmite en ningún momento sin haber recibido un DL. **(v15)** Las fases y los plazos son los de §9.2 (d) (**(v16)** R16-5 a R16-11, Prueba 18).
    - Una captura marcada o con A no libre no libera ni confirma ningún canal, y sí puede marcarlos ocupados.
    - **Δ grande:** con \|Δ\| = 12, 15 y 20 MHz y el UL en el canal activo, el detector corrido por Δ da el mismo M que corrido por Δ_a (mismas muestras).
14. **(v14, R14-2; rehecho en la v15 y en la v16, R16-1 a R16-4) Vuelta del TX después de la VS1 (requerido).** Modelo `ESQ/ia17/sim17.py` (el `sim16v.py` del verificador más la ventana creciente, la CPE en tiempo real y el residuo en pilotos) con `ESQ/ia17/s17.py`.
    - **Geometría real de S** (j = 30):
      - En el Cliente se omiten los UL j+1..j+4 y los DL j..j+3; en el Gateway, al revés.
      - El TX está apagado solo dentro del silencio común: [(j+1)·P + 6400 muestras + 0.1 ms, (j+4)·P − 0.3 ms).
      - El UL j+4 del Cliente sale en ceros con su fuga.
      - La fuga cambia ±6 dB con fase nueva y la SI da un salto de fase en T_on. SIR_in es el de antes del silencio.
      - En el Cliente, la 1.ª trama con W ≥ 2 es el DL j+7: pierde 3 palabras (DL j+4..j+6), entre ellas la 1.ª repetición del Formato A del DL j+6. No cambia ninguna latencia: el Formato A se repite 20 veces y el `ConfirmadorControl` pide 2. En el Gateway la 1.ª trama con W ≥ 2 es la j+6.
    - **Grilla:** los dos lados, SIR_in −27, −10 y +10 dB, CFO de la SI de 3, 30, 100, 300 y 1000 Hz, fuga ±6 dB.
    - **Requerido, control:** 0 fallos en las tramas con W ≥ 2 y 0 palabras falsas. SINR de control ≥ 11.5 dB por palabra a −27 dB y ≥ 25 dB a −10 dB. Referencia [V `ESQ/ia17/logs/r152.jsonl`, `lee17.txt`; 8 semillas por punto, 60 puntos]:

      | Lado | −27 dB: media antes → después (mín) | −10 dB: después (mín) | +10 dB: después (mín) |
      |---|---|---|---|
      | Gateway | 14.6-15.0 → 14.2-14.5 (12.0) | 30.9-31.0 (27.1) | 41.0-41.7 (35.9) |
      | Cliente | 14.2-14.5 → 14.4 (12.3) | 30.9-31.0 (27.1) | 41.0-41.7 (36.6) |

      Con 1000 Hz, el Cliente a −27 dB da 14.4 dB (mín 12.6). La v15 daba 11.4 (9.6) porque ajustaba la recta de CPE sin contar la guarda interna del UL (R16-3).
    - **Requerido, recuperación de datos (R16-2):** con la ventana creciente, el SINR de datos a −10 y +10 dB, en los dos lados, vuelve a **≤ 1 dB del de antes del silencio cuando la ventana junta 20 tramas** (≈ 43 ms), y a ≤ 1.5 dB con 8 a 10 tramas. Referencia, diferencia contra el valor de antes (media; peor punto de la grilla):

      | Tramas en la ventana | Gateway −10 | Gateway +10 | Cliente −10 | Cliente +10 |
      |---|---|---|---|---|
      | 1.ª con W ≥ 2 (2 a 3 tramas) | −0.9; −1.2 | −2.4; −3.0 | −1.4; −2.0 | −5.1; −5.6 |
      | 5 a 7 | −0.6; −0.9 | −1.4; −1.8 | −0.5; −0.8 | −2.2; −2.7 |
      | 10 a 12 | −0.5; −0.7 | −0.7; −1.3 | −0.2; −0.3 | −1.0; −1.3 |
      | ≥ 20 | −0.4; −0.5 | −0.1; −0.6 | 0.0; −0.1 | 0.0; −0.4 |

      A −27 dB la diferencia es ≤ 0.8 dB desde la 1.ª trama. Con la ventana fija de 1 trama de la v15, el Cliente queda en −3.1 dB (a −10) y en −8.2 dB (a +10) **hasta la VS1 siguiente**; la prueba tiene que ver esa pérdida al fijar la ventana en 1.
    - **Requerido, control de profundidad (R16-1):** el control compara el residuo en los pilotos del deseado, promediado en las tramas propias 20 a 23 desde T_on, con la media de las 10 tramas anteriores al silencio. Dispara con > 3 dB.
      - **0 disparos en toda la grilla con ganancia 0** (los 60 puntos).
      - **Disparo siempre con +6 dB de ganancia de la SI a SIR_in −27 y −10 dB.**
      - Referencia [V `ESQ/ia17/prof17.py`, `logs/prof17.txt`]:

        | Cambio de la SI en T_on | SIR_in −27 dB | −10 dB | +10 dB |
        |---|---|---|---|
        | Ninguno (fuga ±6 dB, 3 a 1000 Hz) | **0 / 160** | **0 / 160** | **0 / 160** (exceso máximo 2.8 dB) |
        | Retardo de 1 o 3 muestras | 0 / 32 | 0 / 32 | 0 / 32 |
        | −6 dB | 0 / 16 | 0 / 16 | 0 / 16 |
        | +1 dB | 0 / 16 | 0 / 16 | 0 / 16 |
        | +3 dB | 16 / 16 (exceso de 7 dB) | 16 / 16 | 0 / 16 |
        | **+6 dB** | **32 / 32** (16 a 20 dB) | **32 / 32** (16 a 19 dB) | 5 / 32 |

      - A +10 dB, +6 dB de ganancia no siempre dispara, y no hace falta: el SINR de datos baja de 35 a 33 dB y el control queda en 38.5 dB. Ahí el residuo lo pone el error de estimación, no la SI.
      - Evaluar antes no sirve: con 4 tramas en la ventana hay 36 disparos falsos en 160 a +10 dB, y con 8 tramas, 5 en 160.
      - El exceso (7 dB con +3, hasta 20 con +6) es mayor que el cambio de ganancia porque el ADC satura: su fondo de escala es fijo.
      - **Costo:** la falla se detecta a los 23 tramas (≈ 50 ms) de T_on. Con +6 dB a −27 dB el control falla durante esos 50 ms; con +3 dB falla el 9 % de las palabras.
    - **Requerido (§30-2), gate antes de volver a FD**, con un salto de ganancia de la SI que no se va. Se parte de FD con la SIC en régimen:
      - **Salto durante el silencio de la VS1.** +6 dB con SIR_in de −24 y −10 dB, y +3 dB con −24 dB: el control dispara y la fase HD mide el SIR_in nuevo (±1 dB).
        - Desde −24 dB queda en −27 o −30 dB, bajo el gate de −24 dB: **el enlace sigue en HD, con 0 vueltas a FD en 10 s**.
        - Desde −10 dB con +6 dB queda en −16 dB, sobre el gate: vuelve a FD **una sola vez**, con un MCS ≤ 6, y el control no dispara de nuevo en las 60 VS1 siguientes.
        - La prueba falla si el enlace alterna FD/HD. Con la regla anterior (volver siempre) tiene que verse FD por debajo del gate.
      - **Salto a mitad de intervalo entre dos VS1.** El control de profundidad **no** lo ve: en la VS1 siguiente la referencia ya incluye el salto. Se exige lo que hacen los mecanismos que ya están: si el control cae, vence el timeout de 24 tramas y el enlace se rearma en HD pasando por el gate; si no cae, sigue en FD con el MCS que da el SINR medido, sin palabras de control falsas. Referencia [V `ESQ/ia18/medio18.py`, `logs/medio18.txt` y `medio18b.txt`, 8 semillas por punto y lado]:

        | SIR_in antes | Salto | Hasta la VS1 siguiente (Ĥ_SI vieja): control / datos | Después (Ĥ_SI nueva): control / datos | Qué tiene que pasar |
        |---|---|---|---|---|
        | −24 dB | +6 dB | 0 % de palabras | ≤ 1.4 % de palabras | Si faltan ≥ 24 tramas para la VS1: timeout → HD, y el gate no deja volver. Si faltan menos (~36 % de los saltos): **sigue en FD con ≤ 1.4 % del control** |
        | −24 dB | +3 dB | ≤ 2 % de palabras | 98 %, 11 dB / 8 a 9 dB | timeout → HD si faltan ≥ 24 tramas para la VS1; si no, sigue en FD a −27 dB, en el piso medido del control |
        | −10 dB | +6 dB | 35 a 73 %, rachas de ≤ 14 tramas / −9.8 dB | 100 %, 12.7 dB / 9.9 dB | sigue en FD; los datos se pierden hasta la VS1 siguiente (≤ 151 ms) |
        | −10 dB | +3 dB | 100 %, 10 a 12 dB / −2.3 dB | 100 %, 24 dB / 22 dB | ídem |
        | +10 dB | +6 dB | 100 % / 10 dB | 100 % / 33 dB | sigue en FD |

        Las cifras de "después" son del Gateway en +10 y −10 dB, y de los dos lados en −24 dB. **Queda declarado:** desde −24 dB, con un salto de +3 a +6 dB que cae a menos de 24 tramas de la VS1 (~36 % de los casos), el enlace puede seguir en FD bajo el gate sin que nada lo avise. Control perdido después de la VS1: ~2 % con +3 dB, ~17 % con +4, 35 a 41 % con +4.5, 68 % con +5 y ≥ 98.6 % con +6 (verificador, `/tmp/claude-1000/s/890697729072/scratchpad/verif18/medio_v.txt` y `racha_cab.txt`). No se agrega un mecanismo para eso.
    - **Requerido (Ĥ_SI nueva en T_on):** con retardos de 1 y 3 muestras y con +1 dB, 0 fallos en W ≥ 2. El control queda a ≤ 0.6 dB del de antes con los retardos (14.4-14.5 dB a −27) y en 13.2-13.3 dB con +1 dB. Sin re-estimar Ĥ_SI, +0.5 dB lleva el control a 8.6 (Gateway) y 11.3 dB (Cliente), y los datos a −2.7 dB.
    - **Requerido (la prueba detecta los errores de la v14), por SINR (R16-4):** el criterio es la **media del SINR de control en las 5 primeras tramas con W ≥ 2 por debajo de 12 dB**.
      - Con el tono re-estimado incluyendo el UL j+4 en ceros, el Cliente a −27 dB da 5.0, 6.9, 8.3, 9.6 y 10.1 dB en esas tramas (mínimo por palabra 4.6) contra 14.2-14.8 dB en nominal. Puede no haber ningún fallo de decodificación (0 en mi corrida), así que contar fallos no sirve.
      - Con la ventana creciente el efecto se diluye y 8 tramas después vuelve a 11.9 dB: por eso se miran solo las primeras.
      - Sin re-estimar el tono, 143 (Gateway) y 200 (Cliente) palabras fallan.
      - Con el modo elegido por los umbrales de ρ de la v14 a 20-100 Hz, el control falla (verificador: 0/104 a −27 dB con 20 Hz).
    - **Requerido:** el silencio no cuenta como falla para el gate (§9.6) ni para la detección de deshabilitación del criterio 12. Es una deshabilitación planificada, en el silencio común.
    - **Se reporta:** el SINR de datos en los dos modos de SIC contra la tabla del criterio 11. Con 1000 Hz y −27 dB los datos bajan de 12.3-12.7 a 8.6-9.1 dB, antes y después del silencio: es el costo del CFO de la SI dentro del símbolo, no de la vuelta del TX.

### 13.2 4a-3 (HD): ya no hay regresión separada

Con D-B rechazada, 4a-3 usa la trama de campo. La regresión 4a-3 con CP 1/4 que pedía la v5 deja de aplicar. Lo que queda:

- 4a-3 se corre con la rejilla de 454 (D-A) y debe reproducir la Prueba 16 migrada (§12.3: `IDX_PREAMBULO`, control por dirección, cabecera v2, estimador nuevo).
- PER ≤ curva AWGN + 0.5 dB en p16.
- Control: 0 fallos en ≥ 299 palabras con SNR ≥ 5 dB, en las dos direcciones.

### 13.3 Prueba 18: MAC/HARQ (fase 1), comportamiento nuevo hoy sin prueba

Fragmentación por capacidad:

- 1500 B en MCS0-2 se parten en 4 / 2 / 2 fragmentos; 2042 B en MCS0, en 5.
- Reensamblado fuera de orden por frag_idx.

Tipos de frame:

- A-MSDU nunca fragmentado.
- `decapsular` rechaza `tipo` > 2 y bits reservados.

Deduplicación con ventana de 64.

HARQ:

- Chase entre MCS distintos.
- ACK_ref con la FIFO:
  - **Caso VS1 en HD** (UL k−2, UL k−1): 0 NACK espurios en 35 ciclos.
  - **Caso VS1 en FD**: ACK_ref = 4 sin vencer D_max (= 4 desde la v8).
  - **VS1 + preámbulo DL o UL perdido adyacente**: ACK_ref = 2 (HD) / **4** (FD, con R7-2) sin NACK espurio. **(v8)** En la regla de respaldo (R8-3) el mismo caso pide 5: vence D_max = 4, sale una RTX redundante y la deduplicación la elimina (se verifica que no se entrega duplicado).
  - Un slot no detectado no genera ACK y no deja retraso permanente en la cola (`ESQ/fifo_ack.py` como referencia).
- Vencimiento de D_max.
- Cabecera de portador perdida → RTX redundante deduplicada.

Vida (§6.4) y salto:

- **(v9)** VIDA_HARQ = 19 ciclos (HD) = 38 tramas (FD) desde la 1.ª transmisión (v6-v8: 15 / 30).
- **Casos exigidos** (referencia `ESQ/vida_v7.py`), en las dos direcciones de datos: VS1 + 2.ª transmisión perdida + un preámbulo **DL o UL** perdido en cualquier posición entre j−10 y j+20 → la 3.ª transmisión se combina con las dos anteriores (peor **sin VS2**: 25 tramas FD, 12 ciclos HD; **con VS2, 32 tramas FD y 14 ciclos HD**, caso de abajo; **también con datos DL cuando el preámbulo perdido es UL**). Sin perder la 2.ª, un preámbulo UL perdido: 20 tramas FD / 10 ciclos HD con datos DL. Con dos preámbulos DL o UL perdidos además de la 2.ª transmisión también (**(v8)** peor: **25 tramas FD con D_max 5 y 23 con D_max 4**, 13 ciclos HD; la v7 decía 26 tramas, que era la regla de la v6). La referencia pasa a `ESQ/vida_v8.py`, y **(v9)** a `ESQ/vida_v9.py` con la VS2 (abajo).
- Una RTX que terminaría después de 1.ª + VIDA_HARQ sale como transmisión nueva (bitmap_RTX = 0) y el RX no combina.
- Vaciado de HARQ y de la FIFO al saltar.
- **(v7)** En FD el Cliente no transmite el UL 2c−1 cuando el salto se ejecuta en el DL 2c, y la palabra de control del ciclo c−1 se confirma con el UL 2c−2 (§9.1).
- **(v7)** Regla del UL en FD (R7-2): el UL sale aunque falte el DL anterior; solo calla en el calendario de VS1 (UL j+1..j+4), en VS2 anunciadas y tras 24 tramas sin DL.
- **(v8) Calendario de VS1 (B1)**, con un modelo de eventos por trama del Gateway y el Cliente (sin PHY; las cabeceras se borran o se entregan según el caso):
  - **Ancla (v9, R9-3):** el Cliente arranca sin fase, en la regla de respaldo. Con la primera cabecera DL válida con `fase_vs1` = v en la trama t, calla en las UL j+1..j+4 con j = t + v, pero sigue en respaldo. Con una 2.ª cabecera concordante (misma j) pasa a "UL en todas las tramas" y calla exactamente las UL j+1..j+4 y las de cada VS1 siguiente (j + 70·m), para t par e impar y v en 1..70. Con `fase_vs1` = 127 no calla nada y queda en la regla de respaldo.
  - **(v9) Fase candidata:** con la fase confirmada en j, una cabecera inyectada que apunta a j' ≠ j hace que el Cliente calle en las UL de las dos VS1 hasta 2 cabeceras concordantes. Con 2 que apuntan a j', se mueve a j'. Con 2 que apuntan a j, descarta j'.
  - **La D0 de VS2 no mueve el calendario:** una VS2 anunciada con D0 en cualquier posición (incluso confirmada con ±1 ciclo) deja la VS1 siguiente en j + 70.
  - **Cliente sin contador:** borradas todas las cabeceras DL desde la trama k, el Cliente usa la regla de respaldo desde la 4.ª trama DL esperada sin cabecera (las tramas de VS1/VS2 programadas no cuentan) y vuelve a "UL en todas las tramas" con la primera cabecera válida.
  - **Contaminación y N = 1:** Cliente con la fase corrida ±1 y ±2 tramas (inyectado). El Gateway detecta el UL en la ventana, extiende el silencio a lo sumo 8 tramas y toma la captura cuando junta 4 tramas sin UL (un Cliente que deja de recibir cabeceras se calla por R8-3 dentro de la extensión). Con un Cliente que ignora la regla (sigue transmitiendo), **(§30-5)** al final de la extensión el Gateway dispara **D1 directo**: Formato A en el DL j+14 y evacuación ≤ 277.0 ms (N = 6: DL j+16, ≤ 281.3 ms), sin pasar a HD ni repetir la VS1. En el primer caso se exige una captura válida en ≤ 8 tramas + 4 tramas desde el inicio de la VS1 programada, y que la VS1 siguiente del calendario no se mueva.
  - **Silencio UL en una VS2:** con una D0 (c_i, d) confirmada en c_i y en c_i ± 1, no hay UL en 2c_i−3 .. 2(c_i+d)+1, el UL vuelve en 2(c_i+d)+2, y las tramas de la VS2 no cuentan para N_conf ni para el timeout.

- **(v9) VS2 y vida (R9-2)** (referencia `ESQ/vida_v9.py`):
  - D0 con d = 1 y d = 2 en todas las posiciones de j−24 a j+29 que no se solapan con la VS1, con el Cliente ubicando c_i con δ = −1, 0 y +1. Con la 2.ª transmisión perdida y un preámbulo DL o UL extra en j−10..j+20, la 3.ª transmisión se combina con las dos anteriores en las dos direcciones. Peor caso: **32 tramas FD** (datos UL, d = 2) y **14 ciclos HD**, ambos dentro de VIDA_HARQ = 38 tramas / 19 ciclos.
  - El `PlanificadorControl` rechaza una D0 con d > 2 cuando el modo es FD, y la parte en varias.
  - Una VS2 sin pérdidas deja vencer ≤ 6 ACK (≤ 7 con d = 3 inyectado a mano). Las RTX que salen de ahí se descartan por la deduplicación y no llegan a la capa superior.
- **(v9) Cambio de modo (R9-3)**, con el modelo de eventos por trama:
  - **FD → HD:** el Gateway pasa a `modo` = 0 en la trama k. Con todas las cabeceras entregadas, el Cliente no transmite ningún UL FD desde la trama k+1 y transmite el primer UL HD tras la 2.ª cabecera concordante. Borrando 1 de las cabeceras, el último UL FD es anterior a la 2.ª cabecera DL `modo` = 0 recibida.
  - **Cabecera espuria:** una sola cabecera `modo` = 0 inyectada en medio de FD (las demás en 1) deja al Cliente callado hasta 2 concordantes en FD, y vuelve a FD sin secuencia de arranque.
  - **HD → FD:** el Cliente sigue en "UL k solo tras DL k" hasta 2 concordantes con `modo` = 1, y entra a FD por la regla de respaldo.
  - **Evacuación con la VS1 contaminada:** el caso de extensión sin éxito de arriba (§30-5).

- **(v10) Varias VS2 y vida (R10-4)** (referencia `ESQ/vida_v10.py`, con `DMAX_FD=4`):
  - Dos D0 de d = 2, con G = 12 ciclos libres entre el fin de la 1.ª y el inicio de la 2.ª, con la 1.ª D0 en todas las posiciones de j−48−2G a j+24, con la VS1 antes, entre o después de ellas, y el Cliente ubicando c_i con δ ∈ {(−1,−1), (0,0), (1,1), (−1,1), (1,−1)}. Con la 2.ª transmisión perdida y un preámbulo DL o UL extra en j−30..j+20, la 3.ª transmisión se combina con las dos anteriores. Peor caso: **32 tramas** (datos UL) y 27 (datos DL), igual que con una sola VS2.
  - El `PlanificadorControl` rechaza en FD una D0 que empiece a menos de 12 ciclos del fin de la anterior, y la corre.
  - Con G = 10 inyectado a mano la prueba ve **41** tramas > 38 (verificador, `verif11/harq/log_dos_d2_G10.txt`; mi modelo daba 39, y la v10 citaba ese valor): la 3.ª transmisión sale como nueva (bitmap_RTX = 0). Así se verifica que la prueba detecta la violación de la regla.
  - Sin pérdidas, dos VS2 dejan vencer ≤ 12 ACK. Las RTX redundantes se deduplican y no llegan a la capa superior.
- **(v10) HD con d > 2 (R10-4):** D0 de d = 4, 8 y 16 en HD. Con d = 4 la 3.ª transmisión se combina (peor 16 ciclos ≤ 19). Con d = 8 y 16 (peor 20 y 28 ciclos) la RTX que vencería VIDA_HARQ sale como transmisión nueva sin combinar: se verifica que el RX no combina con un buffer vencido, que el frame se entrega una sola vez y que no queda estado HARQ colgado.
- **(v14, R14-3; reemplaza el punto de R10-5) `fase_vs1` en HD:** en HD todas las cabeceras DL llevan la fase real de la próxima VS1 HD (2 ciclos). El Cliente silencia su TX en esos 2 ciclos y no cambia la regla "UL k solo tras DL k". Dos cabeceras HD que apuntan a la misma trama j son concordantes; una HD y una FD nunca lo son (distinto `modo`). En la transición HD → FD el Cliente fija la fase con las 2 primeras cabeceras FD concordantes. Con las cabeceras borradas, el Cliente no silencia: la VS1 sale con la fuga remota (inyectada a 25 y 45 dB) y la guarda da A no libre (criterio 13).
- **(R11-5, §30-5) Vuelta a FD sin oscilación, con salto.** Cada extensión fallida termina en D1 en ≤ 277.0 ms y el enlace arranca en HD en el canal nuevo. Se corren 60 s y 10 min (referencia `ESQ/ia18/tope18.py`):
  - **Cliente que nunca calla en FD:** H = 70, 140, 280 y 560 ciclos, nunca menos, aunque cambie el canal. El 5.º salto deja FD deshabilitado en ≤ 6 s, con el evento `fd_deshabilitado`. **Exactamente 5 saltos en 60 s y en 10 min**, y el enlace sigue entregando datos en HD. En HD, 0 VS1 marcadas, también con 10 y 50 % de DL perdidos.
  - **Cliente que falla 1 de cada 11 VS1 FD:** 5 saltos y FD deshabilitado en ≤ 14 s.
  - **FD deshabilitado** se conserva en un salto por un primario y en un Targeted Rendezvous, y solo lo quita el rearme manual, que pone n = 0.
  - **Cliente que cumple, 24 h simuladas** con Pfa de 10⁻⁴ por VS1: nunca llega al tope (referencia: n máximo 2).
  - **Cliente que falla 1 de cada 31:** se reporta, sin exigir (referencia: 119 saltos en 10 min, sin llegar al tope).
  - **Cliente que cumple:** 0 saltos por esta causa y FD en ≥ 99 % del tiempo.
  - **Cliente que también contamina en HD** (UL sin DL, o fuga con L_DC > 20 dB y la CNN en libre): al 3.er evento en HD sin 30 VS1 HD limpias seguidas entre medio, el Gateway deja de emitir en ≤ 277 ms desde la VS1 programada, no entra en Targeted Rendezvous y emite `enlace_detenido_contaminacion`. Con un Cliente que contamina siempre, ≤ 3 saltos antes del cese. **Excepción (se reporta, sin exigir):** si contamina 1 de cada 31 VS1 no hay cese (referencia: ~127 saltos en 10 min).
  - **Fuga del Cliente solo en FD (§30-13):** UL callado y TX sin silenciar en la VS1 FD, L_DC > 20 dB y CNN en libre; en HD, limpio. Cada D1 sale por R12-3 en ≤ 285.6 ms (N = 4), y n y m no cambian. Se reportan los saltos en 60 s, sin exigir un máximo.
  - **n sobrevive** al salto y a un Targeted Rendezvous intermedio. Un salto por un primario no cambia n ni corta la racha. Cada 30 VS1 FD limpias seguidas bajan n en 1.
  - La prueba falla si se quita la espera: tiene que verse ~200 saltos en 60 s.
- **(§30-5) Retirada** la prueba de la VS1 HD en j+18 (R10-7, R12-2): ese camino ya no existe. Se verifica que después de una extensión fallida no hay ninguna VS1 HD en A.
- **(v12, cifras de §30-5) Latencia de proceso:** todo el modelo de eventos de la evacuación se corre con L_p = 0.10, 0.62, 4.40, 4.41, 6.69 y 8.71 ms. Con 4.40 el máximo es 294.2 ms; con 4.41, 298.5 ms; con 6.69 (N = 6) y 8.71 ms (N = 4 y HD) sigue < 300 ms, y con 6.70 y 8.72 ms la prueba tiene que ver ≥ 300 ms (referencia `ESQ/ia18/evac18.py`). En la migración a GNU Radio se mide L_p real, desde la última muestra de la captura hasta el Formato A en el modulador, y tiene que quedar **≤ 4.40 ms en el p99**.
- **(v11) Captura con el TX deshabilitado (R11-4)**, con el modelo de eventos por trama:
  - Nunca en FD: el `PlanificadorControl` rechaza la captura si el modo es FD y, a demanda, primero pasa a HD planificado.
  - En HD: con la D0 entregada y también con la D0 borrada, desde el último DL hasta el siguiente pasan ≤ 8 ciclos, y el Cliente no llega a su timeout de 12 ciclos ni deja el enlace por caído.
  - Ĥ_SI y el tono quedan inválidos desde la deshabilitación, y la vuelta a FD pasa por M = 20 slots de estimación.
  - La captura se marca `tx_deshabilitado` y queda sin exclusión por fuga **solo si** el dato de MT-12 de fuga remota en la zona tapada del alias (±3.2 MHz, R12-1) está bajo el piso. Si no, mantiene la exclusión.
  - En el arranque (ningún TX habilitado), la captura no tiene exclusión por fuga.
  - **(v12; cifra de la v14)** Con un primario que aparece en A al empezar la captura, la evacuación queda ≤ 294.2 ms (L_p = 4.40 ms, VS1 HD de 2 ciclos). El `PlanificadorControl` rechaza la captura durante una extensión y durante las tramas j..j+22 de una evacuación.
  - **(v12)** El paso a HD planificado y la vuelta a FD no cambian n del backoff ni la racha (R11-5).
  - **(v12)** T_off + T_on: se inyectan 19.5 ms (pasa) y 23.85 ms con T_retune 1 ms (el límite exacto: pasa sin margen); con 19.5 ms y T_retune de 3.1 ms también pasa, y con 3.3 ms no.
- **(v13; cifras de la v14) Confirmación de A en FD (R13-2):** tras una VS1 FD con A no libre, las 2 VS1 extra se piden por la extensión de R8-4, que empieza en el DL j+6 (con L_p coherente). Con el Cliente que cumple, D1 en **281.3 ms** (1.ª extra) o **285.6 ms** (2.ª extra). Una VS1 extra marcada cuenta como no libre. Con el Cliente que ignora la extensión, las extras salen marcadas y D1 sale en la 1.ª extra (281.3 ms).
- **(v13) D1 sin destino confirmado (R13-3):** con Top 4 vacío o vencido, el Gateway deja de transmitir en A (TX deshabilitado) dentro del mismo presupuesto de evacuación y pasa a Targeted Rendezvous; si no hay lista, al arranque. Se verifica que no queda ningún DL en A después de 300 ms del inicio del primario.
- **(v14, R14-1) Silencio de los dos TX en la VS1**, con el modelo de eventos por trama y T_off / T_on inyectados:
  - el T_off de cada nodo empieza en el fin del último UL (inicio del silencio común) y su T_on termina antes del primer DL después del silencio; ningún nodo cambia el estado del TX mientras recibe una trama deseada;
  - con T_off + T_on = 1.048 ms en FD (N = 4) y 4.313 ms en HD (2 ciclos), la captura entra con ≥ 100 µs de cada lado; con 1.06 ms en FD el `PlanificadorControl` pasa a la variante N = 6, y con 4.32 ms en HD rechaza la configuración;
  - con la variante N = 6, una extensión de R8-4 sin éxito dispara D1 directo y la evacuación queda **≤ 281.3 ms** (§30-7); sin pérdidas vencen ≤ 10 ACK por VS1 y la vida queda ≤ 38 tramas (referencia `ESQ/ia15/vida15.py`: 36);
  - en HD con la VS1 de 2 ciclos y D_max = 2: vida ≤ 14 ciclos ≤ 19 y ≤ 2 ACK vencidos sin pérdidas por VS1 (referencia `ESQ/ia15/vida15h.py`, `logs/vidah_nv2_dm2.txt`).
- **(v14, R14-5) Extras de confirmación:** FD, 281.3 / 285.6 ms (D1 con la 1.ª / 2.ª extra, 10 / 12 DL omitidos); HD, ≤ 272.7 / ≤ 277.0 ms. Se verifica que el `PlanificadorControl` nunca omite más de 12 DL seguidos por confirmación (**(v15)** 14 en N = 6) ni más de 8 por contaminación. Con 12 DL omitidos, ninguna RTX combina con un buffer vencido, el frame se entrega una sola vez y no queda estado HARQ colgado.
- **(v16, R16-5 a R16-11; reemplaza los puntos de R14-6 y R15-1) Targeted Rendezvous**, con el modelo de eventos de `ESQ/ia18/tr18.py`.
  - **Constantes inyectadas:** T_retune = 3.6 ms, T_off + T_on = 4.313 ms en el Gateway, T_on = 4.313 ms en el Cliente, L_p = 4.40 ms. Se repite con los valores que den MT-09 y la Prueba 4a-0.
  - **Escenarios:**
    - (a) "Cliente no oye X": el 1.er destino libre del Gateway es inaudible para el Cliente.
    - (b) "Top 4 desactualizado": el Cliente tiene la versión anterior, una mezcla de versiones, o una de más de 10 s (sin canales en común).
    - (c) Canal de arranque ocupado, solo y combinado con (a) y (b).
    - (d) Un solo canal libre, el último del Top 4 del Cliente.
    - (e) L_G de 9, 13, 17 y 29 canales, y 2 canales de L_G que el Cliente no recibió.
    - (f) Un solo canal libre en toda la lista fija, el último (50 por defecto), fuera de L_C y L_G.
    - (g) Ningún canal libre.
    - Con y sin pérdidas (30 % de los DL y de los UL) y con Pfa de 0, 5 y 18 % por captura de confirmación.
  - **Requerido, sin pérdidas y con Pfa 0:** TTR máximo según la columna "Exigido" de la tabla única de §9.2 (d): ≤ 230 ms (T1), ≤ 560 ms (T2), ≤ 3.1 s (T3), ≤ 58 s (T6). Con pérdidas o Pfa > 0 se reportan p99 y máximo observado, sin cota (§30-10).
  - **Requerido en todas las condiciones:**
    - 0 casos sin encuentro si existe un canal libre y audible en la lista fija;
    - ningún nodo emite ni confirma en un canal fuera de la lista configurada (37 y 51 por defecto), y los dos nodos rechazan arrancar con listas distintas en la prueba (§30-4);
    - el Gateway nunca emite en un canal que no confirmó libre en esa visita;
    - el Cliente nunca transmite sin haber decodificado el DL de ese ciclo;
    - con ningún canal libre, nadie emite y los dos siguen recorriendo.
  - **Encuentro parcial (R16-9):** se borra el 2.º DL después de que el Cliente decodificó uno. El Cliente silencia su TX en ese ciclo y sigue escuchando el mismo canal el tiempo que le quedaba. Los ciclos de VS1 de las balizas no disparan esta regla.
    - **(§30-3)** Se borran todos los UL después del 1.º: el Gateway sigue emitiendo, a los 12 ciclos sin UL (sin contar VS1) deja de emitir y recorre desde la fase 1. El Cliente no da el enlace por hecho antes del 6.º ciclo seguido. Con 30 % de pérdidas, los dos terminan encontrándose en el 100 % de los casos con un canal libre y audible.
  - **Balizas (R16-11):** en las emisiones de 300 y 600 ms hay una VS1 de 2 ciclos cada 35. Con un primario inyectado durante la baliza, el Gateway deja de emitir en ≤ 163.8 ms.
  - **Exclusión respecto de A (R16-10, §30-1):** la confirmación de un X mantiene la exclusión por tramo respecto de A hasta t_DL + (12 + ciclos excluidos) ciclos + T_off; en HD, (14 + d) ciclos + T_off. Un X con el alias de A en un tramo (k = 4: alias a +5.57 MHz) y un NTSC de −8 dB no se libera antes. Se inyectan los casos de la tabla de §9.2 (d), y en cada uno el Cliente silencia su TX en el instante indicado (±1 ciclo). **Caso nuevo: VS1 HD más una D0 de d = 3, 4 y 16: 77.5, 81.8 y 133.5 ms.** Con los 75 y 99.1 ms fijos, la prueba tiene que ver una confirmación con el Cliente todavía en A.
  - **Exclusión respecto de todo X cuyo límite no venció (§30-6):** el Cliente decodifica una ráfaga de 20 ms y habilita su TX en X; la captura del canal siguiente no empieza antes de que lo silencie (T_off de 1.05 y 4.31 ms), salvo que la geometría no excluya ese canal. Ídem después de una estancia de 300 o 600 ms.
  - **Requerido (la prueba detecta los errores de las versiones anteriores):**
    - con las reglas de la v14 (esperas sin plazo), (a) y (b) no se reconectan nunca;
    - con el tope de 9 canales de la v15 y Top 4 cambiando, aparecen casos sin canal común (verificador: 1000/1000 en `verif16/tr/`);
    - sin la lista fija, (f) no se reconecta nunca.
- **(v15, R15-4) Extensión con A no libre:** una VS1 válida dentro de una extensión de R8-4 con p_A ≥ 0.20 (o con L_DC > 20 dB) dispara D1 sin extras.
  - Con el silencio de la extensión hasta el DL j+8 / j+10 / j+12, el Formato A sale en el DL j+10 / j+12 / j+14, con evacuación de 268.4 / 272.7 / 277.0 ms (L_p = 4.40 ms).
  - Con las reglas de la v14 (extras también dentro de la extensión) la prueba tiene que ver 302.9 ms (verificador, `verif15/logs/t15v.txt`).
  - En la variante N = 6, la confirmación omite como mucho **14** DL seguidos. Se verifica:
    - no se combina ninguna RTX con un buffer vencido;
    - vida ≤ 38 tramas y ≤ 10 ACK vencidos por VS1 (verificador `verif15/logs/h15v.txt`: 36 tramas y 8 ACK).
- **(v15, R15-5) Silencio por captura:**
  - en las extras HD, el Gateway transmite el DL j+4 y recibe el UL j+5; su T_off empieza después de ese UL, no después del DL j+4 (verificador: desde el fin del DL j+4 solaparía el UL j+5);
  - en FD, cada extra de la extensión tiene su propio T_off, después del último UL de esa extensión;
  - con T_off + T_on = 4.313 ms en HD, las extras siguen dando ≤ 272.7 / ≤ 277.0 ms.
- **(v15, R15-6) Fase candidata en HD:** con una sola cabecera HD que mueve `fase_vs1` (candidata, sin confirmar), el Cliente silencia su TX en los 2 ciclos de la fase vigente y en los de la candidata. Con una cabecera espuria, el costo es ≤ 2 UL HD de más callados.

Cabecera:

- RX ante MCS reservado o versión ≠ 01: descarta el slot y procesa el control.
- **(v9)** Cabecera blanqueada: ida y vuelta de 88 bits con `prbs9(397, 0x0B5)`; una cabecera sin blanquear no pasa el CRC (salvo 2⁻¹⁶); CRC igual a `SDR.inband_control.crc16` en entradas de 72 bits.

OLLA:

- Contra las curvas PER, con el resultado de §7.1 ± 5 %.

Formatos B y D1, rejilla por dirección y `CICLO_TDD_MS`: casos nuevos de `SDR/test_inband_control.py` (§12.3).

---

## 14. Dependencias de mediciones (corregido H6/H7)

| Medición | Para qué |
|---|---|
| MT-02 | CPU del Orange Pi 5: falta medir `cc_decoder` a **≥ 11.1 Mbit/s** (MCS9 HD) y **≥ 22.2 Mbit/s por dirección** (MCS9 FD). Los 102 Mbit/s son del i7 de desarrollo. Hoy el procedimiento usa `ccsds_fec.py` con criterios ≥ 5.6 Mbit/s (TDD) y ≥ 11.5 Mbit/s (FD), los dos obsoletos: actualizar (§12.3) |
| MT-03 | Si RX y TX comparten tasa de muestreo |
| MT-05 | Linealidad de las ganancias TX/RX (base para calcular SIR_in) y saturación del RX por la SI |
| MT-09 | **(v9)** Además: alias de la fuga para Δ hasta ±30 MHz, en Δ_a = ((Δ + 9.216) mod 18.432) − 9.216 MHz (R9-4); piso con el TX en ceros en cada geometría de captura (**(v10)** ya no es referencia del detector, fila siguiente) y banda útil del filtro a 18.432 MSPS; DC estático residual con el seguimiento congelado (b de R9-1). Ancho de la fuga DC: si afecta a alguno de los seis bins de control (#252, #253, #254, #255, #257, #259). Fija el estado del seguimiento de DC del AD9361. Medir también la fuga con el TX habilitado en ceros (§9.2, §9.3 paso 5) y, **(v7)**, en la geometría VS2 (LO de RX a ±3 MHz del canal activo): nivel en RX2 en el tramo central del canal activo y en los vecinos (§9.2). **(v8)** Además: (a) **alias de la fuga** con el LO de RX a ±12-15 MHz del LO de TX (cae a f − 18.432 MHz dentro de la captura); (b) **estado fijo del seguimiento de DC del AD9361**: se especifica RF DC tracking y BB DC tracking **congelados tras la calibración de arranque** (no adaptativos durante FD), porque un seguimiento adaptativo cambia la componente b del tono mientras la SIC la tiene estimada; MT-09 mide la fuga en los dos estados y verifica que congelado la componente b sea estable (≤ 1 dB y ≤ 5° en 1 min) |
| MT-09 (v10) | Fuga y alias con el **TX deshabilitado**; tiempo de deshabilitar/habilitar el TX; atenuación del diezmado en el alias para Δ = 18 y 36 MHz (R10-3). El piso con el TX en ceros ya no es referencia del detector (R10-1) |
| MT-11 | Aislamiento intra-placa TX1→RX1: P_SI en el puerto RX, para SIR_in. **(v8)** Además, **frecuencia relativa entre el LO de TX y el de RX** de la misma placa (el CFO de la SI): tono CW por TX1, captura de 1 s en RX1 con los dos LO a la misma frecuencia nominal, frecuencia del tono recibido por ajuste de fase lineal; en los canales 14, 33 y 51 y a 3 temperaturas de placa. Es el parámetro que dimensiona la red del bin DC (§9.3 paso 5): la propuesta se verificó hasta 100 Hz. **(v9)** Además, la estabilidad de ese CFO en 1 s y entre capturas separadas 10 min, que justifica estimar ω con 20 tramas de historia (R9-1) |
| MT-09 (v11) | T_off y T_on del módulo TX con asentamiento; ≤ 19.5 ms juntos para la captura en HD planificado (R11-4) |
| MT-09 (v14) | Mecanismo de silencio del TX y sus T_off / T_on en p99.9 (≤ 1.048 ms FD N = 4; ≤ 4.313 ms HD); continuidad de Ĥ_SI al volver (≤ 1 dB); fuga residual en la VS1 con los dos TX silenciados: L_DC ≤ 10 dB en p99.9 y huella ≤ 1 dB sobre el piso por tramo en 0.2-2.8 MHz, por canal, ganancia y 3 h; perfil de ruido de fase relativo TX/RX (1 kHz-10 MHz) contra los modelos `pll` / `plld` / `plld2`; seguimiento de DC al volver. **Riesgo:** si ningún mecanismo entra en 4.313 ms, la opción S se reabre (R14-1) |
| MT-09 (v13; la parte de la fuga en la VS1 se reemplaza en la v14) | IRR de RX2; barrido de la captura completa con el TX habilitado en ceros en cada geometría (armónicos, espurios del PLL, piso blanco de fase); nivel, huella, deriva en 3 h y dependencia con la atenuación de TX de la fuga propia y remota en DC de la VS1 (L_DC): reemplaza los umbrales 30 / 45 dB y el ancho de ±0.5 MHz de R13-1 |
| MT-09 (v12) | Latencia fija del camino TX para la marca por timestamps (R12-4); nivel del alias por Δ, que decide qué imágenes dejan de taparse (R12-1); T_retune (reserva del criterio de 19.5 ms) |
| MT-12 | **(v11)** Además: fuga del TX **remoto** en RX2 del Gateway en f_A y en la zona tapada del alias (±3.2 MHz, R12-1) para **todas las \|k\| ≡ 0 o 1 mód 3, \|k\| ≥ 3** (v13; la v11 decía k = 3 y 6), y en DC de la VS1 (L_DC, R13-1), y nivel del UL remoto en RX2 en 4a-4 (riesgo de Pd, §9.2). **(v10)** Aislamiento intra-placa TX1→RX2 y **nivel de la fuga de portadora en RX2** con el TX habilitado sin tramas, en la VS1 y en la VS2 (§9.2; la v9 lo atribuía a MT-11) |
| MT-14 | Latencia RX→TX: (b) más Δ_loop para el TA; HD p99 < 2.08 ms ("UL k tras DL k", sin cambio); T_ack y T_rtx ≤ 3.265 ms (§6.2). **(v8)** Vuelve el umbral FD de p99 < 2.98 ms para la regla de respaldo ("UL k+1 solo tras DL k", R8-3); el de 0.83 ms sigue retirado |
| MT-16 | Referencia común CFO/SFO (sin ella, +0.97 dB de pérdida de estimación: 0.50 → 1.47 dB, §3) y deriva de la rejilla FD (§9.7) |
| MT-17 | Curvas PER vs SNR (umbrales de §2.1 en hardware, MCS 0-9) y validación del SNR por residuo. Hoy cubre solo BPSK/QPSK/16-QAM y SNR por pilotos: actualizar |
| MT-21 | Degradación FD: SIR_in tolerable, G, E y ρ, control en #252/#253/#259 y #254/#255/#257, estado del seguimiento de DC. Mide EVM relativa (degradación), no el piso absoluto. **(v8)** Con el fondo de escala del ADC fijo en el punto de operación FD (ganancia RX fija, AGC apagado). **(v9)** SINR de control antes, durante y después de un hueco propio largo (±0.5 dB) |
| MT-20 | Guarda TDD alcanzable: confirma la guarda de 430 muestras (70 µs), la misma en HD y en FD. **No** sirve para SIR_in |
| MT-12 (v14) | Fuga del Cliente silenciado en RX2 del Gateway en DC de la VS1 (L_DC ≤ 10 dB) y del Cliente con el TX habilitado sin tramas (si ≤ 20 dB, un Cliente que no silencia no cuesta nada; si no, da A no libre por la guarda, nunca libre) |
| MT-26 (v14) | Asentamiento del PA en T_on en HD de campo, sumado a T_on (total ≤ 4.313 ms), sin conmutar la polarización del PA; ruido de salida del PA sin entrada en la cadena de sensado. Con S, la fuga propia de ~46 dB con PA estimada por el verificador para la VS1 de campo no está en el aire |
| MT-11 (v14; reemplazada en la v15) | El CFO de la SI decide si la elección del modo de SIC por ρ sirve: con 100 Hz la simulación elige "CPE por trama" y el control falla (antes y después de la VS1; criterio 14). Si MT-11 da ≳ 30 Hz, se fija "CPE por símbolo" o se corrige ρ por el CFO |
| MT-09 (v15) | T_off + T_on en **p99.9**; L_DC residual con DC estático y seguimiento congelado; **MT-09b:** continuidad de Ĥ_SI en décimas de dB (diagnóstico, no gate, por R15-2) y profundidad antes y después de la re-estimación (fija el umbral de 3 dB) |
| MT-12 (v15) | Fuga del Cliente no silenciado en RX2 del Gateway durante las extras (~20 dB estimado). Si da > 20 dB, la confirmación pasa a D1 directo |
| MT-11 (v15) | Reemplaza la fila de la v14: el modo de SIC ya no depende del CFO (R15-3). El CFO de la SI se mide para el error de la rampa de CPE (criterio 14 hasta 1000 Hz) |
| MT-26 (v15) | Sin cambio respecto de la v14 (asentamiento del PA sumado a T_on ≤ 4.313 ms en HD) |
| L_p (v15) | p99 ≤ 4.40 ms medido en GNU Radio (sin cambio; ahora también sostiene los 277.0 ms de R15-4) |
| **T_retune, T_off y T_on (v16)** | **Fijan el TTR** (tabla única de §9.2 (d)). Referencia: 3.6 ms y 4.313 ms. Límites de T_retune: **≲ 13.6 ms** para que sirva la fase 1 (20 ms de escucha por canal); **≈ 28 ms** para la condición de una pasada con D_C = 600 ms y 9 canales. Más allá D_C sube solo por su fórmula, y el TTR con él. Los dos nodos tienen que usar los mismos valores de configuración |
| MT-11 (v16) | CFO de la SI: error de la recta de CPE y punto de cruce de los dos modos de SIC (R16-3, R16-14). Sin medir; la simulación cubre de 3 a 1000 Hz |
| MT-09b (v16) | Continuidad de Ĥ_SI y residuo en pilotos antes y después del silencio: fija el umbral de +3 dB del control de profundidad (R16-1). En la simulación, un cambio de +3 dB de ganancia de la SI ya lo dispara y uno de +1 dB no |
| MT-12 (v16) | **(§30-6, corrige la redacción anterior)** Fuga del Cliente en A hasta (14 + d) ciclos + T_off después de t_DL: la cubren la exclusión por tramo respecto de A (R16-10) y la guarda L_DC. Fuga del Cliente **en X** durante un encuentro parcial: **ni la exclusión respecto de A ni L_DC la cubren**, porque al capturar el canal siguiente X no es A y no está en el centro. La cubre la misma exclusión respecto de todo X cuyo límite no venció. Nivel estimado de ~20 dB, sin medir |
| Canales 37 y 51 | **(§30-4)** Fuera de la lista fija, del Top 4 y de L_G hasta la respuesta del MTC. Si se autorizan, se agregan a la configuración de los dos nodos: con 38 canales D_F sube a 1.49 s y T6 a ~62 s |
| Saltos por extensión fallida | **(§30-5)** Con la espera de R11-5, un Cliente que nunca calla en FD salta 5 veces y a los ~6 s queda en HD, con FD deshabilitado hasta el rearme manual y aviso al operador (`fd_deshabilitado`). **Queda:** uno que falla menos de 1 de cada 30 VS1 no llega al tope y salta hasta ~12 veces por minuto. Se vigila con `extension_fallida`. Si también contamina en HD, el Gateway deja de emitir al 3.er evento y avisa al operador, **salvo que contamine menos de 1 de cada 30 VS1**: las rachas de 30 limpias ponen m = 0, no hay cese y salta ~13 veces por minuto también en HD (verificador, `/tmp/claude-1000/s/890697729072/scratchpad/verif18/tope_v.txt`). Un par TVWS ajeno con la misma numerología, presente en 3 canales seguidos, también llevaría al cese |
| Fuga del Cliente solo en FD | **(§30-13)** Un Cliente que calla sus UL pero no silencia el TX en la VS1 FD, con fuga de L_DC > 20 dB y la CNN en libre, da A no libre por la guarda y dispara D1 por la confirmación de R12-3. No es una extensión fallida ni un evento en HD: **no sube n ni m, así que no tiene espera ni tope**, y se repite en cada sesión FD mientras siga el defecto. La evacuación se cumple (≤ 285.6 ms con N = 4). Queda declarado, sin mecanismo. MT-12 dice si la fuga llega a 20 dB |
| Pfa de la confirmación (v16) | Con 18 % por captura (geometría VS1, umbrales de hoy) el TTR tiene colas de segundos. Pedido a IA: ≤ 5 % (§12.3) |
| MT-25 / MT-27 | Ganancia y compresión del PA / ACLR. **No miden EVM**; la EVM con PA queda sin MT |
| **MT-31 (nuevo)** | Piso de EVM y SNR de saturación TX→RX en C1 (un bladeRF, loopback) y C3 (dos bladeRF por cable): EVM TX/RX real, imagen TX (para el #252) y SNR máximo medible. Fija el techo del criterio "reproducir el link budget por SNR" y la G de la SIC |
| T_ack, T_rtx ≤ 3.265 ms | CPU, fuera de alcance |

La MT-30 que proponía la v5 (perfil de retardo para decidir CP 1/8 en campo) se retira: CP 1/8 quedó descartado.

---

## 15. Errores corregidos respecto del esquema original

| # | Problema | Corrección |
|---|---|---|
| E1 | VS1 FD con 3 tramas: 3.265 ms < 4.17 ms (con CP 1/8 eran 3.375 ms) | 4 tramas (2 ciclos): 5.418 ms |
| E2 | Ciclo de 4.307 ms: no es entero en muestras | Ciclo en muestras: 26460 (4.306640625 ms), el mismo en HD y FD |
| E3 | "TA calibrado con MT-14" | TA = Δ_loop + 2τ_cable − τ_SI |
| E4 | d = 1 general | d = 1 solo DL→UL en HD; FD usa d = 2 / 3 |
| E5 | ACK_válido de 1 bit | ACK_ref relativo al nominal + FIFO (solo slots detectados); D_max HD = 2, FD = 4 (v8; FD = 5 en la v6-v7) |
| E6 | Largos de 12 bits | 11 bits |
| E7 | SNR_req al estilo 802.11 | Umbrales [V] de §2.1 |
| E8 | `decode_ccsds_27_fb` | `fec.cc_decoder` |
| E9 | SNR LOO | SNR por residuo |
| E10 | SIC por bin | SIC en el tiempo, adaptativa |
| E11 | CP 1/8 propuesto para el banco (v1-v5) | CP 1/4 en banco y campo (D-B rechazada en la ronda 6) |
| E12 | Fragmentar solo por encima de 2042 B | Por capacidad del slot al MCS vigente |
| E13 | Preámbulo sobre los bins de control de la otra dirección | `IDX_PREAMBULO` sin los seis bins de control |
| E14 | (error propio de la v3) "Los pilotos periódicos sesgan Ĥ_SI": falso | Estimación sobre todos los bins propios; la mejora se atribuye a la SIC adaptativa y a M = 20 |
| E15 | (error propio de la v3) Control con SIC verificado con M = 6 y 308 palabras | Rehecho con M = 20 y 600 palabras: **piso medido −27 dB; gate de −24 dB como margen elegido de 3 dB**; gate efectivo = máximo de los pisos (v5, y repetido con CP 1/4 en la v6) |
| E16 | (v6) Trama FD con CP 1/4 y UL contiguo: rejillas DL y UL desalineadas 215 muestras, control sin SIC 4/320 en el Gateway | Guarda de 430 muestras en el mismo intervalo absoluto en las dos direcciones; UL desde el símbolo 10 |
| E17 | (error propio de la v5) Vida HARQ de 8 ciclos / 16 tramas: no cubría datos UL con el ACK perdido (20 tramas) ni la 2.ª transmisión perdida | 15 ciclos = 30 tramas, regla explícita (§6.4) |
| E18 | (error propio de la v6, bloqueante de la 7.ª verificación) Tono reconstruido con la CPE congelada en los huecos propios: diverge en huecos largos (Cliente, −24 dB: control de 29.7 a 2.8 dB en ~25 tramas, fallos desde la trama 47). La regla "UL k+1 tras DL k" producía esos huecos cuando el enlace se degrada | Slot vacío en vez de tramas en ceros (R7-1), UL en todas las tramas en FD (R7-2), tono seguido por el bin DC desde la primera trama del hueco (R7-3): 600/600 con hueco de 42 tramas a −24 y −27 dB |
| E19 | (v6) Fase HD de arranque sin decir qué pasa con el tono en los slots RX: sin restarlo, el control DL del Cliente cae a 2.6 dB (−24) y 2/320 (−27) | Tono restado en los slots RX y re-estimado cada ciclo (R7-4) |
| E20 | (v6) Fuga del TX habilitado en la VS2: cae dentro del canal activo (LO de RX a ±3 MHz), no en el DC | Canal activo descartado de toda captura VS2 (R7-5; requisito para IA) |
| E21 | (v7, bloqueante de la 8.ª verificación) Calendario de VS1 por D0: cada VS2 lo re-anclaba mal; sin respaldo si se perdía la D0; sin tramas UL definidas en la VS2 de FD; cada VS1 contaminada sumaba ~150 ms a la evacuación (~400 ms > 300) | `fase_vs1` en la cabecera (R8-1), D0 sin efecto sobre el calendario (R8-2), respaldo con N_conf = 4 (R8-3), extensión y N = 1 (R8-4), UL 2c_i−3 .. 2(c_i+d)+1 en VS2 (R8-5) |
| E22 | (v7) Slot vacío con "aleatorizador" que no existe: ceros por el K=7 dan PAPR de 25.3 dB | PRBS-15 mapeado directo, PAPR p99.9 10.5 dB |
| E23 | (v7) Red del bin DC con media simple: depende del CFO de la SI, supuesto de 3 Hz (Cliente −27: 4.2 dB a 100 Hz) | Media compensada en rotación (R8-7) y medición del CFO de la SI en MT-11 |
| E24 | (v7) Evidencia de la fase HD con el deseado solapado y el ADC con fondo de escala por RMS global (bajaba tramas FD de 14.3 a 10.1 dB) | Modelo HD fiel (geometría `hd`) y ADC con fondo de escala fijo; criterio estadístico fijado a partir del resultado |
| E25 | (v7) Peor vida FD con R7-2 de 20 / 25 tramas: faltaban pares mixtos DL/UL (es 25 / 25 con D_max 5); ACK_ref máximo FD 4, no 5 | D_max FD = 4, 23 / 23 tramas (R8-8) |
| E26 | (v8) Red del bin DC con la pendiente de pares de un símbolo: el ruido de ω̂ hundía el control con señal débil y ε alto (Cliente −10 dB: 22.2 dB) | ω de la CPE de la SI + resta de b (R9-1) |
| E27 | (v8) VIDA_HARQ de 30 tramas no cubría una VS2 de FD (32 tramas) | 38 tramas / 19 ciclos, d ≤ 2 en FD (R9-2) |
| E28 | (v8) Sin señal de vuelta a HD; fase de VS1 movida por una sola cabecera | Bit `modo`, 2 cabeceras concordantes, silencio conservador (R9-3) |
| E29 | (v8) Detector de contaminación de solo preámbulo: no detecta un UL a 0 dB | Energía en la banda del canal activo con Δ (R9-5; reemplazado por R10-1, E31) |
| E30 | (v8) PAPR de n = 1 en el slot vacío: 18.2-18.6 dB p99.9 | Blanqueo PRBS-9 de la cabecera (R9-6) |
| E31 | (v9) Detector de contaminación por energía: confunde un primario con un UL (ISDB-Tb −3 dB: 95/100; NTSC 0 dB, TV adyacente ≥ 40 dB, piso +2 dB: 100 %), y la captura marcada se descartaba | Detector por CP (sin piso), y la captura marcada va igual a la CNN como "solo ocupado" (R10-1) |
| E32 | (v9) "Sin verificación de UL" con \|Δ\| > 6.4 MHz: ningún canal a 2 o más canales del activo podía liberarse; "no es una pérdida nueva" era falso | El detector vale para todo Δ (mismas muestras con Δ y Δ_a); categoría retirada (R10-2) |
| E33 | (v9) "Captura alternativa" implícita para los canales tocados por el alias: no existe a 18.432 MSPS, porque el alias respecto del canal no depende del LO de RX | Confirmación con el TX deshabilitado y exclusión solo hasta MT-09 (R10-3) |
| E34 | (v9) Varias VS2 sin separación: 38-64 tramas de vida (verificador), y "~4 capturas por D0 de d = 2" (son 3 con T_retune 1 ms) | G ≥ 12 ciclos entre D0 en FD: 32 tramas; 3 capturas (R10-4) |
| E35 | (v9) `fase_vs1` en HD sin definir; sin regla de vuelta a FD tras una caída por contaminación | 127 en HD, concordante con 127; espera H = 70·2^n ciclos (R10-5) |
| E36 | (v9) b y la red del bin DC solo con la SIC encendida (apagada: 15.9 dB en el Cliente); historia de CPE que cruzaba re-sintonías; criterio 12 sin métrica | Red del bin DC en todos los modos (38.1 dB), reinicio de la CPE, criterio por realización (R10-6) |
| E37 | (v9) Evacuación estimada (289 / 293 ms) sin la VS1 HD fija | Cifras del verificador: 255.5 ms nominal, 289.9 ms con la VS1 HD en j+18 (R10-7) |
| E38 | (v10) Premisa "un UL no detectado solo empuja hacia ocupado": falsa, la CNN no es monótona entre canales (vecino de −8 dB libre en 32-60/60) | Máscara de A ±3.2 MHz y bloqueo con A ocupado o marcada (R11-1) |
| E39 | (v10) Media DC de 128 muestras: una fuga de 60 dB tapaba el UL en la VS2; e solo con \|y[n]\|²: un DL propio de 33-54 µs en el borde marcaba | NDC = 16, e simétrica, margen de colocación de 100 µs (R11-2) |
| E40 | (v10) Respaldo W = 0 con piso de 12 dB: con ε 0.25 da 8.5 dB; W = 1 da 20.1 dB, bajo los 25 exigidos | W = 0 sin control; pisos de 18 y 25 dB (R11-3) |
| E41 | (v10) Captura con el TX deshabilitado: ignoraba la fuga del TX remoto, sin excepción registrada ni cota frente al timeout | Solo arranque o HD planificado, D0 y ≤ 8 ciclos, MT-12 (R11-4) |
| E42 | (v10) Backoff que se reiniciaba con 10 VS1 limpias: 31 caídas en 60 s | n − 1 cada 30 limpias (R11-5) |
| E43 | (v10) 295.3 ms con 3 cabeceras perdidas; 26/74 sin declarar la ventana; G = 10 → 39 | 298.5 ms; 22/74 con ±2.8 MHz; 41 (R11-6) |
| E44 | (v11) La máscara de A no tapaba el alias de la fuga propia: con el alias junto a X, X con un primario de −8 dB salía libre en 54-60/60 | Máscara de toda posición de emisión propia y exclusión por solape (R12-1) |
| E45 | (v11) Evacuación calculada con 0.11 ms de latencia de proceso; texto de las 298.5 ms incorrecto; 3 cabeceras perdidas daban 302.9 ms con un ciclo de latencia | L_p ≤ 4.42 ms; D1 con la VS1 HD marcada: 294.2 ms (R12-2) |
| E46 | (v11) Sin acción para p_A en [0.20, 0.65): VS1 bloqueadas sin D1 por tiempo indefinido | 2 de 3 VS1 o 4 de 10 → D1 (R12-3) |
| E47 | (v11) Un DL propio de hasta 108 µs en la captura no marcaba y hacía leer A ≥ 0.65 (evacuación espuria); "~200 µs" sin respaldo | Marca por timestamps y presupuesto de error (R12-4) |
| E48 | (v11) W = 1 con piso de 18 dB: 13.0 dB a 300 Hz y 6.3 dB a 1000 Hz | W ≤ 1 borrado (R12-5) |
| E49 | (v11) Pfa "0 por punto" (falla con TV adyacente, 5/18 000); Pd a 0 dB en VS2 de 200/200 (es 180-187); 22/74 sin la variación por geometría | Tasas con cota del 95 %, cifras del verificador (R12-6) |
| E50 | (v12) A se leía sin máscara en la VS1 con la fuga propia en DC: con ≥ 60 dB, D1 cada 150-300 ms sin primario (la evidencia de R12-3 solo usaba 30 dB) | L_DC por VS1, máscara ±0.5 MHz hasta 45 dB, VS1 con el TX deshabilitado sobre 45 dB (R13-1) |
| E51 | (v12) VS1 extra de R12-3 sin mecanismo en FD; 268.4 ms | Extensión de R8-4, marcada = no libre; 277.0 / 281.3 ms (R13-2) |
| E52 | (v12) L_p ≤ 4.42 ms (no entraba); FD "j+5" y holgura 1.15 ms | L_p ≤ 4.41 ms; j+6 y 0.62 ms (R13-5) |
| E53 | (v12) Exclusión por bin, distinta de la agregación por tramo con el adyacente | Por tramo (R13-4) |
| E54 | (v12) D1 sin destino confirmado sin regla | Cesar el TX en A y Targeted Rendezvous o arranque (R13-3) |
| E55 | (v11/v12) MT-12 "k = 3 y 6"; Prueba 18 "tramo del alias"; HER³ sin supuesto | Todas las \|k\| ≡ 0 o 1 mód 3; zona ±3.2 MHz; supuesto de independencia (R13-5) |
| E56 | (v13) La regla de L_DC confundía un primario fuerte con fuga: con un ISDB-Tb de +62/+65 dB en A la VS1 dejaba de juzgar a A, y la VS1 con el TX deshabilitado tampoco lo juzgaba; el Gateway seguía transmitiendo en un A ocupado sin límite de tiempo | Opción S: toda VS1 con los dos TX silenciados, ninguna VS1 deja de juzgar a A, guarda de una dirección con L_DC > 20 dB (R14-1, R14-4) |
| E57 | (v13) Evacuación > 300 ms en 3 casos del modo con el TX deshabilitado (440.7, 307-324 y 358.8 ms) | Esos caminos desaparecen con S; tabla rehecha, peor caso 298.5 ms (R14-6) |
| E58 | (v13) Extras de R13-2 desde el DL j+4, incoherente con L_p (empiezan en j+6: 281.3 / 285.6 ms); 10-12 DL omitidos sobre el máximo de 8 de R8-4 | Cifras corregidas; máximo de 12 DL por confirmación, explícito (R14-5) |
| E59 | (v13) L_p ≤ 4.41 ms (con 4.41 el camino de contaminación da 298.5 → 302.9 ms con la VS1 HD de 2 ciclos) | L_p ≤ 4.40 ms; holgura exacta 4.4066 ms (R14-6) |
| E60 | (v13) Targeted Rendezvous sin confirmación de Top 4 antes de las balizas y sin regla de salida para el Cliente | Captura con el TX silenciado antes de la baliza; K = 3 pasadas y canal de arranque (R14-6) |
| E61 | (v13) "Sin primario, 0 D1 en 10 s en todo el rango" y "el modelo de fuga más pesimista (Wiener 2°)": falsas con el perfil de PLL `plld2` (69-100 % de D1 a 43-45 dB) | Frases retiradas con R13-1; la evidencia de la v14 incluye los perfiles de PLL; MT-09 con criterios cuantitativos (R14-6) |
| E62 | (v14) Targeted Rendezvous con bloqueo mutuo: el Cliente esperaba en el canal de arranque sin plazo y el Gateway emitía balizas en X sin plazo | 3 fases con plazo y recorrido común de velocidades distintas (R15-1) |
| E63 | (v14) Tono re-estimado con el UL j+4 en ceros; criterio 14 sin la geometría real de S; "2 palabras perdidas" (son 3, DL j+4..j+6) | Solo tramas con señal; geometría real; 3 palabras, incluida la repetición del Formato A del DL j+6, sin efecto en latencia (R15-2) |
| E64 | (v14) Modo de SIC elegido por un ρ que cae con el CFO de la SI; "CPE por símbolo" con la fase constante dentro del símbolo | Dos modos elegidos por SINR medido, CPE con rampa (R15-3) |
| E65 | (v14) Ĥ_SI conservada si MT-09 la ve continua dentro de 1 dB: la tolerancia real es de décimas de dB | Ĥ_SI re-estimada siempre con la 1.ª trama con señal, con control de profundidad (R15-2) |
| E66 | (v14) Caso de 302.9 ms (extras dentro de una extensión); 14 DL omitidos en N = 6 con un máximo declarado de 12 | D1 sin extras dentro de una extensión; máximo de 14 en N = 6 (R15-4) |
| E67 | (v14) "El Gateway sigue silenciado hasta la última captura", contradicho por los DL j+4/j+5; criterio 12 sin eximir el silencio de la VS1; criterio 13 "0 no libres" a 20 dB; R14-6 "sin máscara" con el Cliente todavía en A | R15-5, R15-6, R15-7 y la exclusión respecto de A hasta t_DL + 60 ms (R15-1) |
| E68 | (v15) Control de profundidad contra el modelo E: disparos falsos en nominal (Cliente a ±10 dB, 8/8 a 1000 Hz) | Referencia = residuo medido antes del silencio (R16-1) |
| E69 | (v15) "Una 2.ª trama no mejora nada" y "≤ 0.3 / 0.8 dB": solo valían a SIR_in −27 dB. Con 1 trama, el Cliente pierde ~3 dB de datos a −10 dB y ~8 dB a +10 dB | Ventana creciente de 1 a 20 tramas (R16-2) |
| E70 | (v15) Recta de CPE ajustada como si los símbolos fueran contiguos; la guarda interna del UL la sesga con CFO alto (Cliente a 1000 Hz: 11.4 dB) | Tiempo real del símbolo (R16-3) |
| E71 | (v15) C_G sin T_off + T_on; TTR de ≤ 212 / 252 ms, ≤ 0.4 / 1.0 s y ≤ 3.0 / 3.9 s según la sección | Tabla única (R16-5, R16-6) |
| E72 | (v15) El tope de 9 canales en L_G rompía L_C ⊆ L_G | Sin tope, D_C escalado y lista fija (R16-7, R16-8) |
| E73 | (v15) "El Cliente deja A a más tardar a t_DL + 51.7 ms": no contaba las VS1, las VS2, la D0 de R11-4 ni T_off | Hasta t_DL + (12 + ciclos excluidos) ciclos + T_off (R16-10, §30-1) |
| E74 | (v15) Balizas de 300 y 600 ms sin ninguna VS1 | Trama HD con VS1 (R16-11) |

---

## 16. Cambios v2 → v3

| Hallazgo | Corrección |
|---|---|
| H1 | El "P = 33.8 dB" pasa a ser E (ruido de estimación de la SIC, depende de M). Se quitó de §2.1 y de los márgenes. Los márgenes de campo se rehicieron con la EVM de la hoja (−37.9 dB combinada): SNR_ef 27.64, márgenes +7.5 / +3.6 / +2.0, MCS9 de campo con 2.0-2.5 dB. Los criterios se expresan contra el SNR medido |
| H2 | SIC v3 (en v4 se retira "solo sobre datos", ver §17): estimación solo sobre datos, M = 20, modo adaptativo por ρ, tono con CPE. Nunca es peor que sin SIC en todo el barrido [V]. Modelo §9.4 con el término E. Prueba 17: criterios 2 y 3 nuevos |
| H3 | La imagen TX no está publicada; el −50 dBc es *carrier leakage*; la imagen sobre #252 queda ~10.5 dB bajo el residuo y ya está en la simulación. MT-31 nueva. EVM a `SPECS EQUIPOS/SDR_ENLACE` |
| H4 | CFO ≤ 0.12 subportadoras; ≥ 299 palabras; esquinas y lado Cliente [V]. Hallazgo del preámbulo (E13). Gate del control sin SIC en −4 dB |
| H5 | FIFO de ACK + D_max HD = 2; caso de 2.9 % de NACK espurios resuelto; caso agregado a la Prueba 18 |
| H6 | MT-14 con umbrales FD |
| H7 | Referencias MT corregidas (MT-02, MT-03, MT-05 + MT-11 + MT-21, MT-20, MT-25/27); MT-30 y MT-31 propuestas |
| H8 | Incompatibilidad MAC silenciosa: versión en la cabecera PHY, migración atómica y validación en `decapsular` |
| H9 | §0.2 con D-A y D-B, alternativas, costos y regresión con CP 1/4 obligatoria |
| H10 | §12.3 completa: `CONTROL_IDX`/`inject`/`extract`, `actualizar_respaldo`, `programar_ajuste_ul`, tests, pruebas 10, 11 y 15, `arquitectura_transmision_datos`, `CLAUDE.md`, `SPECS`, README de la Prueba 05, MT-21, planificador una vez por ciclo, MCS reservado, bits 4-6 ignorados al recibir |
| H11 | Formato B: migración conjunta, sin promesa de compatibilidad |
| H12 | Texto del bug: "probablemente", 4.6 s banco / 5.1 s campo, MCS0 aún no existe, cifras solo en la Prueba 05, patrón y tasas en (c) |
| H13 | Referencias internas revisadas (§9.3, §9.4, §12.1, §5.2, §7 de `arquitectura_enlace_datos`) |

---

## 17. Cambios v3 → v4

| Ítem | Corrección |
|---|---|
| 1 | §9.3: se retira la justificación de "solo datos" (era falsa: con Δ = 0 los pilotos nunca coinciden, desfase ≡ 3 mod 8; usar solo datos es 0.1-1.0 dB peor). La estimación usa todos los bins; la mejora sobre la v2 se atribuye a la SIC adaptativa y a M = 20. §9.4 rehecha con todos los bins (`ESQ/fd_sirhi6.py`) |
| 2 | §9.5 con SIC rehecha: M = 20, ≥ 600 palabras, Δ −56/0/+4, CFO 0/0.12, los dos lados. El Cliente con CFO 0.12 falla en −27 dB (595-596/600) — **defecto del simulador, corregido en la v5** (B1, §18): no era un fenómeno físico. Tres variantes de tono probadas; ninguna mejora el caso base. Piso del control con SIC en −24 dB (600/600 en todas las esquinas). Gate efectivo = máximo de los pisos (§9.6). Criterio 5 de la Prueba 17 recalibrado |
| 3 | §0.2: impacto de la alternativa a D-A en §1.1, §2.2, §4, §5.2, §8, §13 (7198 sc/slot en campo, 399 = 2 × 172 + 55). §0.3 nueva: cambios a `ESQUEMA_POR_CABLE` §1.1 y criterios 0 y 2 de §1.2; el gate de 90-110 dB pasa a gate por SIR_in = I − A |
| 4 | §12.3: `mac_encap_block.py`, `cadena.py` (8, 22, 27-33), `test_rx_completo.py:61`, `canal_sintetico.py` (25, 39, 51), `test_canal_sintetico.py:43`; MT-02 (cc_decoder, 24.6 Mbit/s por dirección) y MT-17 (MCS 0-9, SNR por residuo) |
| 5 | ρ: estimado en línea (ρ ≈ −SIR_in + 40); histéresis ±2 dB; decisión solo tras cada VS1; los umbrales dependen de M = 20; pérdida de ~3 dB cerca de ρ 9-10 dB. Criterio 11 de la Prueba 17 |
| 6 | E marcado [S]; valores del modelo limpio (34.3 con M = 6 / 38.3 con M = 20) frente a los míos (34.8); el gate usa 34.5 (conservador); se mide en MT-21 |
| 7 | Tono de 2 componentes (a sigue la CPE; b estática del lado RX), LS conjunto [V con DC de −20 dB: 9.0 → 10.1 dB]; estado del seguimiento de DC del AD9361 en MT-09 y MT-21 |
| 8 | §1.1: en el Cliente el preámbulo cae en n=11 (símbolo de mensaje); en el Gateway en n=12 (referencia) |
| 9 | §2.1/§14: MT-21 y MT-22 miden EVM relativa; faltan el piso absoluto de EVM (MT-31) y la EVM con PA |
| 10 | §12.1: el RX viejo no rechaza mod = 3 (`campos` y `ConfirmadorControl` lo entregan); `actualizar_respaldo` es del lado TX |
| 11 | Criterio 8: 59 símbolos = 101 952 muestras a 18.432 MSPS (5.53 ms) ≥ 76 800 requeridas |
| 12 | D_max FD = 5, verificado con `ESQ/fifo_ack.py` (VS1 + preámbulo perdido adyacente → 5). Regla nueva: solo los slots detectados generan ACK (si no, cada preámbulo perdido deja un retraso permanente) |
| 13 | §4.1: n = 1..N−1; ACK_ref 3-6 inválidos en HD y 6 en FD. §5.3: el CRC-16 deja pasar ~1/2^16; la mezcla en el aire es improbable, no imposible |

---

## 18. Cambios v4 → v5

| Ítem | Corrección |
|---|---|
| B1 | **Defecto de borde del simulador corregido.** La fuga y la EVM se generaban en todo el intervalo, pero la SI y el tono solo se reconstruían para f < F. La última trama deseada perdía ~10 dB de SINR de control. Corrección: EVM solo donde hay señal, y fuga más su reconstrucción en todo el intervalo con el TX habilitado (opciones (i) + (ii); (iii) se descartó porque ocultaba el defecto). La causa deja de ser [S]: el 100 % de los fallos de la v4 caía en f = F−1 (verificador) |
| B1, 2 | §9.5 con SIC rehecha (`ESQ/fd_ctl_v5.py`), los dos lados, Δ −56/0/+4, CFO 0.12 (y CFO 0 en Δ 0), −24 / −27 / −30 / −33 dB, 600 palabras. **Piso medido: −27 dB** en todas las esquinas. Desde −30 dB, **fallos esporádicos en ambos lados** (−30: Cliente 598/600 con Δ +4; −33: 594-597/600 en los dos lados) |
| B1, 3 | Gate de control de **−24 dB** declarado como **3 dB de margen elegido** sobre el piso medido. Gate efectivo y cotas de I recalculados (§9.6, §0.3). Criterio 5 de la Prueba 17 exige −27 dB (medido) y verifica −24 dB |
| B1, 4 | Explicación corregida: **la causa era el defecto; la cercanía al DC explica por qué solo lo sufría el Cliente** (la fuga sin restar cae en el DC y, con CFO, se reparte sobre #255/#257, vecinos del DC en el control DL). Con el defecto corregido los dos lados dan el mismo SINR de control. Con residuo de DC (DC estático de −20 dB y tono de una componente) el Cliente pierde 1.5 dB frente a 0.2 dB del Gateway (verificador, `verif6/t_*`). Cifras del tono rehechas con el simulador v5 (11.5 / 9.9 → 11.6 dB) |
| B1, 5 | §9.3, paso 5: el tono se reconstruye en todo símbolo con el TX habilitado (tramas omitidas, arranque y parada) y se corta si el TX se deshabilita. Simulado: un hueco de 4 tramas no degrada [V `ESQ/fd_borde_vs1.py`]. Prueba 17, criterio 12 nuevo |
| M1 | Cotas exactas de I por MCS (−4.0 / −3.4 / +0.9 / +2.4 / +3.8 / +8.5 / +10.8 dB) en §0.3 y §9.6 |
| M2 | El bit 33 del control es relleno **0** (como en el repo) |
| M3 | Criterio 11: modo inicial (CPE por símbolo, al arrancar y tras un salto), barrido de 1 dB por VS1, oscilación de ±1.5 dB alrededor de ρ 10 y 30 dB → 0 cambios de modo |
| M4 | Vida HARQ: 8 ciclos (HD) / 16 tramas (FD), desde la 1.ª transmisión |
| M5 | Criterio 5 con fuente explícita por esquina (v5, verificador, v4 como cota) |
| M6 | 0.66 % del pool vs +0.67 % de capacidad, aclarados. Fila −20 de la tabla §9.4 corregida. MT-02: el criterio TDD de 5.6 Mbit/s también es obsoleto → ≥ 12.3 Mbit/s (MCS9 HD) en §12.3 y §14 |

---

## 19. Cambios v5 → v6

"Líneas v5" se refiere a `ESQ/ESPEC_v5.md`.

| Ítem | Líneas v5 | Cambio en la v6 |
|---|---|---|
| Decisiones de la ronda 6 | 1-6, 20-64 (§0) | §0.2 pasa de "pendientes de aprobación" a decisiones cerradas: D-A adoptada, D-B rechazada, §0.3 aceptado, vida HARQ, TX siempre habilitado. Se borra la tabla de impacto de la alternativa de D-A (líneas 43-55). §0.3 reescrita con el texto de reemplazo final para `ESQUEMA_POR_CABLE` y las cotas de I de la v6 |
| D-B: numerología única | 67-133 (§1), 103-126 (§1.2), 128-132 (§1.3) | Una sola tabla de tiempos (CP 1/4). Se borra §1.3 (cuándo pasar el campo a CP 1/8) y la propuesta MT-30. Ciclo en muestras = 26460 en HD y FD; deriva de `CICLO_TDD_MS` y deriva entre nodos (§1.2) |
| E13 con CP 1/4 | 86-92 | Re-simulado [V `ESQ/pre6.py`]: preámbulo de hoy 174/320 (Gateway) y 186/320 (Cliente) → 320/320 con el preámbulo corregido. El preámbulo propio cae en n = 10 del deseado en los dos nodos |
| §2-§4, §6.1: independientes del CP | 138-191, 223-258, 312-325 | Se aclara por qué no se re-simulan (modelo por subportadora, sin ISI). §2.2 y §4 sin cambios; §4.1 n = 1..19 |
| §3 estimación | 195-219 | Re-simulado con CP 1/4 y taps −8..135 [V `ESQ/logs6/canal_rv*.txt`]; comparación con taps −8..71 |
| §5.2 capacidad | 281-300 | Una sola columna (7150 sc/slot) |
| §6.2 mapeo HARQ | 327-338 | Derivado en muestras con la trama FD nueva (`ESQ/vida_v6.py`): mismos d y RTX; T_ack, T_rtx ≤ 3.265 ms (antes 3.28 ms) |
| §6.3 FIFO | 340-377 | Re-corrido (`ESQ/logs6/fifo_ack.txt`): D_max HD 2 / FD 5 sin cambio |
| §6.4 vida HARQ (decisión 4) | 379-383 | 8 ciclos / 16 tramas → **15 ciclos = 30 tramas = 64.6 ms**, regla explícita de 4 puntos; hallazgo E17 (datos UL) |
| §7.1 OLLA | 389-398 | Re-corrido con la capacidad y el ciclo de CP 1/4 (`ESQ/logs6/olla.txt`) |
| §8 HD | 409-431 | 4a-3 = campo; VS1 HD 4.377 ms; throughput de campo |
| §9.1 trama FD | 437-448 | 23 símbolos con CP 1/8 → **20 símbolos + 430 muestras de guarda común (13230 muestras = medio ciclo)**; UL desde el símbolo 10. Justificación de la guarda común (sin SIC: 4/320 → 320/320 en el Gateway) y de S0 = 10. Throughput FD nuevo; MT-02 ≥ 22.2 Mbit/s por dirección |
| §9.2 regla UL y VS1 | 450-468 | Tabla nueva: N = 4 tramas, 5.418 ms; reacción 0.833 / 2.987 ms; fuga del TX en ceros durante la VS1 |
| §9.3 SIC (decisión 5) | 470-515 | Paso 5 reescrito: TX siempre habilitado en operación, arranque en HD con estimación de M = 20 slots, sensibilidad al corte (verificador CP 1/8 y mía CP 1/4). ρ y profundidad re-simulados (G = 39.3 dB) |
| §9.4 modelo | 517-544 | Re-simulado: tabla con Gateway SNR 39/60 y Cliente SNR 39; E ajustado 39.5-39.8 dB, el gate sigue con E = 34.5 (margen elegido) |
| §9.5 control | 546-634 | Todo re-simulado con CP 1/4 (sin SIC, con SIC en 3 Δ × 2 CFO × 4 SIR × 2 lados, tono, bordes). Esquinas de Δ: −56 → −120. Fuentes "(v4)" y "(verificador, verif5)" reemplazadas por corridas propias (M-fuentes). M3: explicación de B1 ("la causa era el defecto; la cercanía al DC explica por qué solo lo sufría el Cliente", Cliente −1.5 dB frente a Gateway −0.2 dB con residuo de DC). Piso medido −27 dB y gate −24 dB sin cambio |
| §9.6 gate | 636-667 | Recalculado con G = 39.3: cotas de I −4.0 / −3.0 / +1.3 / +2.8 / +4.2 / +8.9 / +11.2 dB. M7: "MCS0-3 en I ≥ −7" → "MCS0-2 en I ≥ −7.0 y MCS3 en I ≥ −6.4" (con CP 1/4; con las cifras de la v5 era −6.8) |
| §9.7 TA | 669-674 | Δ ∈ [−120, +4]; deriva entre nodos |
| §10 bug | 689 | Solo la equivalencia de campo (5.1 s) |
| §11 tiempos | 722-738 | Una sola columna; vida HARQ agregada |
| §12.3 migración (decisión 1) | 797-905 | Tabla exacta de cambios de D-A en `CLAUDE.md`, `.claude/agents/tvws-transmision-proposer.md`, `README.md` y `SDR/inband_control.py`. `CP_LEN` y `N_SIMBOLOS_SLOT` ya no cambian. MT-02 ≥ 11.1 / 22.2 Mbit/s. Riesgos: ítem 15 sin cambio |
| §13.1 Prueba 17 | 911-952 | Numerología de campo; M5 (TX propio una trama más, o excluir f = F−1); Δ −120; criterio 5 con fuentes de la v6; criterio 8 con 33 290 muestras; criterio 10 con la geometría; M6 en el criterio 11 (estado inicial convergido, se excluye el cambio en la primera VS1); criterio 12 reescrito por la decisión 5 |
| §13.2 regresión | 954-959 | Eliminada (D-B rechazada); queda la nota de 4a-3 con la Prueba 16 migrada |
| §13.3 Prueba 18 | 961-999 | Casos de vida HARQ con la 2.ª transmisión perdida (25 tramas / 12 ciclos) y con dos preámbulos extra (26 / 13) |
| §14 MT | 1003-1020 | MT-02 ≥ 11.1 / 22.2 Mbit/s; MT-14 0.83 / 2.98 ms y T_ack; MT-20 guarda de 70 µs en HD y FD; MT-30 retirada |
| §15 | 1028-1043 | E1, E2, E11 actualizados; **M4: E15 dice "piso medido −27 dB; gate de −24 dB como margen elegido"**; E16 (geometría FD) y E17 (vida HARQ) nuevos; se borra la fila de "cambios de decisión pendientes" |
| §17 | 1072 | **M4:** "595-596/600" marcado como defecto del simulador corregido en la v5 |
| §18 | 1092, 1094 | **M4:** B1-2 dice "fallos esporádicos en ambos lados desde −30". **M3:** B1-4 con la explicación de la cercanía al DC y el −1.5 / −0.2 dB |

**Scripts nuevos o cambiados en la v6** (todos en `ESQ/`):

| Archivo | Qué es |
|---|---|
| `phy.py` (cambiado) | Numerología por `ESQ_CP` (por defecto 14 = CP 1/4; 18 reproduce v2-v5); `TRAMA_FD` = 13230 |
| `trama.py` (cambiado) | `TAPS_DEF` = −8..CP+7 (o `ESQ_TAPS_MAX`); opción `PRE_HOY` para comparar el preámbulo de hoy |
| `throughput.py` (cambiado) | Ciclo y trama desde `phy` (lo usa `olla.py`) |
| `sim_fd6.py` | Simulador FD de la v6, un solo archivo para los dos lados, geometrías `gap_comun` y `contigua`, TX propio extendido (M5), TX habilitado/deshabilitado con corte del tono |
| `ctl6.py` | Control con y sin SIC, ≥ N palabras por punto |
| `sirhi7.py`, `prof6.py`, `gate_v6.py` | Modelo §9.4, profundidad y gate §9.6 |
| `tono6.py`, `borde6.py`, `pre6.py` | Variantes del tono, bordes de VS1 (ceros / deshabilitado), hallazgo E13 |
| `throughput_v6.py`, `vida_v6.py` | Throughput y MT-02; vida HARQ con la FIFO y el mapeo derivado en muestras (`--doble` para dos pérdidas extra) |
| `viejos/v5/` | Copias de la v5 de `phy.py`, `trama.py`, `sim_fd.py`, `sim_fd_cli.py`, `sim_canal.py`, `throughput*.py`, `fifo_ack.py`, `gen_cli.py`, `olla.py` |

**Logs nuevos** (`ESQ/logs6/`): `ctl_<lado>_<Δ>_<CFO>_<SIR>.txt` (40 archivos con SIC), `nosic_*.txt`, `geom_contigua_*.txt`, `pre_*.txt`, `sirhi_*.txt`, `prof_*.txt`, `gate_ajuste.txt`, `gate_ctl27.txt`, `tono_*.txt`, `borde_*.txt`, `canal_rv0.txt`, `canal_rv8.txt`, `canal_rv8_taps72.txt`, `throughput.txt`, `olla.txt`, `fifo_ack.txt`, `fifo_ack_v3regla.txt`, `vida.txt`, `vida_doble.txt`.

---

## 20. Cambios v6 → v7

Responde a la séptima verificación (1 bloqueante y 7 menores; evidencia en `/tmp/claude-1000/s/890697729072/scratchpad/verif7/`). "Líneas v6" se refiere a `ESQ/ESPEC_v6.md`.

| Ítem de la verificación | Líneas v6 | Cambio en la v7 |
|---|---|---|
| 1. **Bloqueante**: el tono con la CPE congelada diverge en huecos largos | 494-557 (§9.2, §9.3 paso 5), 964-977 (criterios 8, 9 y 12) | **R7-1:** en FD no hay tramas en ceros fuera de VS1/VS2/enlace caído; slot vacío con N_frames = 0 y relleno conocido. **R7-2:** en FD el Cliente transmite el UL de todas las tramas; calla solo en el calendario de VS1 (UL j+1..j+4, fijado con una D0 al habilitar FD y protegido por la detección de preámbulo UL en el Gateway), en VS2 y tras 24 tramas sin DL; "UL solo tras DL" sigue en HD. **R7-3:** tono seguido por el bin DC desde la 1.ª trama del hueco. Hueco de 42 tramas: 600/600 a −24 y −27 dB en los dos lados (control 32.6-39.5 dB); con la CPE congelada, Cliente 226/320 y 154/320. Criterio 12 extendido (hueco ≥ 30 tramas a −24 y −27), criterios 8, 9 y 9b nuevos. E18 |
| 2. Fase HD de arranque | 546 (§9.3 paso 5, arranque) | **R7-4:** el tono se resta en los slots RX y se re-estima cada ciclo, con la red del bin DC si falta un slot propio. Simulado: 320/320 en los 4 puntos (−24/−27, dos lados), Cliente de 2.5-5.5 dB sin restar a 16.2-19.0 dB. E19 |
| 3. §12.3 y §0.3 incompletas | 49-51 (§0.3), 844-925 (§12.3) | §0.3: cinco filas nuevas (`ESQUEMA_POR_CABLE` líneas 64, 70-75, 77-82, 133, 374). §12.3: `brief` línea 69, `riesgos` líneas 13, 102, 109-110, 534 y 545 (pares #253↔#259 y #260→#252), `protocolo_mediciones` líneas 191, 482, 509-510 y 830, `TRANSMISION/pruebas/README.md` línea 59, README de la Prueba 16 línea 21, `test_trama_slot.py` línea 9, `test_ofdm_tx.py` línea 76, Prueba 04 (`mac_frame.py` línea 19, README línea 18), `arquitectura_transmision_datos.md` línea 198 (4.307), `arquitectura_enlace_datos.md` línea 159; `IA/README.md` línea 39 como pendiente del chat de IA. Tabla de la revisión por grep con lo que no cambia y por qué |
| 4. Pérdida de preámbulos UL | 357-376 (§6.4), 1014-1015 (Prueba 18) | Filas nuevas en §6.4: un preámbulo DL o UL extra → 20 tramas / 10 ciclos sin perder la 2.ª y **25 tramas / 12 ciclos con datos DL** perdiendo la 2.ª (coincide con el verificador). VIDA_HARQ (30 / 15) sigue cubriendo. Con R7-2 las cifras FD no empeoran (dos extra: 20 / 25 en vez de 22 / 26) [V `ESQ/vida_v7.py`, `--regla7`, `--doble`] |
| 5. Fuga del TX en la VS2 | 517 (§9.2, solo trataba la VS1) | **R7-5:** el TX sigue habilitado; el canal activo se descarta de toda captura VS2 (se evalúa solo en la VS1, donde la fuga cae en el DC ya excluido). Tabla de las cuatro opciones. Requisito para el chat de IA en §12.3; MT-09 en la geometría VS2. E20 |
| 6. UL que ocupa dos ciclos en el salto | 475 (§9.1) | **R7-6:** el Cliente no transmite el UL 2c−1; la palabra del ciclo c−1 y su referencia van completas en el UL 2c−2. Tabla de opciones. Re-estimación de la SIC tras el salto. Caso en la Prueba 18 |
| 7. Guarda interna del UL FD en `trama_slot` | 39 (§0.2), 896 (§12.3) | §12.3: `slot_a_tiempo` inserta 430 muestras entre n = 9 y n = 10 en el UL FD; `demodular_slot` corrige las ventanas de n ≥ 10 y el control de largo; tests nuevos. §0.2: "sin mapeo que dependa del modo" → "sin mapeo **en frecuencia**…" con la excepción temporal |
| 8a. ρ en +30 dB | 526, 535 | 10.2-10.8 → **10.0-11.0**; caso del Gateway que quedó en "off" (ρ = 10.0, sin histéresis en el simulador): 29.6 dB en vez de ~36; con la histéresis no ocurre |
| 8b. 5.1 s | 735, 742-743 | **≈ 5.1 s en HD y ≈ 2.5 s en FD**, también en el texto propuesto para la Prueba 05 |
| 8c. Docstrings de CP 1/8 | `ESQ/phy.py`, `ESQ/throughput.py`, `ESQ/sim_canal.py` | Corregidos a la numerología única (CP 1/4, 20 símbolos, 26460 / 13230 muestras, 7150 sc); `ESQ_CP=18` queda documentado como reproducción de v2-v5 |
| Derivado de R7-2 | 919, 1039 (MT-14) | Se retiran los umbrales FD de reacción (0.83 / 2.98 ms); en FD rige T_ack ≤ 3.265 ms. Timeout FD = 24 tramas (§11) |

**Scripts nuevos o cambiados en la v7** (todos en `ESQ/`; copia del simulador de la v6 en `ESQ/viejos/sim_fd6_v6.py`):

| Archivo | Qué es |
|---|---|
| `sim_fd6.py` (cambiado) | Parámetros nuevos `seguir_dc`, `k_dc` (20), `act_dc` (trama del hueco desde la que se activa) y `sin_tono_hueco` (no restar el tono en el hueco). Sin ellos reproduce la v6 |
| `hueco7.py` (nuevo) | Hueco propio largo (`largo`, desde la trama 19) y fase HD (`hd`, propio en una trama de cada dos), modos `hold` (v6), `sin` y `dc` |
| `borde6.py` (cambiado) | Caso `ceros_dc` (hueco de 4 tramas con la red) |
| `vida_v7.py` (nuevo) | `vida_v6.py` más pérdida de preámbulos UL y la regla R7-2 (`--regla7`) |
| `phy.py`, `throughput.py`, `sim_canal.py` (docstrings) | Ítem 8c |

**Logs nuevos** (`ESQ/logs7/`): `largo_<lado>_<SIR>_{dc,hold,sin}.txt`, `largo_<lado>_-24_dc_act{2,3,5}.txt`, `hd_<lado>_<SIR>_{dc,hold,sin}.txt`, `borde_<lado>_ceros_dc.txt`, `vida.txt`, `vida_doble.txt`, `vida_regla7.txt`, `vida_regla7_doble.txt`.

---

## 21. Cambios v7 → v8

Responde a la octava verificación (1 bloqueante y 8 menores; evidencia en `/tmp/claude-1000/s/890697729072/scratchpad/verif8/`). "Líneas v7" se refiere a `ESQ/ESPEC_v7.md`. Decisiones en §0.2c.

| Ítem de la verificación | Líneas v7 | Cambio en la v8 |
|---|---|---|
| **B1. Calendario de VS1 ambiguo y sin respaldo** | 536-540 (§9.2), 1077 (criterio 8) | **R8-1:** campo `fase_vs1` de 7 bits (tramas hasta la próxima VS1) en todas las cabeceras DL; período y fase fijos en la sesión FD. Cabecera de 80 → 87 bits, 397 = 2 × 186 + 25, ~0.3 dB de HER (eco40 −2 dB: 0.0020 → 0.0042), margen ≥ 1.8 dB sobre MCS0. **R8-2:** las D0 no tocan el calendario. **R8-3:** sin cabecera válida en las últimas 4 tramas DL esperadas, regla de respaldo "UL k+1 solo tras DL k". **R8-4:** VS1 contaminada → extensión ≤ 8 tramas (17.2 ms) → si sigue, vuelta a HD; N = 1 porque la evacuación queda en ≤ ~276 ms y con N = 2 serían ~400 ms. **R8-5:** en una VS2 de FD el Cliente calla los UL 2c_i−3 .. 2(c_i+d)+1. Casos nuevos en la Prueba 18 (ancla, D0 sin efecto, sin contador, contaminación y N = 1, silencio UL en VS2) y criterios 8 y 9a de la Prueba 17. E21 |
| M1. "Aleatorizador" inexistente; PAPR 25.3 dB con ceros | 525-530 (§9.2), 0.2b R7-1 | Relleno **PRBS-15** (x¹⁵ + x¹⁴ + 1, estado 0x7FFF al habilitar el TX, corre sin reinicio sobre los slots vacíos) mapeado directo a la constelación del MCS vigente, sin FEC. PAPR p99.9: ceros por el K=7 24.5-24.9 dB, PRBS-15 10.5-10.6 dB, datos aleatorios 10.5 dB [V `ESQ/papr8.py`, `ESQ/logs8/papr.txt`]. Frase de potencia y PAPR corregida. E22 |
| M2. Red del bin DC frente al CFO de la SI | 606-614 (§9.3 paso 5), 1088 (criterio 12), §14 | **R8-7:** media compensada en rotación (pendiente de fase por pares de símbolos consecutivos). Ver tabla de §9.3 paso 5: Cliente −27 a 100 Hz, 4.2 → ~30 dB; a 30 Hz, 14.0 → ~31 dB. Criterio 12 con barrido de 3/10/30/100 Hz. MT-11 mide la frecuencia relativa LO TX / LO RX; MT-09 fija el seguimiento de DC congelado. E23 |
| M3. Evidencia de R7-4 | 616-628 (§9.3 paso 5), 1089 | Modelo HD fiel (geometría `hd`: propio y deseado en tramas alternas, sin solape) y ADC con fondo de escala fijo en el punto de operación FD. Criterio estadístico fijado con el resultado (§9.3 paso 5, criterio 12). Con el ADC fijo, las tramas FD previas a un hueco vuelven a 14.1-14.5 dB (verificador: 10.1). E24 |
| M4. Vida y ACK_ref con R7-2 | 357-378 (§6.3-§6.4), 551, 1130 | Pares mixtos: 25 / 25 con D_max 5 (coincide con el verificador). **D_max FD 5 → 4** (R8-8): 23 / 23 tramas; ACK_ref FD 0..4, 5-6 reservados. Prueba 18: 26 → 25 (D_max 5) / 23 (D_max 4); caso ACK_ref = 5 → 4, más el caso de respaldo que pide 5 y genera una RTX redundante deduplicada. E25 |
| M5. Requisito IA solo en VS2 | 563-575 (§9.2), 1002 (§12.3) | **R8-6:** toda captura con LO de RX ≠ LO de TX (incluye las re-sintonizadas de `cola_confirmacion_vs1` sobre un canal adyacente, que ven el activo al 96 %); exclusión del tramo del alias de la fuga cuando \|f_TX − f_LO_RX\| ∈ (9.216, 18.432) MHz; MT-09 mide el alias a ±12-15 MHz |
| M7. Referencias faltantes | §12.3, §0.3 | `README.md` 140 y 186, `arquitectura_enlace_datos.md` 409 (UL a −48/−36/+36 kHz), `protocolo_mediciones.md` 196, 657 y 678, `arquitectura_transmision_datos.md` 198 (D0 en FD, regla de respaldo), `LINK_BUDGET/app.py` 329 en la tabla de excepciones (IBFD de campo) |
| M8. D1 es DL | 68 (§0.3, criterio 3 de 4a-3) | "A, B y D (D0 y D1; DL) en #254/#255/#257 y C (UL) en #252/#253/#259" |
| M9. Pruebas faltantes | §13.1, §12.3 | Criterio 12: re-estimación tras cambio de LO y CFO de la SI; `test_trama_slot.py`: caso explícito de slot vacío (con `fase_vs1` y PAPR ≤ 11 dB) |
| Derivado de R8-3 | MT-14 | Vuelve el umbral FD p99 < 2.98 ms para la regla de respaldo |

**Scripts nuevos o cambiados en la v8** (todos en `ESQ/`; copia del simulador de la v7 en `ESQ/viejos/sim_fd6_v7.py`):

| Archivo | Qué es |
|---|---|
| `sim_fd6.py` (cambiado) | `SI_CFO_HZ` (CFO de la SI, antes fijo en 3 Hz); `ADC_FIJO` (fondo de escala por la potencia del punto de operación FD, no por el RMS de la corrida); `dc_est="pend"` (media compensada en rotación, con rampa de fase dentro del símbolo); geometría `hd` (UL alineado a la trama, ciclo HD real) y `omit_des` (tramas sin deseado) |
| `hueco8p.py` (nuevo) | Hueco largo con CFO de la SI, estimador y k_dc; fase HD fiel (`hdfiel`); inicio del hueco configurable (transitorio de arranque) |
| `vida_v8.py` (nuevo) | Pérdidas mixtas DL/UL simples y en pares, D_max FD por entorno (`DMAX_FD`), ACK_ref máximo con la definición de §6.3 |
| `cab8.py` (nuevo) | HER de la cabecera de 80 y 87 bits, AWGN y eco40 |
| `papr8.py` (nuevo) | PAPR del slot vacío: ceros por el FEC, PRBS-15 y datos aleatorios |

**Logs nuevos** (`ESQ/logs8/`): `cfo_<lado>_<SIR>_<Hz>_<est><k>.txt`, `hdfiel_<lado>_<SIR>_<modo>.txt`, `arranque_<lado>_-27_pend.txt`, `ctl_<lado>_0_0.12_-27_adcfijo.txt`, `vida_r7_dmax{4,5}.txt`, `vida_r7_doble_dmax{4,5}.txt`, `ackref_r7_dmax{4,5}.txt`, `cab8.txt`, `papr.txt`.

---

## 22. Cambios v8 → v9

Novena verificación: v8 rechazada sin bloqueantes (B1 resuelto). Evidencia del verificador en `/tmp/claude-1000/s/890697729072/scratchpad/verif9/`. Logs nuevos en `ESQ/logs9/`.

| Hallazgo / pedido | Dónde estaba (v8) | Qué cambia en la v9 |
|---|---|---|
| 1. R8-7 (pendiente) empeora casos validados en la v7: Cliente −10 dB 40.8 → 22.2; ε 0.25 26.7 → 21.2; ε 0.5 20.7 → 13.6; Gateway −6 a −11 dB | §0.2c R8-7, §9.3 paso 5, criterio 12 | **R9-1:** ω de la pendiente de la CPE de la SI (20 tramas propias previas) y resta de la componente estática b; respaldo con los pares de todo el hueco. Barrido SIR_in −27/−24/−10/0/+10, ε 0.12/0.25/0.5, CFO de la SI 3/30/100 Hz, los dos lados: 600/600 en todo, mínimo por trama 32.9 dB (ε ≤ 0.25) y 25.1 dB (ε 0.5). Criterio 12 extendido con ≥ 25 dB. Fase HD 1200/1200, 33.9-38.1 dB. Se retira la frase "~1 dB a 3 Hz" (era −18.6 dB a −10 dB) |
| 2. VIDA_HARQ no cubre la VS2 en FD (32 > 30 tramas) | §6.4, §9.2 R8-5, Prueba 18 | **R9-2:** modelo `ESQ/vida_v9.py` con VS2 (d, δ = ±1, todas las posiciones no solapadas) y respaldo R8-3. Peor caso con d ≤ 2: 32 tramas FD y 14 ciclos HD. **VIDA_HARQ = 19 ciclos = 38 tramas = 81.8 ms**. d ≤ 2 en FD; sin separación mínima extra (no cambia el peor caso). RTX redundantes por VS2: ≤ 6 ACK vencidos, descartados por la deduplicación |
| 3. Falta el mecanismo de vuelta a HD; `fase_vs1` se movía con una sola cabecera | §9.2 R8-1/R8-4 | **R9-3:** bit `modo` en la cabecera (88 bits). Cambio de modo y de fase con 2 cabeceras concordantes; silencio conservador con una sola (deja el UL FD; calla en las dos VS1 candidatas). Evacuación recalculada: 271 / 280 ms (offset de captura FD) + 8.6 ms de cambio de modo ≈ **289 ms** (293 ms con una cabecera más perdida). Casos nuevos en la Prueba 18 |
| 4. Requisito IA (R8-6) | §9.2, §12.3 | **R9-4:** alias en ((Δ + 9.216) mod 18.432) − 9.216 MHz para todo Δ, hasta que MT-09 lo vea bajo el piso; un canal con tramos excluidos no se libera ni se confirma; prueba pedida en `IA/`; MT-09 ampliada a Δ hasta ±30 MHz |
| 5. Detector de contaminación en VS1 y VS2 | §9.2 R8-4, Prueba 17 | **R9-5:** energía en la banda del canal activo desplazada por Δ (bloques de 0.25 ms, umbral 1.5 dB sobre el piso con el TX en ceros) OR preámbulo; válido con \|Δ\| ≤ 6.4 MHz; fuera de eso la captura solo ocupa. Pfa 0/400 y Pd 100/100 a 0 dB en VS1 y VS2 (Δ = +3, −6, +6.4 MHz). Criterio 13 nuevo en la Prueba 17 |
| 6. PAPR de la cabecera del slot vacío (n = 1: 18.2-18.6 dB) | §4, §9.2 | **R9-6:** blanqueo PRBS-9 (semilla 0x0B5) de los 397 bits de n = 1 en todas las cabeceras: n = 1 p99.9 10.5-10.6 dB, slot 10.4-10.5 dB. HER y CRC sin cambio (cambio de signo de LLR antes del MRC) |
| 7. Cifras desactualizadas | §5.3 "10 B"; §15 E5 "FD = 5"; §6.3 línea 395; §6.4 "25 tramas"; §13.3; docstring de `cab8.py` "86 bits"; convención del CRC | §5.3 → cabecera v2 de 88 bits; E5 → FD = 4 (v8); §6.3 → nota de que el 5 es la cifra histórica de la v6 y que el vigente es 4; §6.4 → el bullet de 25 tramas queda marcado como histórico (v7) y la tabla nueva manda; §13.3 → 38 tramas / 19 ciclos y peor caso 32 / 14; `cab8.py` corregido a 87 (y `cab9.py` con 88); **R9-7:** CRC-16/CCITT-FALSE bit a bit sobre 72 bits, poly 0x1021, init 0xFFFF, MSB primero, sin reflexión ni xorout (= `SDR.inband_control.crc16`, 2000/2000) |
| 8. §12.3 | §12.3 | Adiciones de MT-09 (alias general, DC congelado, piso con el TX en ceros, banda útil), MT-11 (CFO de la SI y su estabilidad) y MT-21 (ADC fijo, hueco largo) en `protocolo_mediciones.md`; migración de la cabecera en `trama_slot.py`; tabla de los 9 `test_output.txt` versionados (8 se regeneran o se re-corren, 1 no) |

Código nuevo o cambiado (en `ESQ/`, sin tocar el repo):

- `sim_fd6.py`: `dc_est` = `"cpe"`, `"hib"` (el de R9-1) y `"larga"`, y `W_CPE`. Copia de la v8 en `viejos/sim_fd6_v8.py`.
- `hueco9p.py`: ε, DC del RX y PN por entorno; semilla válida para SIR_in > 0.
- `vida_v9.py`: VS2 con δ, respaldo R8-3, HD con VS2, ACK vencidos.
- `cab9.py`: HER 87/88 con y sin blanqueo, CRC, PAPR.
- `det9.py`: detector de contaminación.
- `mk_v9.py`: genera esta especificación desde `ESPEC_v8.md`.

---

## 23. Cambios v9 → v10

Décima verificación: la v9 fue rechazada con 2 bloqueantes en los requisitos de sensado (B1 = R9-5, B2 = R9-4(3)). R9-1, R9-6 y R9-7 quedaron confirmados (107 000 palabras con 0 fallos, CFO de la SI hasta 1000 Hz y huecos de 182 tramas). La evidencia del verificador está en `/tmp/claude-1000/s/890697729072/scratchpad/verif10/` y mis logs nuevos en `ESQ/logs10/`.

| Hallazgo / pedido | Dónde estaba (v9) | Qué cambia en la v10 |
|---|---|---|
| **B1.** El detector de energía confunde un primario con contaminación (ISDB-Tb −3 dB: 95/100; NTSC 0 dB, TV adyacente ≥ 40 dB, piso +2 dB: 100 %) | §0.2d R9-5, §9.2, criterio 13 | **R10-1:** ninguna captura se descarta. Una captura marcada va a la CNN y solo aporta "ocupado". Detector nuevo por la estructura del CP (retardo 512, plegado 640, ETA 0.30), sin piso ni rama de energía ni de preámbulo. Pfa 0/23 400 con ISDB-Tb/NTSC de −8 a +30 dB, TV adyacente de 30 a 60 dB, piso +1..+3 dB, fuga e imagen; 1/1000 con fuga de 60 dB y 2° de ruido de fase. Pd 100 % a 25 dB. La extensión y la vuelta a HD de R8-4 se disparan solo con este detector. Criterio 13 reescrito |
| **B2.** Con Δ = 6k MHz y k ≥ 2 nunca había verificación de UL; Top 4 y Targeted Rendezvous sin candidatos | §9.2 R9-5 ("sin verificación"), R9-4, §12.3 | **R10-2:** el detector vale para todo Δ (Δ y Δ_a dan las mismas muestras), y la categoría "sin verificación" se retira. **R10-3:** exclusión solo del tramo del alias y sus vecinos, y solo hasta que MT-09 lo vea bajo el piso. El alias respecto del canal objetivo no depende del LO de RX (`ESQ/alias10.py`: 26 de 74 distancias, con k = 3 y 6 entre las cercanas, en las 5 geometrías), así que **no hay "otra geometría"**: el canal se confirma con una captura con el TX deshabilitado (arranque, salto, vuelta de enlace caído o a demanda). La zona DC y el borde de banda no son exclusión. Frase de §9.2 corregida |
| **M1.** Varias VS2: vida de 38-64 tramas; HD hasta 127 | §6.4, §9.2 R9-2 | **R10-4:** G ≥ 12 ciclos libres entre D0 sucesivas en FD (`ESQ/vida_v10.py`, `ESQ/logs10/vida_dos_g*.txt`: G = 0/4/8/10 → 40/40/39/39 tramas; G = 12/14/16/19 → 32). No hace falta separación VS2-VS1 aparte: el modelo incluye la VS1 entre las dos VS2. VIDA_HARQ no sube. HD con d grande: d = 4 → 16 ciclos, d = 8 → 20, d = 16 → 28 (`vida_hd_d*.txt`); con d ≥ 8 la RTX sale como nueva sin combinar (benigno, documentado). "~4 capturas" → 3 con T_retune 1 ms. Nivel 3 (19 capturas, 7 D0): ≥ 7 × 14 ciclos = 422 ms, dentro de su período de 10-30 s. La separación no toca la evacuación |
| **M2.** `fase_vs1` en HD; regla de vuelta a FD | §9.2 R9-3 | **R10-5:** `fase_vs1` = 127 en HD, y 127 = 127 es concordante. Vuelta a FD tras caer por contaminación: H = 70·2^n ciclos (n = caídas anteriores desde la última racha de 10 VS1 FD limpias, tope 4 → 4.8 s) |
| **M3.** (a) b en todos los modos; (b, c) respaldo sin CPE en 17.6-23.7 dB; (d) reinicio de la CPE; (e) métrica del criterio 12 | §9.3 paso 5, criterio 12 | **R10-6:** (a) red del bin DC también con la SIC apagada: Cliente 15.9 → 38.1 dB y Gateway 24.6 → 39.4 dB (`ESQ/logs10/m3/off_*`); (d) reinicio de la historia de CPE en cada re-sintonía; (b, c) el respaldo queda solo para la 1.ª trama tras el reinicio, con criterio propio (≥ 12 dB por realización, 0 fallos), y con 1 trama de historia ya da ≥ 27.4 dB (`m3/w1_*`); b es obligatoria (sin b, 16 dB); (e) criterio 12 por realización (mínimo ≥ 25 dB con ε ≤ 0.25), grilla ampliada a 1000 Hz |
| **M4.** Evacuación | §9.2 R9-8 | **R10-7:** tabla con las cifras del verificador: 255.5 ms nominal FD, 289.9 ms con la VS1 HD fijada en j+18 (tolera 2 cabeceras `modo` = 0 perdidas; j+16 solo toleraba 1: 285.6 ms), ≈ 295 ms con 3 perdidas (caso de falla) |
| **M5.** §12.3 línea 1238 (regla de alias estrecha sin marcar); Prueba 18 "25 tramas"; MT-11 → MT-12; contradicción de R9-4 con el DC; borde de banda | §12.3, §13.3, §9.2, §14 | La fila de la v8 queda marcada como reemplazada por R9-4/R10-3. "25 tramas" pasa a "25 tramas sin VS2; con VS2, 32". La fuga en RX2 se mide en MT-12 (agregada a §14). El DC y el borde de banda (regla de `FRACCION_DECISION`) no son exclusión |
| **M6.** Salidas versionadas que faltaban | §12.3 | Agregadas: Prueba 05 `test_puncturing_r34_output.txt`; Prueba 08 `frames_mac.txt` y `verificacion_output.txt`; Prueba 09 `simbolos_stream.txt` y `verificacion_output.txt`; Prueba 12 `flowgraph_output.txt` y `payloads_entregados.txt`; Prueba 15 `benchmark_output.txt`; y, sin regenerar, las de las Pruebas 02 y 03 |
| **M7.** Pruebas para lo nuevo | §13.1, §13.3 | Criterio 12: respaldo (W = 0, ≥ 12 dB), reinicio de la CPE, b con la SIC apagada. Criterio 13: Pfa con primarios, Pd, regla "solo ocupado", Δ grande. Prueba 18: varias VS2 (con G = 10 inyectado como control negativo), HD con d = 4/8/16, `fase_vs1` = 127 y concordancia, vuelta a FD sin oscilación, VS1 HD en j+18 |

Simplificaciones respecto de la v9: se retiran la rama de energía, la de preámbulo, la referencia de piso con el TX en ceros para el detector y la categoría "sin verificación de UL". El único mecanismo nuevo es la captura con el TX deshabilitado para los canales tocados por el alias, y solo se usa si MT-09 muestra el alias sobre el piso.

Código nuevo o cambiado (en `ESQ/`, sin tocar el repo):

- `det10p.py`: detector por CP, con los generadores del verificador más ISDB-Tb modo 3 real.
- `alias10.py`: posición de la fuga y de su alias respecto del canal objetivo, para 5 geometrías y \|k\| ≤ 37.
- `vida_v10.py`: varias VS2 (`FAM=dos`, separación `G`), HD con d grande. Correr con `DMAX_FD=4`.
- `sim_fd6.py`: `DC_EN_OFF` (red del bin DC con la SIC apagada), `FORZAR_MODO`, `FORZAR_SIN_CPE` y `B_DESCONOCIDO` (estas tres como en `verif10/sim/sim_fd6v.py`). Copia de la v9 en `viejos/sim_fd6_v9.py`.
- `hueco10p.py`: `W_CPE`, `MODO_SIC`, `DC_EN_OFF`, `SINCPE` y `BDESC` por entorno, y el mínimo y el p1 por realización.
- `mk_v10.py`: genera esta especificación desde `ESPEC_v9.md`.

---

## 24. Cambios v10 → v11

Undécima verificación: la v10 fue rechazada con 1 bloqueante y 9 menores. Los dos bloqueantes de la v9 quedaron resueltos (detector por CP: 0/75 600 falsas alarmas; alias invariante al LO). Evidencia del verificador en `/tmp/claude-1000/s/890697729072/scratchpad/verif11/`; logs míos nuevos en `ESQ/logs11/` y `ESQ/det12/logs/`.

| Hallazgo / pedido | Dónde estaba (v10) | Qué cambia en la v11 |
|---|---|---|
| **B1.** La premisa de R10-1 es falsa: un UL o contenido fuerte en A hace que un vecino débil se lea libre (VS1, −8 dB: 32/60 con v3, 59/60 con el ensamble; evacuación con primario de 30 dB + UL: 50/60; fuga de 60-70 dB en la VS2: 3-6/60) | §9.2 R10-1, criterio 13, §12.3 | **R11-1:** (a) máscara de A en f_A ± 3.2 MHz a 0 dB sobre el piso para decidir X ≠ A; A solo en la VS1 sin máscara. (b) Una captura con A ocupado o marcada no libera ni confirma. Evaluado con los ONNX del repo (`ESQ/ia12.py`): con (a) ±3.2 + (b), 0-1/60 en todos los escenarios, por debajo de la referencia sin nada en A (1-5/60). Con ±3.0 el ensamble daba 12/60 sin (b). Se retiran la premisa y "la Pd no es un requisito de seguridad". Caso pareado en el criterio 13 y prueba exigida en `IA/` |
| M1. Criterio 12 por W | §9.3 paso 5 (punto 7), criterio 12 | **R11-3:** W = 0 no entrega control (8.5 dB en el peor caso); W = 1 → 18 dB (20.1 medido); W ≥ 2 → 25 dB (28.9 medido, `ESQ/logs11/w*_e25.txt`) |
| M2. Evacuación con 3 cabeceras perdidas | §9.2 R10-7, Prueba 18 | 298.5 ms: la VS1 repetida omite los DL j+20 y j+22 |
| M3. 26/74 contra 22/74 | §9.2 alias | 22/74 con la ventana de decisión de `nucleo` (±2.8 MHz) y el tramo ±1; las 26 salían de una ventana de ±3 MHz |
| M4/M5. Captura con el TX deshabilitado | §9.2, §14, criterio 12, Prueba 18 | **R11-4:** excepción registrada; solo arranque o HD planificado (a demanda, pasando por HD); D0 más una ventana de ≤ 8 ciclos frente al timeout de 12 ciclos (T_off + T_on ≤ 19.5 ms); limpia el alias solo si la fuga del TX remoto queda bajo el piso (MT-12). Planificada frente a falla en el criterio 12; prueba en la Prueba 18 |
| M6. e explícita y colocación | §9.2, criterio 13 | **R11-2:** e simétrica y NDC = 16. DL propio de 50 dB hasta 108 µs en el borde: 0/200 (v10 con \|y\|²: 36-99/100 con 33-54 µs). Margen de 100 µs a cada lado. Caso nuevo en el criterio 13 |
| M7. Backoff | §9.2 R10-5 | **R11-5:** n − 1 cada 30 VS1 FD limpias seguidas; cualquier VS1 FD marcada corta la racha. ≤ 16 caídas en 60 s (1 de cada 11: 12, era 31) |
| M8. "~39 dB en el banco" | §9.2 | Marcado como riesgo a medir (RX2 en antena en 4a-4): MT-12 (b). Detector nuevo: 200/200 a 0 dB, 0-2/200 a −3 dB. Con (a)+(b) es eficiencia, no seguridad |
| M9. §12.3 y G = 10 | §12.3, Prueba 18 | Filas de MT-09 de la v9 ("\|Δ\| ≤ 6.4 MHz") y "R9-5 (detector)" marcadas como reemplazadas; G = 10 → 41 tramas |

Código nuevo o cambiado (en `ESQ/`, sin tocar el repo):

- `ia12.py`: reglas (a) y (b) con los ONNX del repo (solo lectura, `~/envs/IA`).
- `det12/det12.py`: detector con NDC por entorno y e simétrica, más el escenario `ul+fuga` (copia de `verif11/det/det11.py`); `det12/run.sh` y `det12/jobs.txt` (la grilla del verificador más 86 casos).
- `modo12.py`: backoff de R11-5 (copia de `verif11/modo/modo11.py`), con `RACHA` por entorno.
- `mk_v11.py`: genera esta especificación desde `ESPEC_v10.md`.

---

## 25. Cambios v11 → v12

Duodécima verificación: la v11 fue rechazada con 1 bloqueante y 7 menores. Se confirmaron el detector (Pfa 2/93 600 con NDC = 16, la media de 16 sin falsas alarmas de más), R11-4, R11-5 (≤ 16 caídas en 60 s), la compatibilidad de (a) con `_mascara` y la cobertura de NTSC en A. Evidencia del verificador en `/tmp/claude-1000/s/890697729072/scratchpad/verif12/`; logs míos nuevos en `ESQ/ia13/logs/`.

| Hallazgo / pedido | Dónde estaba (v11) | Qué cambia en la v12 |
|---|---|---|
| **B1.** La regla (a) no tapa el alias de la fuga propia: con \|Δ\| > 9.216 MHz la fuga cae en Δ_a, junto a X. Alias de 70 dB: X con −8 dB libre en 57-60/60 (k = 2) y 31-60/60 (k = 4); VS2 con A en +21: 13-43/60 | §9.2 R11-1 y R10-3, criterio 13, §12.3 | **R12-1:** máscara de toda posición f_A + m·18.432 MHz (A directo, A parcial y alias) ±3.2 MHz, y exclusión del X con un bin tapado en su ventana; fusiona R10-3. Con los dos ONNX (`ESQ/ia13/ia13.py`, k = 2, 4, 5, 8, 11, VS2 en +21, A parcial; 60 y 70 dB): ISDB-Tb −8 dB en X, 0/60 en todos; la v11 daba lo mismo que el crudo en los casos de alias. k = 4 y VS2 en +21 quedan excluidos: 48/74 distancias hasta MT-09. Casos nuevos en el criterio 13 y en la prueba pedida a IA |
| M1. W = 1 bajo el piso | §9.3 paso 5 (punto 7), criterio 12 | **R12-5:** solo W ≥ 2 (≥ 25 dB, peor 26.5 dB); W ≤ 1 se borra. No afecta al `ConfirmadorControl` ni a la evacuación |
| M2. Evacuación y latencia de proceso | §9.2 R10-7, Prueba 18 | **R12-2:** texto corregido (DL j+20 transmitido, se omite el j+22); requisito L_p ≤ 4.42 ms; tabla con 259.8 / 255.5 / 294.2 ms; la VS1 HD marcada dispara D1 (294.2 ms en lugar de 302.9). Holgura de la VS1 HD: con margen de 100 µs sobran 7 µs de silencio, en muestras exactas; el error de colocación se presupuesta en ≤ 35 µs (R12-4) |
| M3. 22/74 | §9.2 alias | "22-24/74 según la geometría" para la exclusión de la v11, reemplazada por las 48/74 de R12-1 |
| M4. "~200 µs" y DL propio en el borde | §9.2 colocación | **R12-4:** se retira "~200 µs"; presupuesto de error; captura centrada; marca por timestamps del TX propio, así el DL propio siempre marca |
| M5. "A visible" y acción con A ocupado | §9.2 R11-1 | "A visible" = alguna zona de f_A + m·18.432 toca la captura (incluye A parcial). **R12-3:** acción según `clasificar_estado`, sin estados indefinidos (`ESQ/ia13/regla_b13.txt`) |
| M6. Criterio 13 | criterio 13 | Pfa como tasa con cota del 95 % por geometría; TV adyacente con multitrayecto en la VS2 (≤ 10⁻³); Pd a 0 dB en VS2 180-187/200 |
| M7. R11-4 | §9.2, Prueba 18 | Relación con la VS1 HD de A (285.7 ms; ≤ 290.0 con L_p); el HD planificado no cambia n; 23.85 ms exacto, 19.5 ms queda como criterio (reserva para T_retune ≤ 3.1 ms) |
| Pedido a IA (no bloquea) | §12.3 | NTSC −8 dB en X libre con `modelos_v3` (54-60/60 en la re-sintonizada) y con el ensamble (33-39/60 en la VS1); NTSC de −6 a −8 dB en el canal activo leído libre por `modelos_v3` (93-99.7 %); un tono fuerte aislado en un vecino hace que un primario débil se lea libre |

Código nuevo (en `ESQ/`, sin tocar el repo):

- `ia13/ia13.py`: máscara de todas las posiciones y exclusión, con los ONNX del repo (solo lectura, `~/envs/IA`); copia de `verif12/ia/ia_v12.py`.
- `ia13/alias13.py`: cuenta de distancias excluidas sobre la rejilla de `nucleo`, en 5 geometrías.
- `ia13/pa13.py`, `ia13/regla_b13.py` (y `regla_a13.py`, la variante de 3 seguidas, descartada: mediana de 314 ms con NTSC −4 dB): distribución de p_A y regla de acción sobre A.
- `mk_v12.py`: genera esta especificación desde `ESPEC_v11.md`.

---

## 26. Cambios v12 → v13

Decimotercera verificación: la v12 fue rechazada con 1 bloqueante y 7 menores. Se confirmaron R12-1 (48/74 en las 5 geometrías), R12-2, M6, M7 y R12-5 (W = 2, peor 27.5 dB). Evidencia del verificador en `/tmp/claude-1000/s/890697729072/scratchpad/verif13/`; logs míos nuevos en `ESQ/ia14/logs/`.

| Hallazgo / pedido | Dónde estaba (v12) | Qué cambia en la v13 |
|---|---|---|
| **B1.** La fuga propia en el DC de la VS1, con R12-3, dispara D1 en cada canal: con ≥ 60 dB, v3 da p_A ≥ 0.95 en el 67-100 % de las VS1 sin primario; el ensamble, D1 con mediana de 8.6 ms | §9.2 R12-3 (A sin máscara) | **R13-1:** L_DC medido en cada VS1 (error < 0.1 dB); ≤ 30 dB sin máscara, 30-45 dB máscara de ±0.5 MHz, > 45 dB VS1 con el TX deshabilitado en HD. Con 4 modelos de ruido de fase, fuga remota y los dos ONNX: 0 D1 en 10 s sin primario en todo el rango. Pd de A: el ISDB-Tb pasa de detectarse a −8 dB a detectarse a −6 dB con la máscara; NTSC con el ensamble sin cambio. Se compara con restar el piso calibrado y se descarta (frágil a la deriva; inseguro a 70 dB). Prueba exigida en el criterio 13 y en `IA/` |
| M2. VS1 extra en FD sin definir | §9.2 R12-3, evacuación | **R13-2:** por la extensión de R8-4; marcada = no libre dentro de la confirmación; 277.0 / 281.3 ms |
| M3. L_p exacto 4.413 / 4.410 ms | evacuación, Prueba 18 | L_p ≤ 4.41 ms; la Prueba 18 corre 4.41 y 4.42 ms |
| M4. FD "j+5" y holgura | evacuación | j+6 (el Formato A va por ciclo); holgura 0.62 ms con el centrado de 624 µs |
| M5. Bin o tramo | §9.2 (a), §12.3 | **R13-4:** por tramo; el adyacente queda excluido en 2 geometrías y se decide desde la VS1 de A |
| M6. D1 sin destino | §9.2 | **R13-3:** cesar el TX en A, Targeted Rendezvous o arranque; 12-15 de 36 decidibles por A hasta MT-09; confirmación de 30 s |
| M7. Textos v11 | §14 MT-12, §12.3, Prueba 18 | Todas las \|k\| ≡ 0 o 1 mód 3, \|k\| ≥ 3; zona de ±3.2 MHz |
| M8. HER³ | evacuación | Supuesto [S] de pérdidas independientes; MT-29 da la duración de los desvanecimientos |
| Riesgos del verificador | §14 MT-09 | IRR del RX; barrido de la captura completa con el TX en ceros en cada geometría; nivel de la fuga propia y remota en RX2 en la VS1 |
| Pedido a IA | §12.3 | NTSC −6/−8 dB en A libre en el 74-100 % con v3; entrenar con fugas de 45-70 dB en DC y vecinos y con piso elevado por ruido de fase; TV adyacente ≥ 50 dB con hombros de IM da p_A ≥ 0.95 |

Código nuevo (en `ESQ/`, sin tocar el repo):

- `ia14/huella14.py`: huella espectral de la fuga en DC con 4 modelos de ruido de fase.
- `ia14/pa14.py` y `ia14/pa14b.py`: p_A en la VS1 con la fuga en DC (30-70 dB), con máscaras de ±0.3 a ±1.5 MHz, con el piso calibrado con el TX en ceros y con deriva de 2 dB, con los dos ONNX.
- `ia14/nivel14.py`: estimador L_DC.
- `ia14/regla14.py`: tiempo hasta D1 con R12-3 y las extras por la extensión (función `corre` copiada de `verif13/ia/regla13v.py`).
- `mk_v13.py`: genera esta especificación desde `ESPEC_v12.md`.

---

## 27. Cambios v13 → v14

Decimocuarta verificación: la v13 fue rechazada con 1 bloqueante y 6 menores. Se reprodujeron L_DC (exacto), la Pd con la máscara (~2 dB), 48/74 por tramo, los 14 decidibles, j+6 y 0.62 ms. Evidencia del verificador en `/tmp/claude-1000/s/890697729072/scratchpad/verif14/`; logs míos nuevos en `ESQ/ia15/logs/`.

| Hallazgo / pedido | Dónde estaba (v13) | Qué cambia en la v14 |
|---|---|---|
| **B1.** L_DC no separa fuga de primario (ISDB-Tb: L_DC ≈ SNR − 16.3 dB). Con +62/+65 dB la VS1 no juzgaba a A en 52-60/60; la VS1 con el TX deshabilitado tampoco; con la fuga remota > 45 dB, igual | §9.2 (d) R13-1 | **Opción S (R14-1), evaluada antes de parchear, como pidió el coordinador.** Toda VS1 con los dos TX silenciados. **Se retira R13-1 entero.** Ninguna VS1 deja de juzgar a A. Guarda de una dirección: L_DC > 20 dB → A no libre (R14-4). Primario de +30 a +70 dB: 60/60 no libre y emergencia con los dos ONNX. Fuga residual ≤ 20 dB: 0/3000 VS1 no libres por ONNX con 5 modelos de ruido de fase, incluidos los de PLL del verificador; no baja la Pd de ningún primario débil. Costo: VS1 HD de 2 ciclos (goodput HD −3.0 %); FD sin costo si T_off + T_on ≤ 1.048 ms |
| B1, consistencia con la decisión de la ronda 6 | §9.3 paso 5 | Se reformula como "ningún TX cambia de estado mientras su nodo recibe una trama deseada": T_off empieza con el silencio común y T_on termina antes de que acabe. La sensibilidad al corte que motivó la decisión era con el deseado en el aire |
| B1, re-estimación al volver | §9.3 paso 5 | **R14-2:** sin re-estimar Ĥ_SI. Se reinicia la CPE y se re-estima el tono a desde T_on. Con salto de fase y fuga ±6 dB: 200/200 en todos los puntos, a ≤ 0.6 dB (salvo un caso de 41 → 39 dB). Sin re-estimar el tono, el control cae a 2.1 / −5.3 dB. Criterio 14 nuevo |
| B1, criterio 13 con ISDB-Tb de +55 a +70 dB; ruido de fase con perfil de PLL; "0 D1" y "más pesimista" | criterio 13, §9.2 | Agregados y exigidos; los perfiles `pll`, `plld` y `plld2` son obligatorios; las dos frases se corrigen (§9.2 (d), evidencia) |
| M1. Evacuación > 300 ms en 3 casos | tabla de evacuación | Rehecha con S: todas las filas < 300 ms (peor 298.5 ms); los 3 casos desaparecen |
| M2. R13-2 con L_p coherente empieza en j+6; 10-12 DL omitidos sobre el máximo de 8 | §9.2, evacuación | 281.3 / 285.6 ms; máximo de 12 DL por confirmación (R14-5) |
| M3. L_p < 4.410 ms | evacuación, Prueba 18 | L_p ≤ 4.40 ms; holgura exacta 4.4066 ms; la Prueba 18 corre 4.40 y 4.41 ms |
| M5. R13-3 contra `README.md` §7.4 | §9.2 | El Gateway confirma Top 4 con una captura con el TX silenciado antes de las balizas; el Cliente va al canal de arranque tras K = 3 pasadas (R14-6) |
| M6. MT-09 cuantitativo | §14, §12.3 | Criterios: T_off + T_on ≤ 1.048 / 4.313 ms en p99.9; L_DC residual ≤ 10 dB en p99.9; huella ≤ 1 dB sobre el piso por tramo en 0.2-2.8 MHz; Ĥ_SI continua a ≤ 1 dB; perfil de ruido de fase comparado con los modelos |
| Riesgos para §14 | §14 | MT-09 (perfil de ruido de fase, huella 0.2-2.8 MHz, seguimiento de DC); MT-12 (fuga remota silenciada y sin silenciar); HD de campo con PA (la fuga de ~46 dB con PA desaparece con S); MT-26 (asentamiento del PA en T_on, sin conmutar la polarización) |
| Pedido a IA | §12.3 | Falta de monotonía con un tono en DC de 30-45 dB (el ensamble pierde un NTSC de −8 dB a 45 dB); entrenar con faldas de perfil de PLL; se retira el pedido del hueco de ±0.5 MHz |
| Hallazgo de paso (no bloquea S) | criterio 14 | Con CFO de la SI de 100 Hz, el modo de SIC elegido por ρ es "CPE por trama", y el control falla igual antes y después del silencio. Con "CPE por símbolo" forzado anda. Es la elección del modo con un CFO de la SI alto (MT-11), no la opción S |

**Costo total de S frente a la v13:**

- FD sin costo si MT-09 da T_off + T_on ≤ 1.048 ms. Si no, la variante N = 6 cuesta 2.9 puntos de throughput FD.
- HD −3.0 % de goodput (MCS 9: 9.59 → 9.31 Mbit/s).
- Dos palabras de control borradas por lado después de cada VS1, por el reinicio de la CPE.
- Hasta 2 RTX redundantes por VS1 HD (D_max = 2; vida 14 ciclos ≤ 19).

A cambio se retiran tres umbrales, una máscara, un modo de operación con su VS1 de medición y cuatro filas de la tabla de evacuación.

Código nuevo (en `ESQ/ia15/`, sin tocar el repo):

- `pa15.py`: p_A en la VS1 con los dos TX silenciados: fuga residual de 5-30 dB (`fuga`), primarios de −8 a +70 dB (`prim`) y primario más fuga (`mix`), con los dos ONNX y los modelos de `verif14/ia/g14v.py`.
- `sim_s14.py` (copia de `sim_fd6.py` con salto de fase de la SI, cambio de la fuga al volver y re-estimación del tono) y `salto14.py`: criterio 14.
- `vida15.py` y `vida15h.py` (copias de `vida_v10.py` con el largo de la VS1 como parámetro): HARQ con la VS1 FD de 6 y 8 tramas y la VS1 HD de 2 ciclos.
- `t15.py`: presupuestos de silencio y tabla de evacuación (convención del verificador).
- `mk_v14.py`: genera esta especificación desde `ESPEC_v13.md`.

---

## 28. Cambios v14 → v15

Ronda 15: 2 bloqueantes y 10 menores del coordinador (evidencia en `/tmp/claude-1000/s/890697729072/scratchpad/verif15/`). Criterio: robustez y simplicidad. Evidencia nueva mía en `ESQ/ia16/`:

| Script | Qué agrega |
|---|---|
| `sim_v16.py` | El `sim_v15.py` del verificador más `REEST_H`: re-estimación de Ĥ_SI con las primeras tramas propias con señal desde T_on |
| `s16.py` | Driver, con la opción `rh` |
| `tr16.py` | Modelo de eventos del Targeted Rendezvous |

Logs en `ESQ/ia16/logs/`: `s16.txt`, `s16b.txt`, `s16c.txt`, `s16d.txt` y `tr16.txt`.

| Pedido | Cambio | Dónde |
|---|---|---|
| B1 (bloqueo mutuo del Targeted Rendezvous) | 3 fases: Top 4 con plazo de 300 ms para el Gateway; canal de arranque 600 ms; recorrido común (Cliente 600 ms por canal, Gateway ≤ 270 ms por vuelta). TTR ≤ 212 ms / 0.4 s / 3.0 s; 0 casos sin encuentro con un canal factible (R15-1) | §0.2j, §9.2 (d), Prueba 18, §12.3 |
| B2 (tono con el UL en ceros; geometría del criterio 14) | Tono solo con tramas con señal; criterio 14 con la geometría real; 3 palabras perdidas en el Cliente (DL j+4..j+6), incluida la repetición del Formato A del DL j+6, sin efecto en latencia (R15-2) | §0.2j, §9.3, criterio 14 |
| 3 (ρ y CFO de la SI) | Dos modos ("apagada" / "CPE por símbolo con rampa") elegidos por SINR medido; ρ desrotado solo como diagnóstico. Se retira "CPE por trama": solo ganaba con CFO ≲ 10 Hz y SIR_in +25..+30 dB, con ≥ 29.6 dB igual (R15-3) | §0.2j, §9.3 paso 2, criterio 14, MT-11 |
| 4 (Ĥ_SI en la vuelta) | Re-estimación siempre con la 1.ª trama con señal (sin costo de aire; 2 tramas no mejoran) y control de profundidad (> 3 dB → HD con M = 20); MT-09b como diagnóstico en décimas de dB (R15-2) | §0.2j, criterio 14, §12.3, §14 |
| 5 y 6 (302.9 ms; 14 DL en N = 6) | D1 sin extras en una extensión con A no libre (≤ 277.0 ms); máximo de 14 DL en N = 6 (R15-4) | tabla de evacuación, Prueba 18 |
| 7 (redacción de R14-1) | Silencio por captura; en las extras HD, el T_off del Gateway después del UL j+5 (R15-5) | §0.2j, Prueba 18 |
| 8 (criterio 12) | El silencio de la VS1 queda exento de la secuencia de arranque y sigue R15-2 (R15-6) | criterio 12, §9.3 |
| 9 (criterio 13) | "0 no libres" separado para la CNN sola (5-20 dB) y con guarda (5-15 dB) (R15-7) | criterio 13 |
| 10 (`README.md` §7.4) | TTR de R15-1; VS1 HD de 8.7 ms | §12.3 |
| 11 (exclusión con el Cliente en A) | Exclusión por tramo respecto de A hasta t_DL + 60 ms (R15-1) | §9.2 (d), Prueba 18 |
| 12 (fase candidata en HD) | El Cliente silencia en la fase vigente y en la candidata (R15-6) | §9.2 punto 7, Prueba 18 |
| Riesgos de §14 | MT-09 (p99.9, L_DC con el seguimiento congelado, MT-09b), MT-12 (extras), MT-11 (corregida), MT-26, L_p, T_retune | §14 |
| Pedido a IA | No monotonía con tono de DC de 25-30 dB; `modelos_v3` con NTSC −8 / −6 dB en A | §12.3 |

**Lo que no cambia:** la opción S, la guarda L_DC > 20 dB (R14-4), los presupuestos de T_off + T_on, la VS1 HD de 2 ciclos, la vida HARQ y el resto de la tabla de evacuación (peor caso 298.5 ms en la v15; 294.2 ms desde §30).

---

## 29. Cambios v15 → v16

Ronda 16, versión de cierre: 14 menores del coordinador (evidencia en `/tmp/claude-1000/s/890697729072/scratchpad/verif16/`). Ningún mecanismo nuevo fuera de esos puntos. Evidencia mía en `ESQ/ia17/`, con semillas nuevas (base 17100 y 17160):

| Script | Qué hace | Logs |
|---|---|---|
| `sim17.py` (generado por `mk_sim17.py` desde `sim16v.py` del verificador) | Ventana creciente de Ĥ_SI, CPE en tiempo real del símbolo, SIR_in fijado antes del silencio, residuo en pilotos por trama | — |
| `s17.py`, `lee17.py` | Driver y lectura de la vuelta del TX: 112 puntos × 8 semillas | `logs/r152.jsonl`, `logs/lee17.txt` |
| `prof17.py` | Control de profundidad contra el residuo previo | `logs/prof17.txt` |
| `hist17.py` | Elección de modo: 256 puntos de ventana, 4 reglas de histéresis | `logs/modo.jsonl`, `logs/modo2.jsonl`, `logs/hist17.txt` |
| `tr17.py`, `run_tr2.sh` | Targeted Rendezvous: 16 condiciones × hasta 13 escenarios × 3000 casos | `logs/tr17_1.txt` a `tr17_16.txt` |

| Punto | Dónde quedó | Evidencia |
|---|---|---|
| 1. Control de profundidad | §0.2k R16-1; §9.3 paso 5; criterio 14; MT-09b | [V] `prof17.txt`: 0/480 disparos con ganancia 0; 64/64 con +6 dB a −27 y −10 dB; 5/32 a +10 dB, donde el daño es de 2 dB sobre 35 |
| 2. Ĥ_SI con ventana creciente | R16-2; §9.3 paso 5; criterio 14 | [V] `lee17.txt`: datos a ≤ 0.6 dB del de antes con la ventana completa, a −10 y +10 dB y en los dos lados. Se retiran "≤ 0.3 / 0.8 dB" y "una 2.ª trama no mejora nada" |
| 3. CPE en tiempo real del símbolo | R16-3; §9.3 pasos 2 y 5; criterio 14 | [V] `lee17.txt`: Cliente −27 dB, 1000 Hz, 14.4 dB (mín 12.6). Verificador: 14.3 (12.5) |
| 4. Regresión del tono por SINR | R16-4; criterio 14 | [V] `r152.jsonl` (`solo_on=0`): 5.0 a 10.1 dB en las 5 primeras tramas con W ≥ 2, con 0 fallos |
| 5. Cifras de TTR | Tabla única en §9.2 (d); R16-5, §12.3 y Prueba 18 la citan | [V] `tr17_1.txt` |
| 6. C_G con T_off + T_on; una pasada; límite de T_retune | R16-6; §9.2 (d); §14 | [C] 547.9 + 28 + 20 = 595.9 ≤ 600 ms; [V] `tr17_4.txt` (T_retune 28 ms) |
| 7. L_G sin tope, D_C escalado | R16-7; §9.2 (d); Prueba 18 (e) | [V] `tr17_5..8.txt`: TTR ≤ 3.03 / 3.64 / 5.66 s con 13 / 17 / 29 canales; `tr17_9.txt`: reglas de la v15, sin encuentro |
| 8. Respaldo de vivacidad | R16-8; §9.2 (d); Prueba 18 (f) | [V] N = 2: ≤ 11.9 s sin canal común; 61.2 s en el peor caso (lista de 38 canales; cifras vigentes en §30). `tr17_14..16.txt`: N = 1, 3 y 5 |
| 9. Encuentro parcial | R16-9; §9.2 (d); Prueba 18 | [V] `tr17_12.txt` y `tr17_13.txt` (30 % de pérdidas): 0 casos sin encuentro |
| 10. Exclusión respecto de A | R16-10; tabla en §9.2 (d); Prueba 18; MT-12 | [C] verificador `verif16/misc/t16v.py`: 52.7 / 61.3 / 64.6 / 70.0 / 99.1 ms; [V] `tr17.py` la aplica con 75 y 99.1 ms; corregido en §30-1 |
| 11. Balizas con VS1 y D1 | R16-11; §9.2 (d); fila 12 de la tabla de evacuación; Prueba 18 | [C] ≤ 163.8 ms; [V] `tr17.py` incluye las VS1 y sus falsas alarmas |
| 12. Restos de la v14 | §9.4 (salvaguarda), §9.6, §11, criterios 2, 3 y 11 | Texto; criterio 11 con `hist17.txt` |
| 13. Redacción de R15-5 | §0.2j, §9.2 (d), Prueba 18 | [C] paridad HD: j+5 es un UL (`t16v.py`) |
| 14. Histéresis de 2 dB | R16-14; §9.3 paso 2; §9.4; criterios 3 y 11; MT-11 | [V] `hist17.txt`: 1 cambio por cruce; ≤ 80 por 1000 VS1 en el peor punto (346 con 1 dB) |
| Riesgos de §14 | T_retune, T_off y T_on; MT-11; MT-09b; MT-12; Pfa de la confirmación | §14 |
| Pedido a IA | Pfa ≤ 5 % en las capturas de confirmación; Pd con un tono CW de ~20 dB en A | §12.3 |
| Tabla de evacuación | Una sola, con el peor caso explícito: 298.5 ms al cierre de la v16; **294.2 ms desde §30-5** | §9.2 |

**Qué queda sin simular:**

- la CNN dentro del recorrido del Targeted Rendezvous (la Pfa entra como un número independiente por captura);
- un primario que aparece durante una baliza (solo está el cálculo de 163.8 ms);
- la histéresis y el control de profundidad corriendo juntos en un enlace continuo, con la potencia del otro nodo variando;
- la cadena en GNU Radio y cualquier medición en hardware: T_retune, T_off, T_on, L_p, CFO de la SI y fuga del Cliente siguen siendo supuestos.

**Lo que no cambia:** la opción S, la guarda L_DC > 20 dB, los presupuestos de T_off + T_on, la VS1 HD de 2 ciclos, la vida HARQ y el calendario de evacuación.

---

## 30. Correcciones tras la verificación

La v16 quedó confirmada sin bloqueantes, con 10 menores (evidencia del verificador en `/tmp/claude-1000/s/890697729072/scratchpad/verif17/`). Están corregidos en el texto de esta misma versión. Evidencia mía en `ESQ/ia18/`, con semillas nuevas (bases 1801, 18100, 18200, 18300 y 18400).

| Punto | Corrección | Dónde | Evidencia |
|---|---|---|---|
| 1. Exclusión respecto de A | Siempre (12 + ciclos excluidos) ciclos + T_off; en HD, (14 + d) ciclos + T_off: 77.5 / 81.8 / 133.5 ms con d = 3 / 4 / 16. Sin valores fijos | R16-10; §9.2 (d); Prueba 18 (caso nuevo) | [C]; [V] `tr18.py` la aplica con d de 0 a 8 y con d = 16 (`tr18_9.txt`) |
| 2. Vuelta a FD tras el control de profundidad | Gate de §9.6 con el SIR_in medido en la fase HD; si no cumple, se queda en HD | §9.3 paso 5; criterio 14 (salto persistente y salto a mitad de intervalo) | [V] `medio18.py`: un salto a mitad de intervalo no dispara el control; lo que pasa en cada punto está en la tabla del criterio 14. **La secuencia completa disparo → HD → gate → FD no está simulada** |
| 3. Encuentro parcial | Gateway: se queda con el 1.er UL, lo da por hecho con 2 seguidos y con 12 ciclos sin UL recorre de nuevo (lo que supuso el verificador). Cliente: da el enlace por hecho con 6 ciclos seguidos | R16-9; §9.2 (d); Prueba 18 | [V] `tr18_12.txt`, `tr18_13.txt` (30 % de pérdidas): 0 casos sin encuentro |
| 4. Lista fija | De configuración, igual en los dos nodos, solo canales autorizados: 14-36 y 38-50 por defecto. D_F = 1.41 s | R16-8; §9.2 (d); §12.3; §14; Prueba 18 (f) | [V] T6 = 56.1 s (61.2 s con 38 canales) |
| 5. Evacuación | Extensión fallida con N = 4: D1 directo, 277.0 ms. Peor caso del diseño: 294.2 ms. Se retiran la VS1 HD en j+18 y la regla de R12-2. **La espera de R11-5 se mantiene** (la primera redacción de este punto la retiraba): después del salto el enlace arranca en HD en el canal nuevo y espera H = 70·2^n ciclos antes de FD; n es del par de nodos. **En el tope de n, FD queda deshabilitado hasta el rearme manual y se avisa al operador; HD sigue.** Con 3 eventos en HD, cese y aviso al operador. Límite de L_p para < 300 ms: 8.71 ms (N = 4 y HD) y 6.69 ms (N = 6); el requisito sigue en 4.40 ms | §9.2 (VS1 contaminada, punto 8, L_p, tabla única), R13-2, R11-4, §9.3, Prueba 18, §12.3, §14 | [C] `evac18.py`; coincide con el verificador en las 12 filas. [V] `tope18.py`: el que nunca calla y el que falla 1 de cada 11, 5 saltos y HD fijo a los 5.7 y 13.2 s; el que cumple, 0 de 2000 corridas de 24 h llegan al tope. El que falla 1 de cada 31 no llega nunca (119 saltos en 10 min) |
| 6. Fuga del Cliente en X | Misma exclusión respecto de todo X cuyo límite no venció; t_c pasa de 36.5 a 36.6 ms | §9.2 (d); §14 MT-12; §12.3; Prueba 18 | [V] `tr18.py` la aplica en las 15 condiciones |
| 7. N = 6 sin éxito | 281.3 ms, no 289.9 | Prueba 18 | [C] `evac18.py` |
| 8. Restos | §9.3 paso 5 sin "el primer ρ"; R11-4 sin 285.7 / 290.0, solo 294.2 ms | §9.3, §9.2 | Texto |
| 9. Criterio 3 | Promedio de ≥ 8 VS1 seguidas por punto | §13.1 | [V] `crit3.txt`: ≤ 1.87 dB con 8; 4.0 dB con 1 |
| 10. TTR con pérdidas | Rotulados como máximos observados, no cotas | §9.2 (d); Prueba 18 | [V] 260 s en mi modelo con Pfa 5 % (312 s con 18 %); 288 s en el del verificador |

**Ajustes de texto de la comprobación final** (la versión corregida quedó confirmada, sin bloqueantes; evidencia del verificador en `/tmp/claude-1000/s/890697729072/scratchpad/verif18/`). Ninguno cambia reglas. La numeración sigue la de arriba.

| Punto | Ajuste | Dónde | Evidencia |
|---|---|---|---|
| 11. Salto a mitad de intervalo, −24 dB y +6 dB | El timeout solo vence si faltan ≥ 24 tramas para la VS1; si no (~36 %), sigue en FD con ≤ 1.4 % del control. Lo declarado se amplía a +3..+6 dB | Criterio 14 | `medio_v.txt`, `racha_cab.txt` |
| 12. Cese al 3.er evento en HD | No vale si el Cliente contamina menos de 1 de cada 30 VS1: ~13 saltos por minuto también en HD | §14; Prueba 18 | `tope_v.txt` (127 saltos en 10 min) |
| 13. Fuga del Cliente solo en FD | D1 por R12-3 sin subir n ni m: sin espera ni tope. Declarado, con caso nuevo | §14; Prueba 18 | Verificador |
| 14. Instante del timeout | Vence al inicio del 12.º DL esperado; al final habría solapes de ~2.08 ms | §9.2 (enlace caído y exclusión respecto de A) | [C] un slot DL = 2.08 ms |
| 15. R8-4 | 277.0 ms en ese caso y 294.2 ms en el peor del diseño, no 298.5 | §0.2 | `evac_v.txt` |
| 16. p99 del TTR con Pfa 18 % | De 0.20 a 0.36 s, no de 0.31 a 0.38 | §12.3 | [V] `tr18_1.txt`, `tr18_11.txt` |
| 17. Exclusión en X | "Todo X cuyo límite no venció" en vez de "último X". Es lo que ya hace `tr18.py` | §9.2 (d), R16-10, §12.3, §14, Prueba 18 | Texto |
| 18. Fin del TTR | Con el 2.º UL seguido en el Gateway; +17 ms hasta que los dos dan el enlace por hecho. Con 30 % de pérdidas, la mediana de T1 pasa de 0.24 a 0.77 s | §9.2 (d) | Verificador |

**Encontrado al corregir:** la exigencia de T5 ("una vuelta de la lista fija") era menor que el propio máximo simulado. Pasa a timeout + 240 ms + 10·D_C + p·D_F.

**Tabla de evacuación vigente:** 259.8 (nominal) / 281.3 y 285.6 (confirmación FD) / 272.7 y 277.0 (confirmación HD) / 268.4 a 277.0 (extensión con éxito) / **277.0 (extensión fallida)** / 294.2 (R11-4) / N = 6: 264.1, 289.9 y 294.2, 272.7 a 281.3, 281.3 / 163.8 (balizas).

**Qué sigue sin simular:** lo listado en §29, más la secuencia completa del punto 2 y la disponibilidad de destinos confirmados durante los saltos seguidos del punto 5 (`back18.py` y `tope18.py` suponen que siempre hay uno).

# Riesgos y decisiones de la capa de transmisión

Registro del **por qué** de las decisiones de transmisión y de los riesgos
que siguen abiertos. La especificación vigente (el "qué construir") está en
`claudedocs/arquitectura_enlace_datos.md`; las cifras de enlace, en
`LINK_BUDGET/`. Ninguno de estos problemas bloqueó las pruebas de software
de `TRANSMISION/pruebas/` (Fases 1-3), pero varios deben resolverse antes o
durante la Fase 4, con hardware real.

| Problema | Estado |
|---|---|
| 1. Full-duplex co-canal aislado solo por antenas | ✅ Decidido (26/07/2026): TDD por software. Falta medir el aislamiento con TX apagado y el settling del PA |
| 2. Subportadoras de control junto a la fuga DC | 🟡 Índices corregidos (10/12/2026: DC = #256, control en #254/#255/#257). Falta medir el ancho espectral de la fuga (MT-09) |
| 3. FEC | ✅ Decidido (05/09/2026): CCSDS K=7 + perforado 3/4, LDPC descartado |
| 4. Patrón de pilotos | ✅ Decidido e implementado (07/09/2026) |
| 5. Tamaño máximo de frame | ✅ Decidido (21/08/2026) e implementado (04/09/2026) |
| 6, 6b, 7, 8, 9 | Reformulación del 09/11/2026 (abajo) |
| Revisión de OFDM y control | ✅ Decidida e implementada en software (10/12/2026, abajo) |

---

## Problema 1: full-duplex en la misma frecuencia, aislado solo por antenas

**El riesgo.** Para que un receptor no se sature con su propio transmisor
en la misma frecuencia hacen falta típicamente **90-110 dB** de aislamiento
entre las cadenas TX y RX. Dos LPDA separadas en el mismo mástil dan, en el
mejor caso, **30-50 dB**. Los sistemas reales de full-duplex en la misma
banda combinan el aislamiento por antena con cancelación activa (SIC) en
RF y en digital.

**Decisión (26/07/2026): half-duplex por software, TDD sin switch ni filtro.**

- **SIC** para cerrar ~90-110 dB es investigación de punta (p. ej.
  Bharadia/Katti 2013, ~110 dB con hardware RF dedicado): fuera de alcance.
- **FDD con filtro pasabanda** depende de sintonizar un filtro casero sin
  VNA ni analizador de espectro, y limita 16-QAM cerca del borde del filtro.
- **TDD** no necesita switch: cada nodo ya tiene antenas TX y RX dedicadas,
  así que basta con no alimentar el TX cuando toca escuchar.

**Mecanismo.** Trama periódica con slot DL, slot UL y guardas. En el slot
DL transmite el Gateway y el Cliente solo escucha (su TX apagado por
software, sin switch físico); en el UL, al revés. La guarda cubre el
settling del PA al conmutar, mucho más corto que la guarda de 10 ms de un
salto de canal.

**Sincronización sin canal fuera de banda.** Patrón de trama fijo en ambos
nodos, corregido continuamente con el mismo preámbulo Schmidl-Cox que
sincroniza el símbolo OFDM: cada nodo alinea su TX con el timing que
detecta en la señal entrante. Con VCTCXO de ±1 ppm en ambos nodos, la
deriva dentro de un slot es despreciable.

**Costo aceptado.** Se pierde el throughput simultáneo DL+UL (cada
dirección tiene la mitad del tiempo). El balance de enlace no cambia.

**Qué falta medir antes de la Fase 4:**

1. Aislamiento real con el TX apagado: que la fuga residual del LO y del PA
   en reposo quede muy por debajo del piso de ruido.
2. Settling real del bias del PA. La guarda y el duty cycle están cerrados
   como especificación (`arquitectura_enlace_datos.md` §2).
3. Robustez de la sincronización en un arranque en frío: puede hacer falta
   un período inicial de solo escucha en ambos nodos.

El caso con el TX **encendido** (el PA propio llegando a los RX del mismo
nodo) se analiza en el Problema 6b.

---

## Problema 2: subportadoras de control junto a la zona de peor ruido (fuga DC)

**El riesgo.** El campo de control in-band usa tres subportadoras junto al
DC del vector OFDM de 512 puntos y solo anula el bin DC, donde cae la fuga
del AD9361 (índices corregidos el 10/12/2026, ver abajo). Es el único canal de control del sistema: si la fuga real se
extiende un poco más allá de un bin, se corrompe la señalización de salto,
incluido el salto de emergencia que saca al sistema de un canal ocupado por
un primario. La Prueba 10 confirmó que la estructura del símbolo es la
especificada; el riesgo es de la especificación, no de la implementación.

**Hallazgo de hoja técnica (08/09/2026).** RX LO Leakage **−122 dBm típico**
en la banda de 800 MHz (la más cercana que cubre el datasheet; cita en
`SPECS EQUIPOS/SDR_ENLACE`). Frente a una PRx de ≈ −66 dBm a 4 km, queda
~56 dB por debajo de la señal: en potencia total no es un problema.

**Lo que falta.** El datasheet da la potencia total, no el ancho espectral
(cuántos bins quedan sobre el piso). Con ~56 dB de margen es probable que
evitar un solo bin alcance, pero es una inferencia desde un valor típico.
Se mide en banco (Fase 4). Si no alcanza: alejar el campo de control de DC
(rediseñar `InbandControlTX`/`RX`) o sumar redundancia a la que ya da el
pre-anuncio repetido.

**Hallazgo del 10/12/2026: el bin DC era el #256, no el #255.** En
`ofdm_symbol.py` el vector centrado de 512 pasa por `np.fft.ifftshift`,
que pone el índice 256 en la frecuencia 0. Verificado numéricamente y
coherente con las guardas simétricas (26-255 y 257-486, 230 bins a cada
lado del 256). Consecuencia: el nulo #255 estaba a −12 kHz y el **bit de
control #256 caía justo sobre la fuga DC**. Además, el bin DC del enlace
recibe la fuga de portadora del TX remoto (−50 a −32 dBc, `SPECS
EQUIPOS/SDR_ENLACE`), mayor que la fuga del LO de RX. La Prueba 10 no lo
detectó porque validó índices, no frecuencias.

**Decisión (10/12/2026).** Se mantiene la convención (256 = DC) y se
mueve el campo: **#256 nulo, control en #254/#255/#257** (bits 0/1/2, a
−24, −12 y +12 kHz), con amplitud ±√2 (+3 dB sobre datos). El pool de
pilotos y datos no cambia (457 posiciones), así que el peine, las cuentas
de datos, el throughput y la fragmentación quedan iguales. Se descartó
cambiar la convención de índices porque movía las guardas y el pool.
Medidas complementarias:

- **Imagen IQ.** El #255 y el #257 son imagen uno del otro alrededor del
  DC; el #254, del #258 (dato). El +3 dB y la referencia conocida en
  n = 12..19 del slot (`README.md` §5.4) lo mitigan.
- **Ecualización.** El control se ecualiza con el canal interpolado de los
  pilotos y, en n = 12..19, con su propia referencia. Antes se decidía
  sin ecualizar.
- **Plan B.** Si MT-09 (`claudedocs/protocolo_mediciones.md`) mide una
  fuga más ancha que ±1 subportadora, se mueve el control lejos del DC
  (p. ej. a ±8 subportadoras), sacando 3 posiciones del pool.

Implementado en `ofdm_symbol.py`, `rx_chain.py` y `SDR/inband_control.py`;
la Prueba 10 verifica que el #256 da componente DC.

---

## Problema 3: FEC — convolucional vs. LDPC

**Decisión (05/09/2026).** CCSDS K=7 convolucional como FEC base para
BPSK, QPSK y 16-QAM, con **tasa 3/4 obtenida perforando el mismo código de
tasa 1/2** (no un segundo códec). Implementado en
`TRANSMISION/pruebas/fase1_unitarias/prueba05_fec_roundtrip/`
(`perforar()`/`despuncturar()`); especificación en
`arquitectura_enlace_datos.md` §4.3.

**LDPC se evaluó y se descartó**, por tres razones:

1. Es un código de bloque: el umbral de fragmentación (439 bytes / 18
   símbolos, `arquitectura_enlace_datos.md` §2.4) se derivó para el modelo
   de streaming del convolucional y habría que rehacerlo.
2. **El enlace TDD es simétrico:** el Cliente (Orange Pi 5, ARM64) también
   decodifica en cada ciclo, y el decoder iterativo de LDPC es bastante más
   costoso por bit que Viterbi (64 estados para K=7). Ese costo en el nodo
   débil nunca se midió; fue la razón principal.
3. GNU Radio no trae matrices LDPC de tasa 3/4 (solo ~0.23-0.58), y
   diseñarlas está fuera del alcance del equipo; la tasa 3/4 convolucional
   sale gratis del perforado.

**Riesgo que queda:** el costo real de Viterbi K=7 en el Orange Pi 5
tampoco se midió. Si resultara alto, o si se reconsiderara LDPC, el primer
paso es medir ambos decoders en el hardware ARM64.

**Nota de rendimiento (Prueba 15).** La cadena de referencia en Python mide
~0.35× del throughput objetivo; el FEC en GNU Radio y la MOD/OFDM en
Python puro son cuellos de botella de la implementación de prueba, no de la
arquitectura del códec. Detalle en
`TRANSMISION/pruebas/fase3_loopback_completo/prueba15_throughput_sostenido/README.md`.

---

## Problema 4: patrón de subportadoras piloto

**El riesgo.** Sin pilotos no hay estimación de canal ni corrección de CFO
en el enlace real.

**Decisión (07/09/2026).** Comb escalonado, stride 8, como en LTE: el
subconjunto de pilotos rota símbolo a símbolo y cubre las 457 subportadoras del pool en 8 símbolos. Cuesta ~12-13 %
de pilotos. Se acepta que el peine se ensanche de 8 a 12 subportadoras
alrededor del hueco de control. Fórmula y valores en `README.md` §5.2;
implementación en `prueba10_ofdm_tx/ofdm_symbol.py` (`PILOTOS_POR_OFFSET`),
verificada en las Pruebas 10, 11 y 14. Desde el 10/12/2026 el offset es
`(n − 1) % 8` con n el símbolo dentro del slot (antes, un contador global
que el receptor no podía conocer); la ecualización con estos pilotos está
implementada en software en la Prueba 16.

**Diferido:** migrar `ofdm_symbol.py` al bloque nativo
`digital.ofdm_carrier_allocator_cvc` de GNU Radio (Fase 4).

---

## Problema 5: sin límite de tamaño de frame MAC/OFDM

**El riesgo.** El control in-band viaja en cada símbolo de datos; un frame
sin tope podía retrasar una orden de salto de emergencia.

**Decisión (21/08/2026).** Un frame no puede exceder lo que cabe en un slot
de 20 símbolos a la modulación activa; si lo excede (pasa con BPSK y
QPSK 1/2 para un MTU de 1500 B), se fragmenta con `seq_num` como ID de PDU
y un bit MF. Implementado el 04/09/2026; diseño en
`arquitectura_enlace_datos.md` §2.4.

---

## Reformulación del 09/11/2026: cuatro hallazgos que cambian la arquitectura

Al revisar el proyecto entero aparecieron cuatro errores de especificación,
confirmados por el equipo el 09/11/2026. Ninguno invalida las pruebas de
software de las Fases 1-3, porque la cadena de pruebas trabaja por índices
de FFT y no usa la tasa de muestreo. Sí cambian cómo se sensa, la tasa del
OFDM, la telemetría y la lógica de decisión. Esta sección registra el
análisis y la decisión. La especificación resultante vive en los docs
canónicos: `arquitectura_enlace_datos.md` (framing, ventanas de silencio,
modulación, métricas), `README.md` §5/§7 (OFDM y formatos de control) y
`arquitectura_transmision_datos.md` (capas de software).

Las cifras de enlace salen de `LINK_BUDGET/core.py` con sus valores por
defecto (4 km, LOS, 600 MHz): EIRP +28.8 dBm, PRx −66.2 dBm, NF de sistema
0.94 dB.

### Problema 6 (🔴): RX1 y RX2 comparten oscilador local, así que el barrido "en paralelo" no es posible

**Qué decía el diseño.** RX2 (discone) barría 5 posiciones de 56 MHz cada
100-200 ms, en paralelo e independiente de TX1/RX1.

**Hechos** (registrados como características del hardware en `SPECS EQUIPOS/SDR_ENLACE`, §"Restricciones de arquitectura").

- El AD9361 tiene un sintetizador para recepción, compartido por RX1 y
  RX2, y otro para transmisión, compartido por TX1 y TX2. La documentación
  de libbladeRF lo dice explícitamente: en un bladeRF Micro, sintonizar
  RX(0) cambia también RX(1)
  ([notas de versión de libbladeRF](https://nuand.com/libbladeRF-doc/v1.7.2/relnotes_2_0.html)).
- Hay un solo PLL de banda base (BBPLL). Según reportes en el foro de
  Nuand, RX y TX muestrean a la última tasa configurada
  ([foro Nuand](https://nuand.com/forums/viewtopic.php?p=17978)). Esto no
  está en documentación oficial; se confirma en banco.
- Dos canales RX a 61.44 MSPS suman 122 Msps. libbladeRF advierte que eso
  supera el máximo recomendado de 80 Msps y que puede perder muestras.

**Consecuencias.**

1. Cada paso del barrido de RX2 saca a RX1 del canal de datos. El Gateway
   perdería el uplink durante el barrido.
2. Capturar 56 MHz por RX2 obliga a RX1 (y probablemente a TX) a muestrear
   a ≥56 MSPS, y con ambos RX activos se excede el USB.
3. Aunque el LO no fuera compartido, sensar durante el slot DL propio no
   sirve: la discone recibe el PA del propio Gateway (ver Problema 6b).
4. El diseño tampoco podía detectar un primario que aparece en el canal
   activo mientras se transmite. Esto ya era cierto antes y no estaba
   tratado.

**Alternativas evaluadas.**

| Opción | Veredicto |
|---|---|
| A. Cambiar la tasa de muestreo para cada barrido | Descartada como base. Reconfigura el BBPLL y los filtros, cambia también la tasa de TX y obliga a reiniciar el stream. Su duración no se conoce y probablemente es de decenas de ms |
| B. Ambos RX a 61.44 MSPS fijos | Descartada. Supera el USB recomendado y no resuelve el LO compartido |
| C. Segundo receptor dedicado al sensado | Resuelve todo, pero hay que comprar otro SDR de ≥20 MHz. El RTL-SDR disponible solo ve 2.4 MHz. Queda como plan B si las mediciones de la opción D no cierran |
| **D. Usar el LO compartido a favor: sensado por niveles en ventanas de silencio** | **Elegida** |

**Decisión propuesta (opción D).**

- **Tasa de interfaz única y fija de 18.432 MSPS** en TX y en ambos RX, en
  los dos nodos. Es 3 veces la tasa OFDM corregida del Problema 7. No se
  cambia la tasa durante la operación. Carga USB del Gateway: 2 × 18.432
  (RX) + 18.432 (TX) ≈ 55 Msps, bajo el límite de 80.
- **RX2 entrega muestras siempre, con el mismo LO que RX1.** El LO
  compartido deja de ser un obstáculo: cuando el Gateway recibe datos, RX2
  ya está mirando el canal activo.
- **Nivel 1, canal activo, sin re-sintonía (VS1).** El Gateway omite un
  slot DL. Por la regla nueva de MAC (abajo), el Cliente tampoco transmite
  en el slot UL siguiente. Resultado: un ciclo de silencio de 4.31 ms, con
  ~4.17 ms útiles (~76 800 muestras). A 18.432 MSPS, RX2 ve el canal activo
  completo y parte de los dos vecinos. Período inicial: 150 ms (~35
  ciclos), lo que cuesta ~2.9 % del tiempo de enlace.
- **Niveles 2 y 3, otros canales, con re-sintonía (VS2).** El Gateway
  anuncia la ventana con el Formato D (abajo) y, durante ella, repite
  re-sintonía + captura de 1 ms (dos canales por captura), y al final
  vuelve al canal de datos. Duración ≈ n_capturas × (T_retune + 1 ms) +
  T_retune.
  - Nivel 2: lista de respaldo Top 4 y vecinos, cada ~1-2 s.
  - Nivel 3: banda completa, 19 capturas para los canales 14-51, repartidas
    en varias VS2, cada ~10-30 s.
  - La baja frecuencia está justificada: los primarios de TV son casi
    estáticos (`espectro_tv_digital_peru.md`) y la autorización legal viene
    de la base de datos con refresco de 24 h (Art. 17-18), no del sensado.
  - Cada captura se centra en el borde entre dos canales, así que la fuga
    DC del receptor cae en el hueco entre canales.
- **Regla nueva de MAC: "UL solo tras DL".** El Cliente transmite en un
  slot UL solo si recibió el preámbulo del slot DL inmediatamente anterior.
  Así VS1 sale gratis, y el Cliente nunca transmite si el Gateway no está
  activo.
- **Timeout del Cliente.** Declara caída del enlace solo después de N
  ciclos sin DL que no estén cubiertos por una VS anunciada, con N ≥ 12
  (~52 ms, más largo que una VS1). El peor caso de reconexión pasa a ser
  ~52 ms de detección + 80 ms de recorrido de la lista ≈ 132 ms.
- **Formato D (Flag_Type 11, el único libre).** Subtipo 00: silencio
  programado (inicio y duración en ciclos). Subtipo 01: ajuste del enlace
  UL (Problema 9). Especificación en `README.md` §7.
- **Latencia de evacuación.** ≈ 150 ms (período VS1) + ~86 ms (pre-anuncio
  de 20 repeticiones del Formato A, una por slot DL desde el 10/12/2026)
  + ≤4.3 ms (espera de slot) + 10 ms (guarda de salto) ≈ 250 ms. Cumple el
  objetivo de <300 ms. Hasta el 10/12 se estimaban ~212 ms, suponiendo
  11 símbolos por repetición sin alinear al slot.
- **Extensión posible, no especificada.** Durante una VS1, el Cliente
  también podría medir su canal activo con RX1 y reportarlo, lo que
  detectaría un primario cercano al Cliente que el Gateway no ve. No
  requiere hardware nuevo.
- **Impacto en `IA/`.** El modelo pasa a recibir capturas de 18.432 MHz
  (dos canales completos más los bordes de los vecinos). Implementado en el
  modelo v3 (07/12/2026, `IA/README.md`). El dataset real de este formato
  hay que capturarlo con el bladeRF, porque el RTL-SDR solo ve 2.4 MHz.

**Qué falta medir.** Bloquea la implementación de VS2, no la de VS1.

1. T_retune: tiempo de re-sintonía del LO de RX vía libbladeRF, con y sin
   perfiles de sintonía rápida.
2. Si RX y TX comparten tasa de muestreo.
3. Que 55 Msps por USB no pierdan muestras, tanto en el Gateway como en el
   Orange Pi 5 (que solo usa TX + RX1, ~37 Msps).
4. Tiempo de re-sincronización del enlace al terminar una VS.
5. Costo de CPU de interpolar y diezmar ×3 en el Orange Pi 5.

### Problema 6b (🔴, derivado del 6): el front-end RX propio recibe el PA propio en cada slot DL

Con TDD sin conmutador, los receptores de cada nodo siguen conectados a
sus antenas mientras el PA del mismo nodo transmite. El Problema 1 solo
analizó la fuga con el TX apagado, no este caso.

| Dato | Valor | Fuente |
|---|---|---|
| Potencia del PA (promedio / pico) | +24.5 / +33 dBm (+23.8 / +32.3 en el conector de antena) | `LINK_BUDGET/`, `SPECS EQUIPOS/PA.md` |
| Aislamiento entre antenas del mismo mástil | 30-50 dB (estimación de este doc, Problema 1) | Sin medir |
| LaNA: entrada máxima / OP1dB | 0 dBm / ~+18 dBm | `SPECS EQUIPOS/LNA.md` |
| AD9361: entrada RX máxima | +2.5 dBm pico | `SPECS EQUIPOS/SDR_ENLACE` |

[cálculo] Nivel en la entrada del SDR (LNA de +20 dB, ~1 dB de cables
después del LNA):

| Aislamiento | Entrada LNA (prom. / pico) | Entrada SDR (prom. / pico) |
|---|---|---|
| 30 dB | −6 / +1 dBm | +13 / +19 dBm |
| 40 dB | −16 / −9 dBm | +3 / +10 dBm |
| 50 dB | −26 / −19 dBm | −7 / 0 dBm |
| 60 dB | −36 / −29 dBm | −17 / −10 dBm |

Para no superar el máximo del AD9361 con 3 dB de margen hace falta un
aislamiento de **≥ ~52 dB**. Para proteger la entrada del LaNA basta con
**≥ ~35 dB**. Con la estimación actual (30-50 dB), ninguno de los dos está
garantizado. Afecta a RX1 (LPDA) y RX2 (discone) en el Gateway, y a RX1 en
el Cliente, porque ambos nodos tienen PA.

Lo mismo pasa en pruebas a corta distancia. En la prueba "misma azotea"
(~30 m), la PRx es de −21.6 dBm: unos −2.6 dBm promedio en el SDR, con
picos por encima de +2.5 dBm. Nunca deben correrse con el PA a potencia
nominal.

**Mitigación propuesta, de menor a mayor costo** (detalle de montaje en
`estructura_fisica_instalacion.md` §2.1):

1. **Polarización cruzada DL/UL.** Por ejemplo, TX del Gateway y RX del
   Cliente en horizontal; TX del Cliente y RX del Gateway en vertical. Cada
   sentido del enlace sigue copolarizado de punta a punta, pero en cada
   nodo el TX y el RX quedan cruzados. Típico: 15-25 dB extra con LPDA, a
   medir. No ayuda a la discone, cuya polarización no está documentada.
2. **Separación vertical ≥2 m** entre la antena TX y las antenas RX, con la
   discone en el punto más alto. Como orientación, la fórmula de separación
   vertical da ~52 dB a 2 m y 600 MHz.
3. **Medir el acoplamiento en sitio antes de conectar LNA y SDR**, con el
   PA apagado o a baja potencia.
4. Si el aislamiento medido queda bajo 52 dB: agregar protección
   (limitador o atenuador fijo entre LNA y SDR), evaluando cuánto empeora
   el NF.

**Bloquea:** conectar antenas con el PA activo (despliegue de campo). No
afecta a la Fase 4a por cable, que no usa PA y ya tiene la regla de nunca
dejar el atenuador en 0 dB.

### Problema 7 (🔴): los parámetros OFDM no caben en el canal de 6 MHz

**Qué decía el diseño.** 7.68 MSPS, FFT de 512, subportadoras activas en
los índices 26-486 (461 bins), símbolo de ~89 µs y CP de ~56 µs
(`README.md` §5.1).

**[cálculo] Lo que daban esos números.**

- Separación de 15 kHz, así que lo ocupado es 461 × 15 kHz = **6.915 MHz**.
  Eso deja 0.46 MHz fuera del canal por cada lado, justo encima de las
  portadoras del ISDB-Tb vecino, cuya meseta empieza 0.357 MHz sobre el
  borde inferior del canal (`espectro_tv_digital_peru.md` §3.1).
- El Art. 10 limita la emisión fuera de canal a −42.8 dBm/100 kHz, y el
  diseño ponía ahí ~6 dBm/100 kHz: unos 49 dB por encima del límite.
- Además, el símbolo real era de 83.3 µs (no 89) y el CP de 16.7 µs
  (no 56).
- La tabla de throughput vieja (BPSK 1/2 ≈ 1.9 Mbps) no correspondía a
  7.68 MSPS, que habría dado ~2.4 Mbps. En cambio, era coherente con un
  símbolo de ~104 µs.

**Alternativas evaluadas.**

| Opción | Veredicto |
|---|---|
| A. Mantener 7.68 MSPS y ensanchar las guardas hasta ≤373 bins | Descartada. Pierde ~19 % de subportadoras y obliga a rehacer el pool de pilotos, los índices de datos, las constantes de las Pruebas 10, 11 y 14 y el umbral de fragmentación |
| **B. Bajar la tasa OFDM a 6.144 MSPS y mantener FFT 512 y todos los índices** | **Elegida** |

**Decisión (opción B).**

| Parámetro | Nuevo valor [cálculo] |
|---|---|
| Separación entre subportadoras | 12 kHz |
| Ancho ocupado | 5.532 MHz, con 0.234 MHz de guarda por lado. Similar a la meseta del ISDB-Tb (5.572 MHz) |
| Símbolo / parte útil / CP | 104.17 µs / 83.33 µs / 20.83 µs |
| Slot de 20 símbolos | 2.083 ms |
| Ciclo TDD (guarda 2 × 70 µs) | 4.307 ms, con 96.7 % de eficiencia |
| CFO máximo (±1 ppm por nodo, 698 MHz) | 1.4 kHz ≈ 0.12 de la separación. Schmidl-Cox lo corrige como fraccional |

- Ningún código de `TRANSMISION/pruebas/` usa la tasa de muestreo; todo se
  maneja por índices. Las pruebas siguen valiendo tal cual, y el umbral
  de fragmentación (medido en símbolos) no cambia.
- **Contención espectral (Art. 10).** Corregir la tasa no alcanza. Los
  lóbulos laterales del OFDM sin ventana decaen lento, y el PA agrega
  recrecimiento espectral (Problema 6 de `cumplimiento_normativo_tvws.md`).
  Propuesta:
  - Interfaz ×3 (18.432 MSPS, la misma del Problema 6), con interpolación
    y filtro de canal (o ventana WOLA) en el host de ambos nodos.
  - Medir la emisión fuera de canal en banco.
  - El filtro analógico y el ACLR del PA siguen abiertos.
  - El ×3 deja además lugar para una predistorsión futura: el recrecimiento
    de tercer orden ocupa ~16.6 MHz, menos que 18.4 MHz.
- **Link budget.** El ancho de ruido real baja a 5.53 MHz, lo que da
  +0.35 dB de margen. `LINK_BUDGET/` mantiene 6 MHz como supuesto
  conservador, así que las cifras canónicas no cambian.
- **Densidad espectral legal.** 23.8 dBm − 10·log10(5.532 MHz / 100 kHz) ≈
  6.4 dBm/100 kHz, dentro del rango ya documentado en
  `cumplimiento_normativo_tvws.md` (Problema 4).

### Problema 8 (🟠): la telemetría del Formato C se satura en operación normal

**Qué decía el diseño.** `RSSI_rx`: 5 bits, de −100 a −68 dBm en pasos de
1 dB (33 valores para 32 códigos). `SNR_rx`: 5 bits, de 0 a 31 dB. No se
definía cómo se mide el SNR (hueco 3 de `arquitectura_transmision_datos.md`).

**[cálculo] Valores reales esperados.**

| Escenario | PRx | Efecto en el campo |
|---|---|---|
| 4 km a 470 / 600 / 698 MHz | −64.1 / −66.2 / −67.6 dBm | RSSI clavada en el máximo en casi toda la banda |
| SNR térmico a 4 km (piso de ruido −105.3 dBm) | — | ~39 dB, por encima del tope de 31 |
| Banco de la Fase 4a con margen 0 dB | ~−100.8 dBm | En el piso del rango |
| Prueba "misma azotea" | ~−22 dBm | Fuera del rango por arriba |

Con este mapeo, el Gateway no podría distinguir el enlace nominal a 4 km de
uno a 30 m. El control de potencia (Art. 11), la modulación adaptativa y
cualquier análisis posterior trabajarían con valores recortados.

**Decisión.**

- Se mantiene la distribución de bits del Formato C y se cambia solo el
  mapeo:
  - `RSSI_rx`: pasos de 3 dB. Código k = −115 + 3k dBm, es decir, de ≤−115
    a ≥−22 dBm.
  - `SNR_rx`: pasos de 1.5 dB. Código k = −3 + 1.5k dB, es decir, de ≤−3 a
    ≥43.5 dB.
  - Los códigos 0 y 31 son valores censurados (≤ o ≥), no lecturas exactas.
    Quien los consuma debe tratarlos así.
- **Definición del SNR** (corregida 10/12/2026). La fórmula original,
  SNR = 1 / mean(|ŷ_p − p|²) sobre los pilotos ecualizados, da infinito con
  la ecualización LS, que pasa exactamente por los pilotos. Se mide dejando
  uno afuera: cada piloto se ecualiza con el canal interpolado de sus
  4 vecinos y se corrige el ruido de esa interpolación. Validado en la
  Prueba 16 a 10, 20 y 30 dB con error < 1 dB (definición y cifras en
  `README.md` §7.3).
- **Definición de la RSSI.** Potencia referida al conector de antena.
  Requiere calibrar la ganancia RX en banco con una señal de nivel
  conocido.
- **Quién mide qué.** El Gateway mide el SNR del UL localmente, lo que
  llena `snr_actual_db` para esa dirección. El SNR del DL llega en el
  Formato C.
- La resolución de 1.5 dB alcanza, porque los umbrales entre modos de
  modulación están separados 3-6 dB.
- Código actualizado en `SDR/inband_control.py`.

### Problema 9 (🟠): "la CNN predice degradación" no tiene implementación, la modulación adaptativa dependía del margen de la CNN y la modulación no se señaliza

**Qué decía el diseño.**

- `README.md` §7.1: el Formato A "se usa cuando la CNN predice degradación
  gradual".
- `arquitectura_enlace_datos.md` §4.1: la modulación adaptativa depende de
  `margen_db` de la CNN.
- La Capa 4 tiene un "umbral de degradación" sin fuente de datos.

**Por qué no funciona.**

- La CNN clasifica una PSD por vez y no tiene memoria, así que no predice
  nada.
- `margen_db` estima la holgura de un canal candidato en la antena de
  sensado del Gateway. No es el SNR del enlace en el receptor del Cliente.
- En el código de pruebas, el receptor conoce de antemano la modulación y
  el largo del frame (`rx_chain.py` solo demodula BPSK y recibe
  `n_bytes_frame_mac` como parámetro). El campo `mod_scheme` viaja dentro
  del payload modulado, así que con modulación adaptativa real el receptor
  no tendría cómo saber qué modulación le llega.

**Decisión.**

- **Disparadores explícitos del `CognitiveEngine`:**

  | # | Evento | Acción |
  |---|---|---|
  | D1 | Primario detectado en el canal activo durante una VS1 | Formato A inmediato hacia el Top 1, sin esperar confirmación (por la asimetría de costos) |
  | D2 | Degradación medida del enlace: promedio móvil exponencial (EWMA) del SNR, local para UL y vía Formato C para DL | Primero bajar la modulación. Si ya está en BPSK 1/2 y el SNR promediado sigue bajo el umbral de BPSK + 3 dB durante ≥1 s, Formato A planificado hacia el Top 1 |
  | D3 | La consulta a la base de datos o al RNF (Art. 18, al menos cada 24 h) retira el canal activo | Formato A planificado |
  | D4 | Caída abrupta: N ciclos sin preámbulo fuera de una VS | Targeted Rendezvous, sin cambios |

- **Modulación adaptativa con SNR medido e histéresis.** Valores
  iniciales, a calibrar con las curvas de BER del banco:
  - Requisitos de SNR tomados de `LINK_BUDGET/`: BPSK 4.5, QPSK 7.5 y
    16-QAM 13.5 dB. No distinguen tasa 1/2 de 3/4.
  - Subir de modo si el SNR promediado ≥ requisito del modo siguiente +
    6 dB durante 1 s.
  - Bajar de modo si el SNR promediado < requisito del modo actual + 3 dB.
  - `margen_db` de la CNN queda solo para ordenar canales candidatos y
    elegir el `Mod_Scheme` de aterrizaje del Formato B.
- **Señalización.**
  - Cabecera PHY en BPSK 1/2 en el símbolo n = 1 de cada slot, DL y UL,
    con modulación, tasa, número y largo de los frames, y CRC (el mismo
    patrón que el campo SIGNAL de 802.11). **Cerrada 10/12/2026**: formato
    en `README.md` §5.4, implementada en la Prueba 16. Las Pruebas 11-15
    todavía reciben la modulación como dato conocido.
  - UL: Formato D subtipo 01, del Gateway al Cliente, con modulación, tasa
    y atenuación de TX. Además le da al control de potencia del Art. 11 un
    mecanismo en el UL. En el DL, el Gateway aplica el control de potencia
    localmente.
- Un predictor con IA queda como trabajo futuro, solo si los datos de campo
  muestran degradaciones lentas que el promedio móvil no anticipa a
  tiempo.

---

## Revisión del 10/12/2026: OFDM, subportadoras y control in-band

Una revisión conjunta de la trama OFDM y del control encontró 15
inconsistencias. Las decisiones, ya implementadas en software, son:

| # | Problema | Decisión |
|---|---|---|
| 1 | El DC era el #256 y un bit de control caía sobre la fuga | #256 nulo, control en #254/#255/#257 (Problema 2) |
| 2 | El RX probaba el CRC en una ventana deslizante: con ruido, ~1 aceptación falsa cada 65 000 símbolos (~7 s) | Un mensaje por slot en n = 1..11; CRC probado una vez, solo tras el preámbulo |
| 3 | El slot no tenía estructura escrita: preámbulo, cabecera y datos se suponían, pero nadie los ubicaba | n = 0 preámbulo, n = 1 cabecera PHY, n = 2..19 datos (`README.md` §5.4) |
| 4 | No había ecualización: el control se decidía sobre la fase cruda | LS por pilotos + interpolación; referencia de control en n = 12..19 |
| 5 | El offset de pilotos dependía de un contador global | `(n − 1) % 8`, se reinicia en cada slot (Problema 4) |
| 6 | Nada impedía cambiar la palabra de control a mitad del mensaje ni ordenaba los formatos | `PlanificadorControl`: cambio solo en el borde de slot, prioridad A > D0 > D1 > B |
| 7 | El orden de los bits no estaba escrito | MSB primero; CRC primero, `Flag_Type` al final (`README.md` §7) |
| 8 | La Capa 5 describía TX solo en el Gateway y RX solo en el Cliente | TX y RX en ambos nodos (`arquitectura_transmision_datos.md`, Capa 5) |
| 9 | El flujo del README seguía con `next_ch` en el header MAC y el RX solo decodificaba A | Corregido (`frag_flags`; el RX decodifica todos los formatos) |
| 10 | En full-duplex de banco un nodo podía decodificar su propio control fugado | Preámbulo distinto por dirección + confirmación doble; se mide en MT-21 |
| 11 | El control tenía la misma energía que un dato y ninguna protección extra | +3 dB (amplitud √2) |
| 12 | La imagen IQ cruza bits de control | Documentada (#255↔#257); mitigada por el +3 dB y la referencia |
| 13 | Las guardas figuraban como "~52 (26 por extremo)" | 26 + 25 = 51, simétricas ±230 alrededor del DC |
| 14 | Faltaba el modo 16-QAM 1/2 en la tabla de throughput | Agregado (`arquitectura_enlace_datos.md` §7.1) |
| 15 | CP de 1/4, sin revisar contra el enlace LOS | Se mantiene; un CP de 1/8 queda como oportunidad tras medir el retardo |

Además, el estimador de SNR del Problema 9 daba infinito con la
ecualización LS y se redefinió (Problema 8). Costo de la confirmación
doble: la evacuación pasa de ~212 a ~250 ms (Problema 6).

## Pendientes, en orden de prioridad

1. **Mediciones de banco de la reformulación** (Prueba 4a-0, un solo
   bladeRF): T_retune, tasa compartida RX/TX, USB a ~55 Msps y emisión fuera
   de canal a 18.432 MSPS.
2. **Acoplamiento TX→RX entre antenas** antes de conectar antenas con el PA
   activo (Problema 6b).
3. **Llevar la trama de slot a GNU Radio** (preámbulo, cabecera PHY,
   ecualización, control alineado) y probar QPSK/16-QAM de punta a punta;
   hoy solo existe en la Prueba 16 con datos BPSK 1/2.
4. Aislamiento con TX apagado y settling del PA (Problema 1).
5. Ancho espectral de la fuga DC (Problema 2, MT-09); decide si hace falta el plan B.
6. Costo de Viterbi en el Orange Pi 5 (Problema 3).

# Riesgos arquitectónicos abiertos — capa de transmisión (full-duplex, OFDM, FEC)

Este doc **no es una guía de implementación** — es un registro de problemas
de diseño detectados al analizar `README.md` §3.1/§5/§9.1 y
`claudedocs/arquitectura_transmision_datos.md` en profundidad, mientras se
ejecutaba el plan de pruebas de `TRANSMISION/pruebas/` (Fase 1-2). Ningún
problema listado aquí bloqueó esas pruebas (son todas de software puro,
sin RF real) — pero sí son riesgos que hay que resolver antes o durante la
Fase 4 (hardware real, bladeRF en ambos nodos).

**Instrucción para quien retome esto:** analizar cada problema, investigar
lo que haga falta (cálculos de link budget, literatura de SIC, medición si
ya hay hardware), y proponer una solución concreta acorde a las
restricciones reales del proyecto (presupuesto ≤S/1000 en algunos rubros,
hardware de consumo bladeRF (mismo modelo en ambos nodos), equipo de estudiantes, timeline del
README §14). No asumir que las "direcciones de solución" sugeridas abajo
son la respuesta correcta — son puntos de partida para investigar, no una
decisión ya tomada.

---

## Decisiones cerradas — sesión 20-21/08/2026 (slot TDD, duty cycle, canales, modulación)

Sesión de seguimiento a `claudedocs/brief_enlace_gemelo_digital.md`, previa
a construir el gemelo digital. Cerró slot/guarda TDD, duty cycle, plan de
canales, modulación/FEC y punto de operación del PA — con dos hechos
nuevos confirmados que cambiaron el resultado respecto al análisis del
13/08: **PA de 2 W en AMBOS nodos** (antes solo el Gateway) y **distancia
real de enlace de 5-6 km** (no 10-15 km). El enlace quedó simétrico y con
mucho más margen del esperado.

**La especificación completa y vigente de estas decisiones vive en
`claudedocs/arquitectura_enlace_datos.md`** (framing TDD detallado, plan
de canales, política de modulación/FEC, punto de operación del PA,
presupuesto de disponibilidad y métricas esperadas) — no se duplica aquí
para evitar que las dos copias diverjan. Este documento conserva el "por
qué" (el análisis que llevó a esas decisiones, más abajo en "Problema 1")
y el registro de lo que sigue sin medirse/decidirse.

> **Nota (28/08/2026):** la distancia de 5-6 km de este párrafo ya no es
> la vigente — el proyecto fijó la distancia final del enlace en **4 km**.
> Ver `claudedocs/arquitectura_enlace_datos.md` y `LINK_BUDGET/` para las
> cifras actuales.

---

## Problema 1 (🔴 el más serio): full-duplex en la misma frecuencia, aislado solo por antenas

### Qué dice el diseño actual

`README.md` §3.1 (líneas 149-165) y §3.2 (línea 357) especifican que DL
(Gateway→Cliente) y UL (Cliente→Gateway) transmiten **simultáneamente en
el mismo canal de 6 MHz** (no TDD, no canales separados en frecuencia).
Cada nodo tiene 2 antenas LPDA dedicadas (una TX, una RX), y la única
medida de aislamiento mencionada es "separación física/angular" entre
ellas (línea 159: *"Requiere separación física/angular adecuada entre las
LPDA de TX y RX de un mismo nodo para minimizar el acoplamiento directo
TX→RX (autointerferencia)"*). No hay ninguna mención de:

- Cancelación de autointerferencia (SIC) digital o analógica.
- Circulador o duplexer.
- Un número concreto de dB de aislamiento requerido/objetivo.

Este diseño reemplazó una arquitectura TDD anterior con conmutador SPDT
(líneas 149-153), descartada por dificultad de conseguir el conmutador en
el mercado local y porque el full-duplex "recupera" ~2 dB de margen que se
perdía en la inserción del switch.

### Por qué es un riesgo real

Para que un receptor no se sature con la señal de su propio transmisor
(33 dBm / 2W en el Gateway, en la *misma* frecuencia que está recibiendo),
hacen falta típicamente **90-110 dB** de aislamiento entre las cadenas
TX/RX. Separar dos antenas LPDA físicamente/angularmente en un mismo
mástil da, en el mejor de los casos, del orden de **30-50 dB** — un
déficit de varias decenas de dB. Sistemas reales de full-duplex en la
misma banda (in-band full-duplex, IBFD) casi siempre combinan aislamiento
por antena **con** cancelación activa (SIC) en RF y/o en el dominio
digital; ninguna de las dos aparece en el diseño.

Si el déficit de aislamiento es tan grande como sugiere la estimación de
arriba, el receptor de cada nodo se desensibiliza o directamente se
satura con su propio TX, y el enlace full-duplex simplemente no funciona
como está descrito — independientemente de qué tan bien esté hecho el
resto de la cadena (MAC/FEC/MOD/OFDM), que es exactamente lo que ya se
validó en `TRANSMISION/pruebas/` Fase 1-2.

### Lo que falta investigar/decidir

1. Calcular el aislamiento **requerido** real: potencia TX (33 dBm
   Gateway con PA, +6 dBm Cliente sin PA — mismo bladeRF, confirmado en
   `claudedocs/bladerf_2_micro_xa4_specs.md`) menos la sensibilidad del
   receptor objetivo, más margen de diseño.
2. Estimar o medir el aislamiento **disponible** por separación de antena
   con la geometría real de instalación (distancia, ángulo, posible
   apantallamiento estructural del mástil) — no asumir un número.
3. Si hay déficit, evaluar direcciones (sin decidir cuál todavía):
   - SIC digital (requiere sustraer una réplica de la señal TX propia del
     stream RX — factible en GNU Radio pero añade cómputo y latencia).
   - Circulador o duplexer con offset de frecuencia (implicaría dejar de
     ser "misma frecuencia exacta" y separar DL/UL por unos MHz dentro de
     la banda TVWS — cambia el link budget y el plan de canales).
   - Volver a TDD (revierte la decisión de líneas 149-153; hay que
     sopesar de nuevo la dificultad de conseguir el conmutador SPDT vs el
     riesgo de que el full-duplex no cierre).
   - FDD real: usar dos canales TVWS distintos para DL y UL (consume 12
     MHz de espectro en vez de 6, pero el filtrado por frecuencia sí es
     trivial de lograr con un simple pasabanda — a diferencia del
     aislamiento por antena).
4. Esto se puede/debe medir en cuanto llegue hardware real (Fase 4 del
   plan de pruebas) — es una de las primeras cosas a verificar, antes de
   invertir más tiempo asumiendo que el full-duplex "solo funciona".

### Solución recomendada (decisión, 26/07/2026): half-duplex por software — TDD sin switch ni filtro

Tras evaluar las tres direcciones del punto 3 (SIC, FDD con filtro
pasabanda, TDD con conmutador RF) contra las restricciones reales del
proyecto (equipo de estudiantes, sin instrumentación de laboratorio RF,
presupuesto ≤S/1000, timeline F2-F4), se descarta perseguir full-duplex
real co-canal y se recomienda esta opción como la de mayor probabilidad
de funcionar:

- **SIC** (cancelación activa RF+digital) para cerrar un déficit de
  ~90-110 dB (cálculo del bloque "Autointerferencia sin filtro", ahora en
  la herramienta `LINK_BUDGET/` — el `.xlsx` original que este documento
  citaba fue reemplazado por esa calculadora Streamlit, ver
  `LINK_BUDGET/README.md`) es trabajo de investigación de punta (ej.
  Bharadia/Katti 2013, ~110 dB con antenas de cancelación y hardware RF
  dedicado) — fuera de alcance en este timeline.
- **FDD con filtro pasabanda** (partir la banda en dos mitades DL/UL) es
  viable en el papel, pero depende de sintonizar bien un filtro DIY de
  cavidad/LC sin VNA/analizador de espectro de laboratorio — alto riesgo
  de no rendir lo calculado a la primera, y además restringe 16-QAM en
  los canales cercanos al borde del filtro (rizado de amplitud/fase).
- **TDD con switch RF** fue descartado originalmente por dificultad de
  aprovisionamiento local de un conmutador con la espec requerida — pero
  resulta que **no hace falta ningún switch** si el "conmutador" es
  simplemente no alimentar el TX cuando toca escuchar: cada nodo ya tiene
  2 antenas dedicadas (TX y RX), así que no hay un puerto de antena
  compartido que conmutar.

**Mecanismo:**

1. Trama TDD periódica con slot DL, slot UL, y ventanas de guarda entre
   ambos.
2. Slot DL: Gateway transmite (TX1 activo); Cliente solo escucha (su TX
   se mantiene apagado — gain=0 / sin alimentar muestras, no un switch
   físico).
3. Slot UL: se invierte — Cliente transmite, Gateway escucha con su TX1
   apagado.
4. Ventana de guarda entre slots para el settling de PA/LNA/AGC al
   conmutar TX on/off (a medir — se espera bastante menor que los 10 ms
   ya usados como guarda de salto de canal, porque ahí la guarda es por
   retuning de PLL, no por apagar/encender potencia).
5. ~~RX2 (sensado, discone del Gateway) sigue operando en paralelo, sin
   relación con este esquema — no comparte antena ni cadena con TX1/RX1.~~
   **Corregido (09/11/2026):** RX2 no comparte antena con RX1, pero sí
   comparte su oscilador local y su reloj de muestreo (mismo AD9361), así
   que no puede barrer en paralelo. El sensado pasa a hacerse en ventanas
   de silencio — ver Problema 6.

**Sincronización entre nodos (sin canal fuera de banda):** sin LoRa ni
control OOB (ver `CLAUDE.md`), la sincronización de slots se resuelve con
lo que ya existe: un patrón de trama fijo pre-programado en firmware de
ambos nodos, corregido de forma continua con el mismo preámbulo
Schmidl-Cox que ya se usa para sincronizar el símbolo OFDM (`README.md`
§6.2) — el nodo receptor alinea su propia ventana de TX respecto al
timing de trama que detecta en la señal entrante, evitando que la deriva
de reloj (VCTCXO ±1 ppm Gateway, TCXO ±2 ppm típico Cliente) acumule
error relevante dentro de un slot. No requiere handshake aparte: el mismo
símbolo de sincronización que ya usa el receptor para detectar inicio de
trama sirve de referencia de fase para el slot TDD.

**Costo aceptado:** se pierde el throughput simultáneo DL+UL que motivó
pasar a full-duplex — el sistema vuelve al perfil de un TDD (mitad del
tiempo por dirección, o duty cycle asimétrico si se prioriza DL). La
tabla de throughput de `README.md` §5.3 debe recalcularse con el duty
cycle real elegido. La mejora de ~2 dB de margen que motivó abandonar TDD
(recuperar la pérdida de inserción de un switch) deja de aplicar, pero
tampoco hay switch cuya pérdida recuperar — el balance de enlace de
`README.md` §9.1 no cambia respecto al escenario full-duplex sin
autointerferencia.

**Qué falta medir/decidir antes de Fase 4:**

1. Aislamiento real de "TX apagado" (gain=0 / sin muestras) — verificar
   que el leakage residual del LO/PA en reposo quede muy por debajo del
   piso de ruido del receptor; no asumirlo.
2. **Tiempo de guarda y duty cycle — cerrados como especificación de
   diseño (20-21/08/2026)**, el asentamiento real de bias del PA sigue sin
   medirse en banco. Detalle completo (framing TDD, tabla de sensibilidad
   guarda/slot, por qué 50/50 simétrico) en `claudedocs/arquitectura_enlace_datos.md`
   §2 — no se duplica aquí.
3. Robustez de la sincronización de slot vía Schmidl-Cox en un arranque
   en frío (sin trama previa que sincronizar) — puede requerir un
   período inicial de "solo escucha" en ambos nodos hasta detectar la
   trama del otro.

---

## Problema 2: subportadoras de control pegadas a la zona de peor ruido (DC leakage)

### Qué dice el diseño actual

`README.md` §5.2 (líneas 261-273) ubica el campo de control in-band en
los índices #254-257 del vector OFDM de 512 puntos (convención centrada,
DC ≈ índice 256), explícitamente evitando **solo** el índice #255 por
"DC offset / LO leakage del SDR Cliente" (ahora: del RFIC AD9361, igual
en ambos nodos ya que ambos son el mismo bladeRF). Los índices #254, #256 y #257
—que sí se usan para los 3 bits del mensaje de control— están a 1-2 bins
de esa misma fuente de ruido.

Verificado en la Prueba 10 (`TRANSMISION/pruebas/fase2_integracion_por_pares/prueba10_ofdm_tx/`):
la estructura del símbolo (guardas, índices de control, CP) es correcta
tal como está especificada — este problema no es un bug de
implementación, es una característica de la especificación misma.

### Por qué es un riesgo real

Este es el **único** canal de control del sistema — no hay LoRa ni ningún
canal fuera de banda de respaldo (eliminado por presupuesto, ver
`CLAUDE.md`). Si el DC leakage real de un bladeRF de consumo (sin
calibración perfecta, o con deriva térmica en campo) se extiende un poco
más allá del único bin que se evita, se corrompe la señalización de salto
de canal — incluyendo, en el peor caso, el mecanismo de emergencia que
saca al sistema de un canal ocupado por un primario de TV. Eso no es solo
una pérdida de throughput, es una posible violación regulatoria si el
salto de emergencia falla en el momento en que más se necesita.

### Hallazgo de hoja técnica (08/09/2026) — mitad "dato de hoja técnica" resuelta, mitad "medición" sigue abierta

Cifra real del datasheet del AD9361 (no del Reference Manual UG-570, que
solo describe el mecanismo de calibración sin publicar números): **RX LO
Leakage −122 dBm típico** en la banda de 800 MHz, referido a la entrada
del front-end RX — la más baja que cubre el datasheet, usada como cota
razonable para la banda TVWS real (470-698 MHz), dado que el leakage baja
con la frecuencia (−110 dBm a 2.4 GHz, −95 dBm a 5.5 GHz). Detalle y cita
completa en `SPECS EQUIPOS/SDR_ENLACE` — no se duplica aquí.

Comparado con la señal recibida real del enlace (PRx Cliente ≈ −66.2 dBm
a 4 km LOS, `README.md` §6.1): el leakage típico queda **~56 dB por
debajo** de la señal deseada — en magnitud total, no es un problema.

**Lo que este número NO resuelve:** es potencia total del leakage, no su
**ancho espectral** — cuántos bins de FFT adyacentes al índice central
quedan por encima del piso de ruido del receptor. Con ~56 dB de margen es
probable que el único bin evitado (#255) alcance incluso si el leakage se
esparce 1-2 bins más, pero eso sigue siendo una inferencia a partir de un
typ de hoja técnica (no un max, no medido en el hardware real), no una
medición. Sigue bloqueado para Fase 4 (SDR real).

### Lo que falta investigar/decidir

1. ~~Caracterizar cuánto se extiende realmente el DC leakage del SDR
   elegido (dato de hoja técnica o medición)~~ — **mitad resuelta
   (08/09/2026):** la magnitud total ya se conoce (hallazgo de arriba,
   ~56 dB de margen). Sigue pendiente medir el **ancho espectral** real en
   banco (Fase 4) — el dato de hoja técnica no lo cubre, y es lo único que
   puede confirmar si 1 bin de guarda alcanza.
2. Evaluar mover el campo de control más lejos de DC (con el costo de
   rediseñar `InbandControlTX`/`InbandControlRX`, que ya asumen los
   índices actuales — ver `README.md` §6.3). Con ~56 dB de margen en
   magnitud, esto ya parece menos urgente que antes del hallazgo de
   arriba, pero no se descarta hasta medir el ancho espectral.
3. Evaluar redundancia adicional en el campo de control (ya hay
   repetición entre símbolos OFDM consecutivos durante el pre-anuncio,
   `README.md` línea 378 — evaluar si alcanza).

---

## Problema 3 (✅ decisión tomada 05/09/2026 — ver abajo): FEC convolucional conservador vs. margen de enlace ajustado

### Qué dice el diseño actual

El código FEC usado en las pruebas de software (`TRANSMISION/pruebas/fase1_unitarias/prueba05_fec_roundtrip/`)
es el estándar CCSDS/"Voyager" (K=7, tasa 1/2, del programa espacial de
los años 70). Es la opción que ya viene integrada en GNU Radio y coincide
con la combinación validada en `README.md` §5.3.

### Por qué era un riesgo (menor que 1 y 2, pero real)

El link budget de diseño (`README.md` §9.1) da solo **~15 dB de margen
NLOS** en el caso conservador validado. Un código LDPC bien ajustado
típicamente da varios dB más de ganancia de codificación que un
convolucional K=7 a la misma tasa — en un enlace con margen ajustado,
esos dB pueden ser la diferencia entre cerrar o no el enlace, aunque con
la distancia final más corta (4 km, actualizada 28/08/2026 — antes 10-15
km) el margen de enlace es más amplio y este riesgo pesa menos que antes.

### Decisión (05/09/2026): CCSDS K=7 convolucional + perforado a tasa 3/4, LDPC explícitamente NO adoptado

**CCSDS K=7 convolucional queda como FEC base para los tres modos de
modulación (BPSK/QPSK/16-QAM)**, con **tasa 3/4 obtenida perforando el
mismo código madre de tasa 1/2** (no un segundo códec). Implementado y
probado en `TRANSMISION/pruebas/fase1_unitarias/prueba05_fec_roundtrip/`
(`perforar()`/`despuncturar()` en `ccsds_fec.py`, `test_puncturing_r34.py`).
Detalle completo, incluyendo la curva de ganancia de codificación medida
(tasa 3/4 ya degrada visiblemente a 1% de BER de canal vs. ~3% de tasa
1/2), en `claudedocs/arquitectura_enlace_datos.md` §4.3 — no se duplica
aquí.

**LDPC fue evaluado y explícitamente descartado** (no diferido, no
prototipado), por tres razones:

1. LDPC es un código de bloque (n,k fijos) — el umbral de fragmentación
   ya cerrado (`claudedocs/arquitectura_enlace_datos.md` §2.4, 505
   bytes/18 símbolos) se derivó alrededor del modelo de streaming
   orientado a bytes del código convolucional; migrar exigiría rehacer
   ese umbral para framing alineado a bloque.
2. **El enlace TDD es simétrico** — ambos nodos codifican y decodifican
   en cada ciclo, y el Cliente es un Orange Pi 5 ARM64, mucho más débil
   que el Gateway (Intel Core Ultra 5). El decoder iterativo de
   belief-propagation de LDPC es inherentemente más costoso por bit que
   Viterbi (trellis de 64 estados para K=7), y ese costo real en el
   Orange Pi 5 **nunca se midió ni se preguntó** en los docs previos
   (que solo consideraban cómputo del lado Gateway) — este riesgo no
   verificado en el nodo más débil fue la razón principal para no
   adoptar LDPC ahora.
3. GNU Radio no trae ninguna matriz LDPC de tasa 3/4 lista
   (`/usr/share/gnuradio/fec/ldpc/` solo trae tasas ~0.23-0.58) —
   construir una es trabajo de diseño de matrices fuera del alcance de
   este equipo, mientras que tasa 3/4 convolucional es gratis vía
   perforado del K=7 ya validado.

### Nuevo riesgo real, preservado para si LDPC se reconsidera algún día

Aunque LDPC no se adoptó, el riesgo de fondo (punto 2 arriba) sigue siendo
un hallazgo genuino, no solo una nota de por qué se descartó: **el costo
real de decodificación Viterbi K=7 en el Orange Pi 5 (ARM64) tampoco se
midió** — no hay hardware Orange Pi 5 disponible en el entorno de
desarrollo actual. Se está asumiendo, sin medir, que Viterbi es lo
bastante liviano para el nodo débil; si esa suposición resultara falsa
(o si el margen de enlace se ajustara más y LDPC se reconsiderara pese al
costo), el primer paso sería medir ambos decoders en el hardware ARM64
real, no seguir asumiendo desde el lado Gateway. Ver también
`claudedocs/arquitectura_enlace_datos.md` §8, punto 4.

### Hallazgo relacionado (Prueba 15, Fase 3): el arnés de pruebas de `ccsds_fec.py` — corregido (04-05/09/2026)

No era un problema de qué código FEC elegir, sino de cómo estaba
*implementado* el wrapper de prueba: `ccsds_fec.codificar()`/`decodificar()`
(`TRANSMISION/pruebas/fase1_unitarias/prueba05_fec_roundtrip/ccsds_fec.py`)
creaban, corrían y destruían un `gr.top_block()` de GNU Radio **por cada
paquete**. La Prueba 15
(`TRANSMISION/pruebas/fase3_loopback_completo/prueba15_throughput_sostenido/`)
había medido el throughput real de la cadena completa y obtenido solo
**~0.35x** del objetivo de `README.md` §5.3 (0.67 Mbps vs. 1.9 Mbps para
BPSK R=1/2), con el desglose de tiempo mostrando que el FEC (codificación
+ decodificación) consumía ~72% del tiempo por paquete — casi todo
overhead de arranque de scheduler, no cómputo real.

**Este arnés ya se reescribió** (04-05/09/2026) para usar un
`gr.top_block()` persistente y de inicialización diferida por dirección
(encode/decode), reutilizado entre llamadas — la firma pública
(`codificar`/`decodificar`) no cambió, así que ningún punto de llamada
existente necesitó modificarse. **Resultado honesto: el fix redujo el
costo por llamada de forma medible (~40-55% menos tiempo), pero no cerró
la brecha al objetivo de throughput** — Prueba 15 sigue midiendo ~0.35x
(~0.67 Mbps). Causa: `tb.run()` conserva overhead de arranque/parada de
scheduler no trivial (~0.25 ms/llamada) incluso con topología persistente,
y a los tamaños de payload medidos el resto de la cadena (MOD/OFDM en
Python puro, símbolo por símbolo, sin vectorización) resultó ser un
cuello de botella igual o mayor que el FEC. Detalle completo en
`TRANSMISION/pruebas/fase3_loopback_completo/prueba15_throughput_sostenido/README.md`.
Esto no invalida la decisión de FEC tomada arriba — es un hallazgo de
performance de la implementación de referencia en Python, no de la
arquitectura del codec en sí.

---

## Problema 4 (✅ decisión tomada 07/09/2026 — ver abajo): patrón de subportadoras piloto sin definir

### Qué dice el diseño actual

`README.md` §5.1 solo dice "~55 dispersas" (línea 253) — sin tabla de
índices concretos. La Prueba 10 (`TRANSMISION/pruebas/fase2_integracion_por_pares/prueba10_ofdm_tx/`)
usó `numpy` directo en vez del bloque `digital.ofdm_carrier_allocator_cvc`
de GNU Radio justamente porque ese bloque exige una tabla de pilotos
concreta que todavía no existe, y probó solo lo que el doc sí especifica
(guardas, control, CP) dejando todos los slots de "datos + pilotos" como
datos.

### Por qué es un riesgo

Sin pilotos reales, no hay forma de hacer estimación de canal ni
corrección de CFO (corrimiento de frecuencia por oscilador) en el enlace
real de 4 km (distancia final, actualizada 28/08/2026 — antes 10-15 km;
LOS confirmado por estudio de sitio 05/09/2026, ya no NLOS) con multipath
residual desconocido (menor esperado que en NLOS, pero no nulo — rebote de
suelo/terreno, no medido). Esto no bloquea las pruebas de software (Fases
1-3, sin canal real), pero sí bloquea cualquier prueba con SDR real (Fase
4+) que dependa de ecualización.

### Lo que faltaba investigar/decidir

1. Definir el patrón de pilotos (espaciado, símbolos piloto, si son fijos
   o tipo comb/block).
2. Migrar `ofdm_symbol.py` (Prueba 10) a usar
   `digital.ofdm_carrier_allocator_cvc` una vez definido, para heredar el
   soporte nativo de GNU Radio en vez de mantener la implementación
   `numpy` manual.

### Decisión (07/09/2026)

Se adoptó un patrón **comb-type escalonado (staggered), stride 8** —
igual que LTE: el subconjunto de pilotos rota símbolo a símbolo
(`offset = indice_simbolo % 8`) para cubrir todo el pool lógico de 457
subportadoras (datos+pilotos, índices FFT `26-253` ∪ `258-486`) en un
ciclo de 8 símbolos, sin overhead adicional de pilotos fijos. El
trade-off aceptado: 57-58 pilotos por símbolo sobre un pool de 457 es
~12-13% de overhead de pilotos, consistente con el patrón conservador ya
usado en otras decisiones del proyecto (p.ej. el FEC del Problema 3
arriba). Se aceptó también una irregularidad menor no considerada bug: el
espaciado del peine se ensancha de 8 a 12 subportadoras alrededor del
hueco de control (#254-257), porque el peine ignora ese hueco al calcular
posiciones — el campo de control y las bandas de guarda quedan idénticos
a como estaban, esta decisión no los toca.

Detalle concreto (fórmula, conteos exactos por offset, valores piloto
BPSK, diagrama) en `README.md` §5.1/§5.2 — no se duplica aquí.

**✅ Implementado y verificado independientemente (07/09/2026):**
`TRANSMISION/pruebas/fase2_integracion_por_pares/prueba10_ofdm_tx/ofdm_symbol.py`
(nueva API `armar_simbolo_ofdm(..., indice_simbolo=0)`,
`PILOTOS_POR_OFFSET`, `DATOS_IDX_POR_OFFSET`,
`N_DATOS_POR_SIMBOLO_POR_OFFSET`), `rx_chain.py` (Prueba 11, extrae datos
con el offset correcto por símbolo), `test_ofdm_tx.py` (Prueba 10, 9/9
incl. 3 casos nuevos de pilotos), `test_prueba14.py` (Prueba 14,
recalculado con el peor caso de 399 datos/símbolo, 5/5). La verificación
independiente confirmó consistencia TX/RX (offset sensible a
`indice_simbolo`, sin estado global que pudiera desincronizarse) corriendo
las Pruebas 4-7, 9-11 y 13-15 sin regresión.

**Explícitamente diferido, no parte de esta decisión:** migrar
`ofdm_symbol.py` del `numpy` manual actual al bloque nativo
`digital.ofdm_carrier_allocator_cvc` de GNU Radio (punto 2 arriba —
queda como trabajo futuro), y la ecualización de canal real usando estos
pilotos (eso es trabajo de Fase 4, con SDR real).

---

## Problema 5 (✅ decisión tomada 21/08/2026 — ver abajo): no hay límite máximo de tamaño de frame MAC/OFDM

### Qué dice el diseño actual

`ofdm_symbol.dividir_en_simbolos_ofdm()` (verificado en
`TRANSMISION/pruebas/fase2_integracion_por_pares/prueba10_ofdm_tx/`) reparte
un frame MAC en tantos símbolos OFDM consecutivos como haga falta, sin
límite superior. La Prueba 14
(`TRANSMISION/pruebas/fase3_loopback_completo/prueba14_paquete_grande/`)
confirmó que esto funciona correctamente incluso para un payload de 1400
bytes (50 símbolos OFDM consecutivos, ~4.5 ms) — y de paso confirmó que
la fragmentación vía `seq_num` (mencionada como pendiente en `README.md`
línea 126) **no está implementada y, con este diseño, no hace falta**.

### Por qué es un riesgo (menor, pero real)

El campo de control in-band viaja embebido en **cada** símbolo de datos
(`README.md` §6.2) — un frame muy largo ocupa el canal de control durante
toda su duración antes de que pueda insertarse una nueva orden de salto.
Con el presupuesto de evacuación de canal de <300 ms (`README.md` línea
525), un frame de 1400 bytes (~4.5 ms) es insignificante, pero no hay
ningún tope definido que impida un frame mucho más grande (o una cola de
varios frames grandes) retrasar una señal de salto de emergencia más allá
de lo aceptable.

### Decisión (21/08/2026)

El límite quedó fijado por el slot TDD, no por el presupuesto de
evacuación de canal directamente: un frame no puede exceder lo que cabe en
un slot de 20 símbolos a la modulación activa — si un payload lo excede
(pasa en BPSK/QPSK-1/2 para el MTU de 1500B de `tun0`, no en QPSK-3/4 ni
16-QAM), se fragmenta vía `seq_num`/PDU ID + bit MF. Diseño completo,
tabla de símbolos-por-modo y propuesta de cambio de header en
`claudedocs/arquitectura_enlace_datos.md` §2.4 — no se duplica aquí.
Beneficio de paso: acota el peor caso de bloqueo del canal de control
in-band a un slot (~2.08 ms con la tasa corregida del Problema 7; antes
se citaba ~1.78 ms) en vez de los ~4.5-5.7 ms de un frame
monolítico grande.

**✅ Implementado (04/09/2026)** — detalle completo en
`claudedocs/arquitectura_enlace_datos.md` §2.4, no se duplica aquí.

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
100-200 ms, en paralelo e independiente de TX1/RX1 (`README.md` §2.2,
§3.3, §4.1, §6.4; punto 5 del Problema 1 de este doc; prueba 4a-7 del brief
de banco cableado).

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
  ~52 ms de detección + 80 ms de recorrido de la lista ≈ 132 ms. Antes se
  citaban 80 ms, sin contar la detección.
- **Formato D (Flag_Type 11, el único libre).** Subtipo 00: silencio
  programado (inicio y duración en ciclos). Subtipo 01: ajuste del enlace
  UL (Problema 9). Especificación en `README.md` §7.
- **Latencia de evacuación.** ≈ 150 ms (período VS1) + ~47 ms (pre-anuncio
  de 20 repeticiones del Formato A) + ≤4.3 ms (espera de slot) + 10 ms
  (guarda de salto) ≈ 212 ms. Cumple el objetivo de <300 ms.
- **Extensión posible, no especificada.** Durante una VS1, el Cliente
  también podría medir su canal activo con RX1 y reportarlo, lo que
  detectaría un primario cercano al Cliente que el Gateway no ve. No
  requiere hardware nuevo.
- **Impacto en `IA/`.** El modelo deja de recibir sub-bandas de 56 MHz. Su
  nueva entrada es una captura de 18.432 MHz: dos canales completos más
  los bordes de los vecinos. Hay que rediseñar el generador sintético,
  `POSICIONES_BARRIDO` (19 posiciones) y los kernels, y reentrenar. El
  código actual queda como línea base del pipeline. El dataset real de
  este formato hay que capturarlo con el bladeRF, porque el RTL-SDR solo
  ve 2.4 MHz. Detalle en `IA/README.md`.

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
  maneja por índices. Las 15 pruebas siguen valiendo tal cual, y el umbral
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
- **Definición del SNR.** Se mide después de la ecualización, sobre los
  pilotos del slot recibido: SNR = 1 / mean(|ŷ_p − p|²), donde p = ±1 es el
  piloto conocido e ŷ_p el piloto ecualizado. Son ~1150 pilotos por slot,
  suficientes para un estimador estable.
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
  - DL: una cabecera PHY fija en BPSK 1/2 en el primer símbolo de datos de
    cada slot, con modulación, tasa, longitud y CRC (el mismo patrón que el
    campo SIGNAL de 802.11). Hoy no existe y las pruebas la reemplazan con
    datos conocidos de antemano. Pendiente de implementar.
  - UL: Formato D subtipo 01, del Gateway al Cliente, con modulación, tasa
    y atenuación de TX. Además le da al control de potencia del Art. 11 un
    mecanismo en el UL. En el DL, el Gateway aplica el control de potencia
    localmente.
- Un predictor con IA queda como trabajo futuro, solo si los datos de campo
  muestran degradaciones lentas que el promedio móvil no anticipa a
  tiempo.

---

## Prioridad sugerida para quien retome esto

0. **Reformulación del 09/11/2026 (Problemas 6-9)**: va antes que todo lo
   demás, porque cambia la tasa, el sensado y la lógica de decisión sobre
   las que se apoyan las Fases 4-5.
   - Primeras mediciones de banco: T_retune, tasa compartida entre RX y TX,
     USB a 55 Msps y emisión fuera de canal a 18.432 MSPS.
   - Antes de conectar antenas con PA: medir el acoplamiento TX→RX
     (Problema 6b).
1. **Problema 1 (full-duplex)** — el de mayor impacto. **Decisión tomada
   (26/07/2026):** se descarta full-duplex real co-canal; se adopta TDD
   por software (ver "Solución recomendada" arriba) — sin switch RF ni
   filtro, apagando el TX digitalmente durante el slot de recepción.
   **Slot, guarda, duty cycle, canales, modulación/FEC y punto de
   operación del PA cerrados el 20-21/08/2026** — especificación completa
   en `claudedocs/arquitectura_enlace_datos.md`. Pendiente: medir
   aislamiento real de "TX apagado" y el settling real de bias del PA
   antes de Fase 4 (puntos 1 y 2 de esa sección).
2. **Problema 2 (control cerca de DC)** — impacto de seguridad/regulatorio
   si falla en el peor momento. **Mitad resuelta (08/09/2026):** dato de
   hoja técnica obtenido (RX LO Leakage −122 dBm típico, ~56 dB de margen
   bajo la señal recibida — ver hallazgo arriba y `SPECS EQUIPOS/SDR_ENLACE`).
   Pendiente: medir el ancho espectral real en banco (Fase 4) — el
   datasheet no lo cubre.
3. **Problema 4 (pilotos)** — **✅ decidido e implementado (07/09/2026):**
   comb-type escalonado stride 8, ver detalle arriba y `README.md`
   §5.1/§5.2.
4. **Problema 3 (FEC)** — **✅ decidido (05/09/2026):** CCSDS K=7
   convolucional base + perforado a tasa 3/4, LDPC explícitamente
   descartado — ver detalle arriba y `claudedocs/arquitectura_enlace_
   datos.md` §4.3. Queda un hallazgo nuevo (no bloqueante): el costo de
   Viterbi en el Orange Pi 5 (ARM64) no se midió, solo se asumió liviano.
5. **Problema 5 (tamaño máximo de frame)** — **✅ decidido e implementado
   (21/08/2026 diseño, 04/09/2026 código):** fragmentación vía `seq_num`/PDU
   ID + bit MF cuando un frame excede lo que cabe en un slot TDD
   (`claudedocs/arquitectura_enlace_datos.md` §2.4).

# Arquitectura detallada del enlace de datos — TDD, canales, modulación, PA

> **Qué es este documento:** la especificación ensamblada y vigente del
> enlace físico de datos (capa TDD/framing, plan de canales, política de
> modulación/FEC, punto de operación del PA, presupuesto de rendimiento
> esperado). Es el **"qué construir"**, pensado para que otra sesión de
> Claude Code (u otra persona) pueda arrancar directamente un aspecto del
> enlace — el gemelo digital, la implementación GNU Radio del framing TDD,
> la selección final de PA — sin tener que reconstruir estas decisiones
> desde cero ni releer el historial completo de cómo se llegó a ellas.
>
> **Qué NO es:** no es el registro de *por qué* se descartaron las
> alternativas (full-duplex real, FDD con filtro, etc.) ni el log de
> riesgos abiertos — eso vive en `claudedocs/riesgos_arquitectura_transmision.md`,
> que este documento no reemplaza. Tampoco cubre el modelo de IA/CNN de
> sensado (`IA/README.md`) ni la arquitectura completa de las 6 capas de
> software del bloque cognitivo (`claudedocs/arquitectura_transmision_datos.md`)
> — este doc trata **solo** la capa física/TDD del enlace de datos. Cuando
> el diseño de aquí necesita una señal que produce la CNN (el margen
> continuo por canal), se referencia como una entrada externa, sin entrar
> en cómo se calcula.
>
> **Fecha de cierre de las decisiones que registra:** 20-21/08/2026, sesión
> de seguimiento a `claudedocs/brief_enlace_gemelo_digital.md`. Si trabajás
> sobre esto en una sesión bastante posterior, verificar contra
> `LINK_BUDGET/` que los parámetros de PA/distancia siguen vigentes antes
> de asumir que las cifras de este doc no cambiaron.
>
> **Reformulación del 09/11/2026.** Este doc se corrigió por cuatro
> hallazgos:
> - La tasa OFDM de 7.68 MSPS ocupaba 6.9 MHz, más que el canal.
> - RX1 y RX2 comparten oscilador local, así que el sensado no podía barrer
>   en paralelo.
> - La telemetría del Formato C se saturaba.
> - La CNN no predice degradación.
>
> Los tiempos de slot, el throughput y la latencia de abajo ya usan la tasa
> corregida (6.144 MSPS) e incluyen las ventanas de silencio de §2.5. El
> análisis completo está en `riesgos_arquitectura_transmision.md`,
> Problemas 6-9.

---

## 1. Resumen ejecutivo (para lectura rápida)

| Parámetro | Valor decidido |
|---|---|
| Duplexado | TDD por software (sin switch RF, sin filtro) |
| Tasa OFDM | 6.144 MSPS, FFT 512, separación de 12 kHz, ocupa 5.532 MHz dentro del canal de 6 MHz (corregido 09/11/2026, antes 7.68 MSPS y 6.9 MHz; `README.md` §5.1) |
| Tasa de interfaz con el AD9361 | 18.432 MSPS fija (×3) en TX y RX, en ambos nodos, con interpolación/diezmado y filtro de canal en el host (§2.5) |
| Slot | 20 símbolos OFDM/dirección (~2.08 ms; antes se citaba ~1.78 ms) |
| Guarda TDD | 25–70 µs (ver desglose §2.2) |
| Duty cycle | 50/50 simétrico DL/UL, con ventanas de silencio periódicas para sensar (§2.5) |
| Regla de MAC | El Cliente solo transmite en el slot UL que sigue a un slot DL recibido (§2.5) |
| Canales | 1 canal de 6 MHz (fase inicial) |
| Fragmentación | Vía `seq_num`/PDU ID + bit MF, frames que no caben en 1 slot (§2.4) |
| Modulación | Adaptativa BPSK/QPSK/16-QAM, ambas direcciones, guiada por el SNR medido del enlace (no por el margen de la CNN, §4.1) |
| FEC | CCSDS K=7 convolucional, tasa 1/2 (línea base) / 3/4 vía perforado del mismo código madre (oportunista) — **cerrado 05/09/2026, LDPC descartado**, ver §4.3 |
| PA (ambos nodos) | Real: "OEM 2W 1-900MHz" clase A, P1dB >32 dBm (`SPECS EQUIPOS/PA.md`), backoff 7.5 dB → salida promedio +24.5 dBm |
| Distancia de diseño | 4 km (final, decidida 28/08/2026 — antes 6 km/rango 5-6 km) |
| Línea de vista | LOS confirmado por estudio de sitio (05/09/2026) — ya no se asume NLOS |
| Margen de enlace (4 km, simétrico, LOS) | BPSK +34.5 dB / QPSK +31.5 dB / 16-QAM +25.5 dB (recalculado 05/09/2026 tras confirmar LOS por estudio de sitio; hojas técnicas reales de PA/antena y distancia final de 4 km sin cambios) |
| Throughput esperado (planificación) | ~1.6–2.4 Mbps por dirección (QPSK), estimado operativo de §7.1 |
| Throughput piso garantizado | ~0.81 Mbps por dirección (BPSK 1/2) |
| Throughput techo oportunista | ~4.8 Mbps por dirección (16-QAM 3/4, no garantizado) |

---

## 2. Framing TDD

### 2.1 Estructura de trama

```
Ciclo completo (símbolo OFDM = 640 muestras a 6.144 MSPS = 104.17 µs,
slot = 20 símbolos ≈ 2.083 ms):

|←── slot DL (Gateway TX) ──→|←g→|←── slot UL (Cliente TX) ──→|←g→|
        ~2.083 ms             ~50µs*      ~2.083 ms             ~50µs*
                          (+ ~20µs prop.)                  (+ ~20µs prop.)

* pesimista, sin medir en banco — ver §2.2

Periodo total del ciclo ≈ 2 × 2.083 ms + 2 × ~70 µs ≈ 4.31 ms
Eficiencia de slot ≈ 2×2.083ms / 4.31ms ≈ 96.7% (con guarda pesimista)
```

> Corregido el 09/11/2026. Antes figuraban 89 µs por símbolo, 1.78 ms por
> slot y 3.70 ms por ciclo, cifras que no correspondían a ninguna tasa
> consistente.

Sincronización: sin canal fuera de banda (no hay LoRa en este diseño, ver
`CLAUDE.md`). Cada nodo alinea su propia ventana de TX respecto al timing
de trama que detecta en la señal entrante, usando el mismo preámbulo
Schmidl-Cox que ya sincroniza el símbolo OFDM (`README.md` §6.2) — no
requiere handshake aparte.

### 2.2 Guarda — dos componentes distintos, no confundir

| Componente | Rango | ¿Necesita medición? | Qué gobierna |
|---|---|---|---|
| Asentamiento de bias del PA al conmutar TX on/off | 5–50 µs (rango de diseño) | **Sí — pendiente, bloqueante antes de Fase 4** | Riesgo de autointerferencia residual (el nodo "se escucha a sí mismo" si el PA no se apagó de verdad) y de spectral splatter en el encendido |
| Retardo de propagación (4 km, ida) | ~13 µs, fijo | No — es física, ya calculado | Tiempo muerto de tránsito en el ciclo completo — reduce eficiencia, no es opcional ni "guarda" en sentido estricto |

**Por qué importa la distinción:** el asentamiento del PA es un riesgo de
*seguridad/correctitud* (autointerferencia, posible violación regulatoria
de emisiones espurias si el encendido no asentó) — no cerrar esa medición
antes de operar en hardware real es un riesgo real, no un detalle de
precisión. El retardo de propagación es determinístico y ya está
incorporado al presupuesto — no bloquea nada, solo se suma al cálculo de
eficiencia.

**Decisión operativa relacionada:** ganancia manual (AGC deshabilitado) en
TX/RX durante los slots, para sacar el settling de AGC de la ecuación —
deja el asentamiento del PA como la única incógnita real de guarda.

### 2.3 Tabla de sensibilidad guarda/slot/eficiencia

Eficiencia = tiempo activo / (tiempo activo + guarda):

| N símbolos/slot | duración slot | guarda 5µs | 15µs | 30µs | 50µs |
|---|---|---|---|---|---|
| 5 | 521 µs | 99.0% | 97.2% | 94.6% | 91.2% |
| 10 | 1.042 ms | 99.5% | 98.6% | 97.2% | 95.4% |
| **20** | **2.083 ms** | 99.8% | 99.3% | 98.6% | **97.7%** |
| 50 | 5.208 ms | 99.9% | 99.7% | 99.4% | 99.0% |

N=20 con guarda pesimista (70 µs total, incluyendo propagación) da ~96.7%
de eficiencia. Es el punto elegido: buen balance entre la espera por turno
(~2.08 ms por dirección, ~4.3 ms en el peor caso de ciclo completo) y el
overhead de guarda. Tabla recalculada el 09/11/2026 con el símbolo de
104.17 µs.

### 2.4 Fragmentación de frames grandes (decidido 21/08/2026)

**El hallazgo:** el slot de 20 símbolos (§2.1) es más corto de lo que un
frame grande necesita en los modos de modulación más robustos. La Prueba
14 (`TRANSMISION/pruebas/fase3_loopback_completo/prueba14_paquete_grande/`)
midió empíricamente que un payload de 1400 bytes ocupa **50 símbolos OFDM**
a BPSK R=1/2 (~28 bytes/símbolo efectivos) — y concluyó en su momento que
no hacía falta fragmentación, porque en Fase 3 (sin TDD modelado) un frame
podía extenderse a cuantos símbolos hiciera falta sin chocar con nada. Con
el slot TDD ya decidido, esa conclusión ya no aplica:

| Modo | Bytes/símbolo (escalado desde la medición de Prueba 14) | Símbolos para MTU 1500B | ¿Cabe en 1 slot (20 símbolos)? |
|---|---|---|---|
| BPSK 1/2 | ~28 | ~54 | **No — necesita ~3 slots** |
| BPSK 3/4 | ~42 | ~36 | **No — necesita ~2 slots** |
| QPSK 1/2 | ~56 | ~27 | **No — necesita ~2 slots** |
| QPSK 3/4 | ~84 | ~18 | Sí, al límite |
| 16-QAM 3/4 | ~168 | ~9 | Sí, con margen |

Justo en el escenario más adverso (enlace degradado, forzado a BPSK — el
mismo escenario del canal de refugio), un frame de tamaño MTU no cabe en
un slot. **Decisión: implementar la fragmentación vía `seq_num` que la
Prueba 14 había dejado pendiente** (reabre esa prueba).

**Diseño de fragmentación:**

- **Regla de segmentación:** el TX calcula, al momento de encolar un
  paquete IP, cuántos símbolos ocuparía a la modulación activa. Si excede
  el presupuesto de un slot (20 símbolos, con margen — el umbral exacto de
  corte, ej. 18 vs 20 símbolos, es un detalle de implementación a ajustar
  con medición real, no una decisión de arquitectura), se fragmenta en N
  trozos que sí quepan cada uno en un slot.
- **Sin reordenamiento posible** (enlace punto a punto, sin rutas
  alternativas) → los fragmentos de un mismo paquete llegan siempre en el
  orden en que se transmitieron. Esto simplifica el diseño: **no hace
  falta un índice de fragmento explícito**, solo un bit "más fragmentos"
  (MF, análogo al de IPv4) y un identificador de PDU para detectar dónde
  empieza cada paquete nuevo.
- **Modulación fija por PDU:** todos los fragmentos de un mismo paquete
  usan la modulación decidida al momento de empezar a fragmentarlo (no se
  cambia de modulación a mitad de un paquete) — simplifica la reconstrucción
  y es irrelevante en la práctica porque la modulación cambia por
  histéresis sobre el SNR promediado (§4.1), en escalas de ~1 s, mucho más
  lento que la transmisión de un PDU completo.
- **Cambio de header propuesto:** el campo `next_ch` de `mac_frame.py`
  (`seq_num|next_ch|mod_scheme|CRC`, `TRANSMISION/pruebas/fase1_unitarias/prueba04_mac_encap_decap/mac_frame.py`)
  resultó **vestigial** — ningún test lo liga a lógica real de salto de
  canal (siempre se pasa como valor fijo/arbitrario en las pruebas), lo
  cual tiene sentido: el salto de canal real ya lo maneja el canal de
  control in-band dedicado (Opción A, subportadoras #254/256/257,
  `README.md` §7), no el header MAC — `next_ch` en `mac_frame.py` parece
  ser un remanente de un diseño anterior a esa decisión. Se propone
  **repurpuesar ese byte como `frag_flags`**: bit 0 = MF, bits 1-7
  reservados. Costo de header: **cero bytes adicionales** (sigue siendo de
  5 bytes) — la alternativa de agregar un byte nuevo (`frag_flags` aparte,
  header de 6 bytes) queda como plan B si al revisar el código se
  encuentra que `next_ch` sí se usa en algún lado no cubierto por esta
  búsqueda.
- **Reensamblado RX:** buffer por `seq_num` (ahora interpretado como ID de
  PDU, no como contador de frame suelto); concatena payloads en orden de
  llegada hasta el fragmento con MF=0. CRC-16 se sigue verificando por
  fragmento (ya existe) — un fragmento corrupto invalida todo el PDU en
  reensamblado (no hay ARQ/retransmisión en este diseño, ver más abajo).
- **Beneficio secundario:** la pregunta que la Prueba 14 dejó abierta
  ("¿cuánto puede ocupar un frame el canal de control in-band antes de
  retrasar un salto de emergencia?") se acota solo: con fragmentación, el
  peor caso pasa de ~4.5-5.7 ms (un frame monolítico de 1500B a BPSK) a
  **un slot completo (~2.08 ms)**, porque ningún frame individual excede
  ya un slot.

**Explícitamente fuera de este diseño — no confundir con fragmentación:**
no existe (ni se diseña acá) un mecanismo de ARQ/retransmisión — la única
protección contra errores es el FEC (§4.3). Si un fragmento llega corrupto,
el PDU completo se descarda en el receptor; no hay NAK ni reenvío
automático. Si esto termina siendo un problema real de calidad de servicio,
es una decisión aparte, no una extensión trivial de este diseño.

**Estado: ✅ implementado (04/09/2026).** `mac_frame.py` repurpuso `next_ch`
como `frag_flags` (bit 0 = MF, bits 1-7 reservados y ahora validados) y
agregó `fragmentar()`/`reensamblar()`; la Prueba 14 se rehizo contra el
slot TDD real (umbral de corte elegido: 18 símbolos, ~10% de margen bajo
el presupuesto de 20 — el paquete de prueba de 1400B fragmenta en 3 piezas
de ≤505 bytes de payload cada una, todas ≤20 símbolos, reensamblado
bit-exacto). 36/36 pruebas afectadas (Pruebas 4, 10, 11, 13, 14) pasan.
Detalle en `TRANSMISION/pruebas/fase1_unitarias/prueba04_mac_encap_decap/README.md`
y `TRANSMISION/pruebas/fase3_loopback_completo/prueba14_paquete_grande/README.md`.
El umbral de 18 símbolos es un valor razonable, no una medición de campo —
ajustable si el settling real de guarda TDD (§2.2, sigue sin medir) termina
dejando menos margen del asumido.

### 2.5 Ventanas de silencio (VS) para sensar y tasa de interfaz (decidido 09/11/2026)

**Por qué existen.** RX1 y RX2 comparten oscilador local y reloj de
muestreo (mismo AD9361), así que RX2 no puede barrer la banda mientras RX1
recibe datos. Además, durante el slot DL propio las antenas de recepción
reciben el PA del mismo nodo. El análisis completo está en
`riesgos_arquitectura_transmision.md`, Problemas 6 y 6b. La solución es
sensar solo cuando ningún nodo transmite.

**Tasa de interfaz.** El AD9361 de ambos nodos trabaja a **18.432 MSPS
fijos** (3 × 6.144 MSPS) en TX y en RX. El host interpola ×3 con un filtro
de canal antes de transmitir (contención espectral, `README.md` §5.1) y
diezma ×3 después de recibir. La tasa no se cambia nunca durante la
operación. Carga USB del Gateway: ~55 Msps (dos RX + TX). Cliente: ~37 Msps
(TX + RX1).

**Regla de MAC "UL solo tras DL".** El Cliente transmite en un slot UL
solo si detectó el preámbulo del slot DL inmediatamente anterior. Si el
Gateway omite un DL, el canal queda en silencio durante ese ciclo sin
ninguna señalización extra.

**Tipos de ventana:**

| Tipo | Cómo se crea | Duración | Qué se sensa | Período inicial |
|---|---|---|---|---|
| **VS1** (nivel 1) | El Gateway omite 1 slot DL. El Cliente calla por la regla de MAC | 1 ciclo (4.31 ms), ~4.17 ms útiles | El canal activo y parte de los dos vecinos, **sin re-sintonía** (RX2 ya está en el canal de datos por el LO compartido) | 150 ms (~35 ciclos): ~2.9 % del tiempo |
| **VS2** (niveles 2-3) | Anunciada con el Formato D, subtipo 00 (`README.md` §7) | n_capturas × (T_retune + 1 ms) + T_retune | Top 4 y vecinos (nivel 2). Banda completa por partes (nivel 3): 19 capturas de 2 canales | Nivel 2 cada ~1-2 s. Nivel 3 completo cada ~10-30 s. ~0.6 % del tiempo si T_retune ≈ 1 ms (sin medir) |

- **Timeout del Cliente.** El Cliente declara el enlace caído solo después
  de **N ≥ 12 ciclos (~52 ms)** sin DL que no estén cubiertos por una VS2
  anunciada.
- **Latencia de evacuación** (primario que aparece en el canal activo):
  ≤150 ms hasta la siguiente VS1, más ~47 ms de pre-anuncio del Formato A
  (20 repeticiones de 11 símbolos ≈ 11 slots DL), más ≤4.3 ms de espera de
  slot, más 10 ms de guarda de salto: **~212 ms**. Cumple el objetivo de
  <300 ms.
- **Pendiente de medir en banco antes de implementar VS2:**
  - T_retune del LO de RX.
  - Si RX y TX comparten tasa de muestreo.
  - Que ~55 Msps por USB no pierdan muestras.
  - Re-sincronización al terminar una VS.

  VS1 no depende de ninguna de estas mediciones, porque no re-sintoniza.

---

## 3. Plan de canales

**Decidido para esta fase: 1 canal de 6 MHz.** No se persigue re-sintonía
multi-ventana (sin presupuesto de latencia de hop cerrado para eso) ni
bonding de canales todavía.

**Extensión futura evaluada — bonding contiguo dentro de la ventana de 56
MHz** (el AD9361 tiene ~56 MHz de ancho de banda instantáneo máximo, así
que 2 canales de 6 MHz contiguos caben sin re-sintonía, mismo LO): viable
en principio para recuperar throughput perdido por TDD, pendiente de
diseño de detalle.

**Descartado explícitamente: 2 canales NO adyacentes simultáneos**, aunque
ambos quepan dentro de los 56 MHz. Razón: un PA no lineal alimentado con
dos bloques OFDM separados en frecuencia genera productos de
intermodulación de tercer orden que caen en el hueco *entre* ambos bloques
(problema conocido de *carrier aggregation* no contigua) — el proyecto usa
un único PA compartido para toda la cadena TX (no hay un PA por portadora
componente como en sistemas comerciales que sí hacen esto), así que
controlar esa intermodulación exigiría más backoff del ya ajustado (7.5
dB), y si hay un primario de TV en ese hueco, la intermodulación podría
interferirlo aunque el canal transmisor esté correctamente autorizado.
**Si se necesita más throughput vía multicanal, preferir contiguo sobre no
adyacente.**

**Fuera de los 56 MHz (dos frecuencias muy separadas, usando TX1+TX2 del
bladeRF a la vez):** casi seguro no es posible de forma simultánea con un
solo bladeRF — el AD9361 tiene un solo sintetizador de TX, compartido por
TX1 y TX2 (y otro de RX, compartido por RX1 y RX2). El modo 2×2 MIMO es para
diversidad/beamforming a la *misma* frecuencia, no para frecuencias
independientes. Registrado como característica del hardware en
`SPECS EQUIPOS/SDR_ENLACE` (§"Restricciones de arquitectura", 07/12/2026).

---

## 4. Modulación y FEC

### 4.1 Política de modulación

Adaptativa, **ambas direcciones** (ya no BPSK forzado en UL — el margen
dejó de estar asimétrico, ver §5).

**Corregido el 09/11/2026.** La selección en tiempo real usa el **SNR
medido del enlace activo**, no la cabeza `margen_db` de la CNN. Ese margen
estima la holgura de un canal candidato en la antena de sensado del
Gateway; no mide la calidad que ve el receptor del otro nodo. Sigue
sirviendo para ordenar candidatos y elegir la modulación de aterrizaje del
Formato B. Análisis en `riesgos_arquitectura_transmision.md`, Problema 9.

- **Fuente del SNR.** Se mide después de la ecualización, sobre los
  pilotos de cada slot recibido (definición en `README.md` §7.3). El
  Gateway mide el UL localmente; el SNR del DL llega en el Formato C.
- **Histéresis.** Valores iniciales, a calibrar con las curvas de BER del
  banco:
  - Requisitos de SNR de `LINK_BUDGET/`: BPSK 4.5, QPSK 7.5 y 16-QAM
    13.5 dB. No distinguen tasa 1/2 de 3/4.
  - Subir de modo si el SNR promediado (EWMA) ≥ requisito del modo
    siguiente + 6 dB durante 1 s.
  - Bajar si el SNR promediado < requisito del modo actual + 3 dB.
- **Señalización (pendiente de implementar).**
  - DL: cabecera PHY en BPSK 1/2 en el primer símbolo de datos de cada
    slot, con modulación, tasa, longitud y CRC. Hoy las pruebas pasan la
    modulación y el largo como datos conocidos.
  - UL: el Gateway le ordena al Cliente modulación, tasa y potencia con el
    Formato D, subtipo 01 (`README.md` §7).

**Umbrales de disponibilidad recomendados** (ver §6 para el razonamiento
completo de margen de fading):

| Modo | Rol |
|---|---|
| BPSK | Garantizado — canal de refugio / condiciones degradadas |
| QPSK | Línea base esperada de operación normal |
| 16-QAM | Oportunista — solo cuando el margen medido en tiempo real lo sostiene, no asumir como modo por defecto |

### 4.2 Canal de refugio (contingencia)

Sin cambios respecto a `README.md` §7.6: si el SNR del canal activo cae
bajo un umbral configurable, ambos nodos saltan de forma autónoma al canal
de refugio pre-acordado (470 MHz, menor FSPL de toda la banda TVWS del
proyecto). No requiere coordinación explícita — destino pre-acordado en
firmware de ambos nodos. **Nota (05/09/2026):** la razón original citada
acá era "mejor difracción NLOS" — ya no aplica, el enlace es LOS
confirmado por estudio de sitio (§1, §8); la elección de 470 MHz se
mantiene por tener la menor pérdida de trayecto de la banda (470-698 MHz),
no por difracción. Ver `README.md` §7.6 para el detalle de la corrección.

### 4.3 FEC — **✅ cerrado (05/09/2026)**

**Decisión:** CCSDS K=7 convolucional como FEC base para **los tres modos
de modulación (BPSK/QPSK/16-QAM)**, con **tasa 3/4 obtenida perforando
(puncturing) el mismo código madre de tasa 1/2** — no un segundo códec.
Implementado y probado en
`TRANSMISION/pruebas/fase1_unitarias/prueba05_fec_roundtrip/` (`perforar()`/
`despuncturar()` en `ccsds_fec.py`, `test_puncturing_r34.py`).

**LDPC fue evaluado y explícitamente NO adoptado** (no diferido, no
prototipado — no hay código LDPC en el repo), por tres razones:

1. LDPC es un código de bloque (n,k fijos por palabra) — el umbral de
   fragmentación cerrado en §2.4 (505 bytes/18 símbolos) se derivó
   alrededor del modelo de streaming orientado a bytes, de longitud
   variable, del código convolucional. Migrar a LDPC exigiría rehacer ese
   umbral para framing alineado a bloque con relleno.
2. **El enlace TDD es simétrico — ambos nodos codifican Y decodifican en
   cada ciclo.** El Gateway es un Intel Core Ultra 5, pero el Cliente es
   un Orange Pi 5 ARM64, mucho más débil. El decoder iterativo de
   belief-propagation de LDPC es inherentemente más costoso por bit que
   Viterbi (trellis de 64 estados para K=7), y ese costo real en el
   Orange Pi 5 nunca se midió ni se preguntó en los docs previos (que
   solo consideraban cómputo del lado Gateway) — este riesgo no
   verificado en el nodo más débil fue la razón principal para no
   adoptar LDPC ahora (ver también punto nuevo en §8 más abajo).
3. GNU Radio no trae ninguna matriz LDPC de tasa 3/4 (solo matrices de
   tasa ~0.23-0.58 empaquetadas en `/usr/share/gnuradio/fec/ldpc/`) —
   construir una es trabajo de diseño de matrices fuera del alcance de
   este equipo, mientras que tasa 3/4 convolucional es gratis vía
   perforado del código K=7 ya validado.

**Qué se midió al cerrar esta decisión:**

- **Fix del arnés de pruebas** (causa raíz que Prueba 15 había señalado:
  `ccsds_fec.py` creaba un `gr.top_block()` por llamada): reescrito a un
  `top_block` persistente y de inicialización diferida por dirección
  (encode/decode). Resultado: ~40-55% menos tiempo por llamada
  (`codificar()`: ~0.59→~0.3 ms; `decodificar()`: ~1.07→~0.48 ms sobre
  payload de 100B), pero **no cerró la brecha al objetivo de throughput de
  diseño** (Prueba 15 sigue midiendo ~0.35x, ~0.67 Mbps vs. 1.9 Mbps
  objetivo BPSK R=1/2) — `tb.run()` conserva overhead de scheduler no
  trivial (~0.25 ms/llamada) incluso con topología persistente, y a los
  tamaños de payload medidos el resto de la cadena (MOD/OFDM en Python
  puro) resultó ser un cuello de botella igual o mayor que el FEC. Detalle
  completo en `TRANSMISION/pruebas/fase3_loopback_completo/prueba15_
  throughput_sostenido/README.md`.
- **Curva de ganancia de codificación (coding gain) real, tasa 1/2 vs.
  3/4**: tasa 3/4 (perforada) ya muestra degradación medible a solo 1% de
  BER de canal (~0.78% residual), mientras que tasa 1/2 sigue corrigiendo
  totalmente hasta ~3% — confirma con un número real el trade-off que la
  tabla de §7.1 ya asumía en teoría. Curva completa en
  `TRANSMISION/pruebas/fase1_unitarias/prueba05_fec_roundtrip/README.md`.

**Lo que esto NO cierra:** el costo real de decodificación Viterbi K=7 en
el Orange Pi 5 (ARM64) tampoco se midió — no hay hardware Orange Pi 5
disponible en este entorno de desarrollo. Se asume, sin medir, que Viterbi
K=7 es lo bastante liviano para el Cliente (es la motivación de rechazar
LDPC en primer lugar), pero eso sigue siendo una suposición, no una
medición — ver punto nuevo en §8.

---

## 5. Punto de operación del PA

| Parámetro | Valor real (`SPECS EQUIPOS/PA.md`) | Nodo |
|---|---|---|
| P1dB | >32 dBm (Psat/salida máxima +33 dBm, cifra distinta) | Ambos (Gateway y Cliente, mismo modelo comprado) |
| Ganancia típica | 30 dB a 500 MHz (máx. 42 dB) | Ambos |
| Backoff aplicado | 7.5 dB | Ambos |
| Salida promedio | +24.5 dBm | Ambos |
| Clase | **A** (no AB — mejor linealidad, menos eficiencia) | Ambos |
| Entrada máxima tolerada | +3 dBm — ⚠ menor que el TX máximo del bladeRF (+6 dBm); operar el SDR a ganancia reducida | Ambos |

**Por qué 7.5 dB y no el mínimo (6 dB) o el valor de trabajo inicial (5
dB):** con margen de enlace abundante a la distancia final de 4 km, subir
el backoff cuesta poco margen (16-QAM queda en +25.5 dB con las hojas
técnicas reales, la distancia final y LOS confirmado por estudio de sitio)
y mejora linealidad/ACPR — y de paso
deja la potencia conducida a la antena (~+23.8 dBm, no depende de la
distancia) dentro del límite legal de densidad espectral (Art. 8 del
decreto, 12.6 dBm/100kHz) con ~6.1-6.6 dB de margen, resolviendo el
excedente que tenía marcado `claudedocs/cumplimiento_normativo_tvws.md`.

**Estado de compra (actualizado 28/08/2026):** el PA ya fue comprado y
**su hoja técnica real ya está confirmada** en `SPECS EQUIPOS/PA.md`
("PA OEM 2W 1-900MHz") — este punto de operación (7.5 dB de backoff sobre
P1dB=32dBm) ya no es un placeholder sobre un P1dB nominal genérico, está
calibrado contra el datasheet real del componente comprado. Lo que sigue
sin confirmar es el ACPR/OIP3 real (no está en la hoja técnica disponible)
— ver `claudedocs/requisitos_pa_lna.md` §3 para el checklist de
verificación completo.

---

## 6. Presupuesto de disponibilidad (margen de enlace vs. margen de fading)

**Fuente de verdad de los números de RF: `LINK_BUDGET/`** — esta sección
es una instantánea, no la fuente. Con el PA real (P1dB 32dBm, `SPECS
EQUIPOS/PA.md`) ambos nodos, backoff 7.5 dB, antena real (5 dBi a 500MHz,
`SPECS EQUIPOS/ANTENA_DIRECCIONAL`), distancia final **4 km** (decidida
28/08/2026 — antes 6 km), **LOS confirmado por estudio de sitio**
(05/09/2026 — ya no se asume NLOS, ver §8), **sin GDT** (eliminado del
diseño 28/08/2026 — enlace de validación de solo ~3h, ver
`claudedocs/estructura_fisica_instalacion.md`):

| Modo | Margen total (4 km, LOS) | Margen residual tras reservar ~10 dB para fading* | Rol |
|---|---|---|---|
| BPSK | +34.5 dB | +24.5 dB | Garantizado |
| QPSK | +31.5 dB | +21.5 dB | Línea base esperada |
| 16-QAM | +25.5 dB | +15.5 dB | Ya no oportunista por margen — colchón amplio incluso reservando fading; sigue limitado por el duty cycle TDD, no por el link budget |

> **Actualizado 05/09/2026 — LOS confirmado por estudio de sitio:** hasta
> el 04/09/2026 esta tabla asumía 15 dB de pérdida NLOS sin revalidar a 4
> km. Un estudio de sitio confirmó línea de vista despejada entre Gateway
> y Cliente, retirando ese término del presupuesto (`LINK_BUDGET/core.py`,
> `perdida_nlos_db` 15.0→0.0 dB por defecto) — el margen sube ~15 dB en
> cada modulación. El margen residual de 16-QAM bajo la reserva de fading
> pasa de +0.5 dB (colchón mínimo, snapshot 28/08/2026 con NLOS asumido) a
> +15.5 dB — ya no es el modo "apenas cierra" que era antes. Esto no
> cambia la reserva de fading en sí (sigue sin medir, ver nota siguiente y
> §8 punto 3), solo el margen total contra el que se resta esa reserva.

\* **Nuance a revisar, no resuelta acá:** los 10 dB reservados se
justificaban originalmente por "fading rápido por multipath, típico en
enlaces **NLOS** UHF fijos" — esa justificación específica ya no aplica
tal cual, porque el enlace es LOS, no NLOS. Un enlace LOS sigue teniendo
riesgo de fading (multipath por rebote en el suelo/terreno, efectos
atmosféricos, fade por lluvia) pero típicamente bien menor que un NLOS.
**No se cambia la cifra de 10 dB acá** — sigue siendo una reserva sin
medición de campo propia (§8 punto 3) — pero la razón por la que se eligió
ese número específico necesita re-examinarse ahora que se sabe que el
enlace es LOS; podría ser que 10 dB sea conservador de más para un
escenario LOS, o podría seguir siendo razonable por otras fuentes de
fading — **no hay datos todavía para decidir eso**, solo se señala que el
razonamiento original (multipath NLOS) ya no describe el escenario real.
A validar junto con la medición de fading en el piloto de azotea UNI
(Fase 3).

**Conclusión operativa:** con LOS confirmado, los tres modos cierran con
margen amplio incluso reservando ~10 dB de fading — QPSK sigue siendo
razonable citar como rendimiento "esperado" por conservadurismo mientras
no haya margen de fading medido en campo, pero 16-QAM ya no tiene el
riesgo de margen ajustado que tenía bajo el supuesto NLOS; su límite
práctico pasa a ser el duty cycle TDD y la política de modulación
adaptativa (SNR medido, §4.1), no el link budget.

---

## 7. Métricas de rendimiento esperadas

### 7.1 Throughput por dirección (recalculado el 09/11/2026)

[cálculo] Bits útiles por símbolo = 399.875 subportadoras de datos
(promedio de los 8 offsets de pilotos) × bits por símbolo de la modulación
× tasa del FEC. Cada símbolo dura 104.17 µs.

- **Columna TDD:** aplica el 48.4 % del tiempo de cada dirección (slot /
  ciclo).
- **Columna operativa:** descuenta además, como supuestos, 1 símbolo de
  preámbulo Schmidl-Cox y 1 de cabecera PHY por slot (×18/20) y ~3.5 % de
  ventanas de silencio (§2.5).
- Ninguna columna descuenta el header MAC de 5 bytes por frame.

| Modo | FEC | Bruto (sin FEC) | Neto (sin TDD) | Con TDD 50/50 | **Estimado operativo** |
|---|---|---|---|---|---|
| BPSK | 1/2 | 3.84 Mbps | 1.92 Mbps | 0.93 Mbps | **~0.81 Mbps** |
| BPSK | 3/4 | 3.84 Mbps | 2.88 Mbps | 1.39 Mbps | **~1.21 Mbps** |
| QPSK | 1/2 | 7.68 Mbps | 3.84 Mbps | 1.86 Mbps | **~1.61 Mbps** |
| QPSK | 3/4 | 7.68 Mbps | 5.76 Mbps | 2.79 Mbps | **~2.42 Mbps** |
| 16-QAM | 3/4 | 15.36 Mbps | 11.52 Mbps | 5.57 Mbps | **~4.84 Mbps** |

La columna TDD casi coincide con la tabla anterior (0.92-5.6 Mbps): esa
tabla era coherente con un símbolo de ~104 µs, no con los 7.68 MSPS que
declaraba. Lo que baja respecto de antes son los descuentos que la tabla
vieja no aplicaba: preámbulo, cabecera PHY y ventanas de silencio.

### 7.2 Latencia

| Componente | Valor |
|---|---|
| Espera de turno TDD (promedio / peor caso) | ~2.15 ms / ~4.31 ms |
| Propagación (4 km) | 0.013 ms |
| Señalización de control in-band | ~1.15 ms de transmisión (11 símbolos) + hasta ~4.31 ms de espera de slot |
| Evacuación de canal (VS1 cada 150 ms + pre-anuncio + guarda, §2.5) | ~212 ms (objetivo <300 ms) |
| Detección de caída por el Cliente + Targeted Rendezvous (peor caso) | ~52 ms + 80 ms ≈ 132 ms |

---

## 8. Qué NO está cerrado — no asumir resuelto

1. **Asentamiento real del bias del PA** — sin medir en banco, bloqueante
   antes de Fase 4 (§2.2).
2. **Pérdida NLOS a 4 km — ✅ resuelto (05/09/2026)**: un estudio de sitio
   confirmó **línea de vista (LOS) despejada** entre Gateway y Cliente a la
   distancia final de 4 km. No era un supuesto pendiente de "revalidar a
   una distancia distinta" — directamente no hay obstrucción NLOS que
   modelar. `LINK_BUDGET/core.py` (`perdida_nlos_db`) pasó de 15.0 a 0.0
   dB por defecto; margen recalculado en §1/§6. **Nuevo ítem que reemplaza
   a este, sigue abierto:** la justificación textual de la reserva de
   fading de ~10 dB (§6, punto 3 de esta lista) citaba específicamente
   "multipath típico de NLOS" como motivo — con LOS confirmado, esa razón
   específica ya no describe el escenario real (un LOS puede tener fading
   por rebote en el suelo, clima, lluvia, pero de otra naturaleza y
   probablemente menor magnitud que el multipath NLOS). No se decidió un
   número nuevo — eso sigue siendo el punto 3 de abajo — solo se señala
   que el *porqué* del número actual necesita re-examinarse.
3. **Margen de fading estadístico no medido** — la reserva de ~10 dB (§6)
   es una regla práctica, no una medición del sitio real. Ver también el
   punto 2 de arriba: la justificación original de esa cifra (multipath
   NLOS) ya no aplica tal cual con LOS confirmado — la cifra en sí no
   cambia hasta que haya datos de campo, pero su razonamiento de origen sí
   quedó desactualizado y merece revisión cuando se mida.
4. **FEC (convolucional vs. LDPC, tasa 1/2 vs 3/4) — ✅ cerrado
   (05/09/2026)**, ver §4.3: CCSDS K=7 base para los tres modos, tasa 3/4
   vía perforado del mismo código madre, LDPC explícitamente descartado.
   **Nuevo hallazgo, sigue abierto:** el costo real de decodificación
   Viterbi K=7 en el Cliente (Orange Pi 5, ARM64) **nunca se midió** — no
   hay hardware Orange Pi 5 en este entorno de desarrollo. La decisión de
   no adoptar LDPC se apoyó en la suposición de que Viterbi es lo bastante
   liviano para el nodo débil, pero esa suposición en sí no está
   verificada; si en algún momento se reconsidera LDPC (p. ej. si el
   margen de enlace se ajusta más y se necesita más ganancia de
   codificación), este es el primer benchmark pendiente — medir
   decode_ccsds_27_fb (o el equivalente Viterbi) en el hardware ARM64 real
   antes de comparar contra el costo de un decoder LDPC.
5. **ACPR/OIP3 real del PA no documentado** — el PA ya está comprado y su
   backoff está calibrado contra su P1dB real (`SPECS EQUIPOS/PA.md`, §5),
   pero esa hoja técnica no incluye ACPR ni OIP3 — la métrica más directa
   de riesgo regulatorio (spectral regrowth hacia canales TV vecinos) sigue
   sin confirmarse experimentalmente.
6. **LO compartido:** para los puertos RX está confirmado por la
   documentación de libbladeRF (09/11/2026) y obliga a las ventanas de
   silencio de §2.5. Para TX1/TX2 sigue asumido (§3). La tasa de muestreo
   compartida entre RX y TX solo está reportada en el foro de Nuand; se
   confirma en banco.
7. **Umbrales de histéresis para subir/bajar de modulación:** hay valores
   iniciales propuestos (09/11/2026, §4.1), pero falta calibrarlos con las
   curvas de BER medidas en banco.
8. **Fragmentación (§2.4) — ✅ implementada (04/09/2026)**, ver detalle
   arriba. Sigue sin cerrar: el umbral de 18 símbolos es una elección
   razonable, no una medición de campo — ajustar cuando se mida el
   asentamiento real de guarda TDD (punto 1 de esta lista). No hay
   ARQ/retransmisión — solo FEC — si un fragmento se corrompe se descarta
   el PDU completo; evaluar si hace falta ARQ es una decisión aparte, no
   fue evaluada acá.
9. **Regulatorio:** la norma peruana exige un modelo de base de datos de
   canales autorizados (Art. 17-18) como mecanismo primario — el sensado
   CNN no es sustituto legal. No bloquea seguir construyendo/validando
   esta arquitectura técnica, pero es el hallazgo más grande pendiente
   para cualquier despliegue real fuera de laboratorio — ver
   `claudedocs/cumplimiento_normativo_tvws.md`.
10. **T_retune del LO de RX** (sin medir). Fija la duración de cada VS2 y
    cada cuánto se refresca la banda completa (§2.5).
11. **Emisión fuera de canal a 18.432 MSPS con filtro de canal** (sin
    medir). Es lo que debe demostrar el cumplimiento del Art. 10 junto con
    el ACLR del PA (punto 5).
12. **Cabecera PHY para señalizar modulación y longitud** (sin
    implementar). Sin ella, la modulación adaptativa no puede operar
    (§4.1).
13. **Acoplamiento TX→RX entre antenas del mismo nodo** (sin medir). Debe
    ser ≥ ~52 dB para no superar la entrada máxima del AD9361 durante el
    slot DL propio. Bloquea conectar antenas con el PA activo
    (`riesgos_arquitectura_transmision.md`, Problema 6b).

---

## 9. Dónde está cada cosa (para no duplicar)

| Tipo de hecho | Vive en |
|---|---|
| Cifras de RF/link budget (EIRP, NF, margen, sensibilidad) | `LINK_BUDGET/` |
| Historial de decisiones y riesgos abiertos de transmisión | `claudedocs/riesgos_arquitectura_transmision.md` |
| Esta especificación ensamblada (framing TDD, canales, modulación, PA) | **este documento** |
| Arquitectura de las 6 capas de software del bloque cognitivo | `claudedocs/arquitectura_transmision_datos.md` |
| Estado del plan de pruebas de transmisión | `TRANSMISION/pruebas/README.md` |
| Modelo de IA / CNN de sensado | `IA/README.md` (fuera de alcance aquí) |
| Cumplimiento normativo TVWS Perú | `claudedocs/cumplimiento_normativo_tvws.md` |
| Requisitos y evaluación de PA/LNA comerciales | `claudedocs/requisitos_pa_lna.md` |

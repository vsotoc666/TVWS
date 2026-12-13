# Arquitectura detallada del enlace de datos — TDD, canales, modulación, PA

> **Qué es:** la especificación vigente del enlace físico de datos (framing
> TDD, ventanas de silencio, plan de canales, modulación/FEC, punto de
> operación del PA, rendimiento esperado). Es el **"qué construir"**.
>
> **Qué no es:** el *por qué* de cada decisión y los riesgos abiertos viven
> en `claudedocs/riesgos_arquitectura_transmision.md`; las 6 capas de
> software, en `claudedocs/arquitectura_transmision_datos.md`; el modelo de
> IA, en `IA/README.md`. Las cifras de RF son un snapshot de `LINK_BUDGET/`:
> verificar ahí antes de asumir que no cambiaron.

---

## 1. Resumen ejecutivo (para lectura rápida)

| Parámetro | Valor decidido |
|---|---|
| Duplexado | TDD por software (sin switch RF, sin filtro) |
| Tasa OFDM | 6.144 MSPS, FFT 512, separación de 12 kHz, ocupa 5.532 MHz dentro del canal de 6 MHz (`README.md` §5.1) |
| Tasa de interfaz con el AD9361 | 18.432 MSPS fija (×3) en TX y RX, en ambos nodos, con interpolación/diezmado y filtro de canal en el host (§2.5) |
| Slot | 20 símbolos OFDM/dirección (~2.08 ms) |
| Guarda TDD | 25–70 µs (ver desglose §2.2) |
| Duty cycle | 50/50 simétrico DL/UL, con ventanas de silencio periódicas para sensar (§2.5) |
| Regla de MAC | El Cliente solo transmite en el slot UL que sigue a un slot DL recibido (§2.5) |
| Canales | 1 canal de 6 MHz (fase inicial) |
| Fragmentación | Vía `seq_num`/PDU ID + bit MF, frames que no caben en 1 slot (§2.4) |
| Modulación | Adaptativa BPSK/QPSK/16-QAM, ambas direcciones, guiada por el SNR medido del enlace (no por el margen de la CNN, §4.1) |
| FEC | CCSDS K=7 convolucional, tasa 1/2 (línea base) / 3/4 vía perforado del mismo código madre (oportunista), §4.3 |
| PA (ambos nodos) | Real: "OEM 2W 1-900MHz" clase A, P1dB >32 dBm (`SPECS EQUIPOS/PA.md`), backoff 7.5 dB → salida promedio +24.5 dBm |
| Distancia de diseño | 4 km |
| Línea de vista | LOS confirmado por estudio de sitio (05/09/2026) |
| Margen de enlace (4 km, simétrico, LOS) | BPSK +34.5 dB / QPSK +31.5 dB / 16-QAM +25.5 dB (`LINK_BUDGET/`) |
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

Sincronización: sin canal fuera de banda (no hay LoRa en este diseño, ver
`CLAUDE.md`). Cada nodo alinea su propia ventana de TX respecto al timing
de trama que detecta en la señal entrante, usando el mismo preámbulo
Schmidl-Cox que ya sincroniza el símbolo OFDM (`README.md` §6.2) — no
requiere handshake aparte.

**Dentro del slot** (cerrado 10/12/2026, detalle en `README.md` §5.4): n = 0
preámbulo (secuencia distinta para DL y UL), n = 1 cabecera PHY, n = 2..19
datos. El mensaje de control va en n = 1..11 y la referencia de control en
n = 12..19. El offset de pilotos es (n − 1) % 8 y se reinicia en cada slot.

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
overhead de guarda.

### 2.4 Fragmentación de frames grandes (✅ implementada 04/09/2026)

El slot de 20 símbolos es más corto de lo que necesita un frame grande en
los modos robustos. Escalado desde la Prueba 14 (un frame de 1400 B
ocupa 57 símbolos en BPSK 1/2, contando la cola del FEC):

| Modo | Bytes/símbolo | Símbolos para MTU 1500 B | ¿Cabe en 1 slot? |
|---|---|---|---|
| BPSK 1/2 | ~28 | ~54 | No, ~3 slots |
| BPSK 3/4 | ~42 | ~36 | No, ~2 slots |
| QPSK 1/2 | ~56 | ~27 | No, ~2 slots |
| QPSK 3/4 | ~84 | ~18 | Sí, al límite |
| 16-QAM 3/4 | ~168 | ~9 | Sí |

**Diseño:**

- El TX calcula al encolar cuántos símbolos ocupa el paquete a la
  modulación activa; si supera el umbral (**18 símbolos**), lo parte en
  fragmentos que quepan en un slot. 18 no es un margen: es exactamente la
  zona de datos del slot (n = 2..19; n = 0 es el preámbulo y n = 1 la
  cabecera PHY, `README.md` §5.4).
- Un slot lleva de 1 a 4 frames MAC enteros (lo declara la cabecera PHY);
  cada uno con su propio FEC.
- El enlace es punto a punto y los fragmentos llegan en orden, así que no
  hace falta índice de fragmento: basta un bit **MF** ("más fragmentos") y
  el `seq_num` como ID de PDU.
- Todos los fragmentos de un PDU usan la misma modulación.
- El campo `next_ch` del header MAC era vestigial (el salto lo maneja el
  control in-band) y se reutilizó como `frag_flags` (bit 0 = MF, bits 1-7
  reservados). El header sigue siendo de 5 bytes.
- El RX concatena por `seq_num` hasta el fragmento con MF=0. El CRC-16 se
  verifica por fragmento; uno corrupto invalida el PDU completo.
- **No hay ARQ.** La única protección es el FEC (§4.3).

Implementación: `fragmentar()`/`reensamblar()` en
`TRANSMISION/pruebas/fase1_unitarias/prueba04_mac_encap_decap/mac_frame.py`;
la Prueba 14 fragmenta 1400 B en 4 piezas de ≤439 B de payload (calculado
con el offset de pilotos de peor caso) y reensambla bit a bit.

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
  ≤150 ms hasta la siguiente VS1, más ~86 ms de pre-anuncio del Formato A
  (20 repeticiones, una por slot DL, `README.md` §7.5), más ≤4.3 ms de
  espera de slot, más 10 ms de guarda de salto: **~250 ms**. Cumple el
  objetivo de <300 ms con ~50 ms de holgura. Si hiciera falta más, bajar
  las repeticiones a 10 ahorra ~43 ms.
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

**Extensión futura evaluada — bonding de 2 canales contiguos** con el mismo
LO: viable en principio para recuperar throughput perdido por TDD. Con la
interfaz fija de 18.432 MSPS (§2.5) cabrían 12 MHz, pero obligaría a
revisar el filtro de canal y las ventanas de silencio. Sin diseño de
detalle.

**Descartado explícitamente: 2 canales NO adyacentes simultáneos**, aunque
ambos quepan en el ancho de banda del AD9361. Razón: un PA no lineal alimentado con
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

**Dos frecuencias muy separadas con TX1+TX2 a la vez:** no es posible con
un solo bladeRF. El AD9361 tiene un solo sintetizador de TX, compartido por
TX1 y TX2; el modo 2×2 MIMO es para diversidad a la *misma* frecuencia
(`SPECS EQUIPOS/SDR_ENLACE`, §"Restricciones de arquitectura").

---

## 4. Modulación y FEC

### 4.1 Política de modulación

Adaptativa, **ambas direcciones** (el enlace es simétrico, §6).

La selección en tiempo real usa el **SNR medido del enlace activo**, no la
cabeza `margen_db` de la CNN. Ese margen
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
  - Cada slot, DL y UL, lleva en n = 1 una cabecera PHY en BPSK 1/2 con
    modulación, tasa, número y largo de los frames, y CRC (`README.md`
    §5.4). Diseñada e implementada en la Prueba 16; la cadena de las
    Pruebas 11-15 todavía recibe la modulación como dato conocido.
  - UL: el Gateway le ordena al Cliente modulación, tasa y potencia con el
    Formato D, subtipo 01 (`README.md` §7). El Cliente las declara en su
    cabecera.

**Umbrales de disponibilidad recomendados** (ver §6 para el razonamiento
completo de margen de fading):

| Modo | Rol |
|---|---|
| BPSK | Garantizado — contingencia / condiciones degradadas |
| QPSK | Línea base esperada de operación normal |
| 16-QAM | Oportunista — solo cuando el margen medido en tiempo real lo sostiene, no asumir como modo por defecto |

### 4.2 Contingencia ante caída del enlace

Targeted Rendezvous: ante una caída abrupta, ambos nodos recorren la lista
de respaldo Top 4 que el Gateway mantiene con el Formato B (`README.md`
§7.4). Reemplazó al canal de refugio fijo en 470 MHz el 08/09/2026.

### 4.3 FEC

**Decisión (05/09/2026):** CCSDS K=7 convolucional para BPSK, QPSK y
16-QAM, con **tasa 3/4 por perforado del mismo código de tasa 1/2** (no un
segundo códec). Implementado en
`TRANSMISION/pruebas/fase1_unitarias/prueba05_fec_roundtrip/`
(`perforar()`/`despuncturar()` en `ccsds_fec.py`). LDPC se descartó; las
razones están en `riesgos_arquitectura_transmision.md`, Problema 3.

- **Ganancia de codificación medida:** la tasa 3/4 ya degrada a 1 % de BER
  de canal (~0.78 % residual), mientras la 1/2 corrige todo hasta ~3 %.
  Curva en el README de la Prueba 5.
- **Sin medir:** el costo de Viterbi K=7 en el Orange Pi 5 (§8).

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

El ACPR/OIP3 real no está en la hoja técnica (`claudedocs/requisitos_pa_lna.md` §3.3).

---

## 6. Presupuesto de disponibilidad (margen de enlace vs. margen de fading)

**Fuente de verdad de los números de RF: `LINK_BUDGET/`** — esta sección
es una instantánea (PA real con backoff 7.5 dB en ambos nodos, antena de
5 dBi, 4 km, LOS, sin GDT):

| Modo | Margen total (4 km, LOS) | Margen residual tras reservar ~10 dB para fading* | Rol |
|---|---|---|---|
| BPSK | +34.5 dB | +24.5 dB | Garantizado |
| QPSK | +31.5 dB | +21.5 dB | Línea base esperada |
| 16-QAM | +25.5 dB | +15.5 dB | Ya no oportunista por margen — colchón amplio incluso reservando fading; sigue limitado por el duty cycle TDD, no por el link budget |

\* **La reserva de ~10 dB no está medida.** Se justificó por el
multipath típico de enlaces NLOS; con LOS confirmado esa razón ya no
describe el escenario (quedan el rebote en el suelo, el clima y la lluvia,
probablemente menores). No se cambia la cifra hasta medir el fading en el
piloto de azotea (Fase 3).

**Conclusión operativa:** con LOS confirmado, los tres modos cierran con
margen amplio incluso reservando ~10 dB de fading — QPSK sigue siendo
razonable citar como rendimiento "esperado" por conservadurismo mientras
no haya margen de fading medido en campo, pero 16-QAM ya no tiene el
riesgo de margen ajustado que tenía bajo el supuesto NLOS; su límite
práctico pasa a ser el duty cycle TDD y la política de modulación
adaptativa (SNR medido, §4.1), no el link budget.

---

## 7. Métricas de rendimiento esperadas

### 7.1 Throughput por dirección

[cálculo] Bits útiles por símbolo = 399.875 subportadoras de datos
(promedio de los 8 offsets de pilotos) × bits por símbolo de la modulación
× tasa del FEC. Cada símbolo dura 104.17 µs.

- **Columna TDD:** aplica el 48.4 % del tiempo de cada dirección (slot /
  ciclo).
- **Columna operativa:** descuenta además, como supuestos, 1 símbolo de
  preámbulo Schmidl-Cox y 1 de cabecera PHY por slot (×18/20, estructura
  de `README.md` §5.4) y ~3.5 % de ventanas de silencio (§2.5).
- Ninguna columna descuenta el header MAC de 5 bytes por frame.

| Modo | FEC | Bruto (sin FEC) | Neto (sin TDD) | Con TDD 50/50 | **Estimado operativo** |
|---|---|---|---|---|---|
| BPSK | 1/2 | 3.84 Mbps | 1.92 Mbps | 0.93 Mbps | **~0.81 Mbps** |
| BPSK | 3/4 | 3.84 Mbps | 2.88 Mbps | 1.39 Mbps | **~1.21 Mbps** |
| QPSK | 1/2 | 7.68 Mbps | 3.84 Mbps | 1.86 Mbps | **~1.61 Mbps** |
| QPSK | 3/4 | 7.68 Mbps | 5.76 Mbps | 2.79 Mbps | **~2.42 Mbps** |
| 16-QAM | 1/2 | 15.36 Mbps | 7.68 Mbps | 3.72 Mbps | **~3.23 Mbps** |
| 16-QAM | 3/4 | 15.36 Mbps | 11.52 Mbps | 5.57 Mbps | **~4.84 Mbps** |

### 7.2 Latencia

| Componente | Valor |
|---|---|
| Espera de turno TDD (promedio / peor caso) | ~2.15 ms / ~4.31 ms |
| Propagación (4 km) | 0.013 ms |
| Señalización de control in-band | 1 mensaje por slot: ~1.25 ms (preámbulo + 11 símbolos) + hasta ~4.31 ms de espera de slot; A, B y D se aplican tras 2 recepciones coherentes |
| Evacuación de canal (VS1 cada 150 ms + pre-anuncio + guarda, §2.5) | ~250 ms (objetivo <300 ms) |
| Detección de caída por el Cliente + Targeted Rendezvous (peor caso) | ~52 ms + 80 ms ≈ 132 ms |

---

## 8. Qué NO está cerrado — no asumir resuelto

1. **Settling real del bias del PA** — sin medir, bloqueante antes de la
   Fase 4 (§2.2).
2. **Margen de fading estadístico** — la reserva de ~10 dB (§6) es una
   regla práctica, y su justificación original (multipath NLOS) ya no
   aplica con LOS.
3. **Costo de Viterbi K=7 en el Orange Pi 5 (ARM64)** — nunca medido. La
   decisión de no usar LDPC supone que Viterbi es liviano para el nodo
   débil; si se reconsidera LDPC, es el primer benchmark.
4. **ACPR/OIP3 real del PA** — no documentado; es la métrica más directa
   del riesgo de interferir canales de TV vecinos.
5. **LO compartido y tasa:** el LO de RX compartido está confirmado por
   libbladeRF y obliga a las ventanas de silencio (§2.5); el de TX1/TX2 es
   arquitectura del AD9361. La tasa compartida entre RX y TX solo está
   reportada en el foro de Nuand; se confirma en banco.
6. **Umbrales de histéresis de modulación** — valores iniciales (§4.1),
   falta calibrarlos con curvas de BER de banco.
7. **Fragmentación sin ARQ** (§2.4): el umbral de 18 símbolos ya es la
   zona de datos exacta del slot, pero un fragmento corrupto descarta el
   PDU completo.
8. **Regulatorio:** la norma exige una base de datos de canales (Art.
   17-18) como mecanismo primario; el sensado no la sustituye
   (`claudedocs/cumplimiento_normativo_tvws.md`).
9. **T_retune del LO de RX** (sin medir). Fija la duración de cada VS2 y
   cada cuánto se refresca la banda completa (§2.5).
10. **Emisión fuera de canal a 18.432 MSPS con filtro de canal** (sin
    medir). Junto con el ACLR del PA, es lo que debe demostrar el Art. 10.
11. **Cabecera PHY y trama de slot**: diseñadas e implementadas en
    software (Prueba 16, datos solo en BPSK 1/2). Falta llevarlas a los
    bloques GNU Radio y probar QPSK/16-QAM en la cadena completa (§4.1).
12. **Acoplamiento TX→RX entre antenas del mismo nodo** (sin medir). Debe
    ser ≥ ~52 dB; bloquea conectar antenas con el PA activo
    (`riesgos_arquitectura_transmision.md`, Problema 6b).
13. **Ancho real de la fuga DC** (sin medir, MT-09). El diseño anula solo
    el #256 y pone control en −24, −12 y +12 kHz. Si la fuga ocupa más de ±1
    subportadora, hay que mover el control
    (`riesgos_arquitectura_transmision.md`, Problema 2).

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
| Verificación del PA y el LNA contra su hoja técnica | `claudedocs/requisitos_pa_lna.md` |

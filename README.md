# Radio Cognitiva TVWS — GNU Radio Cognitive Block

> **Producto principal:** Bloque de software GNU Radio modular con IA sensadora integrada para acceso dinámico al espectro TVWS. Nivel de madurez tecnológica objetivo: **TRL-4** (componente validado en entorno de laboratorio y campo).

**Universidad Nacional de Ingeniería (UNI) — Facultad IITMC**
**Proyecto VRI 2026 | 18 mayo → 15 diciembre 2026**
**PI: Galvez Legua, Mauricio Pedro**

---

## Tabla de contenidos

1. [Identidad del Proyecto](#1-identidad-del-proyecto)
2. [Producto Principal — Bloque Cognitivo GNU Radio](#2-producto-principal--bloque-cognitivo-gnu-radio)
3. [Arquitectura del Sistema de Validación](#3-arquitectura-del-sistema-de-validación)
4. [Hardware por Nodo](#4-hardware-por-nodo)
5. [Parámetros OFDM del Canal de Datos](#5-parámetros-ofdm-del-canal-de-datos)
6. [Canal de Datos — TX/RX Downlink y Uplink](#6-canal-de-datos--txrx-downlink-y-uplink)
7. [Canal de Control In-Band](#7-canal-de-control-in-band)
8. [Modelo de IA — CNN de Sensado Espectral](#8-modelo-de-ia--cnn-de-sensado-espectral)
9. [Link Budget y Parámetros de Rendimiento](#9-link-budget-y-parámetros-de-rendimiento)
10. [Configuración de Cómputo en Tiempo Real](#10-configuración-de-cómputo-en-tiempo-real)
11. [Cronograma Actualizado](#11-cronograma-actualizado)
12. [Estado del Proyecto](#12-estado-del-proyecto)
13. [Software y Dependencias](#13-software-y-dependencias)

---

## 1. Identidad del Proyecto

| Campo | Valor |
|---|---|
| Nombre completo | Diseño y Validación de un Prototipo de Radio Cognitiva basado en Hardware SDR Asimétrico y Deep Learning para el Acceso Dinámico a TVWS en Zonas Rurales |
| Universidad | Universidad Nacional de Ingeniería (UNI), Lima, Perú |
| Facultad | Ingeniería Eléctrica y Electrónica — IITMC |
| Tipo | Investigación Aplicada — VRI Grupo de Investigación |
| Presupuesto total | S/ 40,000 |
| Financiamiento | Fondos estatales — portal RNP |

**Equipo:**
- Franco Rafael Espinoza — Fase 1 (dataset e IA)
- Victor Manuel Soto — Fase 2 (integración SDR y MAC)
- Sandro Gonzalo Niño — Fase 3 (enlace piloto urbano)

---

## 2. Producto Principal — Bloque Cognitivo GNU Radio

El aporte central de este proyecto no es el enlace de radio en sí, sino el **bloque de software GNU Radio** que implementa la radio cognitiva completa: desde el sensado espectral con CNN hasta la señalización de salto de canal in-band. El enlace de 4 km en Fase 4 es la validación de ese bloque en condiciones reales (§9.1).

### 2.1 Arquitectura del bloque

```
┌─────────────────────────────────────────────────────────────────┐
│                  TVWS Cognitive GNU Radio Block                  │
│                                                                  │
│  ┌──────────────┐    ┌──────────────┐    ┌───────────────────┐  │
│  │  Capa de     │    │  Capa de     │    │  Capa de          │  │
│  │  Adquisición │───▶│  Sensado IA  │───▶│  Decisión         │  │
│  │  RadioInterface    │  CNN 1D ONNX │    │  Cognitiva        │  │
│  └──────────────┘    └──────────────┘    └────────┬──────────┘  │
│                                                    │             │
│  ┌──────────────────────────────────────┐          │             │
│  │  Capa de Control In-Band (4 formatos) │◀─────────┘             │
│  │  Subportadoras OFDM #254–257         │                        │
│  └──────────────────────────────────────┘                        │
│                                                                  │
│  ┌──────────────────────────────────────────────────────────┐    │
│  │  Interfaz de Monitoreo (dashboard tiempo real)            │    │
│  │  Espectrograma · Canal activo · CNN confidence · BER     │    │
│  └──────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────┘
```

> **Nota sobre el diagrama:** las flechas Adquisición→Sensado, Sensado→Decisión y Decisión↔Control son conexiones por **puertos de mensajes** (PMT, asíncronas) del scheduler de GNU Radio — no puertos de flujo. La única ruta de streaming en tiempo real (con deadline de símbolo OFDM, ~104 µs a 6.144 MSPS, §5.1) es RX1/TX1 dentro de la Capa de Adquisición y su paso por la Capa de Control In-Band. El sensado (RX2), el cómputo de PSD, la inferencia CNN y la decisión cognitiva corren en rutas de ejecución independientes de esa ruta de streaming. Sin embargo, RX2 comparte oscilador local y tasa de muestreo con RX1 (mismo AD9361), así que solo sensa en ventanas de silencio coordinadas con el TDD (§2.2, Capa 2). Detalle por capa en §2.2.

### 2.2 Capas del bloque

#### Capa 1 — Adquisición (`RadioInterface`)
No es una única clase con llamadas bloqueantes tipo `leer_iq()` — ese modelo no encaja con el scheduler de flujo continuo de GNU Radio. Se divide en dos sub-bloques con roles distintos:

- **`RadioInterfaceDatos`** (RX1/TX1): wiring nativo del flowgraph. El source/sink de `gr-bladeRF` (mismo driver en Gateway y Cliente — ambos nodos usan bladeRF 2.0 micro xA4) conectado directamente por **puertos de flujo** a la cadena OFDM — no expone una API Python de "pedir muestras", es topología de flowgraph pura, como cualquier bloque nativo de GNU Radio.
- **`RadioInterfaceSensado`** (RX2): extrae ráfagas del stream continuo de RX2 para la Capa 2. Expone un **puerto de mensajes de entrada** (`capturar`, con duración y, opcionalmente, frecuencia) y un **puerto de mensajes de salida** (`captura`) que publica el vector IQ de la ráfaga.
  - RX2 no es un receptor independiente. Comparte el oscilador local de RX1 (sintonizar uno mueve el otro, según la documentación de libbladeRF) y, según reportes, también el reloj de muestreo.
  - Una captura del canal activo no necesita re-sintonía. Una re-sintonía, que mueve también a RX1, solo se permite dentro de una ventana de silencio VS2 (Capa 2).
  - Ambos RX y el TX trabajan a una tasa de interfaz fija de 18.432 MSPS (§5.1).
  - Análisis en `claudedocs/riesgos_arquitectura_transmision.md`, Problema 6.

Ambos sub-bloques resuelven internamente la calibración de DC offset (`bladerf_set_correction()`/`libbladeRF`) y corrección IQ — igual en ambos nodos, ya no hace falta abstraer drivers distintos — pero el punto de integración con el resto del bloque cognitivo es siempre un puerto de mensajes o un puerto de flujo, nunca una llamada de método bloqueante entre hilos Python.

**Parámetros configurables:** frecuencia central, ancho de banda de muestreo, ganancia RX, rol de nodo (`gateway` | `cliente`, mismo tipo de hardware `bladerf` en ambos).

#### Capa 2 — Sensado espectral (`SpectralSensor`)
> Un barrido continuo de RX2 en paralelo a los datos es físicamente imposible con un solo AD9361: RX1 y RX2 comparten oscilador local y reloj de muestreo, y durante el slot DL propio la discone recibe el PA del mismo nodo (`claudedocs/riesgos_arquitectura_transmision.md`, Problemas 6 y 6b). Especificación de las ventanas en `claudedocs/arquitectura_enlace_datos.md` §2.5.

Esta capa sensa **solo en ventanas de silencio (VS)**, en las que ningún nodo transmite, y organiza el trabajo en tres niveles:

| Nivel | Qué cubre | Ventana | Re-sintonía | Frescura objetivo |
|---|---|---|---|---|
| 1 | Canal activo y parte de los dos vecinos | VS1: el Gateway omite 1 slot DL (~4.3 ms) | No: RX2 ya está en el canal de datos | ≤150 ms |
| 2 | Lista de respaldo Top 4 y vecinos | VS2 anunciada con el Formato D (§7.4b) | Sí, una captura de 1 ms por cada 2 canales | ~1-2 s |
| 3 | Banda completa: 19 capturas para los canales 14-51 | Repartida en varias VS2 | Sí | ~10-30 s |

- La baja frecuencia de los niveles 2 y 3 está justificada. Los primarios de TV son casi estáticos (`claudedocs/espectro_tv_digital_peru.md`), y la autorización legal viene de la base de datos con refresco de 24 h (Art. 17-18, `claudedocs/cumplimiento_normativo_tvws.md`). El sensado es una capa complementaria.
- Cada captura de los niveles 2 y 3 dura 1 ms a 18.432 MSPS (18 432 muestras) y se centra en el borde entre dos canales, así que la fuga DC cae en el hueco entre ellos.

Implementada como bloque GNU Radio **sin puertos de flujo** (`io_signature(0, 0, 0)`), solo con puertos de mensajes. Pide ráfagas a `RadioInterfaceSensado`, coordina con la Capa 4 cuándo hay una VS, calcula la PSD en el propio handler de mensaje y la publica por `psd_out` hacia la Capa 3.

- La entrada del modelo se calcula con `iq_a_entrada` de `IA/nucleo.py`: PSD de 384 puntos por Welch sobre toda la captura, en dB sobre el piso calibrado de RX2.
- Este cómputo no tiene deadline de símbolo, así que puede usar NumPy/SciPy sin afectar el flowgraph de datos.
- El mapa global de canales lo ensambla la Capa 3 (§8), cada canal con su propia antigüedad.

**Parámetros configurables:** período de VS1, períodos de los niveles 2 y 3, duración de captura, ganancia de RX2 y su piso calibrado.

#### Capa 3 — Clasificador CNN (`ChannelClassifier`) + mapa de ocupación (`SpectralOccupancyMap`)

Modelo CNN 1D v3 (07/12/2026) ejecutado vía ONNX Runtime. Recibe **una captura de 18.432 MHz** de una ventana de silencio (VS1 centrada en el canal activo, o VS2 centrada en el borde entre dos canales), como PSD de 384 puntos en dB sobre el piso de ruido calibrado. Da una salida por tramo de 192 kHz (ocupación y margen), y `ChannelClassifier` las agrupa en los canales que la captura ve. Así un mismo modelo sirve para las dos geometrías y para canales vistos a medias. `SpectralOccupancyMap` arma el mapa de los canales 14–51 con antigüedad y fuente (VS1/VS2) por canal; las lecturas parciales nunca liberan un canal. Se llama en forma síncrona desde la Capa 2. Detalle en §8 e `IA/README.md`.

**Parámetros configurables:** ruta del modelo ONNX, umbrales (libre 0.20, sospechoso 0.65, emergencia 0.95), piso calibrado de RX2.

#### Capa 4 — Decisión cognitiva (`CognitiveEngine`)
Implementa la política de selección de canal y el protocolo de salto. Genera y mantiene actualizada la **Lista de Respaldo Proactiva** (Top 4 canales más limpios según la CNN), que se transmite continuamente al Cliente vía Formato B (ver §7). Ante degradación abrupta, ejecuta el protocolo de **Targeted Rendezvous** (ver §7.4). Además programa las ventanas de silencio de la Capa 2 y decide la modulación y la potencia de ambos sentidos.

**Disparadores explícitos.** La CNN clasifica una PSD por vez y no predice degradación; los saltos los disparan estos eventos (`claudedocs/riesgos_arquitectura_transmision.md`, Problema 9):

| # | Evento | Acción |
|---|---|---|
| D1 | La CNN detecta un primario en el canal activo durante una VS1 | Formato A inmediato hacia el Top 1 |
| D2 | El promedio móvil (EWMA) del SNR medido del enlace (UL local, DL vía Formato C) cae | Primero bajar la modulación. Si ya está en BPSK 1/2 y sigue degradado ≥1 s, Formato A planificado |
| D3 | La base de datos o el RNF (Art. 18, al menos cada 24 h) retira el canal activo | Formato A planificado |
| D4 | Caída abrupta: sin preámbulo durante N ciclos fuera de una VS | Targeted Rendezvous |

**Parámetros configurables:** política de selección (`lowest_free` | `max_margin` | `least_used`), tamaño de la lista de respaldo (1–4), tiempo de pre-anuncio, número de confirmaciones CRC, umbrales de SNR y de histéresis, períodos de las ventanas de silencio, timeout de rendezvous.

#### Capa 5 — Control in-band (`InbandControlLayer`)
Implementa la señalización bidireccional in-band (DL y UL, cada uno dentro de su propio slot TDD — ver §3.1) mediante 4 formatos de mensaje de 32 bits sobre las subportadoras OFDM #254, #255 y #257 (BPSK, 3 bits/símbolo, un mensaje por slot en los símbolos n = 1..11). **Formato A** (DL): Salto Inmediato. **Formato B** (DL): Actualización de Respaldo Proactiva con canal, modulación recomendada, flag de potencia y flag de silencio. **Formato C** (UL): ACK del Cliente con métricas RSSI/SNR. **Formato D** (DL): silencio programado para sensar, o ajuste de modulación y potencia del UL. Ver §7 para la especificación completa y el protocolo de contingencia Targeted Rendezvous.

Separa explícitamente la ruta de decisión (asíncrona, por mensajes) de la ruta de inyección/extracción de bits (síncrona, por símbolo OFDM, con el deadline real de ~104 µs):

- **TX (`InbandControlTX`)**: existe en **ambos nodos** (Gateway: A, B y D; Cliente: C). Bloque de flujo con puerto de mensajes de entrada `orden_control`, por el que el `CognitiveEngine` (Gateway) o la lógica de métricas (Cliente) publica la orden con sus campos. El handler la entrega a `PlanificadorControl`, que elige la palabra de cada slot por prioridad (A > D0 > D1 > B; §7.5). La palabra solo cambia en el borde de slot, nunca a mitad de un mensaje. En cada símbolo, `work()` únicamente escribe los 3 bits que tocan en #254/#255/#257 — el CRC y el empaquetado nunca ocurren dentro de `work()`. Implementación: `SDR/inband_control.py`.
- **RX (`InbandControlRX`)**: existe en **ambos nodos** (el Cliente decodifica A, B y D; el Gateway, C). Recibe por streaming los vectores ya ecualizados y el índice de símbolo dentro del slot (lo da la detección del preámbulo). Acumula los bits de n = 1..11 y prueba el CRC-16 **una sola vez por slot**; publica por el puerto `control_recibido` la palabra completa con sus campos decodificados. `ConfirmadorControl` exige 2 decodificaciones coherentes antes de actuar sobre A, B y D (§7.6).

El **ejecutor del salto** (retuning real de `RadioInterfaceDatos` al llegar `t_hop`, o la actualización de la lista de respaldo del Formato B) se suscribe al puerto `control_recibido` y programa la reconfiguración por temporizador — es un componente explícito de esta capa, no queda implícito entre la decisión (Capa 4) y la radio (Capa 1).

**Parámetros configurables:** índices de subportadoras de control, esquema de modulación del campo de control, número de repeticiones del pre-anuncio, tamaño de la lista de respaldo.

#### Capa 6 — Interfaz de monitoreo (`MonitoringDashboard`)
Dashboard en tiempo real que muestra el estado completo del sistema cognitivo. Implementado como interfaz Qt integrada en GNU Radio con opción de servidor WebSocket para monitoreo remoto (relevante para acceso desde laptop externa al nodo Cliente).

**Paneles:** espectrograma de la banda TVWS, mapa de ocupación de canales con confianza CNN, canal activo y próximo canal anunciado, historial de saltos, métricas en tiempo real (throughput DL/UL, SNR, BER, margen de enlace), estado del clasificador (última inferencia, tiempo de inferencia, accuracy acumulada).

---

## 3. Arquitectura del Sistema de Validación

El bloque cognitivo se valida sobre un enlace punto a punto real, en **half-duplex por TDD (software, sin switch RF)** (§3.1):

```
[Comunidad rural — 4 km]                   [Localidad con fibra]
  Usuarios locales
       │
  [AP WiFi local]
       │
  Orange Pi 5 (16GB)  ←──── OFDM TVWS ────→  Mini PC Core Ultra 5
  + bladeRF 2.0 micro xA4                       + bladeRF 2.0 micro xA4
  Nodo CLIENTE                                 Nodo GATEWAY
  (demodula, ejecuta)                          (CNN + decisión cognitiva)
       │                                              │
  LPDA TX + LPDA RX                            LPDA TX + LPDA RX + discone
  (TDD por software, 2 antenas)                (TDD por software, 2 antenas + sensado)
  LNA (NF≤1dB)                                LNA (NF≤1dB) + PA 2W
                                                      │
                                               Router fibra óptica
                                                      │
                                                  Internet
```

**Principio de operación:** El bloque cognitivo corre íntegramente en el Gateway. El Cliente solo ejecuta las órdenes de salto recibidas vía el campo de control in-band, sin lógica cognitiva propia.

### 3.1 Arquitectura half-duplex por TDD software (decisión 26/07/2026)

El full-duplex real (DL y UL simultáneos con antenas dedicadas) se descartó: requiere ~90-110 dB de aislamiento TX→RX y la separación de antenas da ~30-50 dB. Se adoptó **TDD por software**: el mismo hardware de 2 antenas dedicadas por nodo, sin switch ni filtro, con DL y UL alternando en el tiempo y el TX propio apagado digitalmente en el slot de recepción. Análisis y alternativas descartadas (SIC, FDD con filtro): `claudedocs/riesgos_arquitectura_transmision.md`, Problema 1.

- 4 antenas LPDA (2 por nodo: TX y RX), más la discone de sensado en el Gateway.
- **Trama:** slot de 20 símbolos OFDM por dirección (~2.08 ms), duty cycle **50/50** DL/UL, ganancia manual (AGC deshabilitado) durante los slots. Guarda de diseño de 25-70 µs (settling del bias del PA + ~13 µs de propagación a 4 km); con la guarda pesimista, el ciclo dura ~4.31 ms y la eficiencia de slot es ~96.7 %. Detalle en `claudedocs/arquitectura_enlace_datos.md` §2.
- **Regla "UL solo tras DL".** El Cliente transmite en un slot UL solo si recibió el slot DL inmediatamente anterior. Así el Gateway crea ventanas de silencio para sensar con solo omitir un DL (`claudedocs/arquitectura_enlace_datos.md` §2.5).
- **Riesgo del front-end propio.** Sin conmutador, los RX de cada nodo siguen conectados a sus antenas mientras transmite el PA del mismo nodo. Hacen falta ≥ ~52 dB de aislamiento entre antenas para no superar el máximo de +2.5 dBm del AD9361; hay que medir el acoplamiento antes de conectar antenas con el PA activo (`claudedocs/riesgos_arquitectura_transmision.md`, Problema 6b; montaje en `claudedocs/estructura_fisica_instalacion.md` §2.1).
- El margen de enlace de §9.1 no depende del duplexado: es el margen de una dirección a la vez.
- Pendiente de medir antes de Fase 4: el aislamiento real con el TX apagado y el settling del bias del PA. La guarda de 25-70 µs es un rango de diseño, no una medición.

### 3.2 Planos de comunicación

| Plano | Medio | Dirección | Implementación |
|---|---|---|---|
| **Datos** | OFDM 6 MHz, 470–698 MHz | DL y UL (TDD por software, no simultáneo — ver §3.1) | GNU Radio, bladeRF 2.0 micro xA4 TX1/RX1 en ambos nodos |
| **Control** | Subportadoras OFDM #254–257 | Bidireccional (DL + UL, dentro de sus respectivos slots TDD) | In-Band: 4 formatos (Salto, Respaldo Proactivo, ACK Uplink, Silencio/Ajuste UL) + Targeted Rendezvous, ~1.15 ms de transmisión por mensaje |
| **Sensado** | bladeRF RX2 (antena discone) | Gateway escucha espectro | Puerto RX dedicado, pero con el mismo LO y la misma tasa que RX1. Sensa solo en ventanas de silencio (§2.2, Capa 2) |

> **Nota:** El control cognitivo opera íntegramente in-band. No se utiliza canal de control fuera de banda. La contingencia ante degradación abrupta se resuelve mediante el protocolo de Targeted Rendezvous (ver §7.4).

### 3.3 Banda de operación

- **TVWS UHF:** 470–698 MHz (plan de atribución peruano)
- **Canales disponibles:** 38 canales de 6 MHz (14-51)
- **Frecuencia de referencia para cálculos:** 600 MHz
- **RX2 sensado:** por niveles en ventanas de silencio: canal activo cada ≤150 ms, Top 4 cada ~1-2 s y banda completa cada ~10-30 s (§2.2, Capa 2)

---

## 4. Hardware por Nodo

> **Fuente de las características de cada equipo: `SPECS EQUIPOS/`** (un archivo por equipo, con la hoja técnica real). Esta sección es la lista de equipos y la cadena lógica; los `#` son filas de `PRESUPUESTO COMPLETO.xlsx`. El montaje físico (orden en el mástil, conectores por tramo) está en `claudedocs/estructura_fisica_instalacion.md`, que también explica por qué no hay GDT (enlace de validación de ~3 h).

### 4.1 Nodo Gateway

| Componente | Modelo (`SPECS EQUIPOS/`) | Función |
|---|---|---|
| SDR | bladeRF 2.0 micro xA4, AD9361 (`SDR_ENLACE`, #11, x2: 1 por nodo) | TX datos DL (TX1) + RX uplink (RX1) + RX sensado (RX2). Los dos RX comparten LO y tasa |
| PC | Mini PC, spec genérica de licitación (`COMPUTADORA_GATEWAY`, #14) | GNU Radio + inferencia ONNX. §10 asume un Intel Core Ultra 5 225, a confirmar contra la unidad entregada |
| PA | "OEM 2W 1-900MHz", clase A, P1dB >32 dBm (`PA.md`, #15, x2: 1 por nodo) | Amplificar TX. **⚠ Entrada máxima +3 dBm, menor que el TX máximo del bladeRF (+6 dBm): bajar la ganancia TX por software antes de conectarlo** (`claudedocs/requisitos_pa_lna.md` §3.4) |
| LNA RX | Nooelec LaNA, NF 0.9 dB, +20 dB (`LNA.md`, #4, x2: RX1 de cada nodo) | En la boca de la antena, alimentado por el bias-tee del bladeRF |
| LNA sensado | Nooelec LaNA ("Gastos de subvención" #4, x1, solo Gateway) | En la boca de la discone |
| Antenas TX y RX | LPDA PCB WA5VJB 400-1000 MHz, 5 dBi a 500 MHz (`ANTENA_DIRECCIONAL`, #10, x4: 2 por nodo) | TX downlink y RX uplink, dedicadas |
| Antena sensado | Discone Tram 1411, SO-239 (`ANTENA_OMNIDIRECCIONAL`, #12, x1, solo Gateway) | Entrada de RX2. En el punto más alto del mástil, ≥2 m sobre la antena TX (Problema 6b). **⚠ Su abrazadera (≤35 mm) no calza en el mástil real (60/48 mm): necesita reductor** |

**Cadena RF TX Gateway (downlink):**
```
bladeRF TX1 — ganancia TX reducida por software (NO al máximo +6 dBm: el
  PA solo tolera +3 dBm de entrada, ver nota de la tabla)
  → RG-316 pigtail (SMA-M↔SMA-M)
  → PA "OEM 2W 1-900MHz" (P1dB real 32 dBm, backoff 7.5 dB → salida
    promedio +24.5 dBm, clase A)
  → LMR-400 (conectores a confirmar — todo lo demás en esta cadena es
    SMA; longitud según instalación real, no fija, ver
    claudedocs/estructura_fisica_instalacion.md)
  → LPDA TX 5 dBi (SMA)
  → EIRP: ~+28.8 dBm (LINK_BUDGET/)
```

**Cadena RF RX Gateway (uplink):**
```
LPDA RX 5 dBi (SMA)
  → jumper corto (antena→LNA, pérdida ≈0 dB, ambos conectores SMA)
  → LNA Nooelec LaNA (NF 0.9 dB, +20 dB) — atornillado directo a la
    antena, en el tope del mástil, alimentado por bias-tee del propio
    bladeRF (circuito integrado en el puerto RX del SDR — sin inyector
    de hardware adicional, ver claudedocs/estructura_fisica_instalacion.md §6.1)
  → LMR-400 (longitud según instalación real, baja el mástil)
  → RG-316 pigtail (SMA-M↔SMA-H)
  → bladeRF RX1
  → NF sistema total: ~0.94 dB (se cumple porque el LNA va ANTES del
    tramo largo de cable, no después — ver claudedocs/estructura_fisica_instalacion.md §3.2)
```

**Cadena RF RX2 (sensado espectral — cadena de antena propia, pero mismo LO y tasa que RX1; ver `SPECS EQUIPOS/SDR_ENLACE`):**
```
Discone Tram 1411 (SO-239)
  → adaptador SO-239↔SMA (todo lo demás en la cadena es SMA)
  → LNA de sensado — en el tope del mástil, junto a la discone, bias-tee
  → LMR-400 (longitud según instalación real)
  → bladeRF RX2 (mismo LO y tasa que RX1, 18.432 MSPS)
  → Sensado por niveles en ventanas de silencio (§2.2, Capa 2) → CNN
```

### 4.2 Nodo Cliente

| Componente | Modelo (`SPECS EQUIPOS/`) | Función |
|---|---|---|
| SDR | bladeRF 2.0 micro xA4, igual que el Gateway | RX datos DL + TX uplink, alternados por TDD (§3.1) |
| SBC | Orange Pi 5, 16 GB RAM, RK3588 (ARM64) | GNU Radio RX/TX, scripts de prueba, monitoreo remoto |
| PA TX | "OEM 2W 1-900MHz", igual que el Gateway (misma advertencia de entrada máxima) | Enlace UL simétrico al DL (§9.1) |
| LNA RX | Nooelec LaNA, igual que el Gateway | En la boca de la antena, bias-tee del bladeRF |
| Antenas RX y TX | LPDA WA5VJB, igual que el Gateway | Dedicadas |
| Gabinete | IP65, 300×250×150 mm (#13, x2 comprados; destino del segundo en `claudedocs/estructura_fisica_instalacion.md` §7) | Aloja bladeRF, PA y Orange Pi 5 |

> **Alimentación del Cliente — sin resolver:** el presupuesto no tiene
> ningún ítem de panel solar, batería o controlador de carga, pese a que
> el sitio no tiene red eléctrica confiable. Ver
> `claudedocs/estructura_fisica_instalacion.md` §6.2 — bloqueante para F4
> si no se resuelve antes.

**Consideraciones para el SDR del Cliente:**
- DC offset / LO leakage del AD9361: calibrar con `bladerf_set_correction()` / `libbladeRF` antes de cada sesión, igual que en el Gateway.
- IQ imbalance: bloque IQ Corrector en GNU Radio.
- Mismo VCTCXO ±1 ppm que el Gateway; se mantiene la guarda de 10 ms en los saltos de canal.
- GNU Radio en ARM64: `gr-bladeRF`/`libbladeRF` se compilan desde fuente para el RK3588.

---

## 5. Parámetros OFDM del Canal de Datos

### 5.1 Configuración de la trama

| Parámetro | Valor | Justificación |
|---|---|---|
| Ancho de canal | 6 MHz | Canal TVWS estándar peruano |
| Tasa de muestreo OFDM | **6.144 MSPS** | Deja la señal dentro del canal (`claudedocs/riesgos_arquitectura_transmision.md`, Problema 7) |
| Separación entre subportadoras | 12 kHz | 6.144 MHz / 512 |
| Ancho ocupado | **5.532 MHz** (índices 26–486, 461 bins) | Deja 0.234 MHz de guarda a cada borde del canal; similar a la meseta ISDB-Tb (5.572 MHz) |
| Tasa de interfaz con el AD9361 | 18.432 MSPS (×3), interpolación y filtro de canal en el host | Contención espectral (Art. 10) y la misma tasa que necesita el sensado (§2.2). La emisión fuera de canal sigue sin medir |
| Subportadoras totales (FFT) | 512 puntos | Resolución frecuencial adecuada |
| Subportadoras de datos | 399 (offset 0, peor caso) / 400 (offsets 1-7) | Resto son guardas y pilotos — ver §5.2 |
| Subportadoras piloto | 57-58 según offset (comb escalonado, stride 8) | Estimación de canal + corrección CFO — ver §5.2 |
| Subportadoras de guarda | 51 (26 abajo, índices 0–25; 25 arriba, 487–511) | Ocupado simétrico: ±230 subportadoras alrededor del DC (#256) |
| Subportadoras de control | 3 útiles (#254, #255, #257) a +3 dB; #256 = DC, nulo | Campo de control in-band (Formatos A-D, §7) |
| Prefijo cíclico (CP) | 1/4 de la parte útil: 128 muestras = **20.83 µs** | Protección contra multipath; holgado para un enlace LOS de 4 km. Se mantiene: un CP de 1/8 ganaría ~11 % de tasa, pero cambia el símbolo y el slot (oportunidad a evaluar con el retardo medido en campo) |
| Duración símbolo OFDM | **104.17 µs** (CP + FFT) | 640 muestras a 6.144 MSPS |
| Modulaciones soportadas | BPSK / QPSK / 16-QAM | Selección adaptativa por el SNR medido del enlace (`claudedocs/arquitectura_enlace_datos.md` §4.1) |
| Tasa de código FEC | Convolucional CCSDS K=7, 1/2 o 3/4 por perforado | LDPC descartado (`claudedocs/riesgos_arquitectura_transmision.md`, Problema 3) |

### 5.2 Distribución del vector IFFT (512 puntos)

```
Índice   0–25:   Banda de guarda inferior (26 sub → 0+0j)
Índice  26–253:  Datos + pilotos dispersos (~228 sub)
Índice 254–257:  Campo de control in-band (ver §7), BPSK a ±√2 (+3 dB)
                   #254 → bit 0 del símbolo de control (−24 kHz)
                   #255 → bit 1 del símbolo de control (−12 kHz)
                   #256 → DC (0 Hz): NULO (fuga del LO del AD9361, ambos nodos)
                   #257 → bit 2 del símbolo de control (+12 kHz)
Índice 258–486:  Datos + pilotos dispersos (~229 sub)
Índice 487–511:  Banda de guarda superior (25 sub → 0+0j)
```

**Convención de índices (corregida 10/12/2026):** el vector se arma
centrado y se pasa por `np.fft.ifftshift`, así que el índice **256** es
el DC. Hasta esa fecha los docs decían que el DC era el #255 y el bit 1
viajaba sobre la fuga del LO (`claudedocs/riesgos_arquitectura_transmision.md`,
Problema 2). La imagen IQ del transmisor y del receptor refleja cada
subportadora alrededor del DC: #255↔#257 y #254↔#258. El bit 1 y el bit 2
se interfieren entre sí a través de la imagen (por eso el +3 dB, y la
referencia de n = 12..19 de §5.4).

**Patrón de subportadoras piloto:** comb-type
escalonado (staggered), stride 8, igual que LTE — el subconjunto de
pilotos rota símbolo a símbolo para cubrir toda la grilla de frecuencia
en un ciclo de 8 símbolos sin overhead adicional de pilotos fijos.

- **Pool lógico** (todo lo que no es guarda ni control, índices FFT
  `26–253` ∪ `258–486`): 457 posiciones.
- **Fórmula:** `offset = (n − 1) % 8` para el símbolo n = 1..19 del slot
  (se reinicia en cada slot; el preámbulo n = 0 no lleva pilotos de
  peine). Las posiciones piloto de ese símbolo son `pool[offset::8]` (el
  resto del pool, ese símbolo, son datos).
- **Ejemplo concreto — offset 0** (58 pilotos, el peor caso): primeros
  cinco índices FFT `26, 34, 42, 50, 58`; últimos tres `470, 478, 486`.
  Datos ese símbolo: 399. Offsets 1-7 dan 57 pilotos / 400 datos cada
  uno. La suma de pilotos de los 8 offsets es 457 — cobertura exacta del
  pool en un ciclo de 8 símbolos, sin solape ni huecos.
- **Valores piloto:** BPSK fijo (+1.0/−1.0), alternando según la
  *posición del piloto dentro del símbolo* (el primero es +1.0, el
  segundo −1.0, etc.) — no según el índice FFT absoluto. Determinista,
  hardcodeado igual en ambos nodos (enlace simétrico, mismo firmware),
  sin negociación en tiempo de ejecución.
- **Irregularidad aceptada (no es bug):** el espaciado del peine se
  ensancha de 8 a 12 subportadoras justo alrededor del hueco de control
  (#254-257), porque el peine ignora ese hueco al calcular las
  posiciones.
- Para el listado exhaustivo de índices por offset (los 457×8 valores),
  la fuente de verdad es el código:
  `TRANSMISION/pruebas/fase2_integracion_por_pares/prueba10_ofdm_tx/ofdm_symbol.py`,
  variables `PILOTOS_POR_OFFSET` / `DATOS_IDX_POR_OFFSET` — no se
  duplica aquí. Detalle de por qué se decidió este patrón (y qué se
  descartó) en `claudedocs/riesgos_arquitectura_transmision.md`,
  Problema 4.

### 5.3 Throughput por modo

La tabla completa (bruto, neto, TDD y estimado operativo con preámbulo,
cabecera PHY y ventanas de silencio descontados) y sus supuestos viven en
`claudedocs/arquitectura_enlace_datos.md` §7.1. Resumen por dirección:

| Modulación | Tasa FEC | Neto (sin TDD) | Con TDD 50/50 | **Estimado operativo** |
|---|---|---|---|---|
| BPSK | 1/2 | 1.92 Mbps | 0.93 Mbps | **~0.81 Mbps** |
| BPSK | 3/4 | 2.88 Mbps | 1.39 Mbps | **~1.21 Mbps** |
| QPSK | 1/2 | 3.84 Mbps | 1.86 Mbps | **~1.61 Mbps** |
| QPSK | 3/4 | 5.76 Mbps | 2.79 Mbps | **~2.42 Mbps** |
| 16-QAM | 1/2 | 7.68 Mbps | 3.72 Mbps | **~3.23 Mbps** |
| 16-QAM | 3/4 | 11.52 Mbps | 5.57 Mbps | **~4.84 Mbps** |

> Neto = 399.875 subportadoras de datos × bits por símbolo × tasa FEC /
> 104.17 µs. Columna TDD = neto × 0.484 (slot / ciclo, con guarda pesimista
> de 70 µs). Con el margen de §9.1, 16-QAM es viable en ambas direcciones;
> el límite es el duty cycle, no el margen de enlace.

### 5.4 Estructura del slot (cerrada 10/12/2026)

Cada slot (DL o UL) tiene 20 símbolos, n = 0..19. Implementación de
referencia y pruebas: `TRANSMISION/pruebas/fase3_loopback_completo/prueba16_trama_slot/`.

| n | Contenido |
|---|---|
| 0 | **Preámbulo Schmidl-Cox:** BPSK pseudoaleatorio (PRBS-9) en las subportadoras pares de 26..486 (sin el DC), ×√2; impares en 0. Da dos mitades idénticas en el tiempo: detección, temporización y CFO fraccional (el RX resta la media del buffer y prueba varios máximos de la métrica, así un preámbulo propio más fuerte no tapa al esperado). **Secuencia distinta para DL y UL**, para que un nodo no se sincronice con su propio preámbulo (importa en el banco full-duplex) |
| 1 | **Cabecera PHY**, BPSK 1/2: `Mod` 2 b, `Tasa` 1 b, `N_frames` 3 b (0-4 frames MAC; 0 = slot solo de control, para que el Gateway envíe A/D sin tráfico), 4 largos de 12 b (bytes; 0 si no se usa), 2 b reservados = 56 b + CRC-16 = 9 bytes. Codificada con el CCSDS K=7 (208 bits) y repetida cíclicamente sobre las 399 subportadoras de datos (191 bits con 2 copias, 17 con 1); el RX promedia las copias. El RX descarta una cabecera con CRC válido pero incoherente (Mod 3, largo 0 en un frame usado, frames que no caben) |
| 2..19 | **Datos:** frames MAC enteros, cada uno con su FEC, en la modulación y tasa que declara la cabecera (18 símbolos: 7198 bits codificados por slot) |
| 1..11 | **Control in-band** (en #254/#255/#257, a la par de lo anterior): mensaje de 32 bits + 1 de relleno |
| 12..19 | **Referencia de control:** bits conocidos (1, 1, 1), para ecualizar las subportadoras de control |

- **Pilotos:** peine de §5.2 en n = 1..19, offset (n − 1) % 8.
- **Ecualización:** LS en los pilotos de cada símbolo, interpolación
  lineal en frecuencia (parte real e imaginaria). En n = 12..19 se suman
  como pilotos las 3 subportadoras de control. El CFO fraccional se
  corrige con el preámbulo antes de la FFT.
- **Umbral de fragmentación:** 18 símbolos es exactamente la zona de
  datos, no un margen (`claudedocs/arquitectura_enlace_datos.md` §2.4).

---

## 6. Canal de Datos — TX/RX Downlink y Uplink

### 6.1 Flujo TX Downlink (Gateway → Cliente)

```
[Internet / datos usuario]
    ↓
[MAC] Empaquetado: seq_num | frag_flags | mod_scheme | CRC (fragmenta si no cabe en n = 2..19)
    ↓
[FEC] Convolucional CCSDS K=7 (tasa 1/2, o 3/4 por perforado)
    ↓
[MOD] Mapeador: bits → símbolos I+jQ según BPSK/QPSK/16-QAM
    ↓
[PHY] Slot de 20 símbolos: preámbulo DL + cabecera PHY + datos (§5.4)
    ↓
[OFDM] Carrier Allocator 512 sub (pilotos + control #254/#255/#257) → IFFT → CP 128 muestras
    ↓
[SDR] bladeRF DAC 12 bits → up-convert canal TVWS activo
    ↓
[RF]  PA 2W real (backoff 7.5 dB) → LMR-400 (longitud según instalación,
      sin GDT — ver §4.1) → LPDA TX (dedicada)
    ↓
[AIRE] EIRP ~+28.8 dBm | PRx Cliente ≈ −66.2 dBm a 4 km (LOS)
```

### 6.2 Flujo RX Downlink (en el Cliente)

```
[LPDA RX → LNA → LMR-400 → bladeRF Cliente ADC 12 bits]
    ↓
[SYNC] Schmidl-Cox sobre el preámbulo DL: detecta el inicio del slot, estima el CFO
    ↓
[CORR] DC offset (herramienta de calibración del fabricante) + IQ Corrector (GNU Radio)
    ↓
[FFT]  512 puntos → 512 símbolos complejos en frecuencia
    ↓
[EQ]   Ecualización por canal usando pilotos como referencia
    ↓
[PHY] Cabecera PHY (n = 1): modulación, tasa y largos de los frames
    ↓
[CTRL] Extrae #254, #255, #257 en n = 1..11 → CRC-16 una vez por slot → Formatos A, B o D → confirmación doble (§7.6)
    ↓
[DEMOD] Demapeo constelación → Viterbi → paquetes IP
    ↓
[APP]  Orange Pi 5 → AP WiFi → usuario final
```

### 6.3 Flujo TX Uplink (Cliente → Gateway, en su slot TDD — ver §3.1)

```
[Orange Pi 5 / datos usuario hacia Internet]
    ↓
[MAC + FEC + modulación adaptativa BPSK/QPSK/16-QAM]
    ↓
[OFDM] Slot con preámbulo UL + cabecera PHY → IFFT 512 + CP 128 (incluye campo de control in-band Formato C: ACK + RSSI + SNR)
    ↓
[SDR] bladeRF 2.0 micro xA4 Cliente, ganancia TX reducida → PA 2W (backoff 7.5 dB)
    ↓
[RF]  LMR-400 (longitud según instalación, sin GDT — ver §4.1) → LPDA TX (dedicada)
    ↓
[AIRE] EIRP ~+28.8 dBm | PRx Gateway ≈ −66.2 dBm a 4 km (LOS)
```

### 6.4 Flujo RX Uplink (en el Gateway)

```
[LPDA RX → LNA → LMR-400 → bladeRF Gateway RX1]
    ↓
[SYNC + FFT + EQ] — misma cadena que el Cliente en DL
    ↓
[DEMOD] Demapeo BPSK/QPSK/16-QAM (adaptativo) → Viterbi → paquetes IP → router fibra → Internet
```

> **TDD por software (§3.1):** TX1 y RX1 del bladeRF usan antenas LPDA dedicadas pero **no transmiten/reciben datos simultáneamente** — alternan por slot (DL/UL). RX2 (sensado) tiene su propia discone, pero comparte con RX1 el oscilador local y la tasa de muestreo. No es un canal independiente: sensa solo en las ventanas de silencio que crea el propio esquema TDD (§2.2, Capa 2).

---

## 7. Canal de Control In-Band

El sistema opera control bidireccional **íntegramente in-band**, embebido en las subportadoras OFDM #254, #255 y #257 (BPSK a +3 dB; el #256 es el DC y queda nulo, §5.2). No requiere hardware adicional ni canal fuera de banda. Capacidad: **3 bits por símbolo OFDM**.

Los mensajes de control son de **32 bits (4 bytes)**: **un mensaje por slot**, en los símbolos n = 1..11 (33 bits, el último es relleno 0), con referencia conocida en n = 12..19 (§5.4). El receptor sabe dónde empieza el mensaje porque detectó el preámbulo; no hay búsqueda deslizante. **Orden de bits:** MSB primero. Se transmite primero el CRC-16 (bits 31-16) y después el payload (bits 15-0); `Flag_Type` son los bits 1-0 del payload, así que llegan al final. Los campos de las tablas siguientes se listan desde el bit 0 del payload. Se definen cuatro formatos según el tipo de instrucción, identificados por los 2 bits de `Flag_Type`: 00 = A, 01 = B, 10 = C, 11 = D.

### 7.1 Formato A — Salto Inmediato (Gateway → Cliente)

Se usa cuando el `CognitiveEngine` decide un salto planificado: primario detectado en el canal activo durante una ventana de silencio (D1), degradación medida del SNR del enlace que ya no se resuelve bajando la modulación (D2), o retiro del canal por la base de datos (D3). Ver §2.2, Capa 4.

| Campo | Bits | Descripción |
|---|---|---|
| `Flag_Type` | 2 | `00` — Identifica este formato |
| `next_ch` | 6 | ID del canal TVWS destino: canal − 14 (0–37 para los canales 14–51) |
| `t_hop` | 8 | Tiempo hasta el salto, en ciclos TDD de ~4.307 ms (0–255, máx. ~1.1 s) |
| **CRC-16** | 16 | Detección de errores (checksum de bits 0–15) |
| **Total** | **32** | |

> Implementación: `InbandPacketBuilder.build_format_a_canal(canal, t_hop_ciclos)` en `SDR/inband_control.py`.

### 7.2 Formato B — Actualización de Respaldo Proactiva (Gateway → Cliente)

Se transmite **continuamente** durante el periodo de enlace estable (horas/días). El Gateway actualiza al Cliente con los mejores canales de respaldo, uno a la vez, incluyendo instrucciones precisas de comportamiento al aterrizar.

| Campo | Bits | Descripción |
|---|---|---|
| `Flag_Type` | 2 | `01` — Identifica este formato |
| `Rank_ID` | 2 | Posición en la lista de respaldo (0 a 3) |
| `Channel_ID` | 6 | Canal TVWS asignado a esa posición, con la misma convención que `next_ch` (canal − 14) |
| `Mod_Scheme` | 2 | Modulación recomendada al llegar (`00`=BPSK, `01`=QPSK, `10`=16QAM, `11`=reservado) |
| `Power_Flag` | 1 | `1`= Reducir ganancia TX si canal adyacente a TV activo (mitigación OOBE) |
| `Quiet_Flag` | 1 | `1`= El primer ciclo en el canal nuevo es una VS1 (~4.3 ms de silencio de ambos nodos) para que la CNN re-confirme el canal |
| `Reservado` | 2 | Bits reservados para expansión futura |
| **CRC-16** | 16 | Detección de errores (checksum de bits 0–15) |
| **Total** | **32** | |

> **Nota sobre `Power_Flag`:** la reducción de potencia se aplica sobre la ganancia TX del SDR por software, antes del PA.

### 7.3 Formato C — ACK y Métricas Uplink (Cliente → Gateway)

El Cliente usa sus subportadoras in-band en el uplink para confirmar comandos y reportar la salud del enlace.

| Campo | Bits | Descripción |
|---|---|---|
| `Flag_Type` | 2 | `10` — Identifica este formato |
| `ACK_Type` | 2 | `00`=Respaldo recibido, `01`=Salto completado, `10`=Heartbeat, `11`=Reservado |
| `Rank_ACK` | 2 | Posición de respaldo que se confirma (si aplica) |
| `RSSI_rx` | 5 | Nivel de señal recibida referido al conector de antena: código k = −115 + 3k dBm (0 → ≤−115 dBm, 31 → ≥−22 dBm) |
| `SNR_rx` | 5 | SNR post-ecualización del último slot DL: código k = −3 + 1.5k dB (0 → ≤−3 dB, 31 → ≥43.5 dB) |
| **CRC-16** | 16 | Detección de errores (checksum de bits 0–15) |
| **Total** | **32** | |

> Por qué este mapeo: `claudedocs/riesgos_arquitectura_transmision.md`, Problema 8.
>
> - Los códigos 0 y 31 son valores censurados (≤ o ≥), no lecturas
>   exactas.
> - **SNR:** sobre los pilotos del slot, dejando uno afuera: cada piloto
>   se ecualiza con el canal interpolado de sus 4 vecinos (sin usar su
>   propio valor) y SNR = 1.944 / mean(|ŷ_p − p|²), donde 1.944 corrige
>   el ruido de la interpolación. Con la ecualización LS, que pasa por los
>   pilotos, el error en el propio piloto sería 0. Usa ~930 de los ~1090
>   pilotos del slot. Implementación: `snr_pilotos_db` en la Prueba 16.
>   El Gateway mide el SNR del UL localmente.
> - **RSSI:** necesita calibrar la ganancia RX en banco con una señal de
>   nivel conocido.

### 7.4 Protocolo de Targeted Rendezvous (contingencia ante caída abrupta)

El sistema reemplaza el enfoque de "canal refugio fijo" por un mecanismo dinámico de **Targeted Rendezvous**, que explota la asimetría Gateway inteligente / Cliente ciego para minimizar el tiempo de reconexión.

**Durante el periodo estable:** El Gateway transmite continuamente mensajes Formato B, manteniendo en el Cliente una lista actualizada de los mejores canales de respaldo (Top 4), ordenados por calidad según la CNN.

**Cuando el enlace colapsa abruptamente:**

1. **Gateway (inteligente):**
   - Detecta la caída (ausencia de ACKs Formato C en el uplink).
   - Consulta la lista Top 4 compartida con el Cliente.
   - Consulta en el mapa de ocupación cuáles de esos canales siguen libres.
   - Salta al primer canal disponible de la lista y emite balizas de sincronización OFDM (preámbulo Schmidl-Cox repetido).

2. **Cliente (ciego):**
   - Al expirar su timeout de recepción, inicia la secuencia de contingencia. El timeout es de N ≥ 12 ciclos TDD (~52 ms) sin slot DL, sin contar las ventanas de silencio anunciadas con el Formato D. Debe ser más largo que una VS1 (~4.3 ms), que el Cliente no distingue de un slot perdido.
   - **No barre los 38 canales al azar.** Salta exclusivamente siguiendo el orden de la lista de respaldo pre-acordada.
   - Se detiene ~20 ms en cada canal, buscando el preámbulo del Gateway.
   - Al encontrar la baliza, configura los parámetros asociados (modulación, potencia) y el enlace se restaura.

**Time-to-Rendezvous (TTR):** Con una lista de 4 canales y 20 ms por canal, el peor caso es **80 ms**, más los ~52 ms del timeout de detección: ~132 ms en total. Sigue siendo tolerable para TCP/IP.

> **Arranque en frío** (sin lista Top 4 todavía): si hace falta un canal de encuentro de última instancia, conviene 470 MHz, que a 4 km tiene ~3.4 dB menos pérdida de trayecto que 698 MHz (`LINK_BUDGET/core.py::fspl_db`).

### 7.4b Formato D — Silencio programado / Ajuste de enlace UL (Gateway → Cliente)

Usa el único valor libre de `Flag_Type` (11). Para no agotarlo, reserva 2
bits de subtipo. Existe por dos hallazgos de la reformulación:

- El sensado necesita ventanas de silencio largas (VS2) que el Cliente no
  debe confundir con una caída del enlace (Problema 6).
- El UL no tenía forma de recibir una orden de modulación ni de potencia
  (Problema 9; Art. 11, control de potencia).

Ambos análisis están en `claudedocs/riesgos_arquitectura_transmision.md`.

**Subtipo 00 — Silencio programado (VS2):**

| Campo | Bits | Descripción |
|---|---|---|
| `Flag_Type` | 2 | `11` |
| `Subtipo` | 2 | `00` |
| `Inicio` | 5 | Ciclos TDD hasta que empieza el silencio (0–31, ≤ ~134 ms) |
| `Duración` | 7 | Ciclos TDD de silencio (1–127, ≤ ~547 ms) |
| **CRC-16** | 16 | |

El Cliente no transmite durante la ventana y no cuenta esos ciclos para su
timeout de rendezvous. Igual que el Formato A, se repite durante el
pre-anuncio para tolerar pérdidas.

**Subtipo 01 — Ajuste de enlace UL:**

| Campo | Bits | Descripción |
|---|---|---|
| `Flag_Type` | 2 | `11` |
| `Subtipo` | 2 | `01` |
| `Mod_Scheme` | 2 | Modulación UL: `00`=BPSK, `01`=QPSK, `10`=16QAM, `11`=reservado |
| `Tasa_FEC` | 1 | `0` = 1/2, `1` = 3/4 |
| `Atenuación_TX` | 5 | Atenuación de la ganancia TX del Cliente respecto de su punto nominal, en pasos de 1 dB (0–31 dB) |
| `Reservado` | 4 | |
| **CRC-16** | 16 | |

Los subtipos 10 y 11 quedan reservados.

### 7.5 Bloques GNU Radio y construcción de paquetes

Implementación: `SDR/inband_control.py` (constructores de los Formatos A-D, CRC-16, decodificador alineado al slot, `ConfirmadorControl`, `PlanificadorControl` e inserción/extracción de bits por símbolo), con pruebas en `SDR/test_inband_control.py`. Los bloques GNU Radio que envuelven estas piezas no están implementados. El patrón de wiring está descrito en §2.2, Capa 5: el armado del paquete y el CRC ocurren en el handler del mensaje (asíncrono), y `work()` solo inserta o extrae los 3 bits por símbolo OFDM.

**Planificador del Gateway (DL).** Elige la palabra de cada slot antes de n = 1:

- Prioridad: **A** (salto) > **D0** (silencio programado) > **D1** (ajuste UL) > **B** (respaldo).
- **A** se repite en 20 slots seguidos, con `t_hop` descontado en cada uno (21 ciclos por defecto).
- **D0** se repite en cada slot hasta el inicio de la ventana; **D1**, 4 veces.
- **B** se envía cuando no hay otra cosa, rotando los rangos 0-3.
- **Exclusiones:** no se programa un D0 con un salto en curso (se rechaza, no se descarta en silencio); un salto nuevo cancela el D0 pendiente y lo devuelve, y no pisa otro salto en curso salvo que se pida explícitamente.
- El Cliente envía **C** en cada slot UL.

### 7.6 Robustez del campo de control

- **Pérdida:** con PER del 10 % y 20 repeticiones, P(no recibir ninguna) = 0.1²⁰ ≈ 10⁻²⁰. Con la confirmación doble, falla si llegan menos de 2: ≈ 2·10⁻¹⁸.
- **Falsos positivos:** el CRC-16 deja pasar ~2⁻¹⁶ de las palabras aleatorias. Con la ventana deslizante anterior eso daba una aceptación falsa cada ~65 000 símbolos de ruido (~7 s). Ahora:
  - se prueba una sola vez por slot y solo tras detectar el preámbulo de la dirección esperada;
  - A, B y D necesitan **2 decodificaciones coherentes en ciclos distintos**: mismo contenido y, para A y D0, el mismo ciclo absoluto del evento (ciclo de recepción + `t_hop`/`Inicio`, tolerancia ±1). Un B nuevo de un rango reemplaza al anterior y un D1 al D1 anterior, así un cambio X → Y → X se aplica completo;
  - C pasa directo, porque solo informa métricas.
- Una orden de salto falsa necesita dos aceptaciones falsas coherentes dentro de la vida de una observación (64 ciclos).
- Costo: el pre-anuncio ocupa 20 slots DL; la evacuación queda dentro del objetivo de <300 ms (`claudedocs/arquitectura_enlace_datos.md` §2.5).
- **Full-duplex de banco:** el preámbulo distinto por dirección y la confirmación evitan que un nodo decodifique su propio control fugado. Se mide en MT-21 (`claudedocs/protocolo_mediciones.md`).

---

## 8. Modelo de IA — CNN de Sensado Espectral

### 8.1 Arquitectura (v3)

> Detalle de arquitectura, decisiones y métricas en `IA/README.md`, que es el doc canónico del módulo.

| Parámetro | Valor |
|---|---|
| Captura | 18.432 MHz. VS2: 1 ms, 19 posiciones centradas en los bordes 476 + 12k MHz (canales 14–51). VS1: ~4.17 ms, LO en el centro del canal activo |
| Entrada | PSD de 384 puntos (48 kHz/punto, 125 puntos por canal) por Welch sobre toda la captura, en dB sobre el piso de ruido calibrado |
| Salida | Por tramo de 192 kHz (96 tramos): logit de ocupación y margen en dB. `ChannelClassifier` los agrupa por canal con un máximo suave (log-media-exp), excluyendo la zona DC y las guardas |
| Margen | −10·log10(1 + potencia sobre el piso en el canal): 0 = limpio. Solo ordena candidatos; la modulación se elige por el SNR medido del enlace (§2.2, Capa 4) |
| Parámetros / ONNX | ~143 000 / ~28 KB |
| Entrenamiento | PyTorch en CPU; dataset sintético a nivel I/Q (`IA/generar_dataset_sintetico.py`) |

**Por qué salida por tramos:** el modelo no sabe de canales. La misma red sirve para VS1 y VS2, para canales vistos a medias y para cualquier cambio de tasa, y se entrena con etiquetas por canal (las del RNF) porque la pérdida se aplica después de agrupar.

**Por qué escala absoluta:** normalizar por percentiles pierde la referencia de ruido cuando los dos canales de una captura están ocupados (toda la captura queda alta y se parece a ruido). Por eso se resta un piso medido una vez por ganancia, con una carga de 50 Ω y la ganancia de RX2 fija.

### 8.2 Interfaz del clasificador

```python
clf = ChannelClassifier("modelos_v3/spectral_sense.onnx")
r = clf.classify_captura(iq, f_centro_mhz=572.0, piso_db=piso)   # VS2, canales 30-31
# r["canales"][30] -> {prob_ocupado, margen_db, fraccion, decide, estado}
mapa.actualizar(r, timestamp=time.time(), fuente="VS2")
mapa.mapa_actual()   # canales 14-51 con antigüedad y fuente; libres_por_indice;
                     # sin_lectura; evidencia_parcial (vecinos vistos a medias)
```

`libres_por_indice` no viene preordenado: el ranking (`lowest_free`/`max_margin`/`least_used`) es responsabilidad de `CognitiveEngine`.

### 8.3 Dataset

El dataset de entrenamiento real debe capturarse con el bladeRF a 18.432 MSPS, con la misma ganancia fija y el piso calibrado de campo. El RTL-SDR (2.4 MHz, 8 bits) ya no produce el formato del modelo; queda para QA de ocupación contra el RNF (`IA/herramientas/`, formato v2 de legado). Mientras no haya capturas reales, el modelo se entrena con el generador sintético I/Q.

### 8.4 KPIs del modelo (objetivos conservadores)

| Métrica | Objetivo | Condición |
|---|---|---|
| Tasa de falsos negativos (libre→ocupado) | <5% | Asimetría regulatoria: interferir a un primario es la falla inaceptable, no la conservadora |
| Umbral operativo de campo | 0.20 (no 0.5) | Mismo razonamiento de costo asimétrico; 0.5 se usa solo para evaluar calidad del modelo en entrenamiento |
| Tiempo de inferencia por captura | <2 ms | Core Ultra 5 225, ONNX Runtime CPU — deja amplio margen sobre la VS1 de cada 150 ms |
| Tamaño ONNX | <500 KB | El modelo v3 ocupa ~28 KB |
| Tiempo de evacuación de canal E2E | <300 ms | Campo real (sensado + CNN + control in-band + guarda). Estimado: ~250 ms (VS1 cada 150 ms + pre-anuncio de 20 slots + guarda, `claudedocs/arquitectura_enlace_datos.md` §2.5) |

### 8.5 Resultados de validación

Las cifras vigentes (Pd vs SNR contra dos detectores de energía, punto de operación de campo, NTSC sin entrenamiento) están en `IA/README.md`, §Métricas. Resumen: con Pfa = 5 %, la CNN detecta el 96 % de los ISDB-Tb sintéticos entre −8 y −4 dB de SNR, contra 16 % del detector de energía con piso calibrado. Son datos sintéticos: validan el diseño, no el desempeño en campo.

---

## 9. Link Budget y Parámetros de Rendimiento

### 9.1 Link budget

> **Fuente de verdad: `LINK_BUDGET/`.** Esta tabla es el snapshot para lectura rápida: si cambia un parámetro, se recalcula con la calculadora y se actualiza solo este bloque. Supuestos: PA "OEM 2W" con backoff 7.5 dB en ambos nodos, LPDA de 5 dBi, 4 km, LOS confirmado por estudio de sitio (05/09/2026), cables LMR-400, sin conmutador ni GDT.

| Parámetro | Downlink | Uplink |
|---|---|---|
| EIRP TX | +28.8 dBm (PA real, backoff 7.5 dB, sin GDT) | +28.8 dBm (PA real, backoff 7.5 dB, sin GDT) |
| FSPL (4 km, 600 MHz, LOS confirmado por estudio de sitio — sin término NLOS) | −100.0 dB | −100.0 dB |
| Ganancia antena RX | +5 dBi | +5 dBi |
| Potencia recibida estimada | ~−66.2 dBm | ~−66.2 dBm |
| NF receptor | ~0.94 dB | ~0.94 dB |
| Sensibilidad BPSK / QPSK / 16-QAM | −100.77 / −97.77 / −91.77 dBm | −100.77 / −97.77 / −91.77 dBm |
| **Margen BPSK / QPSK / 16-QAM** | **+34.5 / +31.5 / +25.5 dB** | **+34.5 / +31.5 / +25.5 dB** |

> **Backoff del PA de 7.5 dB** (dentro del rango 6-9 dB para linealidad OFDM, `claudedocs/requisitos_pa_lna.md` §3.1): deja ~+23.8 dBm conducidos a la antena, dentro del límite legal de densidad espectral (Art. 8) con ~6.1-6.6 dB de margen (`claudedocs/cumplimiento_normativo_tvws.md`, Problema 4).

### 9.2 Latencias del sistema

> Un paquete espera en promedio
> medio ciclo de trama (~2.15 ms) y, en el peor caso, un ciclo completo
> (~4.31 ms, con guarda pesimista de 70 µs) hasta su slot. La señalización
> in-band viaja dentro del slot de cada dirección (A, B y D en el DL; C en
> el UL), así que hereda esa espera. Detalle en
> `claudedocs/arquitectura_enlace_datos.md` §7.2.

| Componente | Valor | Origen |
|---|---|---|
| Propagación RF (4 km) | 0.013 ms | Física |
| Símbolo OFDM | 104.17 µs | 640 muestras / 6.144 MSPS (§5.1) |
| Slot TDD (20 símbolos) | ~2.08 ms | §3.1 |
| Ventana de guarda TDD (DL↔UL) | 25–70 µs | Settling bias PA + propagación 4 km — rango de diseño, no medido en banco (§3.1) |
| Inferencia CNN (ONNX) | <1 ms por captura | Medido en CPU de desarrollo (`IA/README.md`) |
| Señalización control in-band | 1 mensaje por slot (~1.25 ms: preámbulo + 11 símbolos) + hasta ~4.31 ms de espera de slot | Subportadoras #254, #255, #257 |
| Sensado del canal activo (VS1) | Cada ≤150 ms, ~4.3 ms de silencio | §2.2, Capa 2 |
| Sensado de la banda completa (VS2) | Cada ~10-30 s, repartido en varias ventanas | §2.2, Capa 2; depende de T_retune (sin medir) |
| Ventana de guarda en salto de canal | 10 ms | PLL lock + margen (retuning de frecuencia — distinto de la guarda TDD DL/UL) |
| **Latencia E2E datos** | **~2.2–4.3 ms (espera de slot TDD) + propagación + GNU Radio** | §3.1 |
| **Evacuación de canal** | **~250 ms estimado (objetivo <300 ms)** | VS1 + CNN + pre-anuncio del Formato A + guarda |

---

## 10. Configuración de Cómputo en Tiempo Real

El nodo Gateway usa un procesador Intel Core Ultra 5 225 con **arquitectura híbrida (P-cores + E-cores)**. GNU Radio requiere latencia consistente, por lo que el flowgraph debe anclarse explícitamente a los P-cores para evitar que el scheduler de Linux lo asigne a E-cores (más lentos), lo que causaría jitter o underruns en el flujo USB del bladeRF.

> **Sin confirmar:** `SPECS EQUIPOS/COMPUTADORA_GATEWAY` solo tiene la especificación genérica de licitación. Si la unidad entregada no tiene núcleos híbridos P-core/E-core, esta sección no aplica.

### 10.1 Identificación de núcleos

```bash
lscpu --extended
cat /sys/devices/cpu_core/cpus    # lista los P-cores
cat /sys/devices/cpu_atom/cpus    # lista los E-cores
```

### 10.2 Aislamiento de P-cores (GRUB)

```bash
# En /etc/default/grub, reservar P-cores (ej. núcleos 0-3) del scheduler general:
GRUB_CMDLINE_LINUX="isolcpus=0-3"
# Luego: sudo update-grub && reboot
```

### 10.3 Anclaje del flowgraph GNU Radio

```bash
# Forzar el flowgraph del Gateway a correr solo en los P-cores aislados:
taskset -c 0-3 python3 gateway_flowgraph.py
```

### 10.4 Control de interrupciones

```bash
# Desactivar irqbalance y enrutar IRQs lejos de los P-cores aislados
sudo systemctl disable irqbalance
# Enrutar IRQs del controlador USB a un núcleo no aislado (ej. núcleo 4)
```

> La inferencia CNN (ligera y periódica) y el resto del sistema operativo se ejecutan en los E-cores restantes, sin competir con el flowgraph en tiempo real. Esta configuración se documenta como parte del setup de Fase 2.

---

## 11. Cronograma Actualizado

> Cronograma reestructurado al 15/06/2026. F1 extendida 25 días por retraso en publicación RNP. F2/F3/F4 comprimidas para mantener cierre el 15/12/2026.

| Fase | Descripción | Inicio | Fin | Días | Responsable |
|---|---|---|---|---|---|
| **F1** ⚠ extendida | Recolección dataset + entrenamiento IA + compras HW | 18/05/2026 | 10/07/2026 | 53 | Franco R. Espinoza |
| **F2** comprimida | Integración SDR + capa MAC + bloque cognitivo | 10/07/2026 | 31/08/2026 | 52 | Victor M. Soto |
| **F3** comprimida | Enlace piloto urbano (azotea UNI) | 01/09/2026 | 20/10/2026 | 50 | Sandro G. Niño |
| **F4** comprimida | Despliegue rural 4 km + validación | 21/10/2026 | 02/12/2026 | 43 | Equipo completo |
| **F5** | Análisis + informe final | 03/12/2026 | 15/12/2026 | 13 | Equipo completo |

> **Alerta F5:** Solo 13 días para el cierre. La redacción del informe final debe iniciarse en paralelo desde F4.

---

## 12. Estado del Proyecto

El estado detallado por módulo se mantiene en la tabla de `CLAUDE.md` ("Estado actual del proyecto").

### ✅ Completado

- Arquitectura del bloque cognitivo (6 capas) y control in-band con 4 formatos + Targeted Rendezvous
- Especificación de hardware de ambos nodos con hojas técnicas reales (`SPECS EQUIPOS/`)
- Enlace TDD por software: framing, canal, modulación/FEC y punto de operación del PA (`claudedocs/arquitectura_enlace_datos.md`)
- Reformulación del 09/11/2026 por el LO compartido del AD9361: tasa OFDM de 6.144 MSPS, sensado en ventanas de silencio, Formato C remapeado, Formato D y disparadores explícitos
- Cadena MAC/FEC/MOD/OFDM validada en software, 16/16 pruebas, con la trama de slot completa (`TRANSMISION/pruebas/`)
- Modelo de IA v3 entrenado y evaluado sobre datos sintéticos (§8.5)

### 🔄 Pendiente inmediato

- Mediciones de banco con un bladeRF (Prueba 4a-0): T_retune, tasa compartida RX/TX, USB a ~55 Msps, emisión fuera de canal, y el piso de RX2 para la IA
- Llevar la trama de slot (preámbulo, cabecera PHY, control alineado; Prueba 16) a GNU Radio y a la cadena de las Pruebas 11-15
- Dataset real v3 con el bladeRF y validación del modelo sobre él
- Antes de conectar antenas con PA: medir el acoplamiento TX→RX (≥ ~52 dB)
- Consulta al MTC sobre la base de datos de geolocalización y la autorización experimental (`claudedocs/cumplimiento_normativo_tvws.md`)

### 📋 Pendiente por fase

- **F2:** Flowgraph GNU Radio completo, integración ONNX, afinidad de CPU, pruebas de banco
- **F3:** Enlace piloto en azotea UNI, medición de link budget real, validación de la CNN con primarios de TV
- **F4:** Despliegue rural a 4 km, validación end-to-end
- **F5:** Análisis de resultados, informe final, preparación de publicación

### Cambios respecto a la propuesta original

| # | Aspecto | Original | Actualizado |
|---|---|---|---|
| 1 | SDR Cliente | PlutoSDR (USB 2.0), luego LimeSDR Mini 2.0 | **bladeRF 2.0 micro xA4**, igual que el Gateway |
| 2 | Canal de control | LoRa SX1262 (915 MHz, fuera de banda) | Control in-band bidireccional (4 formatos) + Targeted Rendezvous |
| 3 | LNA Gateway | No contemplado | Añadido (NF≤1 dB), margen UL: +0.9→+3.7 dB |
| 4 | Antenas y duplexado | TDD con conmutador SPDT, luego full-duplex real | 4 LPDA dedicadas sin conmutador, con **TDD por software** (§3.1) |
| 5 | PC Cliente | Mini PC Intel N100 | Orange Pi 5 16 GB (hardware del equipo, ARM64) |
| 6 | PC Gateway | Mini PC Ryzen 9 8945HS | Mini PC Intel Core Ultra 5 225 (con config. de afinidad P-core) |
| 7 | Distancia de enlace | 15–20 km | 4 km (28/08/2026), LOS confirmado |
| 8 | Duración F2/F3/F4 | 61/60/47 días | 52/50/43 días (compresión por retraso F1) |

---

## 13. Software y Dependencias

### Nodo Gateway (Ubuntu 22.04 LTS, x86_64)

| Herramienta | Versión | Uso |
|---|---|---|
| GNU Radio | 3.10.x | Procesamiento de señal SDR |
| gr-bladeRF | última | Driver bladeRF 2.0 |
| ONNX Runtime | ≥1.16 | Inferencia CNN en campo |
| PyTorch | ≥2.0 | Entrenamiento CNN (CPU; no hace falta en el Gateway, que solo usa ONNX Runtime) |
| Python | ≥3.10 | Lógica cognitiva y control |
| util-linux (taskset) | sistema | Afinidad de CPU para tiempo real |

> El equipo Gateway viene con Ubuntu 25.04 preinstalado; se recomienda reinstalar Ubuntu 22.04 LTS para mantener compatibilidad con el stack GNU Radio validado.

### Nodo Cliente (Ubuntu 22.04 LTS, ARM64 — Orange Pi 5)

| Herramienta | Versión | Uso |
|---|---|---|
| GNU Radio | 3.10.x | Demodulación OFDM |
| gr-bladeRF | última (compilado desde fuente para ARM64) | Driver bladeRF 2.0 — mismo paquete que el Gateway |
| libbladeRF (`bladerf_set_correction()`) | última | Calibración DC offset e IQ, nativa del bladeRF |
| Python | ≥3.10 | Scripts de prueba y monitoreo |

### Herramientas de desarrollo

| Herramienta | Uso |
|---|---|
| PyTorch (CPU) | Entrenamiento CNN; el modelo v3 entrena en minutos sin GPU |
| GitHub (este repositorio) | Control de versiones y documentación |
| Overleaf | Informes técnicos en LaTeX |
| Notion | Gestión de tareas y wiki del equipo |

---

*Última actualización: diciembre de 2026 | Contacto: PI Galvez Legua, Mauricio Pedro — UNI FIEE-IITMC*

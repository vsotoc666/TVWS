# Protocolo de mediciones de hardware — parámetros para cerrar la arquitectura

> **Qué es:** el *cómo medir* cada parámetro de hardware que todavía falta
> para cerrar la arquitectura. Para cada medición dice qué parámetro se
> obtiene, qué decisión destraba, en qué configuración física debe estar
> cada tarjeta, cómo se configura, el procedimiento paso a paso, cómo se
> calcula el resultado y dónde se registra.
>
> **Qué no es:** no guarda resultados ni estado. Cada cifra medida se
> escribe en el doc canónico que indica la medición (campo "Registrar en"),
> según la tabla de `CLAUDE.md`. El estado de cada prueba de la Fase 4a vive
> en `TRANSMISION/pruebas/README.md`; la motivación de la Fase 4a, en
> `claudedocs/brief_pruebas_banco_cableado_fullduplex.md` §5.
>
> **Alcance actual:** solo el área de **transmisión** (§3-§6). Las áreas de
> sensado e IA (§7) se completan en otros chats.
>
> Creado: 10/12/2026. Ninguna medición de este doc se corrió todavía: no hay
> bladeRF disponible.

---

## 0. Cómo usar este documento (para un chat de Claude)

1. Buscar la medición por su ID (`MT-xx`) en el índice (§2).
2. Leer las reglas de seguridad (§1.1) y la configuración física que pide
   la medición (§1.3). **No conectar nada sin haber leído §1.1.**
3. Seguir el procedimiento. Si falta una herramienta (script, instrumento),
   decirlo y proponer cómo conseguirla; **no inventar cifras ni dar por
   medida una cifra estimada**.
4. Registrar el resultado **solo** en el doc indicado en "Registrar en", con
   fecha absoluta, configuración usada y número de repeticiones. Si el
   resultado cambia una decisión, actualizar también el doc de decisiones
   que se indica y la tabla de estado de `CLAUDE.md`.
5. Si el procedimiento resulta incorrecto al correrlo con hardware,
   corregir este documento (es el canónico del *cómo*), no crear otro.

Comandos: `bladeRF-cli` (CLI de Nuand), `libbladeRF` vía sus bindings de
Python (`import bladerf`) cuando hace falta temporización por timestamp, y
GNU Radio 3.10 + `gr-osmosdr` en `~/envs/SDR` para la cadena OFDM. **La
sintaxis de los comandos `bladeRF-cli` que aparecen aquí no está verificada
en hardware** (la misma salvedad que `IA/herramientas/formato_bladerf.py`):
confirmarla con `bladeRF-cli -e "help set"` antes de la primera corrida.

---

## 1. Reglas y configuraciones comunes

### 1.1 Seguridad (obligatorio en toda medición)

| Regla | Origen |
|---|---|
| Nunca conectar un TX a un RX con 0 dB de atenuación en línea. Armar la cascada de atenuadores **antes** de conectar el cable al puerto RX | `SPECS EQUIPOS/SDR_ENLACE` §"Potencia máxima de entrada RX"; `TRANSMISION/ESQUEMA_POR_CABLE/README.md` §5 |
| Entrada RX del AD9361: máximo +2.5 dBm pico | `SPECS EQUIPOS/SDR_ENLACE` |
| Objetivo práctico de trabajo: ≤ −20 dBm estimados en cualquier puerto RX (≥ 22 dB de margen bajo el máximo) | Criterio de este doc |
| Empezar cada corrida con la ganancia TX al mínimo y subir de a pasos | `ESQUEMA_POR_CABLE` §5 |
| **Bias-tee apagado** en todo puerto conectado por cable a otro puerto o a un atenuador. Solo se enciende en RX2 cuando lleva el LaNA | Precaución de este doc: el bias-tee pone 3.3 V DC en el conector (`SPECS EQUIPOS/SDR_ENLACE`) |
| Entrada del PA: −20 a +3 dBm. Nunca alimentar el PA con el bladeRF a ganancia máxima sin atenuador previo | `SPECS EQUIPOS/PA.md` |
| Entrada del LaNA: máximo 0 dBm | `SPECS EQUIPOS/LNA.md` |
| Kit de atenuadores Nooelec: 2 W máximo por pad. No poner un pad del kit directo a la salida del PA (pico +33 dBm = 2 W, al límite) | Kit: `PRESUPUESTO COMPLETO.xlsx` #12 vía brief §4.3; salida del PA: `SPECS EQUIPOS/PA.md` |
| Puertos que no se usan: terminados con carga de 50 Ω. Si no hay carga, anotarlo en la bitácora (un puerto abierto actúa como antena) | Prueba 4a-1, README §3.2 |

### 1.2 Configuración de tarjeta por defecto

Salvo que la medición diga otra cosa:

| Parámetro | Valor | Por qué |
|---|---|---|
| Tasa de muestreo | 18.432 MSPS en todo canal activo (TX y RX) | Tasa de interfaz fija (`claudedocs/arquitectura_enlace_datos.md` §2.5) |
| Ancho de banda RF analógico | 18 MHz | Mismo valor que el sensado (`IA/nucleo.py::BW_RF_RX2_HZ_DEFECTO`) |
| AGC | Apagado; ganancia manual fija | `arquitectura_enlace_datos.md` §2.2 |
| Formato de muestras | SC16 Q11 | El que escribe `bladeRF-cli` y lee `IA/herramientas/formato_bladerf.py` |
| Calibraciones DC/IQ | Las que libbladeRF hace por defecto. Anotar versión de libbladeRF y de FPGA (MT-01) | Cambian la fuga DC y el residuo de portadora |
| Frecuencias de prueba | Tres canales: **14** (centro 473 MHz), **33** (587 MHz) y **51** (695 MHz). Centro de canal = 473 + 6·(n − 14) MHz | Cubren los extremos y el centro de la banda TVWS (14-51, `CLAUDE.md`) |
| Descarte inicial | Descartar las primeras 8192 muestras de cada captura | Transitorio tras `rx start` (`IA/nucleo.py::DESCARTE_INICIAL_MUESTRAS`) |

Parámetros que se anotan **siempre** en la bitácora de cada corrida: fecha,
sitio, número de serie de la tarjeta (`bladeRF-cli -p`), host, versión de
libbladeRF/FPGA, frecuencia, tasa, BW, ganancias TX/RX, atenuación en línea
(pads usados), estado de cada puerto (conectado / 50 Ω / abierto),
temperatura ambiente aproximada.

### 1.3 Configuraciones físicas (referenciadas por cada medición)

**C0 — Solo host, sin RF.** Host (PC Gateway u Orange Pi 5) con o sin
bladeRF conectado por USB; ningún cable RF.

**C1 — Un bladeRF en loopback por cable.**

```
bladeRF (A)
  TX1 ──[cable SMA]──[atenuador N dB]──[cable SMA]──▶ RX1
  RX2 ── carga 50 Ω          TX2 ── carga 50 Ω
```

N ≥ 30 dB (con +6 dBm máximos de TX quedan ≤ −24 dBm en RX1). Bias-tee
apagado en los cuatro puertos.

**C2 — Un bladeRF sin cable cruzado (fuga intra-placa).**

```
bladeRF (A)
  TX1 ──[atenuador ≥ 20 dB]── carga 50 Ω     (el TX descarga en una carga, no abierto)
  RX1 ── carga 50 Ω
  RX2 ── carga 50 Ω
  TX2 ── carga 50 Ω
```

Lo único que llega a RX1/RX2 es el acoplamiento dentro de la placa.

**C3 — Dos bladeRF por cable (banco de `ESQUEMA_POR_CABLE`).**

```
Gateway (PC)                                  Cliente (Orange Pi 5)
  TX1 ──[20 dB: pad 20]─────────────────────▶ RX1
  RX1 ◀──[19 dB: pads 10+6+3]─────────────── TX1
  RX2 ── carga 50 Ω (o cadena de sensado, si la medición lo pide)
  TX2 ── carga 50 Ω                            RX2, TX2 ── carga 50 Ω
```

Reparto de pads y razón: `ESQUEMA_POR_CABLE` §6. La "distancia" se simula
bajando la ganancia TX, no con más atenuación.

**C4 — Banco con PA.**

```
bladeRF TX1 ──[pre-atenuador P dB]──▶ PA (12 V) ──[atenuador de potencia ≥ 30 dB, ≥ 5 W]──[pads del kit]──▶ RX1 (del mismo u otro bladeRF)
```

- **Pre-atenuador P por el peor caso:** con la potencia máxima del bladeRF
  (+6 dBm, `SPECS EQUIPOS/SDR_ENLACE`, sin confirmar en la banda), la
  entrada del PA debe quedar ≤ +3 dBm (`SPECS EQUIPOS/PA.md`) → P ≥ 3 dB;
  usar **P = 6 dB** (pad de 6 dB del kit) para tener margen. Así el PA
  nunca recibe más que su máximo, aunque el software falle.
- **Punto de arranque:** ganancia TX del bladeRF al **mínimo** (entrada del
  PA cerca de −20 dBm, el mínimo tolerado), y subir de a pasos. No
  arrancar cerca del punto de operación (entrada ≈ −5.5 dBm con la
  ganancia típica de 30 dB).
- Atenuación total después del PA ≥ 60 dB: con +33 dBm pico de salida
  quedan ≤ −27 dBm en el RX.
- **Reparto de pads con un solo kit** (1/2/3/6/10/20 dB): pre-atenuador =
  6 dB; después del atenuador de potencia, 20 + 10 = 30 dB. Repuesto:
  1 + 2 + 3 dB. Con un atenuador de potencia de 30 dB se llega a 60 dB.
- **Material que falta:** un atenuador de potencia de ≥ 5 W y ~30 dB como
  primera etapa. El kit Nooelec (2 W por pad) no sirve en esa posición
  (§1.1).

**C5 — Nodo de campo con antenas.** Mástil montado según
`claudedocs/estructura_fisica_instalacion.md`, LPDA TX y LPDA RX, discone en
el Gateway. Detalle en la medición correspondiente.

### 1.4 Método relativo de nivel (sin medidor de potencia)

El proyecto no tiene medidor de potencia ni analizador de espectro
(brief §6). Casi todas las mediciones se hacen **en relativo**, con el
método de la Prueba 4a-1:

1. **Captura de referencia:** el mismo TX, a la misma ganancia, por un
   camino de atenuación **conocida** (C1) → nivel de referencia en dBFS.
2. **Captura de medición:** mismo TX, misma ganancia TX, por el camino
   desconocido.
3. Resultado = atenuación conocida + (ganancia RX de medición − ganancia RX
   de referencia) − (nivel de medición − nivel de referencia).

Implementado en
`TRANSMISION/pruebas/fase4a_banco_cableado_fd/prueba4a1_aislamiento_intrachip/calcular_aislamiento.py`.
Requiere que la ganancia RX en dB sea exacta (o corregida por la tabla de
MT-05). Si una señal no aparece, se reporta una **cota inferior**, nunca un
valor puntual. Para tonos débiles, subir el largo del FFT antes que la
ganancia RX (README de 4a-1, §2).

---

## 2. Índice de mediciones de transmisión

"Bloquea" = qué decisión o implementación no se puede cerrar sin la cifra.
"Prueba" = sub-prueba del brief (§5) donde se ejecuta.

| ID | Parámetro | Config. | Prueba | Bloquea |
|---|---|---|---|---|
| **Bloque 0 — host** | | | | |
| MT-01 | Enlace USB 3 real y versiones de software/FPGA | C0 | 4a-0 | Todo lo demás (invalida mediciones si el enlace es USB 2) |
| MT-02 | Costo de CPU en el Orange Pi 5: Viterbi K=7 y re-muestreo ×3 | C0 | 4a-0 | Elección de FEC (Problema 3) y viabilidad de 18.432 MSPS en el Cliente |
| **Bloque A — un bladeRF** | | | | |
| MT-03 | ¿RX y TX comparten tasa de muestreo? | C1 | 4a-0 | Confirma la tasa de interfaz única (§2.5) |
| MT-04 | Pérdida de muestras por USB a 18.432 MSPS (2 RX + TX; RX1 + TX) | C1 | 4a-0 | VS2, carga USB del diseño |
| MT-05 | Linealidad de la ganancia TX y RX, y punto de saturación del RX | C1 | 4a-0 | Simular distancia con la ganancia TX; método relativo (§1.4); Formato D `Atenuación_TX` |
| MT-06 | Potencia TX absoluta del bladeRF en 470-698 MHz | C1 + instrumento | 4a-0 | Ataque seguro al PA; RSSI absoluto; Art. 10 en dBm |
| MT-07 | T_retune del LO de RX (normal y quick tune); RX1 y RX2 se mueven juntos | C1 | 4a-0 | Duración de la VS2 y período del nivel 3 de sensado |
| MT-08 | T_retune del LO de TX | C1 | 4a-0 | Guarda de salto de canal (10 ms) |
| MT-09 | Ancho espectral de la fuga DC en RX1 y residuo de portadora TX en el bin DC | C2 + C1 | 4a-0 | Subportadoras de control #254/255/257 junto al DC #256 (Problema 2) |
| MT-10 | Residuo con el TX "callado" y tiempos de habilitar/deshabilitar el TX | C1 | 4a-0 | Ventanas de silencio; aislamiento con TX apagado (Problema 1) |
| MT-11 | Aislamiento intra-placa TX1→RX1 | C2 + C1 | 4a-1 | Entrada al full-duplex (4a-4) |
| MT-12 | Aislamiento intra-placa TX1→RX2 | C2 + C1 | 4a-1 | Dato de hardware para el banco (no decide el sensado en campo, que va en ventanas de silencio) |
| MT-13 | Emisión fuera de canal y armónicos del bladeRF solo (×3 + filtro de canal) | C1 | 4a-0 | Art. 10 (parte del SDR) |
| MT-14 | Latencia de reacción RX→TX del host | C1 | 4a-0 | Alineación de slots TDD y regla "UL solo tras DL" (también por trama en full-duplex) |
| MT-15 | Transitorio de encendido/apagado de ráfaga TX (sin PA) | C1 | 4a-0 | Guarda TDD (parte del SDR) |
| **Bloque B — dos bladeRF por cable** | | | | |
| MT-16 | Offset de frecuencia (CFO) y de reloj (SFO) entre placas, y su deriva | C3 | 4a-3 | Sincronización y deriva de la trama TDD |
| MT-17 | Curvas BER/PER vs SNR por modulación y tasa FEC; validación del estimador de SNR | C3 | 4a-3 | Umbrales de modulación adaptativa (Problema 9); fragmentación |
| MT-18 | Calibración del RSSI del Formato C | C3 | 4a-3 | Campo `RSSI_rx` del Formato C |
| MT-19 | Re-sincronización tras una ventana de silencio y arranque en frío | C3 | 4a-3 / 4a-7 | Timeout del Cliente; costo real de VS1/VS2 |
| MT-20 | Guarda TDD alcanzable con TX temporizado | C3 | 4a-3 | Eficiencia TDD (§2.2-§2.3) |
| MT-21 | Degradación en full-duplex vs nivel relativo propio/remoto | C3 | 4a-4 | Criterio de aislamiento del banco; viabilidad del full-duplex |
| MT-22 | Calidad del TX (EVM) mientras el LO de RX se re-sintoniza | C3 | 4a-4 / 4a-7 | Si el DL puede seguir durante una VS2 |
| MT-23 | Tiempo total de salto de canal (Formato A) y pérdida de paquetes | C3 | 4a-5 | Guarda de salto; latencia de evacuación |
| MT-24 | Throughput sostenido por modo, TDD y full-duplex | C3 | 4a-8 | Métricas de `arquitectura_enlace_datos.md` §7 |
| **Bloque C — PA y campo** | | | | |
| MT-25 | Ganancia y compresión del PA en la banda | C4 | Fase 5 | Punto de operación (backoff 7.5 dB) |
| MT-26 | Asentamiento del PA en el encendido/apagado de ráfaga | C4 | Fase 5 | Guarda TDD (bloqueante, `arquitectura_enlace_datos.md` §8.1) |
| MT-27 | ACLR / recrecimiento espectral y armónicos del PA en el punto de operación | C4 | Fase 5 | Art. 10; `arquitectura_enlace_datos.md` §8.4 |
| MT-28 | Acoplamiento TX→RX entre antenas del mismo nodo | C5 | Campo | Conectar antenas con el PA activo (Problema 6b) |
| MT-29 | Margen de fading estadístico del enlace de 4 km | C5 | Campo | Reserva de ~10 dB (`arquitectura_enlace_datos.md` §6, §8.2) |

Orden sugerido: MT-01 → MT-05 → MT-03, MT-04 → MT-07 a MT-15 (cualquier
orden) → bloque B → bloque C. MT-05 va temprano porque el método relativo
(§1.4) depende de que la ganancia sea exacta.

---

## 3. Bloque 0 — host (C0)

### MT-01 — Enlace USB 3 real y versiones

- **Parámetro:** velocidad real del enlace USB de cada bladeRF; versiones
  de libbladeRF, firmware FX3 y FPGA.
- **Por qué:** un enlace USB 2 limita la tasa y falsea MT-04 y todo lo que
  transmite a 18.432 MSPS.
- **Configuración:** C0, con el bladeRF conectado a un puerto USB 3 del
  host, sin hub. Alimentación externa de 5 V si se va a usar el bias-tee
  (`SPECS EQUIPOS/SDR_ENLACE`).
- **Procedimiento (en cada host: PC Gateway y Orange Pi 5):**
  1. `lsusb -t` → la línea del bladeRF debe mostrar `5000M`.
  2. `bladeRF-cli -p` → número de serie.
  3. `bladeRF-cli -e "info; version"` → anotar versiones y velocidad USB
     que reporta.
  4. Orange Pi 5: confirmar además que `gr-osmosdr` abre el equipo
     (`SoapySDRUtil --find` y `SoapySDRUtil --probe="driver=bladerf"`).
- **Criterio:** `5000M` / SuperSpeed en ambos hosts. Si no, cambiar de
  puerto o cable antes de seguir.
- **Registrar en:** bitácora de la corrida y `TRANSMISION/ESQUEMA_POR_CABLE/README.md`
  §7 (checklist de USB 3 y de `gr-osmosdr` en ARM64).

### MT-02 — Costo de CPU en el Orange Pi 5

- **Parámetros:**
  - (a) Throughput de decodificación Viterbi K=7 (tasas 1/2 y 3/4), en
    Mbit/s por núcleo.
  - (b) % de CPU de interpolar ×3 (TX) y diezmar ×3 (RX) con el filtro de
    canal a 18.432 MSPS, de forma sostenida.
  - (c) % de CPU de la cadena completa TX+RX del Cliente (OFDM 6.144 MSPS +
    re-muestreo + FEC) a BPSK 1/2 y a 16-QAM 3/4.
- **Por qué:** el Cliente es el nodo débil. Si (a) no llega al throughput
  de 16-QAM 3/4 (~4.8 Mbps, `arquitectura_enlace_datos.md` §1), el techo de
  modulación queda limitado por CPU. Problema 3 y Problema 6 punto 5 de
  `riesgos_arquitectura_transmision.md`.
- **Configuración:** C0 (Orange Pi 5, sin bladeRF para (a) y (b); con
  bladeRF en C1 para (c)). Gobernador de CPU en `performance`; anotar
  temperatura del SoC al final.
- **Procedimiento:**
  1. (a) Correr `ccsds_fec.py`
     (`TRANSMISION/pruebas/fase1_unitarias/prueba05_fec_roundtrip/`)
     decodificando ≥ 10 MB de bits codificados con ruido; medir el tiempo
     de pared. Repetir con el perforado 3/4.
  2. (b) Flowgraph GNU Radio con fuente de ruido complejo a 6.144 MSPS →
     interpolador ×3 con el filtro de canal → sumidero nulo, 5 min; luego
     fuente a 18.432 MSPS → diezmador ×3 → sumidero nulo. Medir CPU con
     `top`/`pidstat -u 1`.
  3. (c) Cadena completa de la Prueba 15
     (`TRANSMISION/pruebas/fase3_loopback_completo/prueba15_throughput_sostenido/benchmark_throughput.py`)
     sobre el Orange Pi, 5 min por modo.
  4. Repetir (a)-(c) en la PC Gateway como referencia.
- **Cálculo:** Mbit/s decodificados por núcleo; % CPU medio y máximo; ¿hay
  pérdidas (`O`/`U` en consola de GNU Radio)?
- **Criterio:** (a) la tasa de bits **decodificados** (no la de payload neto)
  que exige el peor modo, con margen: ≥ 5.6 Mbit/s promedio en TDD y
  ≥ 11.5 Mbit/s en full-duplex (16-QAM 3/4 sin duty cycle); en un núcleo,
  para que el FEC no limite;
  (c) < 70 % de CPU total sostenido para dejar margen.
- **Registrar en:** `claudedocs/riesgos_arquitectura_transmision.md`,
  Problema 3 y Problema 6 ("Qué falta medir", punto 5);
  `claudedocs/arquitectura_enlace_datos.md` §8.3.

---

## 4. Bloque A — un solo bladeRF (Prueba 4a-0 / 4a-1)

### MT-03 — ¿RX y TX comparten tasa de muestreo?

- **Parámetro:** si el AD9361 del bladeRF obliga a RX y TX a la misma tasa
  (BBPLL único); comportamiento cuando se piden tasas distintas.
- **Por qué:** está solo reportado en el foro de Nuand
  (`SPECS EQUIPOS/SDR_ENLACE`). El diseño ya fija 18.432 MSPS en todo para
  no depender de esto, pero hay que confirmarlo para cerrar la decisión.
- **Configuración:** C1, N = 40 dB, canal 33.
- **Procedimiento:**
  1. `bladeRF-cli -e "set samplerate rx 18432000; set samplerate tx 18432000; print samplerate"`.
  2. Cambiar solo TX: `set samplerate tx 6144000; print samplerate` → ¿cambió
     también la de RX?
  3. Cambiar solo RX: `set samplerate rx 30720000; print samplerate`.
  4. Prueba funcional: transmitir un tono de +1 MHz a una tasa TX y
     capturar con RX configurado a otra tasa. Si la tasa es compartida, el
     tono aparece en otra frecuencia aparente (factor tasa_real/tasa_pedida).
- **Criterio:** documentar uno de dos resultados: "compartida" (cambiar una
  cambia la otra, o el tono se desplaza) o "independiente". **Ojo:** el
  AD9361 puede dar tasas RX y TX distintas con decimación distinta sobre el
  mismo BBPLL, así que "independiente" no descarta un BBPLL compartido.
  Registrar también lo que reporta libbladeRF (`print samplerate` y, si
  existe, el estado del BBPLL).
- **Registrar en:** `SPECS EQUIPOS/SDR_ENLACE`, tabla de restricciones,
  fila "Tasa de muestreo" (cambiar la confianza a "medido").

### MT-04 — Pérdida de muestras por USB a 18.432 MSPS

- **Parámetro:** número de overruns (RX) / underruns (TX) y huecos de
  timestamp en 10 min de streaming continuo, por host.
- **Por qué:** el diseño supone ~55 Msps en el Gateway (2 RX + TX) y ~37 Msps
  en el Cliente (RX1 + TX) sin pérdidas (`SPECS EQUIPOS/SDR_ENLACE`).
- **Configuración:** C1, N = 40 dB, canal 33. En el Gateway, RX2 con carga
  50 Ω pero **activo** (stream habilitado).
- **Procedimiento:**
  1. Script con `libbladeRF` (interfaz síncrona con metadatos):
     - Gateway: RX en modo MIMO 2 canales (RX1+RX2) + TX1, todos a
       18.432 MSPS, buffers de 8192 muestras, 16 buffers, 8 transferencias.
     - Orange Pi 5: RX1 + TX1.
     - TX: un OFDM pregrabado en bucle.
     - RX: leer con metadatos; contar `BLADERF_META_STATUS_OVERRUN` y
       saltos de timestamp distintos al tamaño del bloque. Para TX, contar
       `BLADERF_META_STATUS_UNDERRUN`.
  2. Correr 10 min por host. Repetir con la carga de CPU de MT-02(c) en
     paralelo (la cadena real).
  3. Repetir el caso del Gateway con GNU Radio (`osmosdr source/sink`) y
     contar `O`/`U` impresas.
- **Criterio:** 0 pérdidas en 10 min. Si hay pérdidas, probar buffers más
  grandes y anotar la configuración que las elimina.
- **Registrar en:** `SPECS EQUIPOS/SDR_ENLACE`, fila "Ancho de banda USB
  3.0" (cifra real por host y configuración de buffers).

### MT-05 — Linealidad de la ganancia TX y RX; saturación del RX

- **Parámetros:**
  - (a) Nivel recibido (dBFS) vs ganancia TX pedida, en todo el rango de TX
    (`SPECS EQUIPOS/SDR_ENLACE`: −23.5 a 66 dB), en pasos de 1 dB. Error
    respecto de una recta de pendiente 1.
  - (b) Lo mismo para la ganancia RX (todo el rango que reporte
    `bladeRF-cli -e "print gain rx1"`).
  - (c) Nivel de entrada (relativo) en el que el RX comprime 1 dB, para las
    ganancias RX de trabajo, **separado** de la compresión del TX.
- **Por qué:**
  - El banco simula la distancia bajando la ganancia TX hasta ~45 dB
    (`ESQUEMA_POR_CABLE` §6.1).
  - El método relativo (§1.4) resta ganancias.
  - El Formato D subtipo 01 manda `Atenuación_TX` en pasos de 1 dB.

  Si la ganancia no es lineal, todo eso arrastra el error.
- **Configuración:** C1. Para (a) y (b): N = 40 dB. Para (c): N = 30 dB (el
  mínimo seguro). Canales 14, 33 y 51.
- **Procedimiento:**
  1. TX: tono complejo a +1 MHz del LO (evita la fuga DC), amplitud 0.5 FS.
  2. (a) Barrer la ganancia TX de mínimo a máximo, paso 1 dB; en cada paso
     esperar 50 ms, capturar 100 000 muestras y medir el pico del tono
     (Welch, n_fft ≥ 4096). Los ~90 dB del rango TX superan el rango
     dinámico del RX: hacer el barrido **por tramos solapados** de
     ~30 dB, cambiando la ganancia RX entre tramos y empalmando por los
     puntos comunes. Cerca de la ganancia TX máxima, la que comprime puede
     ser la cadena TX: en el último tramo, si el pico deja de crecer,
     repetir con N mayor (si con más atenuación sigue sin crecer, es el
     TX).
  3. (b) TX a ganancia fija media. Barrer la ganancia RX igual.
  4. (c) Compresión del RX **con el TX en zona lineal** (ganancia TX fija,
     del tramo lineal de (a)): variar el nivel de entrada **cambiando los
     pads** del atenuador (40 → 30 dB) o barrer la ganancia RX con entrada
     fija, hasta que el pico deje de crecer 1 dB por dB o aparezcan
     armónicos > −40 dBc. **No pasar de −20 dBm estimados en RX1**
     (§1.1).
  5. Repetir en los tres canales.
- **Cálculo:** tabla ganancia pedida → dB reales (pendiente local y error
  acumulado). El dato de salida es la tabla de corrección, que usan MT-11,
  MT-12, MT-18 y el banco C3.
- **Criterio:** error < ±0.5 dB en el rango de trabajo; si no, usar la
  tabla de corrección.
- **Registrar en:** `SPECS EQUIPOS/SDR_ENLACE` (rango y linealidad
  medidos); la tabla completa como archivo de datos junto al código de la
  medición en `TRANSMISION/pruebas/fase4a_banco_cableado_fd/`.

### MT-06 — Potencia TX absoluta del bladeRF en la banda

- **Parámetro:** potencia de salida en TX1 (dBm) vs ganancia TX, en los
  canales 14, 33 y 51.
- **Por qué:**
  - La cifra actual (+6 dBm a 66 dB) viene del foro de Nuand y sin
    frecuencia (`SPECS EQUIPOS/SDR_ENLACE`).
  - Hace falta para no pasar los +3 dBm de entrada del PA.
  - También para el RSSI absoluto (MT-18) y para expresar MT-13/MT-27 en
    dBm/100 kHz (Art. 10).
- **Configuración:** **requiere un instrumento calibrado** (medidor de
  potencia o analizador de espectro), que el proyecto no tiene. Pedirlo
  prestado (laboratorio de la UNI). TX1 → atenuador de 20 dB → instrumento.
- **Procedimiento:** tono CW a +1 MHz, amplitud 0.5 FS; barrer la ganancia
  TX en pasos de 5 dB; anotar dBm (sumar los 20 dB del atenuador).
  Repetir con la señal OFDM real para tener la potencia media con el PAPR
  real.
- **Si no hay instrumento:** dejar MT-06 pendiente y usar la cota del foro
  (+6 dBm) como peor caso en todos los cálculos de seguridad. No reportar
  cifras absolutas derivadas.
- **Registrar en:** `SPECS EQUIPOS/SDR_ENLACE` (primera sección, línea de
  potencia TX).

### MT-07 — T_retune del LO de RX

- **Parámetros:**
  - (a) Tiempo desde la orden de re-sintonía hasta que la señal es usable,
    con sintonía normal y con quick tune.
  - (b) Si RX1 y RX2 cambian juntos.
  - (c) Dependencia del tamaño del salto: 6 MHz (adyacente), ~50 MHz,
    222 MHz (canal 14 ↔ 51).
- **Por qué:** fija la duración de cada VS2
  (`n_capturas × (T_retune + 1 ms) + T_retune`) y cada cuánto se refresca la
  banda completa (`arquitectura_enlace_datos.md` §2.5, §8.9).
- **Configuración:** C1, N = 40 dB. RX2 activo (captura MIMO RX1+RX2) con
  carga 50 Ω; para (b), mover el cable de RX1 a RX2.
- **Procedimiento:**
  1. **Fuente fija:** TX1 transmite en continuo un tono a +1 MHz del centro
     del canal destino f_B. El LO de TX no se toca durante la medición.
  2. El RX empieza sintonizado en f_A. **Ojo con el salto de 6 MHz:** antes
     de la re-sintonía, el tono ya cae dentro de la captura de
     18.432 MSPS (a +7 MHz). Por eso el tono se mide siempre con un
     **filtro de banda angosta** (p. ej. 50 kHz) centrado en la frecuencia
     esperada tras el salto (+1 MHz en banda base). Con
     `libbladeRF` (Python), streaming RX continuo con timestamps; programar
     `bladerf_schedule_retune(dev, canal_RX1, T0, f_B, quick_tune)` con un
     timestamp T0 conocido. Después, volver a f_A y repetir.
  3. Quick tune: antes, sintonizar una vez cada frecuencia y guardar
     `bladerf_get_quick_tune()`; luego programar los saltos con ese
     perfil.
  4. En la captura, buscar desde T0 el primer instante en que:
     - la potencia del tono en ventanas de 10 µs queda dentro de ±0.5 dB
       de su valor final, y
     - la fase del tono deja de derivar (para usos coherentes).
  5. ≥ 100 saltos por combinación (normal/quick × 3 tamaños de salto ×
     sentido; para el sentido contrario, intercambiar f_A y f_B y mover
     el tono de TX).
  6. (b) Con el cable en RX2, programar la re-sintonía **sobre el canal
     RX1**: si el tono aparece en RX2 en el mismo timestamp, queda
     confirmado que comparten LO y con qué retardo.
- **Cálculo:** T_retune = (muestra de asentamiento − muestra de T0) /
  18.432 MSPS. Reportar mediana, percentil 99 y máximo.
- **Criterio:** no hay umbral de aprobación; la cifra entra en la fórmula
  de la VS2. Referencia del diseño: el cálculo de ~0.6 % del tiempo supone
  ≈ 1 ms.
- **Registrar en:** `SPECS EQUIPOS/SDR_ENLACE`, fila "Tiempo de re-sintonía
  del LO"; actualizar las cifras derivadas en
  `claudedocs/arquitectura_enlace_datos.md` §2.5 (duración y costo de VS2).

### MT-08 — T_retune del LO de TX

- **Parámetro:** tiempo desde la orden de re-sintonía del TX hasta que la
  señal transmitida está en la nueva frecuencia y estable.
- **Por qué:** junto con MT-07 da el tiempo físico de un salto de canal
  (Formato A). El diseño reserva 10 ms de guarda de salto
  (`arquitectura_enlace_datos.md` §2.5).
- **Configuración:** C1, N = 40 dB.
- **Procedimiento:**
  1. RX fijo en el canal destino f_B, streaming continuo con timestamps.
  2. TX transmite un tono a +1 MHz de f_A y, con `bladerf_schedule_retune`
     sobre el canal TX, salta a f_B en T0. Medir con un filtro de banda
     angosta en +1 MHz de banda base (en el salto de 6 MHz el tono previo
     aparece a −5 MHz dentro de la captura).
  2b. Reportar aparte los saltos de > 100 MHz (14 ↔ 51): el AD9361 puede
     correr calibraciones adicionales y tardar más.
  3. Medir en la captura RX cuándo aparece el tono estable (±0.5 dB, fase
     sin deriva).
  4. ≥ 100 saltos, normal y quick tune, salto adyacente y salto 14 ↔ 51.
- **Cálculo y registro:** como MT-07. **Registrar en:**
  `SPECS EQUIPOS/SDR_ENLACE` (agregar fila "re-sintonía del LO de TX").

### MT-09 — Ancho espectral de la fuga DC en RX1

- **Parámetro:** cuántas subportadoras OFDM (bins de 12 kHz) alrededor del
  centro quedan > 3 dB sobre el piso, con y sin la corrección DC de
  libbladeRF, a las ganancias RX de trabajo.
- **Por qué:** el control in-band usa #254, #255 y #257 (−24, −12 y
  +12 kHz) y deja nulo el #256, que es el DC (corregido 10/12/2026). El
  datasheet da la potencia de la fuga pero no su ancho
  (`riesgos_arquitectura_transmision.md`, Problema 2).
- **Mapeo índice → frecuencia:** índice k → (k − 256) × 12 kHz
  (`np.fft.ifftshift` sobre el vector centrado de 512, en
  `TRANSMISION/pruebas/fase2_integracion_por_pares/prueba10_ofdm_tx/ofdm_symbol.py`).
- **Configuración:** dos partes.
  - **(a) Fuga del LO de RX:** C2, con el módulo TX **deshabilitado**
    (`bladerf_enable_module(TX, false)`), RX1 con carga 50 Ω.
  - **(b) Fuga de portadora del TX remoto** (la dominante en el bin DC del
    enlace: −50 dBc a 0 dB de atenuación y −32 dBc a 40 dB, `SPECS
    EQUIPOS/SDR_ENLACE`): C1 con N = 40 dB (o C3, TX del otro nodo),
    TX transmitiendo OFDM, a 3 ganancias TX (alta, media, baja). Cae en
    el DC desplazada por el CFO entre placas (MT-16).

  Canales 14, 33 y 51.
- **Procedimiento:**
  1. RX1 a 18.432 MSPS; diezmar ×3 a 6.144 MSPS con el mismo filtro que la
     cadena RX real.
  2. Capturar 1 s; PSD de Welch con FFT de 512 (= resolución de 12 kHz de
     las subportadoras) y también 8192 (detalle fino).
  3. Repetir a 3 ganancias RX (baja, media, la de trabajo) y, si
     libbladeRF lo permite, con la corrección DC deshabilitada.
  4. Repetir 5 veces separadas por 1 min (deriva térmica).
- **Cálculo:** piso = mediana de los bins de ±1 a ±2 MHz; contar bins
  contiguos al centro con PSD > piso + 3 dB. Reportar también el nivel en
  #254, #255 y #257 respecto del piso.
- **Criterio:** si #254, #255 o #257 quedan > 3 dB sobre el piso (en (a)) o
  el residuo de portadora degrada su decisión BPSK (en (b)), se aplica el
  plan B del Problema 2 (mover el control lejos del DC).
- **Registrar en:** `claudedocs/riesgos_arquitectura_transmision.md`,
  Problema 2; `SPECS EQUIPOS/SDR_ENLACE` §"Impairments RF" (ancho medido).

### MT-10 — Residuo con el TX "callado" y tiempos de conmutación

- **Parámetros:**
  - (a) Nivel recibido en RX1, relativo al TX activo, en tres estados del
    TX:
    1. transmitiendo OFDM;
    2. streaming de ceros a ganancia TX mínima;
    3. módulo TX deshabilitado (`bladerf_enable_module(TX, false)`).
  - (b) Frecuencia del residuo (¿tono en el LO de TX = fuga de portadora?).
  - (c) Tiempo que tarda deshabilitar y re-habilitar el módulo TX, y
    cambiar la ganancia TX.
- **Por qué:**
  - En TDD y en las ventanas de silencio el TX se "apaga" por software sin
    conmutador.
  - El residuo es lo que ven el RX propio, el otro nodo y la discone
    durante el silencio (Problema 1, "Qué falta medir", punto 1).
  - El datasheet da −50 dBc de fuga de portadora a 0 dB de atenuación y
    −32 dBc a 40 dB (`SPECS EQUIPOS/SDR_ENLACE`).
- **Configuración:** C1, N = 30 dB, canal 33. RX1 en el **mismo** canal que
  TX (como en VS1) y luego en un canal adyacente (como en VS2).
- **Procedimiento:**
  1. Estado 1: TX OFDM a la ganancia de trabajo; capturar 1 s; medir la
     potencia en banda.
  2. Estado 2: misma sesión, TX con ceros y ganancia mínima; capturar 1 s
     con ganancia RX alta (corregida con MT-05).
  3. Estado 3: deshabilitar el módulo TX; capturar igual.
  4. Para (c): con timestamps, ordenar enable/disable y medir en la
     captura RX desde la orden hasta que la señal aparece/desaparece
     (≥ 50 repeticiones). Igual para un cambio de ganancia TX de 10 dB.
- **Cálculo:** nivel de los estados 2 y 3 en dB respecto del estado 1
  (método §1.4); identificar si es un tono en el LO o ruido de banda.
- **Criterio:** el residuo, trasladado al nivel real del enlace, debe
  quedar ≥ 10 dB bajo el piso de ruido del receptor afectado. Si el
  estado 2 no alcanza y el 3 sí, el silencio debe deshabilitar el módulo
  (si el tiempo de (c) cabe en la guarda).
- **Registrar en:** `claudedocs/riesgos_arquitectura_transmision.md`,
  Problema 1 ("Qué falta medir", punto 1); `SPECS EQUIPOS/SDR_ENLACE`
  §"Impairments RF".

### MT-11 — Aislamiento intra-placa TX1→RX1

- **Parámetro:** aislamiento (dB) entre el puerto TX1 y el puerto RX1 del
  mismo bladeRF, con TX y RX en la **misma** frecuencia (caso full-duplex
  co-canal) y con RX en el canal adyacente.
- **Por qué:** decide si el full-duplex del banco es viable (gate de 4a-4).
  El datasheet no publica ninguna cifra TX→RX; las de aislamiento que sí
  publica están en `SPECS EQUIPOS/SDR_ENLACE` §"Impairments RF".
- **Configuración:** referencia en C1 (N conocido, p. ej. 40 dB); medición
  en C2.
- **Procedimiento:** el de la Prueba 4a-1
  (`TRANSMISION/pruebas/fase4a_banco_cableado_fd/prueba4a1_aislamiento_intrachip/README.md`
  §3.2), con estas extensiones:
  1. Correrlo en los canales 14, 33 y 51.
  2. Además del tono, medir con la señal OFDM real (potencia en banda de
     5.532 MHz), porque el acoplamiento puede no ser plano.
  3. Repetir con RX1 sintonizado al canal adyacente al TX.
  4. Ganancias corregidas con la tabla de MT-05.
- **Cálculo:** fórmula de §1.4 (`calcular_aislamiento.py`). Si no se
  detecta, cota inferior.
- **Criterio:** se compara con el criterio de entrada de 4a-4
  (`ESQUEMA_POR_CABLE` §1.2, criterio 0). MT-21 da además la medición
  directa del aislamiento que necesita el full-duplex del banco.
- **Registrar en:** `ESQUEMA_POR_CABLE` §9.2 y README de 4a-1 (resultados);
  cifra de hardware en `SPECS EQUIPOS/SDR_ENLACE`.

### MT-12 — Aislamiento intra-placa TX1→RX2

- **Parámetro:** como MT-11, pero hacia RX2 (el puerto de sensado del
  Gateway).
- **Por qué:** es un dato de hardware que el datasheet no publica, útil
  para el banco (cuánto del TX propio llega al puerto de sensado sin PA).
  **No decide** si se puede sensar con el TX encendido en campo: ahí RX2
  recibe el PA propio por las antenas, órdenes de magnitud por encima de
  cualquier fuga intra-placa (`riesgos_arquitectura_transmision.md`,
  Problemas 6 y 6b; el sensado se hace en ventanas de silencio).
- **Configuración:** referencia en C1 pero con el cable a **RX2** (TX1 →
  N dB → RX2); medición en C2.
- **Procedimiento:** igual que MT-11, capturando en RX2 (canal 2 de
  `libbladeRF`, o `set ... rx2` en `bladeRF-cli`). LO de RX en la misma
  frecuencia que TX y luego en el borde entre dos canales (geometría VS2).
- **Cálculo:** fórmula de §1.4.
- **Criterio:** sin umbral de aprobación; se reporta la cifra (o la cota
  inferior). Como referencia para el banco: compararla con el piso de RX2
  con el LNA (`IA/herramientas/calibrar_piso.py`).
- **Registrar en:** `SPECS EQUIPOS/SDR_ENLACE` (aislamiento TX1→RX2
  medido) y `ESQUEMA_POR_CABLE` §9.

### MT-13 — Emisión fuera de canal del bladeRF solo

- **Parámetros:** ACLR (potencia en el canal adyacente / potencia en el
  canal propio) a ±6 MHz y ±12 MHz, y la PSD en dBc/100 kHz fuera del
  canal, con OFDM de 6.144 MSPS interpolado ×3 con el filtro de canal.
- **Por qué:** el Art. 10 limita las espurias a −42.8 dBm/100 kHz fuera del
  canal (`claudedocs/cumplimiento_normativo_tvws.md`, Problema 6). Esta
  medición da la parte del SDR; la del PA es MT-27.
- **Configuración:** C1, N = 30-40 dB, TX en el canal 33.
- **Procedimiento:**
  1. TX: OFDM real (datos aleatorios, BPSK y 16-QAM) a la ganancia de
     trabajo.
  2. RX1 sintonizado al canal propio: medir la potencia en banda
     (5.532 MHz).
  3. RX1 sintonizado al canal adyacente (±6 MHz) y alterno (±12 MHz):
     medir la potencia en 6 MHz y la PSD en ventanas de 100 kHz.
     **Problema:** con 18 MHz de BW RF, la señal fuerte del canal propio
     sigue dentro de la banda del RX; subir la ganancia RX satura el ADC o
     genera productos del propio receptor (IMD, imagen). Para evitarlo:
     - reducir el BW RF analógico del RX al mínimo útil (~6 MHz) y
       desplazar el LO del RX para que el canal medido no caiga sobre el
       DC ni sobre la imagen del canal propio;
     - no subir la ganancia RX más allá del punto en que el canal propio
       llega a −10 dBFS.
  4. **Validar que lo medido es emisión real y no producto del receptor:**
     repetir el paso 3 con **3 dB y 6 dB más** de atenuación en línea (o
     3/6 dB menos de ganancia RX). La emisión real baja 1:1 con la
     atenuación; los productos del receptor bajan ≥ 2:1. Solo vale la
     parte que baja 1:1. Además, repetir con el TX deshabilitado para
     conocer el piso. Si no se puede validar, reportar "ACLR ≥ X dB
     (limitado por el receptor)".
  5. **Armónicos:** medir también 2·f y 3·f (946-2085 MHz para los
     canales de prueba; dentro del rango del bladeRF), con el mismo
     criterio 1:1. Relevantes sobre todo con el PA (MT-27), que es de
     banda ancha y no tiene filtro de salida.
  6. Repetir en los canales 14 y 51 y a 3 ganancias TX.
- **Cálculo:** ACLR en dBc. Para pasar a dBm/100 kHz hace falta MT-06.
- **Registrar en:** cifra de hardware en `SPECS EQUIPOS/SDR_ENLACE`
  §"Restricciones de arquitectura" (donde esa sección prevé registrar las
  cifras de 4a-0); su evaluación contra la norma en
  `claudedocs/cumplimiento_normativo_tvws.md`, Problema 6, y el cierre del
  pendiente en `claudedocs/arquitectura_enlace_datos.md` §8.10.

### MT-14 — Latencia de reacción RX→TX del host

- **Parámetro:** tiempo desde que una ráfaga llega al conector RX hasta que
  el mismo host puede emitir una ráfaga de respuesta por TX, con:
  - (a) el flowgraph GNU Radio de la cadena real;
  - (b) TX temporizado por timestamp (`libbladeRF`, la ráfaga se programa
    para un instante futuro).

  Se mide en la PC Gateway y en el Orange Pi 5.
- **Por qué:** en TDD el Cliente transmite su slot UL a partir del timing
  del DL que detecta (`arquitectura_enlace_datos.md` §2.1, §2.5). La regla
  "UL solo tras DL" exige decidir el slot UL a partir del DL anterior, y lo
  mismo vale por trama en full-duplex. Si la latencia supera un slot
  (~2.08 ms), la regla debe referirse a un DL más viejo, y las ventanas de
  silencio se alargan.
- **Configuración:** C1, N = 40 dB, canal 33.
- **Procedimiento:**
  1. Programa en el host que: transmite una ráfaga de referencia (preámbulo
     Schmidl-Cox), la detecta en RX1 y, apenas la detecta, emite una
     ráfaga de respuesta distinta.
  2. Ambas ráfagas vuelven por el loopback y quedan en la misma captura
     RX1, con timestamps.
  3. (a) Implementado con la cadena GNU Radio real (detector Schmidl-Cox de
     `rx_chain.py`, Prueba 11); (b) con `libbladeRF`: la respuesta se
     programa con timestamp = timestamp de detección + Δ, buscando el Δ
     mínimo que nunca llega tarde (sin `BLADERF_META_STATUS_UNDERRUN` ni
     ráfaga perdida).
  4. ≥ 1000 repeticiones por host y variante; también con la carga de
     MT-02(c).
- **Cálculo:** distribución de la latencia (mediana, p99, máximo) y el Δ
  mínimo seguro de (b).
- **Criterio:** p99 < 1 slot (~2.08 ms) en el Orange Pi 5 para que la regla
  "UL solo tras DL" funcione con el DL inmediatamente anterior.
- **Registrar en:** `claudedocs/arquitectura_enlace_datos.md` §2.5 (regla
  de MAC) y §8 (nuevo pendiente si no cumple).

### MT-15 — Transitorio de encendido/apagado de ráfaga TX (sin PA)

- **Parámetros:** tiempo de subida y bajada de la envolvente al empezar y
  terminar una ráfaga; ensanchamiento espectral en los bordes de la ráfaga
  (*splatter*).
- **Por qué:** es la parte del SDR de la guarda TDD (25-70 µs de diseño en
  total, `arquitectura_enlace_datos.md` §1; desglose en §2.2); la parte del PA es MT-26.
- **Configuración:** C1, N = 40 dB, canal 33.
- **Procedimiento:**
  1. TX en ráfagas temporizadas de 20 símbolos OFDM (un slot) separadas por
     un hueco de 2.08 ms, con y sin rampa de ventana en los bordes.
  2. RX1 captura continua; medir la envolvente con resolución de muestra
     (54 ns a 18.432 MSPS).
  3. PSD solo de los primeros/últimos 100 µs de cada ráfaga vs PSD del
     cuerpo, en el canal propio y en los adyacentes (como MT-13).
- **Cálculo:** tiempo 10 %-90 % de subida y bajada; exceso de potencia
  adyacente en los bordes vs el cuerpo.
- **Criterio:** subida/bajada ≪ 25 µs; si el splatter supera al del cuerpo,
  agregar rampa.
- **Registrar en:** `claudedocs/arquitectura_enlace_datos.md` §2.2.

---

## 5. Bloque B — dos bladeRF por cable (C3, Pruebas 4a-3 a 4a-8)

Común a todo el bloque: banco C3 armado según `ESQUEMA_POR_CABLE` §3 y §6;
ganancias TX ajustadas al escenario de distancia elegido (§6.1 de ese doc)
con la tabla de MT-05; host real en cada nodo (PC Gateway y Orange Pi 5).
RX2 del Gateway con carga 50 Ω salvo que la medición diga otra cosa.

### MT-16 — CFO y SFO entre placas y su deriva

- **Parámetros:** offset de frecuencia de portadora (Hz y ppm) y de reloj de
  muestreo (ppm) entre el Gateway y el Cliente; deriva durante 1 h desde el
  encendido en frío.
- **Por qué:** VCTCXO de ±1 ppm por placa (`SPECS EQUIPOS/SDR_ENLACE`): hasta
  2 ppm relativos, ~1.4 kHz a 695 MHz frente a una separación de 12 kHz. Fija
  cada cuánto hay que re-estimar la frecuencia y cuánto deriva la trama TDD
  entre preámbulos.
- **Configuración:** C3, solo DL activo, canal 51 (peor caso en Hz).
- **Procedimiento:** el Gateway transmite OFDM en continuo; el Cliente
  registra el CFO estimado por Schmidl-Cox por trama y la deriva de
  timing (pendiente del índice de inicio de símbolo vs tiempo). 1 h desde
  el encendido de ambas placas, registro cada 1 s.
- **Cálculo:** CFO medio y su deriva en Hz/min; SFO en ppm.
- **Registrar en:** `SPECS EQUIPOS/SDR_ENLACE` (CFO/SFO medidos entre las
  dos unidades); impacto, si lo hay, en `arquitectura_enlace_datos.md` §2.1.

### MT-17 — Curvas BER/PER vs SNR y validación del estimador de SNR

- **Parámetros:**
  - (a) BER antes del FEC, BER después del FEC y PER, en función del SNR,
    para BPSK/QPSK/16-QAM × tasa 1/2 y 3/4.
  - (b) Error del estimador de SNR por pilotos (Formato C) frente al SNR
    real del banco.
- **Por qué:** los umbrales de la modulación adaptativa son valores
  iniciales "a calibrar con curvas de BER de banco"
  (`riesgos_arquitectura_transmision.md`, Problema 9;
  `arquitectura_enlace_datos.md` §8.6). El SNR de cada punto lo da el
  estimador, así que hay que validarlo primero.
- **Configuración:** C3, half-duplex TDD (una dirección por corrida).
- **Procedimiento:**
  1. Fijar el SNR barriendo la ganancia TX en pasos de 1 dB (MT-05) desde
     SNR alto hasta que PER = 100 %.
  2. SNR "real" de referencia: potencia de señal medida con la ganancia
     TX conocida contra el piso medido con el TX deshabilitado (MT-10),
     ambos en la banda de 5.532 MHz. Para comparar con `LINK_BUDGET/`, que
     usa 6 MHz, convertir (≈ 0.35 dB). Los requisitos de SNR de
     `LINK_BUDGET/` son estimados y no distinguen tasa FEC: esta medición
     los reemplaza.
  3. En cada punto: ≥ 10⁶ bits o ≥ 1000 frames, lo que tarde más; registrar
     el SNR estimado por pilotos, la BER bruta (datos conocidos), la BER
     post-FEC y la PER (CRC-16).
  4. Las seis combinaciones de modulación × tasa, DL y UL.
- **Cálculo:** curvas; SNR requerido para PER = 1 % y 10 % por modo; sesgo
  y desvío del estimador de SNR.
- **Registrar en:** `claudedocs/arquitectura_enlace_datos.md` §4.1
  (umbrales calibrados, cierra §8.6); cifras de SNR requerido también en
  `LINK_BUDGET/` si difieren de las que usa (BPSK 4.5 / QPSK 7.5 /
  16-QAM 13.5 dB).

### MT-18 — Calibración del RSSI del Formato C

- **Parámetro:** relación entre la potencia medida en dBFS (con la
  ganancia RX conocida) y la potencia en el conector RX en dBm.
- **Por qué:** el campo `RSSI_rx` del Formato C "necesita calibrar la
  ganancia RX en banco con una señal de nivel conocido" (`README.md` §7.3).
- **Configuración:** C3 (o C1). Requiere MT-06 (potencia TX absoluta) y
  MT-05.
- **Procedimiento:** con la potencia TX absoluta conocida y la atenuación
  en línea conocida, nivel en el RX = P_TX − atenuación. Barrer la ganancia
  TX y registrar dBFS por ganancia RX de trabajo.
- **Cálculo:** offset dBFS → dBm por ganancia RX; luego referir al conector
  de antena **restando** la ganancia del LNA y **sumando** las pérdidas de
  cable entre la antena y el SDR.
- **Si no se tiene MT-06:** calibración solo relativa; marcar `RSSI_rx`
  como relativo hasta conseguir el instrumento.
- **Registrar en:** `README.md` §7.3 (nota del RSSI).

### MT-19 — Re-sincronización tras silencio y arranque en frío

- **Parámetros:**
  - (a) Tiempo desde el fin de una ventana de silencio hasta el primer frame
    decodificado, para VS1 (1 ciclo) y para silencios de 5, 20 y 100 ciclos.
  - (b) Tiempo de arranque en frío del enlace (ambos nodos encendidos
    desde cero).
- **Por qué:** es un pendiente de la VS ("re-sincronización al terminar una
  VS", `arquitectura_enlace_datos.md` §2.5) y del Problema 1 punto 3
  (arranque en frío).
- **Configuración:** C3, TDD.
- **Procedimiento:**
  1. El Gateway omite los slots DL que correspondan (VS1) o anuncia un
     silencio con el Formato D subtipo 00.
  2. Registrar con timestamps: último frame antes del silencio, fin
     programado del silencio, primer preámbulo detectado y primer frame
     con CRC válido en cada nodo.
  3. ≥ 200 silencios de cada duración.
  4. Arranque en frío: 50 arranques; tiempo hasta el primer frame válido en
     cada dirección.
- **Cálculo:** distribución de (primer frame válido − fin del silencio).
- **Criterio:** re-sincronización dentro del primer slot tras el silencio;
  si no, sumar el tiempo real al costo de cada VS.
- **Registrar en:** `claudedocs/arquitectura_enlace_datos.md` §2.5;
  arranque en frío en `riesgos_arquitectura_transmision.md`, Problema 1.

### MT-20 — Guarda TDD alcanzable con TX temporizado

- **Parámetro:** hueco real (µs) entre el último símbolo del slot DL y el
  primero del slot UL, visto en el RX del Gateway, cuando el Cliente
  programa su UL por timestamp; variación (jitter).
- **Por qué:** la guarda de 25-70 µs es un rango de diseño
  (`arquitectura_enlace_datos.md` §1 y §2.2). Sin PA, la guarda la fijan MT-14 y
  MT-15; esta medición comprueba el valor ensamblado.
- **Configuración:** C3, TDD.
- **Procedimiento:** el Cliente programa cada slot UL con timestamp = inicio
  del DL detectado + duración del slot + guarda objetivo. Probar guardas
  objetivo de 70, 50, 25 y 10 µs. El Gateway captura en RX1 continuo con
  timestamps y mide el hueco y el solapamiento.
- **Cálculo:** hueco medio, jitter (p99 − p1); fracción de slots con
  solapamiento.
- **Criterio:** la guarda mínima sin solapamiento ni pérdida de frames es
  la cifra de diseño sin PA. En campo se suman MT-26 (asentamiento del PA)
  y la propagación (~13 µs a 4 km, `arquitectura_enlace_datos.md` §2.2).
- **Registrar en:** `claudedocs/arquitectura_enlace_datos.md` §2.2.

### MT-21 — Degradación en full-duplex

- **Parámetros:** BER post-FEC, PER, EVM y tasa de decodificación del
  control in-band (#254/255/257) de cada dirección con la otra dirección
  activa, en función de la diferencia de nivel entre el TX propio y la
  señal remota en el puerto RX.
- **Por qué:** mide directamente el aislamiento que necesita el
  full-duplex del banco, sin depender de la cifra de campo de 90-110 dB.
  Responde las preguntas 1 y 2 del brief (§1) y los criterios 1-3 de 4a-4
  (`ESQUEMA_POR_CABLE` §1.2).
- **Configuración:** C3, full-duplex (los dos TX activos en el mismo
  canal). Requiere 4a-3 aprobada y MT-11 corrida.
- **Procedimiento:**
  1. Punto base: misma atenuación y ganancias que la corrida aprobada de
     4a-3. Medir cada dirección con la otra **apagada** (referencia) y
     **encendida**.
  2. Barrido: bajar la ganancia TX del **nodo remoto** en pasos de 2 dB
     (la señal remota baja; la fuga propia queda igual). **En cada punto**
     medir con la otra dirección apagada y encendida: bajar la señal
     remota también baja el SNR térmico, y solo la diferencia
     encendido − apagado en el mismo punto aísla la autointerferencia.
     Parar cuando la referencia (otra dirección apagada) pierda la zona de
     corrección total del FEC (BER bruta > 3 %, Prueba 5).
  3. Repetir para BPSK, QPSK y 16-QAM, DL y UL.
  4. Control in-band: contar mensajes del nodo remoto decodificados con CRC
     válido vs enviados, en cada punto.
- **Cálculo:** degradación de SNR efectivo (encendida vs apagada, en el
  mismo punto) en función de **P_TX propio − P_remoto en el puerto RX**
  (ambos conocidos por la ganancia TX con la tabla de MT-05 y la
  atenuación del cable; no depende de la cifra de MT-11, que puede ser
  solo una cota). Diferencia de nivel máxima tolerable por modo = la que
  produce 1 dB y 3 dB de degradación.
- **Criterio:** los de 4a-4 en `ESQUEMA_POR_CABLE` §1.2.
- **Registrar en:** `ESQUEMA_POR_CABLE` §9.2; si el full-duplex no cierra,
  "Problema 1b" en `riesgos_arquitectura_transmision.md` (como prevé el
  brief §5).

### MT-22 — Calidad del TX mientras el LO de RX se re-sintoniza

- **Parámetro:** EVM y PER del DL que recibe el Cliente durante los
  intervalos en que el Gateway re-sintoniza su LO de RX (como en una VS2),
  frente a los intervalos sin re-sintonía.
- **Por qué:** el LO de TX es independiente, pero comparten chip,
  alimentación y referencia. Si la re-sintonía del RX perturba el TX, el DL
  no puede seguir durante una VS2 en ningún esquema.
- **Configuración:** C3. Gateway: DL continuo; su RX re-sintoniza con el
  patrón de una VS2 de nivel 3 (19 posiciones, `IA/nucleo.py::POSICIONES_VS2`)
  en ráfagas separadas por pausas sin re-sintonía de ≥ 20 ms (para tener
  intervalos de comparación). El Cliente: solo recibe.
- **Procedimiento:**
  1. Registrar en el Gateway cada re-sintonía contra **su propia línea de
     tiempo de TX**: índice de trama y de símbolo DL que estaba saliendo.
  2. En el Cliente, EVM por símbolo y CRC por frame, con el índice de trama
     y de símbolo decodificado.
  3. Alinear por índice de trama/símbolo (no por relojes, que no están
     sincronizados entre placas) y comparar la EVM de los símbolos dentro
     de ±1 ms de cada re-sintonía con la de las pausas.
  4. ≥ 1000 re-sintonías, normal y quick tune.
- **Criterio:** diferencia de EVM < 0.5 dB y sin aumento de PER.
- **Registrar en:** `claudedocs/arquitectura_enlace_datos.md` §2.5 (si el
  DL puede o no seguir durante una VS2).

### MT-23 — Tiempo total de salto de canal (Formato A)

- **Parámetros:** tiempo desde el instante `t_hop` hasta el primer frame
  válido en el canal nuevo, en cada dirección; frames perdidos por salto.
- **Por qué:** valida la guarda de 10 ms de salto y la latencia de
  evacuación de ~250 ms (`arquitectura_enlace_datos.md` §2.5). Prueba 4a-5.
- **Configuración:** C3 (TDD y luego full-duplex). Los atenuadores son de
  banda ancha, así que el salto no cambia el nivel (brief §4.4).
- **Procedimiento:**
  1. El Gateway envía un Formato A (`InbandPacketBuilder.build_format_a_canal` de `SDR/inband_control.py`)
     con 20 repeticiones y un `t_hop` conocido.
  2. Ambos nodos re-sintonizan TX y RX al canal nuevo en `t_hop`.
  3. Registrar con timestamps el último frame en el canal viejo y el
     primero válido en el nuevo, por dirección.
  4. ≥ 100 saltos: adyacentes y 14 ↔ 51.
- **Criterio:** salto completo < 10 ms y pérdida acotada de frames (Prueba
  #18 de Fase 4, `arquitectura_transmision_datos.md`).
- **Registrar en:** `claudedocs/arquitectura_enlace_datos.md` §2.5 (guarda
  de salto y latencia de evacuación).

### MT-24 — Throughput sostenido por modo

- **Parámetro:** throughput útil (Mbit/s de payload IP por `tun0`) por
  dirección, para cada modulación × tasa, en TDD y en full-duplex.
- **Por qué:** contrasta con las métricas de `arquitectura_enlace_datos.md`
  §7.1 (piso ~0.81 Mbps BPSK 1/2; ~1.6-2.4 Mbps QPSK). Prueba 4a-8.
- **Configuración:** C3, enlace completo con `tun0` en ambos hosts.
- **Procedimiento:** `iperf3` UDP y TCP a través de `tun0`, 5 min por modo
  y por dirección; luego ambas direcciones a la vez. Registrar CPU de cada
  host (relacionar con MT-02).
- **Cálculo:** Mbit/s medio y pérdida de paquetes UDP.
- **Registrar en:** `claudedocs/arquitectura_enlace_datos.md` §7.1;
  resultados de la corrida en `ESQUEMA_POR_CABLE` §9.

---

## 6. Bloque C — PA y campo

### MT-25 — Ganancia y compresión del PA en la banda

- **Parámetros:** ganancia del PA (dB) en los canales 14, 33 y 51; curva de
  salida vs entrada y punto de compresión de 1 dB, en relativo y, con MT-06,
  en dBm.
- **Por qué:** el punto de operación (2 W, backoff 7.5 dB, salida media
  +24.5 dBm) se calculó con las cifras de hoja (`SPECS EQUIPOS/PA.md`:
  ganancia típica 30 dB a 500 MHz, máxima 42 dB). Hay que ver la ganancia
  real en la banda para fijar la ganancia TX del bladeRF.
- **Configuración:** C4. Primero sin PA (bladeRF → pre-atenuador →
  atenuación de salida → RX) como referencia; luego con el PA insertado.
- **Procedimiento:**
  1. Referencia sin PA, ganancia TX al mínimo (zona lineal), tono a
     +1 MHz.
  2. Insertar el PA; misma ganancia TX. Ganancia del PA = diferencia de
     nivel recibido (corrigiendo la diferencia de atenuación, si se
     agregó).
  3. Compresión: desde la ganancia TX mínima, subir en pasos de 1 dB. El
     pre-atenuador de C4 (6 dB) garantiza ≤ +3 dBm a la entrada del PA
     aun a ganancia TX máxima. Anotar donde la salida deja de crecer 1 dB
     por dB. Si la ganancia real del PA es baja (~30 dB), puede que no se
     llegue a comprimir con la entrada permitida: reportarlo así (P1dB >
     lo medido). Separar la compresión del TX del bladeRF con la tabla de
     MT-05.
- **Registrar en:** `SPECS EQUIPOS/PA.md` (ganancia medida en la banda);
  `claudedocs/arquitectura_enlace_datos.md` §5 (punto de operación).

### MT-26 — Asentamiento del PA en ráfagas

- **Parámetro:** tiempo de asentamiento de la envolvente y de la fase a la
  salida del PA al empezar y terminar un slot TX; splatter en los bordes.
- **Por qué:** es el pendiente bloqueante de la guarda TDD
  (`arquitectura_enlace_datos.md` §2.2 y §8.1).
- **Configuración:** C4, punto de operación de MT-25.
- **Procedimiento:** el mismo de MT-15, ahora con el PA; comparar con MT-15
  para aislar el aporte del PA. Medir también a la potencia mínima y
  máxima de operación.
- **Criterio:** asentamiento dentro del rango de diseño del asentamiento
  del PA (5-50 µs, `arquitectura_enlace_datos.md` §2.2); la guarda total
  (25-70 µs) suma además la propagación.
- **Registrar en:** `claudedocs/arquitectura_enlace_datos.md` §2.2 (cierra
  §8.1).

### MT-27 — ACLR / recrecimiento espectral del PA

- **Parámetros:** ACLR a ±6 y ±12 MHz y PSD fuera del canal (dBc/100 kHz y,
  con MT-06, dBm/100 kHz) a la salida del PA, en el punto de operación y a
  ±3 dB de él.
- **Por qué:** es la métrica directa del riesgo de interferir canales de TV
  vecinos y del Art. 10 (`arquitectura_enlace_datos.md` §8.4;
  `cumplimiento_normativo_tvws.md`, Problema 6).
- **Configuración:** C4.
- **Procedimiento:** el de MT-13, con el PA en la cadena, incluida la
  validación del piso del receptor. Comparar contra MT-13 para separar el
  aporte del PA.
- **Criterio:** PSD fuera del canal ≤ −42.8 dBm/100 kHz referida a la
  salida de antena (sumar la ganancia de la antena si la norma lo pide así;
  confirmar en `cumplimiento_normativo_tvws.md`).
- **Registrar en:** `claudedocs/cumplimiento_normativo_tvws.md`, Problema 6;
  `SPECS EQUIPOS/PA.md` (ACLR medido).

### MT-28 — Acoplamiento TX→RX entre antenas del mismo nodo

- **Parámetro:** aislamiento (dB) entre el conector de la LPDA TX y el de
  la LPDA RX, y entre la LPDA TX y la discone, en cada nodo, con el montaje
  definitivo.
- **Por qué:** sin conmutador, el PA propio llega a los RX del mismo nodo.
  Hacen falta ≥ ~52 dB para proteger el AD9361 (≥ ~35 dB para el LaNA).
  Bloquea conectar antenas con el PA activo
  (`riesgos_arquitectura_transmision.md`, Problema 6b;
  `estructura_fisica_instalacion.md` §2.1).
- **Configuración:** C5 con el **PA desconectado** y **sin LNA**. bladeRF:
  TX1 directo al cable de la LPDA TX; RX1 directo al cable de la LPDA RX (y
  luego al de la discone). Referencia: los mismos cables unidos por un
  atenuador conocido (método §1.4).
- **Procedimiento:**
  1. Referencia: cable TX → atenuador de 40 dB → cable RX, tono a +1 MHz.
  2. Medición: los cables a sus antenas en el mástil, misma ganancia TX.
  3. Con la polarización cruzada DL/UL que propone el Problema 6b y sin
     ella; anotar la separación vertical real.
- **Restricción de emisión:** aquí el bladeRF radia por una antena real.
  Usar solo canales confirmados **libres** contra el RNF en el sitio
  (RNF del MTC, rnf.mtc.gob.pe/Television; plan de canales en
  `claudedocs/espectro_tv_digital_peru.md`: hay TV en 14-36 y 38-50), en vez de los canales fijos 14/33/51 de §1.2; ganancia
  TX mínima que dé un tono detectable; transmisiones cortas (segundos por
  punto).
- **Cálculo:** fórmula de §1.4.
- **Criterio:** ≥ 52 dB en todas las frecuencias; si no, aplicar las
  mitigaciones del Problema 6b antes de encender el PA.
- **Registrar en:** `claudedocs/estructura_fisica_instalacion.md` §2.1;
  `riesgos_arquitectura_transmision.md`, Problema 6b.

### MT-29 — Margen de fading estadístico

- **Parámetro:** distribución temporal del SNR y del RSSI del enlace real de
  4 km (percentiles 1 %, 0.1 %), en varias campañas y franjas horarias.
- **Por qué:** la reserva de ~10 dB es una regla práctica cuya
  justificación (multipath NLOS) ya no aplica con LOS
  (`arquitectura_enlace_datos.md` §6 y §8.2).
- **Configuración:** C5. `arquitectura_enlace_datos.md` §6 prevé una primera
  medición en el piloto de azotea (Fase 3) antes de cambiar la reserva;
  repetirla en el enlace operativo de 4 km. BPSK 1/2 (el más robusto,
  para no perder muestras en los fades).
- **Procedimiento:** registrar el SNR por pilotos y el RSSI de cada slot en
  ambos nodos (Formato C para el DL) con timestamp, en **campañas de
  ~3 h** (la duración prevista del enlace de validación, que justificó no
  instalar GDT, `claudedocs/estructura_fisica_instalacion.md`), repetidas
  en distintas franjas horarias y días, siempre con supervisión y sin
  lluvia. Una campaña continua de varios días o con lluvia reabre la
  decisión de no usar GDT: no hacerla sin revisar antes esa decisión.
- **Cálculo:** profundidad de fade = mediana − percentil 0.1 %; comparar con
  la reserva de 10 dB.
- **Registrar en:** `claudedocs/arquitectura_enlace_datos.md` §6 (cierra
  §8.2); cifras del enlace en `LINK_BUDGET/` si cambian el margen.

---

## 7. Mediciones de otras áreas (a completar)

Se completan en los chats de cada área, con el mismo formato (ID, parámetro,
por qué, configuración física §1.3, procedimiento, cálculo, criterio,
registrar en):

- **Sensado (RX2 + LaNA + discone):** IDs `MS-xx`. La herramienta existente
  para el piso de RX2 es `IA/herramientas/calibrar_piso.py` (Prueba 4a-0
  del sensado, ver fila IA de la tabla de estado de `CLAUDE.md`).
- **IA (dataset real, umbrales):** IDs `MI-xx`. El protocolo de captura del
  dataset real ya vive en `IA/protocolo_dataset_real.md`; aquí solo se
  agregarían mediciones de hardware que ese protocolo necesite, enlazándolo.

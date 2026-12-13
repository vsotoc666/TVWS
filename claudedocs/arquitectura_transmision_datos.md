# Arquitectura de Transmisión de Datos — Bloque Cognitivo TVWS

> Referencia rápida y autocontenida de las 6 capas del bloque cognitivo GNU Radio (equivalente a README.md §2 y §7, pero condensado). Usar **este archivo** en vez de leer `README.md` completo cuando se trabaje en la arquitectura de software de las capas 1-6. Si hace falta el detalle de hardware/RF/link budget, ese sí sigue solo en `README.md`.
>
> **Estado real (no confundir con diseño):** la **Capa 3** está implementada en `IA/` (`nucleo.py`, `inferencia.py`). De la **Capa 5** existen las piezas sin envoltorio GNU Radio (`SDR/inband_control.py`: formatos A-D, CRC-16, decodificador alineado al slot, confirmación doble, planificador, inserción/extracción por símbolo; trama de slot de referencia en la Prueba 16). Las Capas 1, 2, 4 y 6 son diseño de interfaz, sin código; irían en `GATEWAY/`/`CLIENTE/`, que todavía no existen.

---

## Entornos y sistemas operativos

Hay **dos máquinas Linux distintas** en juego para este tramo — no confundir dónde se desarrolla/prueba con dónde corre en campo:

### Máquina de desarrollo/pruebas

Laptop Ubuntu 22.04 LTS x86_64 con CPU Intel híbrida (i7-12700H, P-cores/E-cores), donde corren las Fases 1-3 del plan de pruebas (software puro, sin SDR). Entorno exacto en `TRANSMISION/pruebas/README.md`.

### Nodo Gateway — destino final de campo (specs en README.md §4.1 y §13)

| Campo | Valor |
|---|---|
| SO objetivo | **Ubuntu 22.04 LTS** — el equipo viene con Ubuntu 25.04 no-LTS preinstalado; hay que reinstalar antes de desplegar, para mantener compatibilidad con el stack GNU Radio 3.10.x validado |
| Modelo PC | Mini PC OptiWork SFF 3050 |
| CPU | Intel Core Ultra 5 225 (10 núcleos, **arquitectura híbrida P-core/E-core**, hasta 4.9 GHz) — requiere aislamiento de P-cores vía GRUB (`isolcpus`) y `taskset` para el flowgraph, ver §10 del README |
| RAM | 32 GB DDR5 4800 MHz |
| Almacenamiento | 1 TB SSD |
| GPU | Intel Graphics integrada (Xe-LPG) — no se usa, ONNX Runtime corre en CPU/OpenVINO (ver `IA/README.md`) |
| Arquitectura | x86_64 |
| Software clave | GNU Radio 3.10.x, `gr-bladeRF`, ONNX Runtime ≥1.16, PyTorch ≥2.0 (solo entrenamiento), Python ≥3.10, `util-linux` (`taskset`) |

**Implicación para las pruebas:** ambas máquinas son Ubuntu 22.04 LTS x86_64 con CPU Intel híbrida — el software escrito y probado en la máquina de desarrollo debería portar sin sorpresas de compatibilidad al Gateway real. La diferencia relevante es de **cantidad** (10 vs 14 núcleos, 32 vs 38 GB RAM) y de que el Gateway necesita la reinstalación limpia de SO antes de recibir cualquier despliegue — no asumir que el Ubuntu 25.04 de fábrica sirve.

### Nodo Cliente — Orange Pi 5 (specs en README.md §4.2 y §13)

| Campo | Valor |
|---|---|
| SO | Ubuntu 22.04 LTS |
| Arquitectura | **ARM64** (no x86_64 — no asumir binarios/wheels de la máquina de desarrollo o el Gateway) |
| SBC | Orange Pi 5, RK3588 |
| RAM | 16 GB |
| SDR | bladeRF 2.0 micro xA4 — mismo modelo que el Gateway (candidato previo LimeSDR Mini 2.0 descartado) |
| Software clave | GNU Radio 3.10.x, `gr-bladeRF`/`libbladeRF` **compilado desde fuente para ARM64** (mismo driver que el Gateway, sin `gr-limesdr`/`gr-plutosdr`), Python ≥3.10 |
| Rol | Sin lógica cognitiva propia — solo demodula y ejecuta las órdenes de salto recibidas por el campo de control in-band (Capa 5) |

**Implicación para las pruebas:** es la única de las tres máquinas que no es x86_64. GNU Radio y `gr-bladeRF` ahí requieren compilación desde fuente (no hay garantía de wheels/paquetes precompilados para RK3588), y cualquier dependencia nativa (ONNX Runtime, si algo de Capa 3 terminara corriendo ahí — no debería, ver `IA/README.md`) necesitaría build ARM64 aparte. Las Fases 1-3 del plan de pruebas (software puro) se pueden validar en la máquina de desarrollo o el Gateway sin tocar el Cliente; el Cliente solo entra en juego a partir de la Fase 4 (bladeRF Gateway↔bladeRF Cliente por cable).

---

## Modelo de ejecución (léase antes de tocar cualquier capa)

GNU Radio tiene dos mecanismos de conexión entre bloques que **no deben mezclarse**:

- **Puertos de flujo (streaming)**: continuos, con deadline real de símbolo OFDM (~104 µs a 6.144 MSPS). Únicamente la ruta RX1/TX1 (datos) y su paso por Control In-Band usan esto.
- **Puertos de mensajes (PMT, asíncronos)**: todo lo demás — retuning de sensado, cálculo de PSD, inferencia CNN, decisión cognitiva, orden de salto. Sin deadline de símbolo. El cómputo pesado (NumPy, CRC-16, ONNX Runtime) debe vivir aquí, **nunca** dentro de un `work()` de streaming.

Regla fija: **streaming solo para la ruta de datos, mensajes para todo el control-plane.** No tratar las capas como hilos Python con `queue.Queue` mezclados con `gr.sync_block`: son paradigmas incompatibles.

---

## Tramo previo — Internet/Router ↔ GNU Radio (antes de Capa 1)

No es una capa nueva de las 6 de abajo — es el tramo que en README §6.1 aparece resumido en una sola línea (`[Internet/datos usuario] → [MAC] Empaquetado`). Cubre desde el cable Ethernet del router de fibra hasta el punto donde el MAC empieza a armar el frame OFDM, en ambas direcciones.

**Pieza clave — interfaz TUN, no un socket genérico:** el bloque nativo de `gr-blocks` **`blocks.tuntap_pdu`** crea/abre una interfaz de red virtual TUN en Linux (ej. `tun0`) y la expone a GNU Radio como puertos de **mensajes** (`pdu_in`/`pdu_out`), no streaming. No hay que escribir el puente a mano.

**TUN (capa 3, solo IP) vs TAP (capa 2, Ethernet completo) — decisión: TUN.** El enlace Gateway↔Cliente es punto a punto, no necesita ARP/broadcast de Ethernet, y cada byte de overhead pesa dado el presupuesto de throughput (~0.8–4.8 Mbps operativos por dirección, README §5.3). El Cliente sí necesita L2 hacia su AP WiFi local, pero eso se resuelve *routeando* entre `tun0` (hacia el Gateway) y `wlan0` (AP local) dentro del Orange Pi, no extendiendo L2 sobre el radio.

### Downlink (Internet → Gateway → Cliente → usuario)

| Etapa | Componente | Entrada | Salida | Tipo |
|---|---|---|---|---|
| 0 | Router fibra → NIC Gateway | — | Trama Ethernet II con datagrama IP (≤1500 B) | física |
| 1 | Tabla de rutas del kernel (Gateway) | IP destinado a la subred rural (ej. `192.168.50.0/24`) | Mismo datagrama, enrutado a `tun0` | kernel |
| 2 | `blocks.tuntap_pdu` (Gateway, `tun0`) | Lectura del fd de `tun0` | PDU: `(dict metadata, u8vector payload)` — 1 paquete IP crudo por mensaje | **mensajes** |
| 3 | MAC — Empaquetado | PDU (IP crudo) | PDU con header: `seq_num`\|`next_ch`\|`mod_scheme`\|CRC + payload | mensajes |
| 4 | FEC + MOD | PDU (bits del frame MAC) | PDU de símbolos I/Q (BPSK/QPSK/16-QAM) | mensajes |
| 5 | "PDU to Tagged Stream" | PDU de símbolos | Stream `gr_complex` tageado con longitud | **frontera mensajes→streaming** |
| 6 | OFDM Carrier Allocator → IFFT → CP | Stream `gr_complex` | Stream `gr_complex[512]` → CP → continuo a 6.144 MSPS (interpolado ×3 a 18.432 MSPS con filtro de canal antes del SDR) | streaming |
| 7 | `RadioInterfaceDatos` TX1 (Capa 1) | Stream `gr_complex` | RF | streaming |

Recepción en el Cliente (espejo): `RadioInterfaceDatos` RX1 → FFT → EQ (streaming) → "Tagged Stream to PDU" (frontera inversa) → DEMOD/Viterbi (PDU) → MAC (valida CRC, quita header) (PDU) → `blocks.tuntap_pdu` del Cliente escribe en su `tun0` → kernel del Orange Pi enruta a `wlan0` (AP WiFi) → usuario final.

### Uplink (usuario → Cliente → Gateway → Internet)

Mismo pipeline espejado. El campo de control in-band lleva el Formato C (ACK y métricas) y la modulación es adaptativa, ordenada por el Gateway con el Formato D subtipo 01.

| Etapa | Componente | Entrada | Salida |
|---|---|---|---|
| 0 | Usuario → AP WiFi Orange Pi | Trama 802.11 | Datagrama IP |
| 1 | Routing/NAT del Orange Pi (`wlan0`↔`tun0`) | IP desde `wlan0` | IP enrutado a `tun0` del Cliente |
| 2 | `blocks.tuntap_pdu` (Cliente) | fd `tun0` | PDU (IP crudo) |
| 3-4 | MAC + FEC + MOD adaptativa | PDU | PDU de símbolos |
| 5-6 | PDU→Stream, IFFT+CP | — | Stream `gr_complex` |
| 7 | bladeRF Cliente TX | Stream | RF |

Recepción en el Gateway: RX1 → FFT → EQ → Stream→PDU → DEMOD (Viterbi) → MAC → `blocks.tuntap_pdu` (Gateway) escribe en `tun0` → kernel enruta al router de fibra → Internet.

### Cómo probar este tramo sin bladeRF/hardware conectado

`blocks.tuntap_pdu` no depende de ningún SDR — se puede validar la ruta Internet↔MAC en el banco (o incluso en una laptop) antes de tener hardware de campo:

```bash
# Crear el TUN de prueba (requiere privilegios de red, o setcap en el binario python)
sudo ip tuntap add dev tun0 mode tun user $USER
sudo ip addr add 10.99.0.1/30 dev tun0
sudo ip link set tun0 up

# Con un flowgraph mínimo: tuntap_pdu('tun0', MTU) -> pdu_to_tagged_stream -> ... -> loopback
# (conectar TX y RX del mismo flowgraph con un canal simulado, sin bladeRF)
# y verificar con:
ping -I tun0 10.99.0.2
```

Esto permite validar el framing MAC/FEC/MOD y la frontera PDU↔streaming de forma aislada, antes de integrar con RadioInterface (Capa 1) real.

### Decisiones abiertas de este tramo

- **NAT vs IP pública ruteada**: depende de si el ISP/RNP asigna una IP pública enrutable por nodo Cliente o solo una al Gateway — define si `tun0` del Gateway hace NAT/masquerade o solo forwarding puro.
- **MTU efectiva**: con el MTU por defecto de `tun0` (1500 B), el MAC fragmenta en BPSK y QPSK 1/2 (`arquitectura_enlace_datos.md` §2.4). Falta decidir si conviene bajar el MTU para evitarlo.
- **Un `tun0` o dos por nodo**: `blocks.tuntap_pdu` soporta full-duplex sobre el mismo fd, así que un solo dispositivo por nodo debería bastar — falta confirmarlo al implementar.

---

## Las 6 capas

### Capa 1 — Adquisición, dos sub-bloques

**`RadioInterfaceDatos`** (RX1/TX1 — bladeRF Gateway o bladeRF Cliente, mismo modelo)
- Sin API Python de "pedir muestras". Es wiring de flowgraph puro.
- Entrada: puerto de flujo (sink TX1) — `gr_complex`, 6.144 MSPS (tasa OFDM), interpolado ×3 en el host a la tasa de interfaz de 18.432 MSPS con un filtro de canal
- Salida: puerto de flujo (source RX1) — `gr_complex`, 18.432 MSPS del SDR diezmados ×3 a 6.144 MSPS

**`RadioInterfaceSensado`** (RX2 — sensado en ventanas de silencio)
- RX2 comparte oscilador local con RX1 (y, según reportes, también la tasa de muestreo), así que no puede barrer en paralelo a los datos (`riesgos_arquitectura_transmision.md`, Problema 6). RX2 entrega muestras siempre, a 18.432 MSPS, con el LO de RX1.
- Entrada: mensaje `capturar` — PMT (duración y, opcionalmente, frecuencia central). Sin frecuencia, captura el canal activo sin re-sintonía. Con frecuencia, re-sintoniza el LO de RX, lo que mueve también a RX1, y solo se acepta dentro de una VS2.
- Salida: mensaje `captura` — PMT vector `gr_complex[N]`
- **Tamaño de ráfaga:** VS1 ≈ 4.17 ms útiles (~76 800 muestras); nivel 2/3 = 1 ms por captura (18 432 muestras; Welch de 384 puntos con 50 % de solape, ~95 segmentos).

Parámetros configurables: frecuencia central, ancho de banda de muestreo, ganancia RX, `hardware` (`bladerf`|`cliente_fd`|`generic`).

### Capa 2 — `SpectralSensor`

Bloque **sin puertos de flujo** (`io_signature(0,0,0)`), solo mensajes. Es una máquina de estados de sensado por niveles, coordinada con las ventanas de silencio (VS) del TDD, no parte de la ruta de muestras. Especificación de las VS en `arquitectura_enlace_datos.md` §2.5.

- Entrada: mensaje `ventana` (de Capa 4) — tipo VS1/VS2, instante y duración
- Salida: mensaje `capturar` (a Capa 1) — durante la ventana: nivel 1 sin re-sintonía; niveles 2/3 con re-sintonía a capturas centradas en el borde entre dos canales
- Entrada: mensaje `captura` (de Capa 1) — I/Q + metadata: frecuencia del LO, tasa (18.432 MSPS), ganancia fija de RX2, tipo de ventana (VS1/VS2), timestamp
- Llamada síncrona a la Capa 3 dentro del mismo handler (ver Capa 3)

El handler de `captura` calcula la entrada del modelo con `iq_a_entrada` de `IA/nucleo.py`: PSD de 384 puntos por Welch sobre toda la captura, en dB sobre el piso de ruido calibrado (no normalizada por percentiles). El piso se mide una vez por ganancia con una carga de 50 Ω. Como no hay deadline de símbolo sobre este cómputo, usar NumPy/SciPy aquí es seguro — no compite con el scheduler de streaming.

Parámetros configurables: período de VS1 (inicial 150 ms), períodos de los niveles 2/3, duración de captura, ganancia de RX2 y su piso calibrado.

### Capa 3 — `ChannelClassifier` + `SpectralOccupancyMap` (única implementada, en `IA/`)

Modelo v3 (07/12/2026): capturas de 18.432 MHz, una salida por tramo de 192 kHz agrupada en canales según la geometría de la captura.

- Entrada: `ChannelClassifier.classify_captura(iq, f_centro_mhz, piso_db)` (o `classify_entrada` con la entrada ya escalada, `float32[384]`)
- Salida por captura: `canales{canal: prob_ocupado, margen_db, fraccion, decide, estado}` para cada canal visible. `decide` = fracción visible ≥ 0.9; `estado` = libre (<0.20) / ocupado / sospechoso (≥0.65) / emergencia (≥0.95)
- Salida agregada (`SpectralOccupancyMap.mapa_actual()`): `canales{prob_ocupado, margen_db, libre, estado, antiguedad_ms, fuente}` (14-51; `fuente` = VS1/VS2), `libres_por_indice`, `sin_lectura`, `evidencia_parcial` (canales vistos a medias, para `Power_Flag`; nunca liberan un canal)

**Decidido (07/12/2026):** se llama de forma síncrona dentro del handler de la Capa 2, sin bloque propio. La inferencia toma <1 ms y no hay deadline de símbolo en esa ruta.

Detalle del modelo (arquitectura, umbrales, métricas) en `IA/README.md`.

### Capa 4 — `CognitiveEngine`

- Entrada: `mapa_actual()` (de Capa 3, vía mensaje `mapa_actualizado` que publica la Capa 2 tras cada captura). Disparador D1 con los estados de la Capa 3: `emergencia` en el canal activo → Formato A inmediato; `sospechoso` → VS1 extra en el ciclo siguiente para confirmar
- Entrada: mensaje `snr_slot` — SNR post-ecualización de cada slot recibido. La publica la cadena RX después de la ecualización, con el estimador de pilotos "dejando uno afuera" de `README.md` §7.3. En el Gateway da el SNR del UL; el del DL llega en el Formato C (`README.md` §7.3).
- Salida: mensaje `orden_control` (a Capa 5 TX) — PMT con el formato y sus campos, p. ej. `(fmt='A', canal, t_hop)`
- Salida: mensaje `ventana` (a Capa 2) y orden de Formato D a la Capa 5 cuando programa una VS2
- Salida: modulación/potencia del UL (Formato D subtipo 01) y del DL (aplicada localmente)

Responsabilidades: política de selección (`lowest_free`|`max_margin`|`least_used`), programación de las ventanas de silencio, modulación adaptativa con histéresis sobre el SNR medido (`arquitectura_enlace_datos.md` §4.1) y disparadores explícitos de salto. Estos últimos reemplazan la idea de que "la CNN predice degradación" (`riesgos_arquitectura_transmision.md`, Problema 9):

- D1: primario en el canal activo detectado en una VS1 → Formato A inmediato.
- D2: SNR promediado en caída, ya en BPSK 1/2 → Formato A planificado.
- D3: retiro del canal por la base de datos o el RNF → Formato A planificado.
- D4: caída abrupta → Targeted Rendezvous.

Parámetros configurables: política, tiempo de pre-anuncio, nº de confirmaciones CRC, umbrales de SNR/histéresis, períodos de las VS, timeout de rendezvous.

### Capa 5 — Control In-Band (Opción A), dos bloques en cada nodo

Los dos bloques existen en **ambos nodos**: el Gateway transmite A, B y D y
recibe C; el Cliente transmite C y recibe A, B y D. Estructura del slot e
índices en `README.md` §5.2 y §5.4.

**`InbandControlTX`**
- Entrada: mensaje `orden_control` (de Capa 4 en el Gateway; de la lógica de métricas en el Cliente) — PMT con el formato y sus campos (p. ej. `(fmt='A', canal, t_hop)`). El handler arma la palabra con su CRC-16 y la entrega a `PlanificadorControl` (prioridad A > D0 > D1 > B, repeticiones; `README.md` §7.5)
- Entrada/Salida streaming: `gr_complex[512]` (pre-IFFT) con el índice de símbolo en el slot (tag) — pass-through, con #254/#255/#257 sobreescritas en `work()`: bits del mensaje en n = 1..11, referencia (1, 1, 1) en n = 12..19. El #256 (DC) queda en 0
- Reglas duras: CRC/empaquetado en el handler, **nunca** en `work()`; la palabra solo cambia en el borde de slot

**`InbandControlRX`**
- Entrada streaming: `gr_complex[512]` **ecualizado** (post-FFT y post-ecualización) con el índice de símbolo en el slot, que da la detección del preámbulo — tap pasivo
- `work()` acumula 3 bits/símbolo en n = 1..11 y prueba el CRC-16 una vez por slot (sin ventana deslizante)
- Salida: mensaje `control_recibido` — PMT con la palabra de 32 bits y sus campos decodificados según `Flag_Type`, el ciclo TDD de recepción y, para A y D0, el ciclo absoluto del evento. Lo publica `ConfirmadorControl` tras 2 recepciones coherentes (A, B, D) o directo (C)

**Ejecutor del salto** (suscrito a `control_recibido`): programa la re-sintonía de `RadioInterfaceDatos` a `t_hop` ciclos TDD (~4.307 ms cada uno). `next_ch` y `Channel_ID` son canal − 14. También despacha el **Formato D**: silencio programado (el Cliente no transmite ni cuenta esos ciclos para su timeout) y ajuste de modulación/potencia del UL. Además aplica la regla de MAC "UL solo tras DL": el Cliente no transmite en un slot UL si no recibió el DL anterior.

En el UL, el campo de control lleva el Formato C (ACK y métricas del Cliente, README §7.3).

Parámetros configurables: repeticiones del pre-anuncio, nº de confirmaciones, vida de una observación sin confirmar. Los índices del campo son fijos (deben coincidir con `ofdm_symbol.py`, lo verifica `SDR/test_inband_control.py`).

### Capa 6 — `MonitoringDashboard`

- Entrada: lectura de todos los topics anteriores (solo observador, read-only)
- Salida: JSON vía WebSocket a clientes externos (laptop remota)
- Decisión de diseño: corre en **proceso separado** del flowgraph crítico (evita que I/O de red lenta hacia un cliente remoto introduzca jitter vía GIL en el hilo de decisión/control — ver README §10, P-cores aislados)
- **Abierto:** no hay puente definido entre los puertos de mensajes PMT (intra-flowgraph) y ese proceso separado (ZMQ/WebSocket). Falta un adaptador explícito PMT→ZMQ.

Paneles: espectrograma, mapa de ocupación + confianza CNN, canal activo/próximo anunciado, historial de saltos, throughput DL/UL, SNR, BER, estado del clasificador.

---

## Tabla resumen de interfaces

| Capa | Entrada | Salida | Tipo |
|---|---|---|---|
| 1 — RadioInterfaceDatos | stream `gr_complex` (TX1) | stream `gr_complex` (RX1) | streaming |
| 1 — RadioInterfaceSensado | msg `capturar` (PMT duración, frecuencia opcional) | msg `captura` (PMT `gr_complex[N]`) | mensajes |
| 2 — SpectralSensor | msg `ventana` + msg `captura` (I/Q + metadata) | msg `capturar` + msg `mapa_actualizado` | mensajes |
| 3 — ChannelClassifier/Map | I/Q + f_LO + piso (o `float32[384]`) | `dict` por canal visible → `mapa_actual()` | llamada síncrona desde la Capa 2 |
| 4 — CognitiveEngine | `mapa_actual()` + msg `snr_slot` + Formato C | msg `orden_control` (A, B, D), msg `ventana` | mensajes |
| 5 — InbandControlTX | msg `orden_control` + stream `gr_complex[512]` | stream `gr_complex[512]` (pass-through modificado) | mixto |
| 5 — InbandControlRX | stream `gr_complex[512]` ecualizado + índice de símbolo | msg `control_recibido` (PMT, CRC OK y confirmado) | mixto |
| 6 — MonitoringDashboard | lectura de todos los topics | JSON/WebSocket | observador, proceso separado |

---

## Huecos abiertos (pendientes de decidir antes de implementar)

1. **Puente PMT ↔ ZMQ/WebSocket** para que la Capa 6 (proceso separado) escuche sin bloquear el flowgraph.
2. Reparto de código entre `GATEWAY/` y `CLIENTE/` para el protocolo de control compartido (evitar que `CLIENTE/` importe módulos de `GATEWAY/`).
3. Dependencia de `torch` si `SpectralSensor` importa `IA/nucleo.py` en el Gateway de campo (la inferencia solo necesita ONNX Runtime y NumPy).
4. NAT vs IP pública ruteada en el tramo Internet↔`tun0` del Gateway (depende de la asignación del ISP/RNP).
5. MTU efectiva de `tun0` (ver "Decisiones abiertas de este tramo").
6. Un `tun0` por nodo (full-duplex) vs dos dispositivos TX/RX: probablemente uno basta, falta confirmar.
7. **Trama de slot en GNU Radio:** preámbulo, cabecera PHY, ecualización y control alineado están diseñados (`README.md` §5.4) e implementados en Python en la Prueba 16. Falta el bloque GNU Radio y que la cadena de las Pruebas 11-15 (`rx_chain.py`) lea la modulación de la cabecera en vez de recibirla como conocida.
8. **Interpolación/diezmado ×3 y filtro de canal** entre la tasa OFDM (6.144 MSPS) y la interfaz (18.432 MSPS), en ambos nodos. Falta implementarlos y medir su costo de CPU en el Orange Pi 5.
9. **Mensaje `snr_slot`:** definido (Capa 4); el estimador existe en la Prueba 16 (`snr_pilotos_db`), falta publicarlo desde la cadena RX.

---

## Plan de pruebas — tramo Internet/Router → GNU Radio

Orden pensado para aislar el tipo de falla en cada fase, en vez de depurar el sistema completo a ciegas. Hay 3 fronteras que fallan distinto: **kernel↔GNU Radio** (`tun0`↔`tuntap_pdu`: permisos, rutas, MTU), **PDU↔streaming** (MAC/FEC/MOD↔Carrier Allocator: framing, longitud, tags), **streaming↔RF** (Capa 1 con SDR real: hardware, timing, calibración).

Fases 4 y 5 necesitan bladeRF físico (la Fase 4 se detalla en `claudedocs/brief_pruebas_banco_cableado_fullduplex.md`). Fase 6 (proceso único) se puede armar sin SDR sustituyendo `RadioInterfaceDatos` por una fuente/sumidero nulo o el loopback de Fase 3, aunque no valida la parte de hardware real.

### Fases 1-3 — Sin SDR (✅ 16/16 aprobadas)

1. **Unitarias** (pruebas 1-7): `tun0`, `tuntap_pdu` lectura/escritura, MAC, FEC, MOD/DEMOD, frontera PDU↔Tagged Stream.
2. **Integración por pares** (8-11): `tun0`→MAC, MAC→FEC→MOD→stream, TX completo hasta antes del SDR, RX completo alimentado con la salida del TX.
3. **Loopback digital completo** (12-16): TX→RX con tráfico real por `tun0`, con canal sintético de errores, paquete mayor que un slot (fragmentación), throughput sostenido por modo y trama de slot completa (preámbulo, cabecera PHY, ecualización y control alineado) sobre un canal con CFO y multitrayecto.

Detalle, evidencia y estado de cada prueba en `TRANSMISION/pruebas/README.md`.

### Fase 4 — Con SDR real, en banco, cable/atenuador (requiere hardware)

| # | Prueba | Qué confirma |
|---|---|---|
| 17 | TX→cable/atenuador→RX del mismo bladeRF (o dos bladeRF por cable) | El hardware real (DAC/ADC, up/down-conversion) no rompe lo validado en Fase 3 |
| 17b | Re-sintonía del LO de RX y ventanas de silencio | Mide T_retune; confirma que RX1 y RX2 se mueven juntos y si RX y TX comparten tasa; valida VS1/VS2 y la re-sincronización posterior |
| 17c | Tasa de interfaz 18.432 MSPS con filtro de canal | Sin pérdidas de muestras por USB (~55 Msps en el Gateway); emisión fuera de canal frente al Art. 10 (−42.8 dBm/100 kHz) |
| 18 | Orden de salto simulada a mitad de transmisión | Pérdida de paquetes acotada a la ventana de guarda de 10 ms |
| 19 | bladeRF Gateway ↔ bladeRF Cliente real, por cable | Interoperabilidad de driver/calibración antes de exponerlo a la antena (mismo modelo en ambos, riesgo reducido) |

### Fase 5 — Con antena (requiere hardware, empalma con Fase 3 del cronograma del proyecto)

| # | Prueba | Qué confirma |
|---|---|---|
| 20 | Enlace corto real (misma azotea) | BER/throughput real vs. link budget de §9.1. A ~30 m la PRx ronda −22 dBm: correr con el PA apagado o con atenuación, nunca a potencia nominal, y medir antes el acoplamiento TX→RX propio (`riesgos_arquitectura_transmision.md`, Problema 6b) |

### Fase 6 — Integración final en un solo proceso

| # | Prueba | Qué confirma |
|---|---|---|
| 21 | Ensamblar TX+RX+MAC+FEC+MOD+`tuntap_pdu` en un único `gateway_flowgraph.py`, con afinidad a P-cores (§10) | Sin regresión de throughput/latencia respecto a las pruebas por partes; jitter dentro del presupuesto |
| 22 | Carga sostenida (horas) sobre el proceso único | Sin fugas de memoria ni degradación progresiva — condición para dejarlo corriendo en campo |

---

*Este documento resume decisiones de arquitectura de software para las capas 1-6, discutidas y corregidas en sesiones de diseño. Para hardware, link budget, cronograma y estado del proyecto, ver `README.md`. Para la Capa 3 ya implementada, ver `IA/README.md`.*

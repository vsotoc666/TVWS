# Esquema de transmisión del banco cableado: 4a-3 (HD TDD) y 4a-4 (FD). Especificación v6

Propuesta de `tvws-transmision-proposer`, 14/12/2026.

- **No está aplicada al repo ni aprobada.** La aprobación técnica la decide `tvws-transmision-verifier`.
- v6 = v5 (confirmada con menores en la quinta verificación) más las **decisiones de la ronda 6**, que el coordinador comunicó como delegadas por el usuario con un criterio: robustez del enlace (tolerancia a pérdidas) antes que throughput. Esas decisiones están en §0.2 y no se reabren acá.
- **Toda cifra que depende del largo de símbolo o de trama se re-simuló con CP 1/4** (ESQ/`logs6/`). Las cifras de CP 1/8 de las versiones anteriores solo aparecen marcadas como históricas o como sensibilidad del verificador (§9.3, paso 5).
- Las tablas de cambios entre versiones están en §16 (v2→v3), §17 (v3→v4), §18 (v4→v5) y §19 (v5→v6).

Marcas usadas en el texto:

| Marca | Significado |
|---|---|
| **[V]** | verificado por simulación o código (se indica el script y el log) |
| **[C]** | cálculo |
| **[S]** | supuesto (a medir o a decidir) |

`ESQ/` = `/tmp/claude-1000/s/890697729072/scratchpad/esquema/`. Los logs de esta versión están en `ESQ/logs6/`. El código de las versiones v2-v5 (CP 1/8) se reproduce con `ESQ_CP=18`; las copias de la v5 están en `ESQ/viejos/v5/`.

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
| D-A | **Adoptada.** El control UL va en **#252/#253/#259** en la rejilla común, igual en campo y en banco. El DC #256 sigue nulo y el DL sigue en #254/#255/#257 a +3 dB. Razones: una sola trama en todas partes, sin mapeo que dependa del modo; control robusto sin SIC; 4a-3 valida la trama exacta de campo | Pool de 454 en todas partes (§1.1). Cambios a `CLAUDE.md`, `README.md` y `SDR/inband_control.py` listados en §12.3 |
| D-B | **Rechazada.** El banco usa **CP 1/4**, igual que el campo. CP 1/8 queda descartado | Una sola numerología (§1.2). La trama FD se rehízo con 20 símbolos de 640 muestras y guarda común de 430 (§9.1). Desaparece la regresión 4a-3 con CP 1/4 (§13.2) y la propuesta MT-30 (§14) |
| §0.3 | **Aceptado.** Se aplican los tres cambios a `TRANSMISION/ESQUEMA_POR_CABLE/README.md` | Texto de reemplazo en §0.3, actualizado a v6 |
| Vida HARQ | Se sube para cubrir la pérdida del preámbulo de una retransmisión | **15 ciclos = 30 tramas FD = 64.6 ms** desde la 1.ª transmisión, con regla explícita (§6.4) |
| TX | En operación el TX nunca se deshabilita: manda ráfagas de ceros. Solo se deshabilita al arrancar o al parar, y después se re-estiman Ĥ_SI y el tono antes de habilitar FD | §9.3 paso 5 y criterio 12 de la Prueba 17 |

### 0.3 Cambios a `TRANSMISION/ESQUEMA_POR_CABLE/README.md` (aceptados; texto de reemplazo)

| Texto vigente | Dónde | Reemplazo |
|---|---|---|
| 4a-4: "Nada en la trama — cambia solo el scheduling" | §1.1, tabla de esquemas | "4a-4 usa la misma trama de slot que 4a-3 y el campo (CP 1/4, 20 símbolos, control DL en #254/#255/#257 y UL en #252/#253/#259 con el conjunto de la otra dirección nulo, también en el preámbulo). Cambia el scheduling: tramas continuas de 20 símbolos más 430 muestras de guarda (13230 muestras, medio ciclo TDD); el UL empieza en el símbolo 10 de la trama DL y la guarda de 430 muestras ocupa el mismo intervalo absoluto en las dos direcciones, así que el UL lleva la guarda entre sus símbolos 9 y 10" |
| Criterio 2 de 4a-4: el control remoto se decodifica "en los mismos bins" que el propio fugado | §1.2 | "El receptor decodifica el control del nodo remoto en su conjunto de bins (DL #254/#255/#257, UL #252/#253/#259), con el conjunto propio nulo, con los umbrales del esquema (§9.5-§9.6 de la especificación): sin SIC, SIR_in ≥ −4 dB; con SIC, SIR_in ≥ −24 dB" |
| Criterio 0 de 4a-4: gate de aislamiento intra-chip ≥ ~90-110 dB (también "~90-110 dB necesarios" en §1.1) | §1.2 y §1.1 | "Gate por SIR_in en el puerto RX. Con ganancias TX iguales en los dos nodos, SIR_in = I − A (I = aislamiento intra-placa TX→RX medido en MT-11, A = atenuación del cable). Requisito: I ≥ A + gate(MCS), con el gate de §9.6; I ≥ A − 4 dB para el control sin SIC (canal de rescate). Con A = 20 dB: I ≥ −4.0 dB (MCS0-3), −3.0 (MCS4), +1.3 (MCS5), +2.8 (MCS6), +4.2 (MCS7), +8.9 (MCS8), +11.2 dB (MCS9), e I ≥ 16 dB para el control sin SIC. Las cotas negativas se cumplen con cualquier aislamiento físico. El RX no debe saturar con la SI (MT-05). La cifra de 90-110 dB es del enlace de campo con antenas (pérdida de trayecto ~100 dB y sin SIC) y no aplica al banco" |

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

## 4. Cabecera PHY v2 (10 B) [V `ESQ/sim_cab_harq.py`]

| Campo | Bits | Contenido |
|---|---|---|
| MCS | 4 | 0..9; 10..15 reservados (§4.1) |
| N_frames | 3 | 0..4; 5..7 reservados |
| largo_i, i = 0..3 | 4 × 11 | Bytes del frame MAC i, incluida su cabecera de 5 B; 0..2047 |
| bitmap_ACK | 4 | |
| ACK_ref | 3 | §6.3; 7 = sin ACK |
| bitmap_RTX | 4 | |
| versión | 2 | **01** = PHY/MAC v2 (antes "reservados"; ver §5.3) |
| CRC-16 | 16 | CCITT sobre los 64 bits anteriores |
| **Total** | **80 = 10 B** | |

Codificación:

- 80 + 6 bits de cola = 86 bits → tasa 1/2 → 172 bits codificados, BPSK, en las 397 subportadoras de n=1.
- Repetición cíclica: 2 copias completas más los primeros 53 bits de una tercera (397 = 2 × 172 + 53).
- El RX combina las 2 o 3 copias de cada bit (MRC) antes de decodificar.

HER [V; modelo por subportadora, no depende del CP]:

| SNR/sc | AWGN v1 | AWGN v2 | eco40 v1 | eco40 v2 |
|---|---|---|---|---|
| −4 dB | 0.064 | 0.033 | 0.156 | 0.095 |
| −3 dB | 0.0057 | 0.0047 | 0.027 | 0.014 |
| −2 dB | 0 | 0 | 0.0017 | 0.0013 |

### 4.1 Comportamiento del RX ante valores reservados

Si la cabecera pasa el CRC pero tiene MCS 10-15, N_frames 5-7, ACK_ref fuera de rango (en HD, 3-6; en FD, 6), versión ≠ 01, o una suma de largos mayor que la capacidad del slot a ese MCS:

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

1. **En el aire la mezcla es improbable, no imposible.** Los frames MAC v2 solo viajan dentro de slots con cabecera PHY v2 (10 B, otro largo y otra repetición). Un receptor v1, con cabecera de 9 B, en general no la decodifica: falla el CRC-16 y descarta el slot. Pero un CRC-16 deja pasar una cabecera ajena con probabilidad ~1/2^16 por slot, así que no es una garantía. Los chequeos de coherencia de la cabecera v1 (`trama_slot.decodificar_cabecera`) bajan esa probabilidad sin anularla. Por eso el campo `versión` (§4), la validación del punto 3 y la migración conjunta de los dos nodos (§12) son las protecciones reales.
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
| FD | **5** | 0..5 | 4 (5 con un preámbulo DL perdido adyacente) |

Valores reservados: 3-6 en HD y 6 en FD; 7 = sin ACK.

Modelo [V `python3 fifo_ack.py solo_detectados`, re-corrido en v6: `ESQ/logs6/fifo_ack.txt`]: el modelo cuenta en oportunidades (tramas o ciclos), no en muestras; lo único que depende de la trama son los d nominales (FD 2 y 3, HD 1 y 2), que `ESQ/vida_v6.py` vuelve a derivar en muestras con la trama de CP 1/4 y dan los mismos valores (`ESQ/logs6/vida.txt`, línea "mapeo"). Resultado: VS1 más un preámbulo DL perdido en cualquier posición entre −6 y +9 tramas (FD) o entre −4 y +5 ciclos (HD): peor ACK_ref FD = 5 (preámbulo perdido en j−1 o j+4), HD = 2. Sin la regla de "solo detectados", FD daría 5 también con pérdidas en j−6..j−2 (`ESQ/logs6/fifo_ack_v3regla.txt`).

**Caso del error que encontró la verificación**, HD, dirección UL→DL, con VS1 en el ciclo k (se omiten DL k y UL k):

- Con la regla v2, el ACK de UL k−2 (portador nominal DL k, omitido) y el de UL k−1 (portador nominal DL k+1) chocaban en DL k+1. El resultado era un NACK espurio en ~1/35 = 2.9 % de los slots UL.
- Con la FIFO: DL k+1 lleva UL k−2 (ACK_ref = 1); DL k+2, nominal de UL k que no existe, lleva UL k−1 (ACK_ref = 1); DL k+3 vuelve a ACK_ref = 0. Resultado: 0 NACK espurios.
- D_max HD = 2 cubre el caso de VS1 + preámbulo perdido adyacente (retraso 2). Dos omisiones adicionales en la misma ventana ya producen un NACK espurio; se acepta, porque ese caso solo agrega un RTX redundante.

En FD, con las 4 tramas DL omitidas desde j, las 4 UL omitidas (j+1..j+4) liberan los portadores DL j+4..j+7. Esos portadores llevan los ACK de UL j−3..j con ACK_ref = 4, y DL j+8 vuelve a 0 [C].

Otras reglas:

- La RTX conserva la posición i y marca bitmap_RTX.
- El RX combina con el buffer de igual (posición, largo); si falla, decodifica solo.
- Una cabecera de portador perdida (HER) hace que venza D_max. El RTX resultante es redundante y lo elimina la deduplicación.

### 6.4 Vida, saltos y ventanas (decisión de la ronda 6)

**Regla de vida (explícita):**

1. **VIDA_HARQ = 15 ciclos = 26460 × 15 = 396 900 muestras = 64.6 ms, en HD y en FD** (en FD son 30 tramas). Se cuenta desde el inicio del slot de la **1.ª transmisión**.
2. El RX descarta el buffer blando de un frame al decodificarlo, al vencer VIDA_HARQ o en un salto.
3. El TX **no programa** una RTX cuyo slot terminaría después de 1.ª + VIDA_HARQ. En ese caso manda el frame como transmisión nueva (bitmap_RTX = 0, contador de intentos en 1), y el RX no combina.
4. Máximo 3 transmisiones por frame dentro de la vida; después el frame vuelve a la cola MAC (o se descarta, según la política de la capa superior).

**De dónde sale el valor** [V `ESQ/vida_v6.py`, `ESQ/logs6/vida.txt`, `ESQ/logs6/vida_doble.txt`]: modelo de eventos con la FIFO de §6.3, los d y RTX de §6.2 derivados en muestras, D_max de §6.3, la VS1, y preámbulos perdidos. Peor tramo de la 1.ª a la 3.ª transmisión, inclusive:

| Caso (VS1 de 4 tramas FD / 1 ciclo HD) | Datos DL, FD | Datos UL, FD | Datos DL, HD | Datos UL, HD |
|---|---|---|---|---|
| VS1 + 1 preámbulo DL perdido que no cae sobre las transmisiones | 16 tramas | **20 tramas** | 9 ciclos | 10 ciclos |
| VS1 + **2.ª transmisión perdida** + 1 preámbulo DL extra en j−10..j+20 | 21 tramas | **25 tramas (53.8 ms)** | 11 ciclos | **12 ciclos (51.7 ms)** |
| VS1 + 2.ª transmisión perdida + 2 preámbulos DL extra (`--doble`) | 22 tramas | 26 tramas (56.0 ms) | 12 ciclos | 13 ciclos (56.0 ms) |
| **VIDA_HARQ** | 30 tramas | 30 tramas | 15 ciclos | 15 ciclos |

- El caso pedido (1.ª → 3.ª con la 2.ª perdida, más un preámbulo DL extra en cualquier posición cercana a la VS1) da **25 tramas FD (53.8 ms) y 12 ciclos HD (51.7 ms), los dos con datos UL**.
- Margen elegido: **+1 RTT** (5 tramas FD, 3 ciclos HD). Con ese margen se llega a 30 tramas FD = 15 ciclos HD = 64.6 ms, que además es el mismo tiempo en los dos modos.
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
- **VS1:** se omiten DL k y UL k. El silencio común es 1 ciclo + 1 guarda = 26890 muestras = **4.377 ms** (80 670 muestras a 18.432 MSPS), por encima de los 4.17 ms (76 800 muestras) necesarios [C]. Se repite cada 35 ciclos (150.7 ms).
- **2DL:1UL:** opción, no es el valor por defecto.

Throughput HD por dirección [C `ESQ/throughput_v6.py`], en Mbit/s, con goodput = MAC × (1 − 1/35 − 0.006) × 0.9:

| MCS | MAC | Goodput |
|---|---|---|
| 0 | 0.82 | 0.71 |
| 1 | 1.65 | 1.43 |
| 2 | 2.48 | 2.15 |
| 3 | 3.31 | 2.87 |
| 4 | 4.96 | 4.31 |
| 5 | 6.62 | 5.75 |
| 6 | 7.45 | 6.47 |
| 7 | 8.27 | 7.18 |
| 8 | 9.93 | 8.63 |
| 9 | 11.04 | 9.59 |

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

### 9.2 Regla de habilitación del UL y VS1

Silencio común cuando el Gateway omite N tramas DL desde la trama j [C]:

| N | "UL k+1 tras DL k": 13230·(N−1) − 6400 muestras | "UL k tras DL k": 13230·N − 6400 muestras |
|---|---|---|
| 2 | — | 20 060 = 3.265 ms, **menos que 4.17 ms** |
| 3 | 20 060 = 3.265 ms, **menos que 4.17 ms** | 33 290 = 5.418 ms |
| 4 | **33 290 = 5.418 ms** (99 870 muestras a 18.432 MSPS) | 46 520 = 7.572 ms |

(El silencio va del fin del último UL transmitido, (j+1)·13230 + 6400 con la primera regla, al inicio del DL j+N.)

**Elección: "UL k+1 tras DL k" con 4 tramas omitidas** (2 ciclos, empezando en trama par). Motivos:

- Presupuesto de reacción RX→TX, desde el fin de la cabecera DL k:
  - "UL k tras DL k": 6400 − 1280 = 5120 muestras = **0.833 ms**.
  - "UL k+1 tras DL k": 13230 + 6400 − 1280 = 18350 muestras = **2.987 ms**.
  - Lo mide **MT-14**, cuyo criterio actual es p99 < 2.08 ms (1 slot) y ya menciona FD. Propongo agregarle umbrales FD (§14): p99 < 0.83 ms para "UL k tras DL k" y < 2.98 ms para "UL k+1 tras DL k".
- 3 tramas son 1.5 ciclos y desalinean la VS1 respecto del ciclo de control.
- Con el criterio de robustez de la ronda 6 se prefiere la regla con más margen de reacción, aunque cueste la cuarta trama (1.4 % del throughput FD).

La VS1 cada 70 tramas cuesta 4/70 = 5.7 %. Si MT-14 en el Orange Pi da p99 < 0.83 ms, se puede pasar a "UL k tras DL k" con 3 tramas (no se propone).

**Fuga del TX propio durante la VS1.** Como el TX queda habilitado mandando ceros (§9.3, paso 5), su fuga de portadora (−32 dBc respecto de la potencia TX, típica) sigue presente durante la VS1 y llega al RX2 por el aislamiento intra-chip. Cae en la frecuencia del LO TX, que en la VS1 (LO en el centro del canal activo) es el DC de la captura, zona que `agrupar_por_canal` ya excluye [S: MT-09 mide la fuga con el TX en ceros; MT-11 el aislamiento hacia RX2].

### 9.3 SIC [V `ESQ/sim_fd6.py`, `ESQ/sirhi7.py`, `ESQ/prof6.py`]

**Algoritmo (sin cambios de la v5, salvo el paso 5):**

1. **Estimación de Ĥ_SI sobre todos los bins propios conocidos** (datos, pilotos, preámbulo y control propios), con suavizado en el dominio del retardo (17 taps, −4..12) y promedio sobre **M = 20 tramas** (43.1 ms; el canal de SI por cable es estático).
2. **SIC adaptativa por ρ.**
   - ρ es la SNR de estimación de la SI en la primera pasada (sin CPE, insesgada): ρ = (Σ|ĥ_l|² − L·σ̂²_tap) / (L·σ̂²_tap), calculada en línea a partir del residuo del ajuste.
   - Con la trama de CP 1/4 [V `ESQ/logs6/sirhi_*.txt`]: SIR_in +40 → 1.4-2.8 dB; +30 → 10.2-10.8; +20 → 20.1-20.3; +10 → 30.1; 0 → 39.9; −10 → 48.2; ≤ −20 → 52-53 dB (satura).

   | ρ (con histéresis ±2 dB) | Modo |
   |---|---|
   | < 10 dB (apaga en < 8, enciende en > 12) | SIC apagada |
   | 10-30 dB (frontera de subida 32, de bajada 28) | CPE de la SI una por trama |
   | ≥ 30 dB | CPE por símbolo (2 pasadas + ajuste lineal por trama) |

   - **Periodo de decisión:** el modo solo cambia en la trama siguiente a cada VS1 (cada 70 tramas, ~151 ms), con el ρ de la ventana de M = 20 tramas.
   - Los umbrales 10 / 30 dB dependen de M = 20 y del número de observaciones por trama (~454 × 20). Con la trama de CP 1/4, ρ en SIR_in +30 y +10 queda a 0.2-0.8 dB de los umbrales (10.2-10.8 y 30.1): en esos dos puntos el modo lo decide la histéresis y el modo previo. Por eso el criterio 11 de la Prueba 17 barre esos puntos.
   - Cerca de ρ ≈ 10 dB (SIR_in ≈ +30 dB) el modo no es óptimo: en el Cliente, SIR_in +30 con CPE por trama da 33.7 dB (Gateway 36.0), contra 29.5 sin SIC [V]. Se acepta porque en ese punto el SINR ya es ≥ 30 dB.
3. **Reconstrucción en el tiempo:** ŝ = conv(x_propio, ĥ_SI)·e^{j·CPE(n)} + **tono propio de dos componentes**:
   - a·e^{j·CPE(n)}: fuga de portadora del TX propio, que pasa por el canal de SI y sigue la fase relativa LO TX/LO RX.
   - b: componente **estática del lado RX** (auto-mezcla del LO de RX y DC residual del ADC), que no sigue la CPE.
   - a y b se estiman por LS conjunto sobre el bin DC de las M tramas.
   - Con un DC estático de −20 dB respecto del deseado, el modelo de una componente baja el SINR del control DL del Cliente de 11.3 a 9.8 dB; el de dos componentes lo devuelve a 11.2 dB (SIR_in −30, CFO 0.12, M = 20) [V `ESQ/tono6.py`, `ESQ/logs6/tono_*.txt`; tabla en §9.5].
   - **Estado del seguimiento de DC del AD9361** (RF DC / BB DC tracking): se fija y se registra en MT-09 y MT-21 (§14).
4. **Orden:** la resta se hace antes de desrotar el CFO del deseado.
5. **TX siempre habilitado en operación (decisión de la ronda 6) y cobertura temporal de la reconstrucción.**
   - **En operación el TX nunca se deshabilita.** Donde no hay trama propia (guarda de 430 muestras, tramas omitidas alrededor de la VS1, trama sin datos) el TX manda **ceros** con el módulo habilitado. La fuga de portadora existe entonces todo el tiempo, y el tono (a y b) se reconstruye en **todas** las muestras, con la última CPE estimada donde no hay señal propia. La parte de datos, conv(x_propio, ĥ_SI), solo existe donde hay señal propia.
   - **El TX solo se deshabilita al arrancar o al parar el enlace.** Secuencia de arranque: (1) TX habilitado; (2) el enlace corre en **HD** (misma trama, 4a-3) mientras se estiman Ĥ_SI y el tono con M = 20 slots propios (en HD el RX también captura durante el slot propio, y el deseado no está, así que la estimación es limpia), ≈ 86 ms; (3) recién entonces se habilita FD, en el modo de SIC "CPE por símbolo" (§9.3, paso 2), y el primer ρ con el deseado presente se mide en la primera VS1. Parada: se vuelve a HD y después se deshabilita el TX. Cualquier deshabilitación del TX (o cambio de ganancia TX) invalida Ĥ_SI y el tono: se repite la secuencia de arranque.
   - **Por qué no se deshabilita en las tramas omitidas (sensibilidad).** Si el TX se deshabilitara en el hueco de la VS1, la reconstrucción del tono tendría que cortarse en el mismo instante. El verificador midió, con CP 1/8, que un corte adelantado 64 muestras deja al Cliente en 312/320 palabras, y que no cortar deja 286/320 (`/tmp/claude-1000/s/890697729072/scratchpad/verif6/hc_-64.txt`, `h_cli_sc.txt`; el Gateway en `hg_*` y `h_gw_*`). Con CP 1/4 lo repetí [V `ESQ/borde6.py`, `ESQ/logs6/borde_*_deshab*.txt`, 320 palabras, SIR_in −27, CFO 0.12]:

     | Caso (tramas propias 30-33) | Gateway | Cliente |
     |---|---|---|
     | TX deshabilitado, corte exacto | 320/320 | 320/320 |
     | TX deshabilitado, corte 64 muestras antes | 320/320 | **315/320** (fallos en las tramas 30 y 34) |
     | TX deshabilitado, sin corte | 320/320 (control en el hueco 8.7 dB) | **286/320** (control en el hueco −0.5 dB) |
     | **TX habilitado en ceros (la regla)** | 320/320 | 320/320 |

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
- **Salvaguarda:** en cada VS1, el Gateway compara el SNR por residuo de los pilotos del deseado con y sin la resta. Si la resta empeora el SNR en más de 0.5 dB, la SIC queda apagada hasta la siguiente comparación (con la misma histéresis de período).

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

La reconstrucción del tono en el hueco, con la última CPE, no degrada ninguna trama vecina: la peor trama queda a 0.1 dB de las lejanas.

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
- **Canal de rescate sin SIC:** SIR_in ≥ −4 dB, o sea I ≥ A − 4 = 16 dB. Si no se cumple, FD solo con SIC verificada (ρ ≥ 30 dB) en cada VS1.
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
- En tiempo: ≈ 5.1 s al MCS0 (CP 1/4, la única numerología). MCS0 todavía **no existe en el repo**; hoy la Prueba 05 usa BPSK 1/2 sin la trama de slot.

**Regla de doc canónico.** Las cifras del bug viven **solo** en el README de la Prueba 05; (b) y (c) enlazan.

**(a) `TRANSMISION/pruebas/fase1_unitarias/prueba05_fec_roundtrip/README.md`**, nueva subsección después de "Arnés de pruebas: `top_block` persistente":

> ### Límite de 2²³ símbolos de `decode_ccsds_27_fb` (hallazgo 13/12/2026)
> El bloque falla de forma permanente a partir de 2²³ = 8 388 608 símbolos blandos acumulados en la
> misma instancia (≈ 350 frames de 1500 B a tasa 1/2), probablemente por desborde de la métrica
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
| Vida HARQ (15 ciclos, §6.4) | 64.6 ms |
| Evacuación ~250 ms | ~58 ciclos |

- D0, Targeted Rendezvous y Formato C no cambian (el Formato C cambia solo la definición del SNR).
- El `PlanificadorControl` salta los 2 ciclos de la VS1 FD.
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
- `prueba10_ofdm_tx/test_ofdm_tx.py`: líneas 155-166 y 216 (`test_pilotos_mas_datos_suman_457` → 454; control por dirección). `prueba10_ofdm_tx/README.md`.
- `prueba11_rx_completo/rx_chain.py`: líneas 34-43 (`CONTROL_IDX` por dirección) y su README. `prueba11_rx_completo/test_rx_completo.py`: línea 61 (desempaqueta `mod_scheme` de `frame_mac_a_payload`).
- `prueba13_canal_sintetico/canal_sintetico.py`: líneas 25 (importa `MOD_BPSK`), 39 (`encapsular(..., MOD_BPSK)`) y 51 (desempaqueta `mod_scheme_rx`); `test_canal_sintetico.py`: línea 43.
- `prueba16_trama_slot/trama_slot.py`: `IDX_PREAMBULO` (líneas 72-73) sin los seis bins de control; control por dirección (líneas 43 y 262-263); cabecera v2 con repetición cíclica; estimador nuevo (taps −8..135); `snr_residuo` en lugar de `errores_piloto_loo` / `FACTOR_LOO`; test de 25 casos por dirección.

**MAC (migración atómica, §5.3)**

- `prueba04_mac_encap_decap/mac_frame.py`: `encapsular` (líneas 78-90); `decapsular` (líneas 93-111, validación de `tipo` y de los bits 4-7); `fragmentar` (líneas 114-140, criterio por capacidad, frag_idx); `reensamblar` (línea 143 en adelante, por frag_idx); constantes `MOD_*` → `TIPO_*`.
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
- `claudedocs/riesgos_arquitectura_transmision.md`: Problema 3 (§10 c); línea 400 (ciclo 4.307 → 26460 muestras); revisión del 10/12, ítem 1 (control en #254/#255/#257 en las dos direcciones → rejilla común, D-A cerrada el 14/12/2026 con su motivo); SNR LOO inválido (Problemas 8 y 9). El ítem 15 no cambia (D-B rechazada).
- `SPECS EQUIPOS/SDR_ENLACE`: agregar EVM TX −40 dB / RX −42 dB (típicos, 800 MHz, referencias 19.2/30.72 MHz, AD9361 Rev. G Tabla 1), aclarar que la Tabla 1 no publica imagen TX, y agregar IRR RX ≈ −54 dB (calculada a partir de 0.2 % / 0.2°).
- `claudedocs/protocolo_mediciones.md`:
  - MT-02: el procedimiento usa `ccsds_fec.py` y los criterios son ≥ 5.6 Mbit/s (TDD) y ≥ 11.5 Mbit/s (FD); los dos quedan obsoletos. Cambiar a `fec.cc_decoder` (§2.2) y a **≥ 11.1 Mbit/s** en TDD (MCS9: 7150 × 8 × 5/6 = 47 667 bits de información por ciclo de 4.306640625 ms, en la dirección que decodifica el nodo) y **≥ 22.2 Mbit/s por dirección** en FD (2 tramas por ciclo), o el máximo MCS que se habilite en el Orange Pi 5.
  - MT-09: medir el ancho de la fuga DC sobre **los seis** bins de control (#252, #253, #254, #255, #257, #259), registrando el estado del seguimiento de DC del AD9361 (RF/BB DC tracking) y la componente estática b del lado RX (§9.3, paso 3); medir también la fuga con el TX habilitado mandando ceros (§9.2 y §9.3, paso 5).
  - MT-17: pasar a MCS 0-9 (§2.1) y al SNR por residuo (§3).
  - MT-14: agregar Δ_loop en (b) y los umbrales FD (§9.2): p99 < 0.83 ms ("UL k tras DL k") y < 2.98 ms ("UL k+1 tras DL k").
  - MT-21: agregar #252/#253/#259; medir ρ, G y E; registrar el estado del seguimiento de DC.
  - Nueva MT-31 (§14).
- `TRANSMISION/pruebas/README.md`: Prueba 5 (§10 b), Pruebas 17 y 18, lista de migraciones.
- `TRANSMISION/ESQUEMA_POR_CABLE/README.md`: los tres reemplazos de §0.3.
- `claudedocs/brief_pruebas_banco_cableado_fullduplex.md`: gate §9.6, SIC adaptativa, trama FD de 13230 muestras con guarda común, VS1 de 4 tramas, TX siempre habilitado en operación.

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
2. **Modelo**: SINR de datos dentro de ±1.5 dB del modelo §9.4. G sale del criterio 1. E se calibra **en SIR_in = 0** de la misma corrida (CPE por símbolo); para la región de CPE por trama se calibra E en SIR_in = +20.
3. **Nunca peor que sin SIC**: SINR(con SIC) ≥ SINR(sin SIC) − 0.5 dB en **todos** los puntos del barrido.
4. **Control sin SIC**, en las dos direcciones (UL en el Gateway, DL en el Cliente): 0 fallos en ≥ 299 palabras por punto en SIR_in = −5 dB, para cada esquina de Δ ∈ {−120, +4} × CFO ∈ {0, 0.12}. Evidencia: 320/320 en las 8 esquinas (`ESQ/logs6/nosic_*_-5.txt`). Los puntos fuera de ese rango (Δ = +16, SIR_in −10) se reportan pero no se exigen.
5. **Control con SIC**, en las dos direcciones, con M = 20:
   - Se exige 0 fallos en ≥ 600 palabras por punto en SIR_in = **−27 dB** (piso medido de §9.5), en cada esquina de Δ ∈ {−120, 0, +4} × CFO ∈ {0, 0.12}. Evidencia [V, CP 1/4]: 600/600 en las 12 esquinas, `ESQ/logs6/ctl_gw_<Δ>_<CFO>_-27.txt` y `ESQ/logs6/ctl_cli_<Δ>_<CFO>_-27.txt`.
   - El gate operativo de −24 dB (−27 dB más 3 dB de margen elegido) también se verifica, con 0 fallos en ≥ 600 palabras en las mismas 12 esquinas. Evidencia [V, CP 1/4]: 600/600 en las 12, `ESQ/logs6/ctl_*_-24.txt`.
   - Se reportan sin exigirse −30 y −33 dB (`ESQ/logs6/ctl_*_-30.txt`, `ctl_*_-33.txt`).
6. **Ninguna palabra aceptada falsa**: 0 palabras con CRC correcto y contenido distinto del transmitido, en todo el barrido (en mis corridas: 0).
7. **PER con el gate**: con el gate §9.6 aplicado, PER de 1500 B ≤ 10 % al primer intento y ≤ 1 % tras HARQ.
8. **VS1 FD**: 4 tramas DL omitidas desde una trama par, regla "UL k+1 tras DL k". El Cliente no transmite durante el silencio. El silencio común dura 33 290 muestras a 6.144 MSPS = 99 870 muestras a 18.432 MSPS (5.418 ms), y debe ser ≥ 76 800 muestras a 18.432 MSPS (los 4.17 ms que requiere la captura VS1).
9. **Regla de habilitación del UL**: si se borra el preámbulo del DL k, el Cliente no transmite el UL k+1.
10. **Preámbulo y geometría**:
    - El preámbulo propio no tiene energía en los seis bins de control. Con SIR_in −10 dB, Δ 0, CFO 0 y sin SIC, el control deseado da 0 fallos en ≥ 299 palabras en los dos lados (referencia: 320/320, 30.7 dB; con el preámbulo de hoy, 174/320 y 186/320) [V `ESQ/logs6/pre_*.txt`].
    - La guarda de 430 muestras cae en el mismo intervalo absoluto en las dos direcciones: los inicios de símbolo propios y deseados coinciden (Δ = 0) en toda la trama.
11. **Adaptación de la SIC**: el modo (apagada / CPE por trama / CPE por símbolo) solo cambia en la trama siguiente a una VS1.
    - **Estado inicial (M6):** la prueba arranca desde un estado convergido. FD se habilita después de la estimación en HD (§9.3, paso 5) en "CPE por símbolo"; el cambio de modo que pueda ocurrir en la **primera** VS1 después de habilitar FD **no se cuenta**. El conteo empieza después de esa primera VS1.
    - **Barrido lento**: SIR_in variando 1 dB por VS1 (~151 ms) entre +40 y −10 dB, ida y vuelta. Exige exactamente un cambio de modo por cruce de cada umbral en cada sentido.
    - **Oscilación**: SIR_in oscilando ±1.5 dB alrededor de los puntos con ρ = 10 dB y ρ = 30 dB (SIR_in ≈ +30 y +10 dB con CP 1/4, §9.3), con periodo de 2 VS1, durante ≥ 20 VS1. Exige **0 cambios de modo**.
12. **Bordes de la VS1 y TX siempre habilitado** (decisión de la ronda 6):
    - **Requerido:** el TX propio omite 4 tramas mandando ceros con el TX habilitado y se reanuda, mientras el deseado sigue transmitiendo. En las tramas del deseado que se solapan con el hueco y con la reanudación, el control cumple el criterio 5 y el SINR de datos no queda más de 1 dB por debajo del de las tramas lejanas al hueco. Referencia: 320/320 en los dos lados, peor trama a 0.1 dB de las lejanas (`ESQ/logs6/borde_*_ceros.txt`).
    - **Requerido (secuencia de arranque):** con el TX recién habilitado, el nodo no decodifica en FD hasta completar M = 20 slots propios de estimación en HD; la prueba verifica que ninguna palabra de control ni ningún frame se decodifica con una Ĥ_SI o un tono estimados antes de la última habilitación del TX.
    - **Requerido (detección de deshabilitación):** si el TX se deshabilita durante la operación (caso de falla), la SIC lo detecta por el estado del módulo TX y el nodo vuelve a HD hasta repetir la estimación. Se reporta, sin exigir, la sensibilidad al corte del tono (TX deshabilitado con corte exacto, adelantado 64 muestras y sin corte; referencia en §9.3, paso 5).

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
  - **Caso VS1 en FD**: ACK_ref = 4 sin vencer D_max.
  - **VS1 + preámbulo DL perdido adyacente**: ACK_ref = 2 (HD) / 5 (FD) sin NACK espurio.
  - Un slot no detectado no genera ACK y no deja retraso permanente en la cola (`ESQ/fifo_ack.py` como referencia).
- Vencimiento de D_max.
- Cabecera de portador perdida → RTX redundante deduplicada.

Vida (§6.4) y salto:

- VIDA_HARQ = 15 ciclos (HD) = 30 tramas (FD) desde la 1.ª transmisión.
- **Casos exigidos** (referencia `ESQ/vida_v6.py`), en las dos direcciones de datos: VS1 + 2.ª transmisión perdida + un preámbulo DL perdido en cualquier posición entre j−10 y j+20 → la 3.ª transmisión se combina con las dos anteriores (peor: 25 tramas FD, 12 ciclos HD). Con dos preámbulos DL perdidos además de la 2.ª transmisión (peor: 26 tramas FD, 13 ciclos HD) también.
- Una RTX que terminaría después de 1.ª + VIDA_HARQ sale como transmisión nueva (bitmap_RTX = 0) y el RX no combina.
- Vaciado de HARQ y de la FIFO al saltar.

Cabecera:

- RX ante MCS reservado o versión ≠ 01: descarta el slot y procesa el control.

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
| MT-09 | Ancho de la fuga DC: si afecta a alguno de los seis bins de control (#252, #253, #254, #255, #257, #259). Fija el estado del seguimiento de DC del AD9361. Medir también la fuga con el TX habilitado en ceros (§9.2, §9.3 paso 5) |
| MT-11 | Aislamiento intra-placa TX1→RX1: P_SI en el puerto RX, para SIR_in |
| MT-14 | Latencia RX→TX: (b) más Δ_loop para el TA; umbrales FD nuevos, p99 < 0.83 ms ("UL k tras DL k") y < 2.98 ms ("UL k+1 tras DL k"); T_ack y T_rtx ≤ 3.265 ms (§6.2) |
| MT-16 | Referencia común CFO/SFO (sin ella, +0.97 dB de pérdida de estimación: 0.50 → 1.47 dB, §3) y deriva de la rejilla FD (§9.7) |
| MT-17 | Curvas PER vs SNR (umbrales de §2.1 en hardware, MCS 0-9) y validación del SNR por residuo. Hoy cubre solo BPSK/QPSK/16-QAM y SNR por pilotos: actualizar |
| MT-21 | Degradación FD: SIR_in tolerable, G, E y ρ, control en #252/#253/#259 y #254/#255/#257, estado del seguimiento de DC. Mide EVM relativa (degradación), no el piso absoluto |
| MT-20 | Guarda TDD alcanzable: confirma la guarda de 430 muestras (70 µs), la misma en HD y en FD. **No** sirve para SIR_in |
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
| E5 | ACK_válido de 1 bit | ACK_ref relativo al nominal + FIFO (solo slots detectados); D_max HD = 2, FD = 5 |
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

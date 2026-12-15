# Esquema de transmisión del banco cableado: 4a-3 (HD TDD) y 4a-4 (FD). Especificación v3

Propuesta de `tvws-transmision-proposer`, 13/12/2026.

- **No está aplicada al repo ni aprobada.** La aprobación la decide `tvws-transmision-verifier`; los cambios de decisión de §0.2 los decide una persona.
- v3 = v2 corregida según la segunda verificación independiente (H1-H13). La tabla de cambios entre versiones está en §16.

Marcas usadas en el texto:

| Marca | Significado |
|---|---|
| **[V]** | verificado por simulación o código (se indica el script) |
| **[C]** | cálculo |
| **[S]** | supuesto (a medir o a decidir) |

`ESQ/` = `/tmp/claude-1000/s/890697729072/scratchpad/esquema/`.

---

## 0. Alcance, decisiones que se respetan y decisiones que esta propuesta CAMBIA

### 0.1 Decisiones que no se reabren

- TDD de campo (Problema 1).
- Código convolucional K=7 (133,171) (Problema 3; cambia el decodificador y el patrón de perforado, no el código).
- Pilotos comb stride 8 (Problema 4).
- Regla "el frame cabe en el slot al MCS vigente" (Problema 5).
- DC = #256 nulo.
- Control in-band sin canal fuera de banda.
- FD (4a-4) es solo de banco.

### 0.2 Cambios de decisión cerrada: PENDIENTES DE APROBACIÓN HUMANA

| # | Decisión vigente | Dónde está cerrada | Propuesta | Alternativa mínima | Costo de la alternativa |
|---|---|---|---|---|---|
| D-A | Control en #254/#255/#257 en las **dos** direcciones | riesgos, revisión del 10/12/2026, ítem 1; `CLAUDE.md`; README §5.2, §7, §7.6, línea 729 | Control UL en **#252/#253/#259** en todas las variantes; cada dirección deja nulo el conjunto de la otra (rejilla común, pool 454) | Control UL en #252/#253/#259 **solo en 4a-4 (FD)**; campo y 4a-3 siguen con #254/#255/#257 en ambas direcciones (pool 457) | Dos rejillas (pool 454 y 457), dos tamaños de entrelazador, ruta de código propia de FD. 4a-3 ya no prueba la rejilla que usa 4a-4. A cambio, el campo gana 0.66 % de capacidad y no cambia nada de lo cerrado. En FD la rejilla separada es obligatoria: con la misma rejilla y sin SIC el control cae a 0 % en SIR_in 0 dB [V v2, `ESQ/log_fd_ctl_mismanosic.txt`] |
| D-B | 4a-3 = mismo esquema que el campo | `TRANSMISION/ESQUEMA_POR_CABLE/README.md` §1.1 | 4a-3 y 4a-4 con **CP 1/8** (22 símbolos) | 4a-3 con CP 1/4 (campo) y CP 1/8 solo en 4a-4 | 4a-4 dejaría de compartir numerología con 4a-3. Si además se quiere FD con CP 1/4: trama de 21 × 640 = 13440 muestras, "ciclo FD" de 26880 muestras (4.375 ms, +1.6 % sobre el ciclo HD); habría que recalcular la VS1 FD |

**En cualquier caso es obligatoria una regresión 4a-3 con CP 1/4** (la configuración de campo vigente) antes de dar por buena una corrida 4a-3 con CP 1/8 (§13.2).

El resto del documento describe la propuesta (D-A y D-B adoptadas). Si se elige la alternativa, cambian solo §1.1-§1.2 (pool y control UL por variante) y §12.3 (alcance de la migración).

---

## 1. Numerología: una rejilla, dos variantes de CP

### 1.1 Parámetros comunes [V `ESQ/phy.py`, `ESQ/trama.py`]

| Parámetro | Valor |
|---|---|
| fs OFDM / FFT | 6.144 MSPS / 512 (Δf = 12 kHz) |
| Guardas | 0-25 y 487-511 (sin cambio) |
| DC | #256, nulo |
| Control DL | #254, #255, #257 a +3 dB (amplitud √2) |
| Control UL | **#252, #253, #259** a +3 dB (D-A) |
| Rejilla común | en cada dirección, el conjunto de control de la otra va **nulo** en todos los símbolos, **también en el preámbulo** (ver nota) |
| Pool de datos + pilotos | 457 − 3 = **454** posiciones |
| Pilotos | comb stride 8, offset `(n−1) % 8` |
| Datos por símbolo | 397 (offsets 0-5) / 398 (offsets 6-7) |
| Slot | n=0 preámbulo (distinto DL/UL); n=1 cabecera PHY; n≥2 datos |
| Palabra de control | 32 bits en n=1..11 (3 bits por símbolo, 33 posiciones; la 33.ª es 1 fijo) |
| Referencia de control | n = 12..N−1 |

**Nota del preámbulo (hallazgo v3) [V].** El preámbulo de hoy (Schmidl-Cox en las subportadoras pares, `trama_slot.py:72-73` `IDX_PREAMBULO`) ocupa #252 y #254, que son bins de control de la otra dirección.

- En FD, el preámbulo propio cae sobre un símbolo de referencia del deseado: n=12 para el UL en el Gateway, n=11 para el DL en el Cliente.
- Con SIR_in −10 dB y sin SIC, eso dejaba el bin de control #252 (Gateway) o #254 (Cliente) con un SINR de 2.6 dB, contra 30 dB en los otros dos bins.
- Corrección: `IDX_PREAMBULO` excluye #252, #253, #254, #255, #257 y #259 (solo cambian #252 y #254, los pares).
- Efecto en el Cliente, con Δ=0, CFO 0 y SIR_in −10 dB: el control DL pasa de 195/308 a 308/308 palabras correctas (SINR de control de 6.9 a 31.2 dB) [V `ESQ/fd_ctl_borde.py`; logs viejos en `ESQ/viejos/`].
- En HD el cambio no tiene efecto (el preámbulo pierde 2 de 230 bins).

**Imagen IQ (corregido H3).**

- La Tabla 1 del AD9361 (Rev. G) **no publica la imagen TX**. El −50 dBc que citaba la v2 es la *carrier leakage* del TX, no la imagen.
- Del RX publica un error de cuadratura de 0.2 % / 0.2°, lo que da IRR ≈ 10·log10((ε² + φ²)/4) ≈ −53.9 dB [C].
- La imagen de la subportadora k cae en 512 − k. La imagen TX del **dato DL #260 cae sobre el control UL #252**, y la del control DL #254 sobre el dato #258. Las parejas #253↔#259 y #255↔#257 quedan dentro del control.
- En FD, la imagen del propio TX sobre #252 **no la cancela la SIC lineal**, que no tiene rama conjugada.
- La simulación modela la imagen TX a −50 dB (`irr_db=50` en `tx_impar`), así que ya está **dentro del residuo simulado** de la SIC: ~10.5 dB bajo la profundidad de SIC de 39.4 dB (§9.3), no "30 dB bajo".
- Si la imagen TX medida (MT-31, §14) resulta peor que −45 dBc, se agrega una rama conjugada a la SIC.

### 1.2 Tabla de variantes [V `ESQ/throughput_v2.py`, C]

| | **Banco (4a-3, 4a-4): CP 1/8** | **Campo (vigente hasta MT-30): CP 1/4** |
|---|---|---|
| CP / símbolo | 64 / 576 muestras = 93.75 µs | 128 / 640 muestras = 104.17 µs |
| Símbolos por slot N | **22** | **20** (como hoy) |
| Símbolos de datos | n = 2..21 (20) | n = 2..19 (18) |
| Referencia de control | n = 12..21 (10 símbolos) | n = 12..19 (8 símbolos, como hoy) |
| Slot | 12672 muestras = 2.0625 ms | 12800 muestras = 2.0833 ms |
| Ciclo HD | **46 × 576 = 26496 muestras = 4.3125 ms** | **26460 muestras = 4.306640625 ms** (el actual) |
| Guarda HD | 2 × 576 muestras (93.75 µs) | 2 × 430 muestras (70.0 µs) |
| Trama FD | 23 × 576 = 13248 muestras = 2.15625 ms; UL desfasado 11 símbolos (6336 muestras) | no aplica |
| Subportadoras de datos por slot | **7944** | **7150** |
| Cabecera (n=1) | 397 subportadoras | 397 subportadoras |
| Pérdida de energía por CP | 0.51 dB | 0.97 dB (CP 1/8 da +0.46 dB por subportadora a igual potencia TX) [C] |

`CICLO_TDD_MS` se deriva de `CICLO_MUESTRAS / 6144`: 4.3125 ms en el banco y 4.306640625 ms en campo.

**Deriva del ciclo actual** [C]:

- 4.307 ms × 6.144 MSPS = 26462.2 muestras, que no es entero.
- La diferencia con 46 × 576 = 26496 es de 33.8 muestras (5.5 µs).
- El ciclo real de hoy, 26460 muestras, deja resto 540 mod 576. Con CP 1/8 no cabe un número entero de símbolos, y en FD la rejilla UL no quedaría fija respecto del DL.
- Con CP 1/4 en HD, 26460 sí es coherente (2 × 12800 + 2 × 430); lo que se corrige es definir el ciclo en **muestras**.

### 1.3 Cuándo pasar el campo a CP 1/8

- `claudedocs/protocolo_mediciones.md` llega a MT-29 y ninguna medición cubre el perfil de retardo de campo. Propongo agregar **MT-30 "perfil de retardo del enlace de 4 km"**: estimación de |h(τ)| sobre los pilotos de la trama de slot en campo; se informa el percentil 99 del retardo con energía > −25 dB respecto del rayo principal.
- Criterio propuesto [S]: CP 1/8 en campo si ese percentil 99 es < 48 muestras (7.8 µs), lo que deja 16 muestras para adelantar la ventana. Respaldo [V `ESQ/sim_canal.py`]: con eco40 y la ventana adelantada 8 muestras, la pérdida de estimación es ≤ 0.43 dB.
- Ganancia: +11.1 % de capacidad y +0.46 dB de SNR por subportadora [C].

---

## 2. Tabla MCS y cadena de bits

### 2.1 MCS 0-9 [V `ESQ/sim_mcs.py`, `ESQ/per_awgn_a.json`, `ESQ/per_awgn_b.json`]

Condiciones: AWGN, CSI ideal, `fec.cc_decoder`, frames de 1500 B, Es/N0 por subportadora.

- Umbral de selección = PER 10 % + 0.5 dB (pérdida de estimación medida, §3).
- Vale para las dos variantes de CP.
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

Con ecos, PER 10 % [V `ESQ/log_ganancias.txt`]:

| Canal | MCS1 | MCS4 | MCS7 |
|---|---|---|---|
| eco40 | 5.37 dB | 15.33 dB | 22.45 dB |
| p16 | 4.09 dB | 13.46 dB | 20.47 dB |

**Márgenes de campo (corregido H1)** [C]. Peor caso: 698 MHz con 10 dB de fading = 28.07 dB por subportadora.

| Piso de EVM | SNR efectiva | MCS7 | MCS8 | MCS9 |
|---|---|---|---|---|
| Sin piso | 28.07 | +8.0 | +4.1 | +2.5 |
| −37.9 dB combinado (EVM TX −40 dB y RX −42 dB, típicos, hoja del AD9361 Rev. G Tabla 1, 800 MHz, referencias 19.2/30.72 MHz) | 27.64 | +7.5 | +3.6 | +2.0 |

- **MCS9 de campo tiene 2.0-2.5 dB de margen.** La EVM con PA (MT-25 mide ganancia y compresión, MT-27 el ACLR) no está medida: ninguna MT actual mide EVM. La propuesta MT-31 (§14) mide el piso de EVM del banco [S].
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

## 3. Estimación de canal y SNR [V `ESQ/trama.py`, `ESQ/sim_canal.py`]

Algoritmo:

1. LS en todos los pilotos y en el preámbulo.
2. CPE iterativa por símbolo, más la rampa de SFO derivada del CFO (requiere referencia común, MT-16).
3. Suavizado LS ponderado en el dominio del retardo (taps −8..71).
4. Interpolación conjunta.

Pérdida frente al canal genio, CP 1/8:

| Condición | Hoy | Propuesto |
|---|---|---|
| Ventana en el borde del CP | 2.1-22.2 dB | 0.20-0.47 dB |
| Ventana adelantada 8 muestras | hasta 24.6 dB | 0.19-0.43 dB |
| Plano 32 dB, SFO sin compensar | — | 1.28 dB |
| Plano 32 dB, PN 0.74° | — | 1.26 dB |

**SNR del Formato C.** El estimador por "dejar uno afuera" (`FACTOR_LOO`) es inválido: está sesgado y no sigue el SNR real con ecos. Se reemplaza por el **SNR por residuo**:

σ̂² = Σ|Y_p − Ĥ_p X_p|² / (N_p − g.l. del suavizado)

- Error ±0.3 dB, desviación 0.1-0.3 dB [V].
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

HER [V]:

| SNR/sc | AWGN v1 | AWGN v2 | eco40 v1 | eco40 v2 |
|---|---|---|---|---|
| −4 dB | 0.064 | 0.033 | 0.156 | 0.095 |
| −3 dB | 0.0057 | 0.0047 | 0.027 | 0.014 |
| −2 dB | 0 | 0 | 0.0017 | 0.0013 |

### 4.1 Comportamiento del RX ante valores reservados

Si la cabecera pasa el CRC pero tiene MCS 10-15, N_frames 5-7, ACK_ref 5-6, versión ≠ 01, o una suma de largos mayor que la capacidad del slot a ese MCS:

- El slot **se descarta entero**: no se decodifican datos ni se procesa el ACK.
- Se cuenta como `cabecera_invalida`.
- El TX de datos lo trata como pérdida (vence el plazo D_max).
- El control in-band del slot (n=1..21) **sí se procesa**, porque no depende de la cabecera.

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

**Regla.** Un frame MAC debe caber en la capacidad del slot al MCS vigente. Se fragmenta cuando el paquete no cabe en `cap_MAC(MCS, variante)` (tabla siguiente) y siempre por encima de 2042 B de payload.

Capacidad MAC por slot [V `ESQ/throughput_v2.py`]:

| MCS | Banco: B/slot | Banco: fragmentos de 1500 B | Campo: B/slot | Campo: fragmentos de 1500 B |
|---|---|---|---|---|
| 0 | 490 | 4 | 441 | 4 |
| 1 | 987 | 2 | 888 | 2 |
| 2 | 1483 | 2 | 1334 | 2 |
| 3 | 1980 | 1 | 1781 | 1 |
| ≥4 | ≥2967 | 1 | ≥2669 | 1 |

Reglas:

- Un fragmento ocupa un slot entero.
- frag_idx de 3 bits admite hasta 8 fragmentos. El peor caso es 2042 B a MCS0 en campo, que da 5 fragmentos.
- El reensamblado es por (seq, frag_idx).
- Un A-MSDU (tipo = 1) lleva subtramas [largo 2 B | paquete], cabe en un frame de ≤ 2042 B y **nunca se fragmenta**.
- Hasta 4 frames por slot.
- Deduplicación con una ventana de 64 seq por dirección.

### 5.3 Cómo se evita la mezcla de versiones

1. **En el aire no hay mezcla posible.** Los frames MAC v2 solo viajan dentro de slots con cabecera PHY v2: 10 B, con otro largo de CRC y otra repetición. Un receptor v1, con una cabecera de 9 B, no la decodifica: falla el CRC y descarta el slot. Además el campo `versión` (§4) deja explícito el cambio para futuras versiones.
2. **En software** (pruebas 08, 12 y 14, que pasan frames MAC sin PHY), la migración es **atómica**: `mac_frame.py` y todos sus llamadores cambian en el mismo commit (§12.3).
3. A partir de ahí, `decapsular` **valida** la cabecera: rechaza `tipo` > 2 y bits 4-7 de frag_flags ≠ 0, y lanza `MACFrameError`. Un frame mal formado deja de pasar en silencio.

---

## 6. HARQ con Chase

### 6.1 Combinación [V `ESQ/sim_cab_harq.py`]

- Suma de LLR a nivel de código madre.
- La retransmisión (RTX) puede usar otro MCS.
- Máximo 3 transmisiones.

Fracción residual de frames sin decodificar:

| MCS | SNR | Tras 1 | Tras 2 | Tras 3 |
|---|---|---|---|---|
| 1 | 3.0 dB | 0.627 | 0 | 0 |
| 4 | 11.0 dB | 1.0 | 0.0075 | 0 |
| 7 | 18.0 dB | 0.922 | 0 | 0 |
| 9 | 23.5 dB | 0.917 | 0.005 | 0 |

### 6.2 Mapeo implícito [C]

- **ACK:** va en el primer slot opuesto que empieza al menos T_ack = 3.28 ms después del fin del slot reconocido.
- **RTX:** va en el primer slot de la misma dirección que empieza al menos T_rtx = 3.28 ms después del fin de la cabecera del ACK.
- T_ack y T_rtx son presupuesto de CPU [S].

| Modo | Datos → ACK (d nominal) | RTX | RTT |
|---|---|---|---|
| HD (CP 1/8 y 1/4) | DL k → UL k+1 (d = 1) | DL k+3 | 3 ciclos (12.94 / 12.92 ms) |
| HD | UL k → DL k+2 (d = 2) | UL k+3 | 3 ciclos |
| FD | DL k → UL k+2 (d = 2 tramas) | DL k+5 | 5 tramas = 10.78 ms |
| FD | UL j → DL j+3 (d = 3 tramas) | UL j+5 | 5 tramas |

### 6.3 ACK_ref: cola FIFO de ACK pendientes (corregido H5)

**Definición.** ACK_ref es el número de oportunidades de portador (slots de la dirección que lleva el ACK) entre el portador **nominal** del slot reconocido y el slot actual. El slot reconocido es aquel cuyo portador nominal es el slot (actual − ACK_ref).

**Regla FIFO (reemplaza al "NACK inmediato si ACK_ref ≠ 0" de la v2):**

- Cada receptor mantiene una cola de ACK pendientes, ordenada por portador nominal.
- Cada slot portador lleva el ACK **más viejo** de la cola.
- Un portador nominal omitido (VS1, salto, trama sin transmitir) no pierde su ACK: el ACK queda en la cola.
- El TX de datos declara NACK de todos los frames del slot **solo cuando vence** nominal + D_max sin haber recibido ese ACK.

| Modo | D_max | Rango de ACK_ref | Retraso máximo de la FIFO con una VS1 [C] |
|---|---|---|---|
| HD | **2** | 0..2 | 1 |
| FD | 4 | 0..4 | 4 |

Valores 5 y 6 reservados; 7 = sin ACK.

**Caso del error que encontró la verificación**, HD, dirección UL→DL, con VS1 en el ciclo k (se omiten DL k y UL k):

- Con la regla v2, el ACK de UL k−2 (portador nominal DL k, omitido) y el de UL k−1 (portador nominal DL k+1) chocaban en DL k+1. El resultado era un NACK espurio en ~1/35 = 2.9 % de los slots UL.
- Con la FIFO:
  - DL k+1 lleva UL k−2 (ACK_ref = 1).
  - DL k+2, nominal de UL k que no existe, lleva UL k−1 (ACK_ref = 1).
  - DL k+3 vuelve a ACK_ref = 0.
  - Resultado: 0 NACK espurios.
- D_max = 2 deja un ciclo de holgura para eventos adyacentes (VS1 junto a un salto o a un D0).

En FD, con las 4 tramas DL omitidas desde j, las 4 UL omitidas (j+1..j+4) liberan los portadores DL j+4..j+7. Esos portadores llevan los ACK de UL j−3..j con ACK_ref = 4, y DL j+8 vuelve a 0 [C].

Otras reglas:

- La RTX conserva la posición i y marca bitmap_RTX.
- El RX combina con el buffer de igual (posición, largo); si falla, decodifica solo.
- Una cabecera de portador perdida (HER) hace que venza D_max. El RTX resultante es redundante y lo elimina la deduplicación.

### 6.4 Vida, saltos y ventanas

- Vida del buffer HARQ: 7 ciclos (HD) / 14 tramas (FD).
- Las VS1 y VS2 no consumen intentos.
- Un salto (Formato A ejecutado) vacía los buffers HARQ en ambos extremos y vacía la FIFO de ACK. Los paquetes sin ACK vuelven a la cola MAC.

---

## 7. Adaptación de enlace

### 7.1 OLLA [V `ESQ/olla.py`, modelo abstracto con curvas AWGN]

- SNR medido: EWMA con α = 1/8, cuantizado a 1.5 dB.
- Histéresis de +2 dB para subir y −1 dB para bajar.
- Δ_OLLA: +0.5 dB por NACK de primer intento, −0.056 dB por ACK, acotado a −3..+10 dB.

| Caso | Sin OLLA | **+2/−1 + OLLA** | +1/0 + OLLA |
|---|---|---|---|
| SNR 21 con desajuste de 2 dB | 6.98 Mbit/s (BLER 0.31) | **7.76 (0.10)** | 7.73 |
| SNR variable 18 ± 3 dB | 6.75 | **6.82** | 6.80 |

### 7.2 Señalización

- **DL:** el Gateway elige el MCS a partir del Formato C.
- **UL:** el OLLA lo corre el Gateway, que emite D1 **solo cuando cambia el MCS**.
- **Arranque:** el MCS inicial es `mcs_ini` del Formato B (§12.1).
- El MCS de cada slot viaja en la cabecera PHY.

---

## 8. Half-duplex (4a-3; también campo con CP 1/4)

- TDD 50/50 con la regla "UL k solo tras DL k" (la de hoy).
- **VS1:** se omiten DL k y UL k. El silencio común es 1 ciclo + 1 guarda: 4.41 ms (banco) / 4.38 ms (campo), por encima de los 4.17 ms necesarios [C]. Se repite cada 35 ciclos.
- **2DL:1UL:** opción, no es el valor por defecto.

Throughput HD por dirección [C `ESQ/throughput_v2.py`], en Mbit/s, con goodput = MAC × (1 − 1/35 − 0.006) × 0.9:

| MCS | Banco MAC | Banco goodput | Campo MAC | Campo goodput |
|---|---|---|---|---|
| 0 | 0.91 | 0.79 | 0.82 | 0.71 |
| 1 | 1.83 | 1.59 | 1.65 | 1.43 |
| 2 | 2.75 | 2.39 | 2.48 | 2.15 |
| 3 | 3.67 | 3.19 | 3.31 | 2.87 |
| 4 | 5.50 | 4.78 | 4.96 | 4.31 |
| 5 | 7.35 | 6.38 | 6.62 | 5.75 |
| 6 | 8.26 | 7.17 | 7.45 | 6.47 |
| 7 | 9.18 | 7.97 | 8.27 | 7.18 |
| 8 | 11.02 | 9.57 | 9.93 | 8.63 |
| 9 | 12.24 | 10.63 | 11.04 | 9.59 |

- Latencia en un sentido: 4.3-8.6 ms.
- RTT de HARQ: 12.9 ms (38.8 ms con 2 RTX).

---

## 9. Full-duplex (4a-4, solo banco, CP 1/8)

### 9.1 Tramas y "ciclo"

- Tramas continuas de 23 símbolos; el UL va desfasado 11 símbolos.
- **Un ciclo FD = 2 tramas = 46 símbolos = 4.3125 ms.** El ciclo c contiene las tramas 2c y 2c+1.
- Las dos tramas de un ciclo llevan la misma palabra de control.
- El RX entrega al `ConfirmadorControl` a lo sumo una decodificación válida por ciclo, con `ciclo = trama // 2`. El `ConfirmadorControl` no cambia.
- El `PlanificadorControl` se ejecuta **una vez por ciclo** (en la trama par) y su salida se repite en la trama impar.
- Los eventos A y D0 se ejecutan al inicio de la trama DL 2c.

Throughput FD por dirección: MAC de 1.82 a 24.48 Mbit/s; goodput (VS1 con 4/70 tramas omitidas) de 1.53 a 20.64 Mbit/s [C].

Para decodificar MCS9 en FD hacen falta ≈ 24.6 Mbit/s por dirección [C]. `cc_decoder` da 102 Mbit/s en el i7; en el Orange Pi 5 está **sin medir** (MT-02, §14).

### 9.2 Regla de habilitación del UL y VS1

Silencio común cuando el Gateway omite N tramas DL desde la trama j [C]:

| N | "UL k+1 tras DL k" (23N − 33 símbolos) | "UL k tras DL k" (23N − 10 símbolos) |
|---|---|---|
| 3 | 36 símbolos = 3.375 ms, **menos que 4.17 ms** | 59 símbolos = 5.53 ms |
| 4 | **59 símbolos = 5.53 ms** | 82 símbolos = 7.69 ms |

**Elección: "UL k+1 tras DL k" con 4 tramas omitidas** (2 ciclos, empezando en trama par). Motivos:

- Presupuesto de reacción RX→TX:
  - "UL k tras DL k" deja 9 símbolos (0.84 ms) entre el fin de la cabecera DL k y el inicio del UL k.
  - "UL k+1 tras DL k" deja 32 símbolos (3.0 ms).
  - Lo mide **MT-14**, cuyo criterio actual es p99 < 2.08 ms (1 slot) y ya menciona FD. Propongo agregarle umbrales FD (§14): p99 < 0.84 ms para "UL k tras DL k" y < 3.0 ms para "UL k+1 tras DL k".
- 3 tramas son 1.5 ciclos y desalinean la VS1 respecto del ciclo de control.
- Costo de la cuarta trama: 1.4 % del throughput FD.

Si MT-14 en el Orange Pi da p99 < 0.84 ms, se puede pasar a "UL k tras DL k" con 3 tramas. La VS1 cada 70 tramas cuesta 5.7 %.

### 9.3 SIC (corregido H1/H2) [V `ESQ/sim_fd.py`, `ESQ/fd_sirhi3.py`, `ESQ/fd_sirhi5.py`, `ESQ/prof_v3.py`]

**Algoritmo v3:**

1. **Estimación de Ĥ_SI solo sobre las subportadoras de datos propias** (n ≥ 2). Los pilotos, el preámbulo y la referencia de control son periódicos con el periodo de trama, igual que los del deseado, y sesgan la estimación sin que el promedio sobre más tramas lo corrija.
   - Suavizado en el dominio del retardo con 17 taps (−4..12).
   - Promedio sobre **M = 20 tramas** (43 ms; el canal de SI por cable es estático).
2. **SIC adaptativa por ρ.** ρ es la SNR de estimación de la SI en la primera pasada, sin CPE e insesgada: ρ = (Σ|ĥ_l|² − L·σ̂²_tap) / (L·σ̂²_tap), que se calcula en línea.

   | ρ | Modo |
   |---|---|
   | < 10 dB | SIC apagada |
   | 10-30 dB | CPE de la SI una por trama |
   | ≥ 30 dB | CPE por símbolo, 2 pasadas, con ajuste lineal por trama |

3. Reconstrucción en el tiempo: ŝ = conv(x_propio, ĥ_SI)·e^{j·CPE}, más el **tono de fuga de portadora propio**. El tono se estima en el marco derrotado por la CPE de la SI y se reconstruye con la misma CPE.
   - Corrección v3: el tono sigue la fase relativa LO TX/LO RX.
   - Sin esto, en el Cliente el residuo del tono, esparcido por la desrotación del CFO, caía sobre #255/#257 (vecinos del DC). Resultado: control DL con SIC en SIR_in −30 = 208/308 palabras y SINR de control 3.3 dB; con la corrección, 307/308 y 8.6 dB.
4. La resta se hace antes de desrotar el CFO del deseado.

**Profundidad** (deseado en SIR_in −40, sin ruido, CFO 0.12 subportadoras, M = 20) [V `ESQ/prof_v3.py`]:

| Δ (muestras) | Datos | Bins de control |
|---|---|---|
| −56, −32, 0, +4, +32 | 39.4 dB en todos | 25.7-29.0 dB |

- La profundidad es plana en Δ porque la SIC se hace en el tiempo.
- La variante "por bin" se descarta: cae a 10-19 dB para Δ > +4 [V v2].
- Sensibilidad (v2, M = 6): EVM TX −35 / −45 dB → 35.3 / 43.0 dB; PN 0.5° → 35.8 dB; ADC de 10 bits → 38.9 dB.
- **La profundidad de ~39.4 dB es un supuesto del modelo** (EVM TX propia de −40 dB, la típica de la hoja). Se mide en banco (MT-21 y MT-31) [S].

### 9.4 Modelo de SINR del UL en el Gateway (corregido H1/H2)

> 1/SINR = 1/SNR + 1/E(modo, M) + 10^(−(SIR_in + G)/10) cuando la SIC está activa.
>
> Con la SIC apagada: 1/SINR = 1/SNR + 10^(−SIR_in/10).

| Término | Qué es | Valor (M = 20) |
|---|---|---|
| SNR | SNR medido del deseado con la otra dirección apagada; incluye la EVM del deseado y el piso del hardware | — |
| E | **Ruido de estimación de la SIC** (Ĥ_SI y CPE estimadas con el deseado actuando como ruido). Es del algoritmo, **no del hardware** | ≈ 34.5 dB con CPE por símbolo; ≈ 37-39 dB con CPE por trama [V, ajustado a `ESQ/log_sirhi3_*`] |
| G | Profundidad de SIC | 39.4-39.8 dB [V del modelo, S como cifra de banco] |

- E depende de M: con CPE por símbolo, E ≈ 31.9 dB con M = 6 y 34.5 dB con M = 20.
- **Retiro de la v2.** La "P = 33.8 dB, piso del deseado o del hardware" de la v2 era E con M = 6 y estimación sesgada por los pilotos. No es piso de hardware y no se usa en ningún margen de campo ni de HD.

Contraste con la simulación (SNR 39 y SNR 60, M = 20, SIC adaptativa) [V `ESQ/log_sirhi5_*.txt`]:

| SIR_in | Modo | SNR 39: con SIC / sin SIC | SNR 60: con SIC / sin SIC |
|---|---|---|---|
| +40 | apagada | 36.9 / 36.9 | 40.2 / 40.2 |
| +30 | CPE por trama | 33.4 / 30.2 | 35.1 / 30.8 |
| +20 | CPE por trama | 36.1 / 20.8 | 38.7 / 20.8 |
| +10 | CPE por trama | 34.8 / 10.8 | 36.6 / 10.8 |
| 0 | CPE por símbolo | 32.4 / 0.8 | 33.3 / 0.8 |
| −20 | CPE por símbolo | 19.8 / −19.2 | 19.8 / −19.2 |
| −40 | CPE por símbolo | 0.1 / −39.2 | 0.1 / −39.2 |

- La SIC v2, que no era adaptativa y usaba M = 6 y todos los pilotos, **degradaba** cuando la SI era débil: en SIR_in +40 daba 26.4 con SIC contra 35.9 sin SIC [V `ESQ/log_sirhi_*`].
- Con la v3, en todo el barrido SINR(con SIC) ≥ SINR(sin SIC).
- **Salvaguarda adicional:** cada 70 tramas (en la VS1) el Gateway compara el SNR por residuo de los pilotos del deseado con y sin la resta. Si la resta empeora en más de 0.5 dB, la SIC queda apagada hasta la próxima comparación.

### 9.5 Control in-band en FD (corregido H4)

Configuración: Formato C (UL, en el Gateway) y Formato B (DL, en el Cliente), con CRC, SNR 39 y ≥ 308 palabras por punto. **|CFO| ≤ 0.12 subportadoras**, porque ±1 ppm por nodo da 0.116 subportadoras a 695 MHz. Con 0 fallos en ≥ 299 palabras, la tasa es ≥ 99 % con 95 % de confianza (Clopper-Pearson) [V `ESQ/fd_ctl_borde.py`, `ESQ/fd_ctl_borde_sic.py`]:

| Lado | SIC | Δ | CFO | SIR_in | Correctas | SINR de control |
|---|---|---|---|---|---|---|
| Gateway (UL #252/#253/#259) | no | +4 | 0.12 | −5 | 308/308 | 8.2 dB |
| Gateway | no | −56 | 0.12 | −5 | 308/308 | 9.4 dB |
| Gateway | no | 0 | 0.12 | −10 | 165/308 | 3.2 dB |
| Cliente (DL #254/#255/#257) | no | +4 | 0.12 | −5 | 308/308 | 12.0 dB |
| Cliente | no | −56 | 0.12 | −5 | 308/308 | 11.1 dB |
| Cliente | no | 0 | 0.12 | −10 | 307/308 | 7.1 dB |
| Gateway | sí | 0 | 0.12 | −30 | 308/308 | 11.4 dB |
| Gateway | sí | +4 | 0.12 | −33 | 306/308 | 8.3 dB |
| Cliente | sí | 0 | 0.12 | −30 | 307/308 | 8.6 dB |
| Cliente | sí | +4 | 0.12 | −33 | 289/308 | 5.6 dB |

Notas:

- El control DL (en el Cliente) aísla mejor sin SIC que el UL: #255 y #257 tienen como vecinos bins nulos (#254, #256), mientras que #253 (UL) es vecino del control DL propio #254, que va a +3 dB.
- La esquina Gateway, Δ +4, CFO máximo, SIR_in −5 queda cerca del borde: 8.2 dB contra unos 7.7 dB necesarios. Por eso el gate (§9.6) exige SIR_in ≥ −4 dB para el control sin SIC: 1 dB de margen sobre el punto verificado.
- Con Δ = +16 (ventana fuera del CP) y CFO 0.08, el control sin SIC en SIR_in −10 cae a 43 % [V v2]. El TA (§9.7) debe mantener Δ ∈ [−56, +4].

### 9.6 Gate de FD

**Medición de SIR_in** (P_deseada − P_SI en el puerto RX):

- Ganancias TX/RX con MT-05.
- Aislamiento intra-placa con MT-11.
- Verificación directa en MT-21. MT-21 debe incluir los bins #252/#253/#259; hoy solo nombra #254/#255/#257.

**SNR**: el medido con la otra dirección apagada (MT-17).

**Condición**: FD con MCS m permitido si SINR_modelo(SNR, SIR_in) − 3 dB ≥ umbral_sel(m), con E = 34.5 y G = 39.7 [C]:

| MCS | SIR_in mínimo (SNR medido 39) | SIR_in mínimo (SNR medido 28.07) |
|---|---|---|
| 0 | −35.4 | −35.4 |
| 4 | −23.4 | −23.1 |
| 7 | −16.2 | −14.4 |
| 8 | −11.5 | +1.2 |
| 9 | −9.2 | no alcanzable (techo con SIC: 27.2 dB) |

- Además, SIR_in ≥ −4 dB para que el control sobreviva sin SIC (canal de rescate para un Formato A). Si no se cumple, FD solo con SIC y con ρ ≥ 30 dB verificado en cada VS1.
- Con SNR 39, el techo de SINR con SIC es 33.2 dB [C].
- Forma general: I ≥ SNR_req + 3 + A − G, con SNR_req = umbral_sel y G a medir.

### 9.7 Timing advance

TA = Δ_loop + 2·τ_cable − τ_SI.

- Δ_loop es el desfase entre los timestamps TX y RX del propio bladeRF en loopback. Agregarlo a MT-14(b).
- Objetivo: ventana dentro del CP con margen de ±16 muestras, y Δ ∈ [−56, +4] (§9.5).

---

## 10. Bug de `decode_ccsds_27_fb`: texto propuesto (no aplicado)

**Hecho** [V por la revisión]:

- El bloque falla de forma **permanente** a partir de **2²³ = 8 388 608 símbolos blandos** acumulados en la misma instancia, hasta que se recrea el `top_block`.
- Causa probable: desborde de la métrica int32.
- Mis corridas: primer frame erróneo en ~8.52 M símbolos con ruido y ~9.41 M sin ruido (`ESQ/bug_ccsds2.py`). La nueva Prueba 05 debe cruzar 2²³ con y sin ruido.

Equivalencias [C]:

- 2²³ símbolos ≈ 350 frames de 1500 B a tasa 1/2.
- En tiempo: ≈ 4.6 s al MCS0 del banco (CP 1/8) y ≈ 5.1 s al MCS0 de campo (CP 1/4). MCS0 todavía **no existe en el repo**; hoy la Prueba 05 usa BPSK 1/2 sin la trama de slot.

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

`CICLO_TDD_MS` = 4.3125 ms (banco, HD y FD) / 4.306640625 ms (campo).

| Elemento | Banco | Campo |
|---|---|---|
| t_hop máximo (255 ciclos) | 1.100 s | 1.098 s |
| A × 20 | 86.25 ms | 86.13 ms |
| D1 × 4 | 17.25 ms | 17.23 ms |
| Timeout de 12 ciclos | 51.75 ms | 51.68 ms |
| VIDA del ConfirmadorControl (64 ciclos) | 276 ms | 275.6 ms |
| VS1 cada 35 ciclos | 150.9 ms (en FD, 4 tramas = 2 ciclos) | 150.7 ms |
| Evacuación ~250 ms | ~58 ciclos | ~58 ciclos |

- D0, Targeted Rendezvous y Formato C no cambian (el Formato C cambia solo la definición del SNR).
- El `PlanificadorControl` salta los 2 ciclos de la VS1 FD.
- La Prueba 16 se parametriza por variante (§1.2).

---

## 12. Formatos in-band y lista de migración

La cabecera PHY v2 (§4) y la MAC v2 (§5) ya son incompatibles con v1. **La migración es conjunta**: PHY, MAC y Formatos B/D1 cambian juntos, y no se garantiza que un nodo viejo y uno nuevo convivan. Los layouts siguientes minimizan el movimiento de bits, pero eso **no** es una garantía de compatibilidad.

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
- **No es compatible con un RX viejo:** `mcs_ini` = 3 cae en el valor reservado de hoy, y `actualizar_respaldo` (`:434-435`) lo rechaza (valida mod en 0-2). Los valores 0-2 conservan la modulación pero fijan la tasa en 1/2, que hoy no estaba definida.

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

**`SDR/inband_control.py`**

- Ciclo:
  - Línea 50: comentario.
  - Línea 54: `CICLO_TDD_MS`, derivado de `CICLO_MUESTRAS / 6144` por variante.
  - Línea 70: lo usa `ms_a_ciclos`.
- `build_format_b` (líneas 96-106): `mod` → `mcs_ini` (0-3).
- `build_format_d_ajuste_ul` (líneas 168-180):
  - Firma `(mcs, atenuacion_db)`, valida MCS 0-9.
  - MCS en los bits 12-15, bits 4-6 en 0.
- `campos()` (líneas 256-274):
  - B: `mcs_ini`.
  - D1: `mcs = (p >> 12) & 0xF`, `atenuacion`; sin `mod` ni `tasa_34`; los bits 4-6 se ignoran.
- `ConfirmadorControl._clave` (claves de B y D1 con `mod` y `tasa_34`): usar `mcs_ini` y `mcs`.
- `PlanificadorControl`:
  - `programar_ajuste_ul` (línea 430): firma `(mcs, atenuacion_db)`.
  - `actualizar_respaldo` (líneas 434-435): validar `mcs_ini` en 0-3, no `mod` en 0-2.
  - Ejecución una vez por ciclo en FD; saltar los ciclos de la VS1 FD.
- `InbandSymbolBuffer` (línea 227, docstring con #254/#255/#257): índices por dirección.
- `CONTROL_IDX` (línea 476), `InbandControlTx.inject` (líneas 484-497) e `InbandControlRx.extract` (líneas 510-514):
  - `CONTROL_IDX` pasa a ser por dirección: `{"DL": (254, 255, 257), "UL": (252, 253, 259)}`.
  - `inject` y `extract` reciben la dirección.
  - `inject` anula el conjunto de la otra dirección.

**`SDR/test_inband_control.py`**

- Línea 87: B con `mod`.
- Líneas 127-146: B y D1 con `mod`, `r["mod"]`.
- Líneas 244-254: `test_format_d_ajuste_ul`.
- Línea 86: `test_ofdm_round_trip` (por dirección).
- Línea 100: `test_indices_coinciden_con_ofdm_symbol` (por dirección).
- Casos nuevos: `mcs_ini` = 3, D1 con bits 4-6 ≠ 0 (aceptado), D1 con MCS reservado.

**PHY**

- `prueba05_fec_roundtrip/ccsds_fec.py`:
  - Línea 154: patrón 3/4.
  - Agregar 2/3 y 5/6.
  - Decodificador `cc_decoder`.
- `test_puncturing_r34.py`.
- README de la Prueba 05, sección "Patrón elegido" (§10 a).
- `prueba06_mod_demod_roundtrip/constelaciones.py`: Gray normalizado, 64QAM y 256QAM.
- `prueba10_ofdm_tx/ofdm_symbol.py`: `CP_LEN` y `N_SIMBOLOS_SLOT` por variante, `CONTROL_IDX` por dirección, pool de 454.
- `prueba10_ofdm_tx/test_ofdm_tx.py`: líneas 155-166 y 216 (`test_pilotos_mas_datos_suman_457` → 454; control por dirección).
- `prueba10_ofdm_tx/README.md`.
- `prueba11_rx_completo/rx_chain.py`: líneas 34-43 (`CONTROL_IDX` por dirección) y su README.
- `prueba16_trama_slot/trama_slot.py`:
  - `IDX_PREAMBULO` (líneas 72-73) sin los bins de control.
  - Cabecera v2 con repetición cíclica.
  - Estimador nuevo.
  - `snr_residuo` en lugar de `errores_piloto_loo` / `FACTOR_LOO`.
  - Referencia de control en n = 12..N−1.
  - Test de 25 casos.

**MAC (migración atómica, §5.3)**

- `prueba04_mac_encap_decap/mac_frame.py`:
  - `encapsular` (líneas 78-90).
  - `decapsular` (líneas 93-111): agregar la validación de `tipo` y de los bits 4-7.
  - `fragmentar` (líneas 114-140): criterio por capacidad, frag_idx.
  - `reensamblar` (línea 143 en adelante): por frag_idx.
  - Constantes `MOD_*` → `TIPO_*`.
- `test_mac_frame.py` (Prueba 04).
- `prueba08_tun0_tuntap_mac/verificar_frames.py` (líneas 54-55) y `flowgraph_prueba08.py` (líneas 25-29).
- `prueba09_mac_fec_mod_stream/cadena.py` (línea 8).
- `prueba12_txrx_loopback_tun0/loopback_block.py` (líneas 43-50, 68-76) y `flowgraph_prueba12.py`.
- `prueba14_paquete_grande/test_prueba14.py` (líneas 123-167).
- `prueba15_throughput_sostenido/benchmark_throughput.py` y su README: throughput con el decodificador nuevo y las capacidades de §5.2.

**Docs**

- `README.md`:
  - §5.1, §5.2.
  - §5.4: slot por variante, cabecera v2.
  - §7.2 (B), §7.3 (SNR por residuo), §7.4b (D1), §7.5.
  - §7.6 (control por dirección).
  - Líneas 185, 501, 717, 729.
- `claudedocs/arquitectura_enlace_datos.md`:
  - §1 (líneas 54-55).
  - §2.1, §2.4.
  - §2.5 (línea 168, VS1 HD; agregar la VS1 FD).
  - §4.1 (tabla MCS).
  - §4.3.
  - §7: throughput y latencias (líneas 366-368: espera de turno y señalización, a recalcular con el ciclo por variante).
  - §8: MT-30 y MT-31 abiertas.
- `claudedocs/arquitectura_transmision_datos.md`:
  - Capa del control in-band (índices por dirección).
  - Ejecutor del salto (línea 198): vaciado de la FIFO de ACK y del HARQ.
- `claudedocs/riesgos_arquitectura_transmision.md`:
  - Problema 3 (§10 c).
  - Línea 400 (ciclo 4.307).
  - Revisión del 10/12: ítem 1, si se aprueba D-A; ítem 15, si se aprueba D-B.
  - SNR LOO inválido (Problemas 8 y 9).
- `CLAUDE.md`: fila de TRANSMISION y el párrafo "OFDM subcarriers #254/255/257" (control por dirección), solo si se aprueba D-A.
- `SPECS EQUIPOS/SDR_ENLACE`: agregar EVM TX −40 dB / RX −42 dB (típicos, 800 MHz, referencias 19.2/30.72 MHz, AD9361 Rev. G Tabla 1), aclarar que la Tabla 1 no publica imagen TX, y agregar IRR RX ≈ −54 dB (calculada a partir de 0.2 % / 0.2°).
- `claudedocs/protocolo_mediciones.md`:
  - MT-09: medir el ancho de la fuga DC sobre **los seis** bins de control, #252, #253, #254, #255, #257 y #259.
  - MT-14: agregar Δ_loop en (b) y los umbrales FD (§9.2).
  - MT-21: agregar #252/#253/#259 y la medición de ρ y de la profundidad de SIC.
  - Nuevas MT-30 y MT-31 (§14).
- `TRANSMISION/pruebas/README.md`: Prueba 5 (§10 b), Pruebas 17 y 18, lista de migraciones.
- `TRANSMISION/ESQUEMA_POR_CABLE/README.md`: §1.1 si se aprueba D-B; §1.2 (modos 4a-3 y 4a-4, regresión con CP 1/4).
- `claudedocs/brief_pruebas_banco_cableado_fullduplex.md`: gate §9.6, SIC adaptativa, VS1 de 4 tramas.

---

## 13. Pruebas

### 13.1 Prueba 17: canal FD sintético (fase 3, sin hardware)

**Montaje:**

- Dos cadenas completas con la rejilla común y CP 1/8.
- Deseado con SNR ajustable, ecos p16 o eco40.
- SI propia de 17 taps.
- Imperfecciones de TX: EVM −40 dB, PN 0.13°, imagen −50 dB, fuga −32 dBc.
- |CFO| ≤ 0.12 subportadoras.
- ADC de 12 bits.

Las referencias son `ESQ/sim_fd.py` (Gateway) y `ESQ/sim_fd_cli.py` (Cliente), con `solo_datos`, `adapt`, `TONO_CON_CPE` e `IDX_PRE` sin los bins de control.

**Barrido:**

- SIR_in ∈ {+40, +30, +20, +10, 0, −10, −20, −30, −40}.
- SNR ∈ {39, 28, 15}.
- Δ ∈ {−56, −32, 0, +4}.
- CFO ∈ {0, 0.12}.
- M = 20.

**Criterios de aprobación:**

1. **Profundidad de SIC** ≥ 36 dB para todo Δ ∈ [−56, +32] y |CFO| ≤ 0.12, con EVM −40 dB. Referencia: 39.4 dB [V].
2. **Modelo**: SINR de datos dentro de ±1.5 dB del modelo §9.4. G sale del criterio 1. E se calibra **en SIR_in = 0** de la misma corrida (CPE por símbolo); para la región de CPE por trama se calibra E en SIR_in = +20.
3. **Nunca peor que sin SIC**: SINR(con SIC) ≥ SINR(sin SIC) − 0.5 dB en **todos** los puntos del barrido.
4. **Control sin SIC**, en las dos direcciones (UL en el Gateway, DL en el Cliente): 0 fallos en ≥ 299 palabras por punto en SIR_in = −5 dB, para cada esquina de Δ ∈ {−56, +4} × CFO ∈ {0, 0.12}. Los puntos fuera de ese rango (Δ = +16, SIR_in −10) se reportan pero no se exigen.
5. **Control con SIC**, en las dos direcciones: 0 fallos en ≥ 299 palabras en SIR_in = −27 dB [C: extrapolación de 307-308/308 en −30]; en −30 dB se exige ≥ 99 % puntual.
6. **Ninguna palabra aceptada falsa**: 0 palabras con CRC correcto y contenido distinto del transmitido.
7. **PER con el gate**: con el gate §9.6 aplicado, PER de 1500 B ≤ 10 % al primer intento y ≤ 1 % tras HARQ.
8. **VS1 FD**: 4 tramas DL omitidas desde una trama par. El Cliente no transmite durante el silencio, y el silencio común es ≥ 59 símbolos (≥ 76800 muestras a 18.432 MSPS).
9. **Regla de habilitación del UL**: si se borra el preámbulo del DL k, el Cliente no transmite el UL k+1.
10. **Preámbulo**: el preámbulo propio no tiene energía en los seis bins de control. Con SIR_in −10 dB y sin SIC, los tres bins de control del deseado quedan dentro de 3 dB entre sí.

### 13.2 Regresión 4a-3 (obligatoria, §0.2)

- 4a-3 con CP 1/4 (rejilla de campo) y con CP 1/8.
- PER ≤ curva AWGN + 0.5 dB en p16.
- Control 0 fallos en ≥ 299 palabras con SNR ≥ 5 dB.
- Con CP 1/4, los resultados deben coincidir con la Prueba 16 vigente.

### 13.3 Prueba 18: MAC/HARQ (fase 1), comportamiento nuevo hoy sin prueba

Fragmentación por capacidad:

- 1500 B en MCS0-2 se parten en 4 / 2 / 2 fragmentos.
- Reensamblado fuera de orden por frag_idx.

Tipos de frame:

- A-MSDU nunca fragmentado.
- `decapsular` rechaza `tipo` > 2 y bits reservados.

Deduplicación con ventana de 64.

HARQ:

- Chase entre MCS distintos.
- ACK_ref con la FIFO: **caso VS1 en HD** (UL k−2, UL k−1 → 0 NACK espurios en 35 ciclos) y **caso VS1 en FD** (ACK_ref = 4 sin vencer D_max).
- Vencimiento de D_max.
- Cabecera de portador perdida → RTX redundante deduplicada.

Vida y salto:

- Vida máxima de los buffers.
- Vaciado de HARQ y de la FIFO al saltar.

Cabecera:

- RX ante MCS reservado o versión ≠ 01: descarta el slot y procesa el control.

OLLA:

- Contra las curvas PER, con el resultado de §7.1 ± 5 %.

Formatos B y D1: casos nuevos de `SDR/test_inband_control.py` (§12.3).

---

## 14. Dependencias de mediciones (corregido H6/H7)

| Medición | Para qué |
|---|---|
| MT-02 | CPU del Orange Pi 5: falta medir `cc_decoder` a ≥ 24.6 Mbit/s por dirección (MCS9 FD). Los 102 Mbit/s son del i7 de desarrollo |
| MT-03 | Si RX y TX comparten tasa de muestreo |
| MT-05 | Linealidad de las ganancias TX/RX (base para calcular SIR_in) |
| MT-09 | Ancho de la fuga DC: si afecta a alguno de los seis bins de control (#252, #253, #254, #255, #257, #259) |
| MT-11 | Aislamiento intra-placa TX1→RX1: P_SI en el puerto RX, para SIR_in |
| MT-14 | Latencia RX→TX: (b) más Δ_loop para el TA; umbrales FD nuevos, p99 < 0.84 ms ("UL k tras DL k") y < 3.0 ms ("UL k+1 tras DL k") |
| MT-16 | Referencia común CFO/SFO (sin ella, +0.95 dB de pérdida de estimación) |
| MT-17 | Curvas PER vs SNR (umbrales de §2.1 en hardware) y validación del SNR por residuo |
| MT-21 | Degradación FD: SIR_in tolerable, profundidad de SIC (G), ρ, y control en #252/#253/#259 y #254/#255/#257 |
| MT-20 | Guarda TDD alcanzable. **No** sirve para SIR_in; confirma la guarda HD de 93.75 µs / 70 µs |
| MT-25 / MT-27 | Ganancia y compresión del PA / ACLR. **No miden EVM**; la EVM con PA queda sin MT |
| **MT-30 (nuevo)** | Perfil de retardo del enlace de 4 km, para decidir CP 1/8 en campo (§1.3) |
| **MT-31 (nuevo)** | Piso de EVM y SNR de saturación TX→RX en C1 (un bladeRF, loopback) y C3 (dos bladeRF por cable): EVM TX/RX real, imagen TX (para el #252) y SNR máximo medible. Fija el techo del criterio "reproducir el link budget por SNR" y la G de la SIC |
| T_ack ≤ 3.28 ms | CPU, fuera de alcance |

---

## 15. Errores corregidos respecto del esquema original

| # | Problema | Corrección |
|---|---|---|
| E1 | VS1 FD con 3 tramas: 3.375 ms < 4.17 ms | 4 tramas (2 ciclos) |
| E2 | Ciclo de 4.307 ms: no es entero en muestras ni está alineado | Ciclo en muestras por variante: 26496 / 26460 |
| E3 | "TA calibrado con MT-14" | TA = Δ_loop + 2τ_cable − τ_SI |
| E4 | d = 1 general | d = 1 solo DL→UL en HD; FD usa d = 2 / 3 |
| E5 | ACK_válido de 1 bit | ACK_ref relativo al nominal + FIFO; D_max HD = 2 |
| E6 | Largos de 12 bits | 11 bits |
| E7 | SNR_req al estilo 802.11 | Umbrales [V] de §2.1 |
| E8 | `decode_ccsds_27_fb` | `fec.cc_decoder` |
| E9 | SNR LOO | SNR por residuo |
| E10 | SIC por bin | SIC en el tiempo, adaptativa |
| E11 | CP 1/8 como valor único | CP 1/8 en banco, 1/4 en campo hasta MT-30 (D-B, pendiente de aprobación) |
| E12 | Fragmentar solo por encima de 2042 B | Por capacidad del slot al MCS vigente |
| E13 | Preámbulo sobre los bins de control de la otra dirección | `IDX_PREAMBULO` sin los seis bins de control |
| — | **Cambios de decisión cerrada** | **D-A (control UL #252/#253/#259) y D-B (CP 1/8 en 4a-3): pendientes de aprobación humana, con alternativas en §0.2** |

---

## 16. Cambios v2 → v3

| Hallazgo | Corrección |
|---|---|
| H1 | El "P = 33.8 dB" pasa a ser E (ruido de estimación de la SIC, depende de M). Se quitó de §2.1 y de los márgenes. Los márgenes de campo se rehicieron con la EVM de la hoja (−37.9 dB combinada): SNR_ef 27.64, márgenes +7.5 / +3.6 / +2.0, MCS9 de campo con 2.0-2.5 dB. Los criterios se expresan contra el SNR medido |
| H2 | SIC v3: estimación solo sobre datos, M = 20, modo adaptativo por ρ, tono con CPE. Nunca es peor que sin SIC en todo el barrido [V]. Modelo §9.4 con el término E. Prueba 17: criterios 2 y 3 nuevos |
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

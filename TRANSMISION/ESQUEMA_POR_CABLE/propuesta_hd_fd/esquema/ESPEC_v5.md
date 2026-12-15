# Esquema de transmisión del banco cableado: 4a-3 (HD TDD) y 4a-4 (FD). Especificación v5

Propuesta de `tvws-transmision-proposer`, 13/12/2026.

- **No está aplicada al repo ni aprobada.** La aprobación la decide `tvws-transmision-verifier`; los cambios de decisión de §0.2 los decide una persona.
- v5 = v4 corregida según la cuarta verificación independiente (bloqueante B1 y menores M1-M6 de la ronda 5). Las tablas de cambios entre versiones están en §16 (v2→v3), §17 (v3→v4) y §18 (v4→v5).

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
| D-A | Control en #254/#255/#257 en las **dos** direcciones | riesgos, revisión del 10/12/2026, ítem 1; `CLAUDE.md`; README §5.2, §7, §7.6, línea 729 | Control UL en **#252/#253/#259** en todas las variantes; cada dirección deja nulo el conjunto de la otra (rejilla común, pool 454) | Control UL en #252/#253/#259 **solo en 4a-4 (FD)**; campo y 4a-3 siguen con #254/#255/#257 en ambas direcciones (pool 457) | Dos rejillas (pool 454 y 457), dos tamaños de entrelazador, ruta de código propia de FD. 4a-3 ya no prueba la rejilla que usa 4a-4. A cambio, el campo gana +0.67 % de capacidad (7198/7150 sc/slot; el pool pierde 3 de 457 posiciones = 0.66 %, y la capacidad sube 0.67 % porque se mide sobre la base menor) y no cambia nada de lo cerrado. En FD la rejilla separada es obligatoria: con la misma rejilla y sin SIC el control cae a 0 % en SIR_in 0 dB [V v2, `ESQ/log_fd_ctl_mismanosic.txt`] |
| D-B | 4a-3 = mismo esquema que el campo | `TRANSMISION/ESQUEMA_POR_CABLE/README.md` §1.1 | 4a-3 y 4a-4 con **CP 1/8** (22 símbolos) | 4a-3 con CP 1/4 (campo) y CP 1/8 solo en 4a-4 | 4a-4 dejaría de compartir numerología con 4a-3. Si además se quiere FD con CP 1/4: trama de 21 × 640 = 13440 muestras, "ciclo FD" de 26880 muestras (4.375 ms, +1.6 % sobre el ciclo HD); habría que recalcular la VS1 FD |

**En cualquier caso es obligatoria una regresión 4a-3 con CP 1/4** (la configuración de campo vigente) antes de dar por buena una corrida 4a-3 con CP 1/8 (§13.2).

El resto del documento describe la propuesta (D-A y D-B adoptadas).

**Si se elige la alternativa de D-A** (pool 457 en campo y en 4a-3, pool 454 solo en 4a-4), cambian además [C, `ESQ/throughput_v2.py` con `POOL_HOY`]:

| Sección | Con pool 454 (propuesta) | Con pool 457 (alternativa, campo y 4a-3) |
|---|---|---|
| §1.1 datos por símbolo | 397 / 398 | 399 (offset 0) / 400 (offsets 1-7) |
| §2.2 entrelazador | podado a 397/398 | podado a 399/400 |
| §4 cabecera (n=1) | 397 sc = 2 × 172 + 53 | 399 sc = 2 × 172 + 55 |
| §1.2 y §5.2 capacidad de campo (CP 1/4) | 7150 sc/slot | 7198 sc/slot (+0.67 %; las B/slot de §5.2 suben en la misma proporción; la cantidad de fragmentos de 1500 B no cambia) |
| §1.2 capacidad del banco (CP 1/8), solo 4a-3 | 7944 sc/slot | 7998 sc/slot |
| §8 throughput HD | tabla de §8 | ×1.0067 (campo) / ×1.0068 (banco 4a-3) |
| §13.1 Prueba 17 | rejilla común | sin cambio (4a-4 sigue con 454) |
| §13.2 regresión 4a-3 | 454 con CP 1/4 y CP 1/8 | 457 con CP 1/4 (= Prueba 16 vigente) y con CP 1/8 |
| §12.3 | `CONTROL_IDX` por dirección en todo el código | `CONTROL_IDX` por dirección **y por modo** (HD/FD), dos pools en `ofdm_symbol.py` |

### 0.3 Decisiones de `TRANSMISION/ESQUEMA_POR_CABLE/README.md` que esta propuesta CAMBIA (pendientes de aprobación humana)

| Texto vigente | Dónde | Por qué cambia | Reemplazo propuesto |
|---|---|---|---|
| 4a-4: "Nada en la trama — cambia solo el scheduling" | §1.1, tabla de esquemas | La contradicen D-A (control UL en otros bins, necesario en FD aun con la alternativa de D-A) y el ciclo de 46 símbolos con CP 1/8 en 4a-4 (necesario aun con la alternativa de D-B, salvo FD con CP 1/4, ver §0.2) | "4a-4 cambia la trama: control UL en #252/#253/#259 y la otra dirección nula en sus bins de control (incluido el preámbulo); tramas continuas de 23 símbolos con CP 1/8" |
| Criterio 2 de 4a-4: el control remoto se decodifica "en los mismos bins" que el propio fugado | §1.2 | Con la rejilla separada el control propio y el remoto ya no comparten bins: la misma rejilla falla sin SIC en SIR_in 0 dB [V v2] | "El receptor decodifica el control del nodo remoto en su conjunto de bins (DL #254/#255/#257, UL #252/#253/#259) con el conjunto propio nulo, con los umbrales de §9.5-§9.6" |
| Criterio 0 de 4a-4: gate de aislamiento intra-chip ≥ ~90-110 dB | §1.2 (y §1.1, "~90-110 dB necesarios") | Esa cifra viene del enlace de campo (pérdida de trayecto ~100 dB, sin SIC). En el banco el deseado llega con A ≈ 19-20 dB de atenuación, y la SIC aporta G ≈ 40 dB | Gate por SIR_in de §9.6. Con ganancias TX iguales, SIR_in = I − A (I = aislamiento intra-placa medido en MT-11, A = atenuación del cable). El requisito pasa a ser I ≥ A + max(piso de datos del MCS, gate de control con SIC de −24 dB) (§9.6), e I ≥ A − 4 dB si se quiere el control sin SIC como canal de rescate. Con A = 20 dB: I ≥ −4.0 dB (MCS0-3), −3.4 (MCS4), +0.9 (MCS5), +2.4 (MCS6), +3.8 (MCS7), +8.5 (MCS8), +10.8 dB (MCS9), e I ≥ 16 dB para el rescate. Las cotas negativas se cumplen con cualquier aislamiento físico. Además, el RX no debe saturar (MT-05) |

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
| Palabra de control | 32 bits en n=1..11 (3 bits por símbolo, 33 posiciones; la 33.ª es relleno 0, como hoy: README.md:491, `SDR/inband_control.py:209`, `inject` con `+[0]`) |
| Referencia de control | n = 12..N−1 |

**Nota del preámbulo (hallazgo v3) [V].** El preámbulo de hoy (Schmidl-Cox en las subportadoras pares, `trama_slot.py:72-73` `IDX_PREAMBULO`) ocupa #252 y #254, que son bins de control de la otra dirección.

- En FD, el preámbulo propio cae sobre un símbolo del deseado: en el Gateway sobre n=12 del UL (un símbolo de **referencia** de control); en el Cliente sobre n=11 del DL (el último símbolo de **mensaje** de control, que lleva bits de la palabra).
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

Si la cabecera pasa el CRC pero tiene MCS 10-15, N_frames 5-7, ACK_ref fuera de rango (en HD, 3-6; en FD, 6), versión ≠ 01, o una suma de largos mayor que la capacidad del slot a ese MCS:

- El slot **se descarta entero**: no se decodifican datos ni se procesa el ACK.
- Se cuenta como `cabecera_invalida`.
- El TX de datos lo trata como pérdida (vence el plazo D_max).
- El control in-band del slot (n = 1..N−1: 21 con CP 1/8, 19 con CP 1/4) **sí se procesa**, porque no depende de la cabecera.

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

1. **En el aire la mezcla es improbable, no imposible.** Los frames MAC v2 solo viajan dentro de slots con cabecera PHY v2 (10 B, otro largo y otra repetición). Un receptor v1, con cabecera de 9 B, en general no la decodifica: falla el CRC-16 y descarta el slot. Pero un CRC-16 deja pasar una cabecera ajena con probabilidad ~1/2^16 por slot, así que no es una garantía. Los chequeos de coherencia de la cabecera v1 (`trama_slot.decodificar_cabecera`) bajan esa probabilidad sin anularla. Por eso el campo `versión` (§4), la validación del punto 3 y la migración conjunta de los dos nodos (§12) son las protecciones reales.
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
- **Solo generan ACK los slots cuya cabecera se decodificó.** Un slot no detectado (preámbulo o cabecera perdidos) no entra en la cola; el TX lo da por NACK al vencer D_max. Sin esta regla, cada preámbulo perdido deja un retraso permanente de 1 en la cola, que una VS1 no drena (omite tantos portadores como slots de datos) [V `ESQ/fifo_ack.py`].
- Cada slot portador lleva el ACK **más viejo** de la cola.
- Un portador nominal omitido (VS1, salto, trama sin transmitir) no pierde su ACK: el ACK queda en la cola.
- El TX de datos declara NACK de todos los frames del slot **solo cuando vence** nominal + D_max sin haber recibido ese ACK.

| Modo | D_max | Rango de ACK_ref | Retraso máximo de la FIFO con una VS1 [C] |
|---|---|---|---|
| HD | **2** | 0..2 | 1 (2 con un preámbulo DL perdido adyacente) |
| FD | **5** | 0..5 | 4 (5 con un preámbulo DL perdido adyacente) |

Valores reservados: 3-6 en HD y 6 en FD; 7 = sin ACK.

Modelo [V `ESQ/fifo_ack.py`, `python3 fifo_ack.py solo_detectados`]: VS1 más un preámbulo DL perdido en cualquier posición entre −6 y +9 tramas de la VS1 (FD) o entre −4 y +5 ciclos (HD). Peor ACK_ref: FD = 5 (preámbulo perdido en la trama anterior a la VS1 o 4 tramas después de su inicio); HD = 2. Con D_max FD = 4 ese caso daba un NACK espurio, así que D_max FD pasa a 5. El valor cabe en el campo de 3 bits.

**Caso del error que encontró la verificación**, HD, dirección UL→DL, con VS1 en el ciclo k (se omiten DL k y UL k):

- Con la regla v2, el ACK de UL k−2 (portador nominal DL k, omitido) y el de UL k−1 (portador nominal DL k+1) chocaban en DL k+1. El resultado era un NACK espurio en ~1/35 = 2.9 % de los slots UL.
- Con la FIFO:
  - DL k+1 lleva UL k−2 (ACK_ref = 1).
  - DL k+2, nominal de UL k que no existe, lleva UL k−1 (ACK_ref = 1).
  - DL k+3 vuelve a ACK_ref = 0.
  - Resultado: 0 NACK espurios.
- D_max HD = 2 cubre el caso de VS1 + preámbulo perdido adyacente (retraso 2). Dos omisiones adicionales en la misma ventana ya producen un NACK espurio; se acepta, porque ese caso solo agrega un RTX redundante.

En FD, con las 4 tramas DL omitidas desde j, las 4 UL omitidas (j+1..j+4) liberan los portadores DL j+4..j+7. Esos portadores llevan los ACK de UL j−3..j con ACK_ref = 4, y DL j+8 vuelve a 0 [C].

Otras reglas:

- La RTX conserva la posición i y marca bitmap_RTX.
- El RX combina con el buffer de igual (posición, largo); si falla, decodifica solo.
- Una cabecera de portador perdida (HER) hace que venza D_max. El RTX resultante es redundante y lo elimina la deduplicación.

### 6.4 Vida, saltos y ventanas

- Vida del buffer HARQ: **8 ciclos (HD) / 16 tramas (FD)**, contados desde la primera transmisión. Con VS1 más un preámbulo perdido adyacente, de la 1.ª a la 3.ª transmisión pasan 8 ciclos / 15 tramas (verificación independiente, `/tmp/claude-1000/s/890697729072/scratchpad/verif5/v5_vida.py` y `v5_vida_hd.py`); 7/14 solo cubría la VS1 sola.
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

### 9.3 SIC [V `ESQ/sim_fd.py`, `ESQ/fd_sirhi6.py`, `ESQ/prof_v3.py`]

**Algoritmo v4:**

1. **Estimación de Ĥ_SI sobre todos los bins propios conocidos** (datos, pilotos, preámbulo y control propios), con suavizado en el dominio del retardo (17 taps, −4..12) y promedio sobre **M = 20 tramas** (43 ms; el canal de SI por cable es estático).
   - Corrección de la v3: la v3 estimaba "solo sobre datos" con el argumento de que los pilotos periódicos sesgaban Ĥ_SI. **Ese argumento era falso.** Con Δ = 0, los pilotos propios nunca coinciden con los del deseado (desfase de 11 símbolos ≡ 3 mod 8). Usar solo datos es 0.1-1.0 dB **peor** que usar todos los bins, también con CFO 0, y pasar de M = 6 a M = 20 mejora 1.5 dB (verificación independiente, `/tmp/claude-1000/s/890697729072/scratchpad/verif4/`).
   - La mejora de la v3 sobre la v2 se debe a **la SIC adaptativa (paso 2) y a M = 20**, no a la restricción a datos. `solo_datos` queda en el simulador como opción, sin uso.
2. **SIC adaptativa por ρ.**
   - ρ es la SNR de estimación de la SI en la primera pasada (sin CPE, insesgada): ρ = (Σ|ĥ_l|² − L·σ̂²_tap) / (L·σ̂²_tap).
   - Se calcula en línea a partir del residuo del ajuste, que trata deseado + ruido como ruido. Con SI dominante en el banco, ρ ≈ −SIR_in + 40 dB [V: +30 → 11.8; +10 → 30.8; 0 → 40.5 dB].

   | ρ (con histéresis ±2 dB) | Modo |
   |---|---|
   | < 10 dB (apaga en < 8, enciende en > 12) | SIC apagada |
   | 10-30 dB (frontera de subida 32, de bajada 28) | CPE de la SI una por trama |
   | ≥ 30 dB | CPE por símbolo (2 pasadas + ajuste lineal por trama) |

   - **Periodo de decisión:** el modo solo cambia en la trama siguiente a cada VS1 (cada 70 tramas, ~151 ms), con el ρ de la ventana de M = 20 tramas. Así se evita que la SIC alterne cerca de un umbral y perturbe la OLLA, que vería saltos de SINR de ~3 dB.
   - Los umbrales 10 / 30 dB **dependen de M = 20** y del número de observaciones por trama (~454 × 22). Si cambia M o la rejilla, se recalibran [S].
   - Cerca de ρ ≈ 9-10 dB (SIR_in ≈ +30 dB) se pierden hasta ~3 dB respecto del mejor modo: la SIC apagada ya no es óptima y la CPE por trama todavía no está habilitada. Se acepta porque en ese punto el SINR ya es ≥ 30 dB.
3. **Reconstrucción en el tiempo:** ŝ = conv(x_propio, ĥ_SI)·e^{j·CPE(n)} + **tono propio de dos componentes**:
   - a·e^{j·CPE(n)}: fuga de portadora del TX propio, que pasa por el canal de SI y sigue la fase relativa LO TX/LO RX.
   - b: componente **estática del lado RX** (auto-mezcla del LO de RX y DC residual del ADC), que no sigue la CPE.
   - a y b se estiman por LS conjunto sobre el bin DC de las M tramas (la diversidad de fase la dan el ruido de fase y el desfase LO TX/RX). Sin diversidad de fase no se separan, pero entonces se comportan igual y basta con la suma.
   - Con un DC estático de −20 dB respecto del deseado, el modelo de una sola componente (v3) baja el SINR del control DL del Cliente de 11.5 a 9.9 dB; el de dos componentes lo devuelve a 11.6 dB (simulador v5, SIR_in −30, CFO 0.12, M = 20) [V `ESQ/fd_tono_var.py`, `ESQ/log_tono_*.txt`].
   - **Estado del seguimiento de DC del AD9361** (RF DC / BB DC tracking): se fija y se registra en MT-09 y MT-21 (§14). Con el tracking activo, b es casi 0, pero el tracking puede atenuar también la parte de a que cae en el bin DC.
4. **Orden:** la resta se hace antes de desrotar el CFO del deseado.
5. **Cobertura temporal de la reconstrucción (v5).** El tono (a y b) se reconstruye en **todo símbolo en que el TX propio esté habilitado**, haya o no trama propia. Esto incluye:
   - las tramas propias omitidas alrededor de una VS1, si el TX queda habilitado mandando ceros;
   - el arranque y la parada del flujo.
   - En esos símbolos la CPE de la SI no se puede medir (no hay señal propia): se mantiene la última estimada.
   - Si el TX se deshabilita (`bladerf_enable_module(TX, false)`), la fuga desaparece y la reconstrucción del tono debe cortarse en el mismo instante. El estado de habilitación del TX es una entrada de la SIC.
   - La parte de datos (conv(x_propio, ĥ_SI)) solo existe donde hay señal propia.
   - El error de la v4 que se corrigió (B1) era exactamente esta omisión, pero en el simulador: la fuga se generaba en todo el intervalo y se reconstruía solo hasta el fin de la última trama propia (§9.5).

**Profundidad** (deseado en SIR_in −40, sin ruido, CFO 0.12 subportadoras, M = 20) [V `ESQ/prof_v3.py`; ~40 dB confirmado por la verificación independiente]:

| Δ (muestras) | Datos | Bins de control |
|---|---|---|
| −56, −32, 0, +4, +32 | 39.4 dB en todos | 25.7-29.0 dB |

Esta corrida (`prof_v3.py`) usó la estimación "solo datos" de la v3. Con todos los bins, la verificación independiente midió ~40 dB, también plano; usar todos los bins no reduce la profundidad.

- La profundidad es plana en Δ porque la SIC se hace en el tiempo. La variante "por bin" se descarta.
- Sensibilidad (v2, M = 6): EVM TX −35 / −45 dB → 35.3 / 43.0 dB; PN 0.5° → 35.8 dB; ADC de 10 bits → 38.9 dB.
- **La profundidad de ~39.4 dB es un supuesto del modelo** (EVM TX propia de −40 dB, típica de la hoja). Se mide en banco (MT-21 y MT-31) [S].

### 9.4 Modelo de SINR del UL en el Gateway

> Con la SIC activa: 1/SINR = 1/SNR + 1/E(modo, M) + 10^(−(SIR_in + G)/10).
>
> Con la SIC apagada: 1/SINR = 1/SNR + 10^(−SIR_in/10).

| Término | Qué es | Valor |
|---|---|---|
| SNR | SNR medido del deseado con la otra dirección apagada (incluye la EVM del deseado y el piso del hardware) | — |
| E | **Ruido de estimación de la SIC**: Ĥ_SI, CPE y tono estimados con el deseado actuando como ruido. Es del algoritmo, **no del hardware**. **[S]** como cifra de banco, a medir en MT-21 | Ajustado en mi simulador con M = 20: ≈ 34.8 dB con CPE por símbolo, ≈ 39.5 dB con CPE por trama [V `ESQ/log_sirhi6_*`]. En el modelo limpio de la verificación (sin PN, ADC ni imagen): 34.3 dB con M = 6 y 38.3 dB con M = 20. Mis valores absorben PN, ADC e imagen. **El gate (§9.6) usa E = 34.5 dB, que es conservador** |
| G | Profundidad de SIC | 39.4-40 dB [V del modelo; S como cifra de banco] |

La "P = 33.8 dB" de la v2 era E con M = 6 y la SIC no adaptativa. No es piso de hardware y no se usa en ningún margen de campo ni de HD.

Contraste (M = 20, todos los bins, SIC adaptativa con tono de 2 componentes) [V `ESQ/log_sirhi6_*.txt`; −40 dB de `ESQ/log_sirhi5_*`]:

| SIR_in | ρ | Modo | SNR 39: con / sin SIC | SNR 60: con / sin SIC |
|---|---|---|---|---|
| +40 | 5.4 | apagada | 36.9 / 36.9 | 40.2 / 40.2 |
| +30 | 11.8 | CPE por trama | 36.6 / 30.2 | 39.5 / 30.8 |
| +20 | 20.9 | CPE por trama | 36.5 / 20.8 | 39.5 / 20.8 |
| +10 | 30.8 | CPE por símbolo | 34.7 / 10.8 | 36.3 / 10.8 |
| 0 | 40.5 | CPE por símbolo | 32.6 / 0.8 | 33.6 / 0.8 |
| −20 | 52.4 | CPE por símbolo | 19.8 / −19.2 | 19.9 / −19.2 |
| −40 | ~52 | CPE por símbolo | 0.1 / −39.2 | 0.1 / −39.2 |

- En todo el barrido, SINR(con SIC) ≥ SINR(sin SIC), con margen de 0 dB en +40 (SIC apagada). La verificación independiente lo confirmó con su propio modelo.
- **Salvaguarda:** en cada VS1, el Gateway compara el SNR por residuo de los pilotos del deseado con y sin la resta. Si la resta empeora el SNR en más de 0.5 dB, la SIC queda apagada hasta la siguiente comparación (con la misma histéresis de período).

### 9.5 Control in-band en FD

Formatos y métricas:

- Formato C (UL, decodificado en el Gateway) y Formato B (DL, decodificado en el Cliente), con CRC y SNR 39.
- |CFO| ≤ 0.12 subportadoras: ±1 ppm por nodo da 0.116 subportadoras a 695 MHz.
- **0 fallos en ≥ 299 palabras** da ≥ 99 % con 95 % de confianza (Clopper-Pearson). Un fallo en 308 palabras **no** lo demuestra: la cota superior de la tasa de error es 1.53 %.

**Sin SIC** (≥ 308 palabras por punto) [V `ESQ/fd_ctl_borde.py`, `ESQ/log_borde_*.txt`; confirmado por la verificación independiente]:

| Lado | Δ | CFO | SIR_in | Correctas | SINR de control |
|---|---|---|---|---|---|
| Gateway | +4 | 0.12 | −5 | 308/308 | 8.2 dB |
| Gateway | −56 | 0.12 | −5 | 308/308 | 9.4 dB |
| Gateway | 0 | 0.12 | −10 | 165/308 | 3.2 dB |
| Cliente | +4 | 0.12 | −5 | 308/308 | 12.0 dB |
| Cliente | −56 | 0.12 | −5 | 308/308 | 11.1 dB |
| Cliente | 0 | 0.12 | −10 | 307/308 | 7.1 dB |

**Con SIC (rehecho en v5)**: M = 20, todos los bins, SIC adaptativa, tono de 2 componentes reconstruido en todo el intervalo con el TX habilitado (§9.3, paso 5); ≥ 600 palabras por punto [V `ESQ/fd_ctl_v5.py`, `ESQ/log_v5ctl_*.txt`]:

| Lado | SIR_in | CFO | Δ = −56 | Δ = 0 | Δ = +4 | SINR de control |
|---|---|---|---|---|---|---|
| Gateway | −24 | 0.12 | 600/600 (verificador) | 600/600 | 600/600 (verificador) | 17.6 dB |
| Cliente | −24 | 0.12 | 600/600 (v4) | 600/600 | 600/600 (v4) | 17.5 dB |
| Gateway | −27 | 0.12 | 600/600 | 600/600 | 600/600 | 14.6 dB |
| Cliente | −27 | 0.12 | 600/600 | 600/600 | 600/600 | 14.6 dB |
| Gateway / Cliente | −27 | 0 | 600/600 (v4) | 600/600 (v4) | 600/600 (v4) | 14.6-14.7 dB |
| Gateway | −30 | 0.12 | 600/600 | 600/600 | 600/600 | 11.6 dB |
| Cliente | −30 | 0.12 | 600/600 | 600/600 | **598/600** | 11.5-11.6 dB |
| Gateway / Cliente | −30 | 0 | | 600/600 / 600/600 | | 11.6 dB |
| Gateway | −33 | 0.12 | 596/600 | 595/600 | 595/600 | 8.6 dB |
| Cliente | −33 | 0.12 | 596/600 | 597/600 | 596/600 | 8.6 dB |
| Gateway / Cliente | −33 | 0 | | 594/600 / 595/600 | | 8.5-8.6 dB |

Fuentes:

- "(verificador)": `/tmp/claude-1000/s/890697729072/scratchpad/verif5/` (`c_gw_*_-24.txt`).
- "(v4)": `ESQ/viejos/v4logs/log_v4ctl_*.txt`. Esas corridas tenían el defecto de borde, que solo degrada, así que el resultado 600/600 vale como cota.

**Qué pasaba en la v4 (B1, corregido).** Los errores del Cliente con CFO 0.12 en −27 dB **eran un efecto de borde del simulador, no un fenómeno físico**:

- `tx_impar` generaba la fuga de portadora y la EVM en todo el intervalo, también después de F·P_S.
- La SI y el tono solo se reconstruían para f < F.
- La última trama deseada se extiende 11-12 símbolos más allá de F·P_S. Ahí la fuga propia no se restaba y, con CFO 0.12, la desrotación del deseado la repartía sobre #255/#257, vecinos del DC.
- La verificación independiente mostró que el 100 % de los fallos caía en f = F−1, y que el SINR medio de control dependía de F (11.0 / 15.0 / 16.1 / 16.9 dB con F = 24 / 40 / 60 / 100).

**Corrección elegida (combina las opciones (i) y (ii)).**

- La EVM del TX solo existe donde hay señal (`mascara` en `tx_impar`).
- La fuga de portadora existe mientras el TX esté habilitado, y la reconstrucción de la SIC cubre todo ese intervalo, con la última CPE fuera de las tramas.
- Se descartó la opción (iii), descartar las tramas que pasan de F·P_S: escondía el defecto sin modelar lo que en hardware sí ocurre. El TX queda habilitado mandando ceros entre ráfagas, y la fuga persiste. De ahí sale el requisito de implementación del paso 5 de §9.3.
- Con la corrección, Gateway y Cliente dan el mismo SINR de control (14.6 dB en −27 dB) y ya no hay dependencia de F.

**Piso medido del control con SIC: −27 dB.** Es 0 fallos en 600 en todas las esquinas, los dos lados y CFO 0 / 0.12. En −30 dB ya aparecen fallos esporádicos (Cliente con Δ +4: 598/600) y en −33 dB fallan todas las esquinas (594-597/600).

**Gate de control elegido: −24 dB**, es decir, **3 dB de margen elegido** sobre el piso medido, no un límite medido. Cubre:

- la diferencia entre E y G del modelo y los del hardware (§9.4, [S]);
- el hecho de que 600 palabras solo demuestran ≥ 99.5 %.

**Variantes del tono** (Cliente, CFO 0.12, SIR_in −30, 120 palabras, simulador v5) [V `ESQ/fd_tono_var.py`, `ESQ/log_tono5_*.txt`]:

| Variante | Correctas | SINR de control |
|---|---|---|
| Base (1 componente) | 120/120 | 11.5 dB |
| Tono de 2 componentes | 120/120 | 11.5 dB |
| Tono estimado en la trama limpia | 120/120 | 11.5 dB |
| DC estático de −20 dB, 1 componente | 120/120 | 9.9 dB |
| DC estático de −20 dB, 2 componentes | 120/120 | 11.6 dB |
| Referencia: Gateway, base | 120/120 | 11.7 dB |

El modelo de 2 componentes solo importa si existe un DC estático del lado RX (+1.7 dB). Se mantiene porque en hardware ese DC depende del estado del seguimiento de DC del AD9361 (MT-09).

**Bordes de VS1 con TX habilitado** (TX propio en ceros en las tramas 30-33 de 60, deseado transmitiendo, SIR_in −27, CFO 0.12, 320 palabras) [V `ESQ/fd_borde_vs1.py`, `ESQ/log_borde5_*.txt`]:

| Lado | Sin hueco | Con hueco |
|---|---|---|
| Gateway | 320/320, control 14.5 dB, datos 12.5 dB | 320/320, control 14.6 dB, datos 12.6 dB |
| Cliente | 320/320, control 14.7 dB, datos 12.7 dB | 320/320, control 14.5 dB, datos 12.6 dB |

La reconstrucción del tono en el hueco (con la última CPE) evita cualquier degradación en las tramas vecinas. El caso con el TX **deshabilitado** en el hueco no está simulado; queda como criterio 12 de la Prueba 17.

**Comparación entre lados.**

- Sin SIC, el control DL (Cliente) aísla mejor que el UL: #255 y #257 tienen vecinos nulos.
- Con SIC, los dos lados quedan iguales (diferencia ≤ 0.2 dB). La diferencia que mostraba la v4 era el defecto de borde, no la cercanía al DC.

Con Δ = +16 (ventana fuera del CP) y CFO 0.08, el control sin SIC en SIR_in −10 cae a 43 % [V v2]. El TA (§9.7) debe mantener Δ ∈ [−56, +4].

### 9.6 Gate de FD

**Medición de SIR_in** (P_deseada − P_SI en el puerto RX):

- Ganancias TX/RX con MT-05.
- Aislamiento intra-placa I con MT-11.
- Verificación directa en MT-21, que debe incluir #252/#253/#259.
- Con ganancias TX iguales en los dos nodos: SIR_in = I − A, con A = atenuación del cable (≈ 19-20 dB).

**SNR**: el medido con la otra dirección apagada (MT-17).

**Pisos** [C], con el modelo §9.4 (E = 34.5, G = 39.7) y el gate de control de §9.5 (−24 dB: piso medido de −27 dB más 3 dB de margen elegido):

| MCS | Piso de datos, SNR 39 | Piso de datos, SNR 28.07 | Gate efectivo = max(datos, −24), SNR 39 | Aislamiento mínimo con A = 20 dB: I ≥ A + gate |
|---|---|---|---|---|
| 0 | −35.4 | −35.4 | −24 | −4.0 dB |
| 1 | −32.4 | −32.4 | −24 | −4.0 dB |
| 2 | −29.8 | −29.7 | −24 | −4.0 dB |
| 3 | −26.8 | −26.6 | −24 | −4.0 dB |
| 4 | −23.4 | −23.1 | −23.4 | −3.4 dB |
| 5 | −19.1 | −18.3 | −19.1 | +0.9 dB |
| 6 | −17.6 | −16.4 | −17.6 | +2.4 dB |
| 7 | −16.2 | −14.4 | −16.2 | +3.8 dB |
| 8 | −11.5 | +1.2 | −11.5 | +8.5 dB |
| 9 | −9.2 | no alcanzable (techo con SIC: 27.2 dB) | −9.2 | +10.8 dB |

- El piso de datos exige SINR_modelo − 3 dB ≥ umbral_sel(m).
- El gate de control (−24 dB) domina para MCS0-3. Sin él, el gate admitiría MCS0 hasta −35.4 dB, por debajo del piso medido del control.
- Con el piso medido en vez del margen (−27 dB), MCS0-3 quedarían en I ≥ −7 dB, y en MCS3 dominaría su piso de datos (−26.8 dB).
- **Canal de rescate sin SIC:** SIR_in ≥ −4 dB (1 dB sobre el punto de −5 dB verificado), o sea I ≥ A − 4 = 16 dB. Si no se cumple, FD solo con SIC verificada (ρ ≥ 30 dB) en cada VS1.
- Las cotas negativas de I (MCS0-4) se cumplen con cualquier aislamiento físico, porque I ≥ 0 dB siempre.
- Con A = 20 dB, el límite real en MCS bajos pasa a ser la saturación del RX por la SI (MT-05; límite de +2.5 dBm en el puerto, `ESQUEMA_POR_CABLE` §5). Esto reemplaza al criterio 0 de 4a-4 (§0.3).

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
- `prueba11_rx_completo/test_rx_completo.py`: línea 61 (desempaqueta `mod_scheme` de `frame_mac_a_payload`).
- `prueba13_canal_sintetico/canal_sintetico.py`: líneas 25 (importa `MOD_BPSK`), 39 (`encapsular(..., MOD_BPSK)`) y 51 (desempaqueta `mod_scheme_rx`); `test_canal_sintetico.py`: línea 43 (desempaqueta `mod_scheme`).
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
- `prueba08_tun0_tuntap_mac/verificar_frames.py` (líneas 54-55), `flowgraph_prueba08.py` (líneas 25-29) y `mac_encap_block.py` (líneas 23-38, parámetros `frag_flags`/`mod_scheme` del bloque).
- `prueba09_mac_fec_mod_stream/cadena.py`: líneas 8 y 22 (importa `MOD_BPSK`) y 27-33 (parámetro `mod_scheme`, chequeo `!= MOD_BPSK`, `encapsular`).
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
  - MT-02: el procedimiento usa `ccsds_fec.py` y los criterios son ≥ 5.6 Mbit/s (TDD) y ≥ 11.5 Mbit/s (FD); los dos quedan obsoletos. Cambiar a `fec.cc_decoder` (§2.2) y a **≥ 12.3 Mbit/s** en TDD (MCS9 HD: 52 960 bits cada 4.3125 ms en la dirección que decodifica el nodo) y **≥ 24.6 Mbit/s por dirección** en FD (MCS9 FD, §9.1), o el máximo MCS que se habilite en el Orange Pi 5.
  - MT-09: medir el ancho de la fuga DC sobre **los seis** bins de control (#252, #253, #254, #255, #257, #259), registrando el estado del seguimiento de DC del AD9361 (RF/BB DC tracking activo o no) y la componente estática b del lado RX (§9.3, paso 3).
  - MT-17: hoy recorre BPSK/QPSK/16-QAM × 1/2 y 3/4 y valida el SNR por pilotos. Pasar a MCS 0-9 (§2.1) y al SNR por residuo (§3).
  - MT-14: agregar Δ_loop en (b) y los umbrales FD (§9.2).
  - MT-21: agregar #252/#253/#259; medir ρ, la profundidad de SIC (G) y E; registrar el estado del seguimiento de DC del AD9361 (el mismo que en MT-09).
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
- DC estático del lado RX: 0 y −20 dB respecto del deseado (`dc_rx_db`).
- |CFO| ≤ 0.12 subportadoras.
- ADC de 12 bits.

Las referencias son `ESQ/sim_fd.py` (Gateway) y `ESQ/sim_fd_cli.py` (Cliente, generado por `ESQ/gen_cli.py`), con `adapt=True`, `tono2=True`, `TONO_CON_CPE`, todos los bins propios (`solo_datos=False`) e `IDX_PRE` sin los bins de control. El simulador todavía no implementa la histéresis ni el periodo de decisión de §9.3: la Prueba 17 debe implementarlos y verificarlos.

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
5. **Control con SIC**, en las dos direcciones, con M = 20:
   - Se exige 0 fallos en ≥ 600 palabras por punto en SIR_in = **−27 dB** (piso medido de §9.5), en cada esquina de Δ ∈ {−56, 0, +4} × CFO ∈ {0, 0.12}. Evidencia [V]: 600/600 en todas las esquinas. Los puntos con CFO 0.12 están en `ESQ/log_v5ctl_*`. Los de CFO 0 vienen de los logs v4 (`ESQ/viejos/v4logs/`), que tenían el defecto de borde y por eso valen como cota.
   - El gate operativo de −24 dB (−27 dB más 3 dB de margen elegido) también se verifica, con 0 fallos en ≥ 600 palabras. Evidencia: Gateway 600/600 en Δ −56/+4 (verificador, `verif5/c_gw_*_-24.txt`) y en Δ 0 (`ESQ/log_v5ctl_gw_0_0.12_-24.txt`); Cliente 600/600 en Δ 0 (v5) y en Δ −56/+4 (v4, cota).
   - Se reportan sin exigirse −30 y −33 dB.
6. **Ninguna palabra aceptada falsa**: 0 palabras con CRC correcto y contenido distinto del transmitido.
7. **PER con el gate**: con el gate §9.6 aplicado, PER de 1500 B ≤ 10 % al primer intento y ≤ 1 % tras HARQ.
8. **VS1 FD**: 4 tramas DL omitidas desde una trama par. El Cliente no transmite durante el silencio. El silencio común dura 59 símbolos = 33 984 muestras a 6.144 MSPS = 101 952 muestras a 18.432 MSPS (5.53 ms), y debe ser ≥ 76 800 muestras a 18.432 MSPS (los 4.17 ms que requiere la captura VS1).
9. **Regla de habilitación del UL**: si se borra el preámbulo del DL k, el Cliente no transmite el UL k+1.
10. **Preámbulo**: el preámbulo propio no tiene energía en los seis bins de control. Con SIR_in −10 dB y sin SIC, los tres bins de control del deseado quedan dentro de 3 dB entre sí.
11. **Adaptación de la SIC**: el modo (apagada / CPE por trama / CPE por símbolo) solo cambia en la trama siguiente a una VS1.
    - **Modo inicial**, al arrancar y después de cada salto: CPE por símbolo. Es el modo seguro con SI fuerte; con SI débil la salvaguarda de §9.4 lo apaga en la primera VS1.
    - **Barrido lento**: SIR_in variando 1 dB por VS1 (~151 ms) entre +40 y −10 dB, ida y vuelta. Exige exactamente un cambio de modo por cruce de cada umbral en cada sentido.
    - **Oscilación**: SIR_in oscilando ±1.5 dB alrededor de los puntos con ρ = 10 dB y ρ = 30 dB (periodo de 2 VS1, durante ≥ 20 VS1). Exige **0 cambios de modo**.
12. **Bordes de la VS1 con TX habilitado**: el TX propio omite 4 tramas (ceros, TX habilitado) y se reanuda, mientras el deseado sigue transmitiendo. En las tramas del deseado que se solapan con el hueco y con la reanudación, el control debe cumplir el criterio 5 y el SINR de datos debe quedar dentro de 1 dB de las tramas lejanas al hueco. Lo mismo, con el TX deshabilitado durante el hueco: la reconstrucción del tono debe cortarse.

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
- ACK_ref con la FIFO:
  - **Caso VS1 en HD** (UL k−2, UL k−1): 0 NACK espurios en 35 ciclos.
  - **Caso VS1 en FD**: ACK_ref = 4 sin vencer D_max.
  - **VS1 + preámbulo DL perdido adyacente**: ACK_ref = 2 (HD) / 5 (FD) sin NACK espurio.
  - Un slot no detectado no genera ACK y no deja retraso permanente en la cola (`ESQ/fifo_ack.py` como referencia).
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
| MT-02 | CPU del Orange Pi 5: falta medir `cc_decoder` a ≥ 12.3 Mbit/s (MCS9 HD) y ≥ 24.6 Mbit/s por dirección (MCS9 FD). Los 102 Mbit/s son del i7 de desarrollo. Hoy el procedimiento usa `ccsds_fec.py` con criterios ≥ 5.6 Mbit/s (TDD) y ≥ 11.5 Mbit/s (FD): actualizar (§12.3) |
| MT-03 | Si RX y TX comparten tasa de muestreo |
| MT-05 | Linealidad de las ganancias TX/RX (base para calcular SIR_in) |
| MT-09 | Ancho de la fuga DC: si afecta a alguno de los seis bins de control (#252, #253, #254, #255, #257, #259). Fija el estado del seguimiento de DC del AD9361 |
| MT-11 | Aislamiento intra-placa TX1→RX1: P_SI en el puerto RX, para SIR_in |
| MT-14 | Latencia RX→TX: (b) más Δ_loop para el TA; umbrales FD nuevos, p99 < 0.84 ms ("UL k tras DL k") y < 3.0 ms ("UL k+1 tras DL k") |
| MT-16 | Referencia común CFO/SFO (sin ella, +0.95 dB de pérdida de estimación) |
| MT-17 | Curvas PER vs SNR (umbrales de §2.1 en hardware, MCS 0-9) y validación del SNR por residuo. Hoy cubre solo BPSK/QPSK/16-QAM y SNR por pilotos: actualizar |
| MT-21 | Degradación FD: SIR_in tolerable, G, E y ρ, control en #252/#253/#259 y #254/#255/#257, estado del seguimiento de DC. Mide EVM relativa (degradación), no el piso absoluto |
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
| E5 | ACK_válido de 1 bit | ACK_ref relativo al nominal + FIFO (solo slots detectados); D_max HD = 2, FD = 5 |
| E6 | Largos de 12 bits | 11 bits |
| E7 | SNR_req al estilo 802.11 | Umbrales [V] de §2.1 |
| E8 | `decode_ccsds_27_fb` | `fec.cc_decoder` |
| E9 | SNR LOO | SNR por residuo |
| E10 | SIC por bin | SIC en el tiempo, adaptativa |
| E11 | CP 1/8 como valor único | CP 1/8 en banco, 1/4 en campo hasta MT-30 (D-B, pendiente de aprobación) |
| E12 | Fragmentar solo por encima de 2042 B | Por capacidad del slot al MCS vigente |
| E13 | Preámbulo sobre los bins de control de la otra dirección | `IDX_PREAMBULO` sin los seis bins de control |
| E14 | (error propio de la v3) "Los pilotos periódicos sesgan Ĥ_SI": falso | Estimación sobre todos los bins propios; la mejora se atribuye a la SIC adaptativa y a M = 20 |
| E15 | (error propio de la v3) Control con SIC verificado con M = 6 y 308 palabras | Rehecho con M = 20 y 600 palabras; piso del control con SIC en −24 dB; gate efectivo = máximo de los pisos |
| — | **Cambios de decisión cerrada** | **D-A (control UL #252/#253/#259) y D-B (CP 1/8 en 4a-3): pendientes de aprobación humana, con alternativas en §0.2** |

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
| 2 | §9.5 con SIC rehecha: M = 20, ≥ 600 palabras, Δ −56/0/+4, CFO 0/0.12, los dos lados. El Cliente con CFO 0.12 falla en −27 dB (595-596/600). Tres variantes de tono probadas; ninguna mejora el caso base. Piso del control con SIC en −24 dB (600/600 en todas las esquinas). Gate efectivo = máximo de los pisos (§9.6). Criterio 5 de la Prueba 17 recalibrado |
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
| B1, 2 | §9.5 con SIC rehecha (`ESQ/fd_ctl_v5.py`), los dos lados, Δ −56/0/+4, CFO 0.12 (y CFO 0 en Δ 0), −24 / −27 / −30 / −33 dB, 600 palabras. **Piso medido: −27 dB** en todas las esquinas. −30 dB: un fallo esporádico (Cliente con Δ +4, 598/600). −33 dB: 594-597/600 en todos los casos |
| B1, 3 | Gate de control de **−24 dB** declarado como **3 dB de margen elegido** sobre el piso medido. Gate efectivo y cotas de I recalculados (§9.6, §0.3). Criterio 5 de la Prueba 17 exige −27 dB (medido) y verifica −24 dB |
| B1, 4 | Explicación corregida: con SIC, los dos lados dan el mismo SINR de control; la diferencia de la v4 era el defecto, no la cercanía al DC. Cifras del tono rehechas con el simulador v5 (11.5 / 9.9 → 11.6 dB) |
| B1, 5 | §9.3, paso 5: el tono se reconstruye en todo símbolo con el TX habilitado (tramas omitidas, arranque y parada) y se corta si el TX se deshabilita. Simulado: un hueco de 4 tramas no degrada [V `ESQ/fd_borde_vs1.py`]. Prueba 17, criterio 12 nuevo |
| M1 | Cotas exactas de I por MCS (−4.0 / −3.4 / +0.9 / +2.4 / +3.8 / +8.5 / +10.8 dB) en §0.3 y §9.6 |
| M2 | El bit 33 del control es relleno **0** (como en el repo) |
| M3 | Criterio 11: modo inicial (CPE por símbolo, al arrancar y tras un salto), barrido de 1 dB por VS1, oscilación de ±1.5 dB alrededor de ρ 10 y 30 dB → 0 cambios de modo |
| M4 | Vida HARQ: 8 ciclos (HD) / 16 tramas (FD), desde la 1.ª transmisión |
| M5 | Criterio 5 con fuente explícita por esquina (v5, verificador, v4 como cota) |
| M6 | 0.66 % del pool vs +0.67 % de capacidad, aclarados. Fila −20 de la tabla §9.4 corregida. MT-02: el criterio TDD de 5.6 Mbit/s también es obsoleto → ≥ 12.3 Mbit/s (MCS9 HD) en §12.3 y §14 |

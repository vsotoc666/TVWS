# Esquema de transmisión del banco cableado — 4a-3 (HD TDD) y 4a-4 (FD) — especificación v2

Propuesta de `tvws-transmision-proposer`, 13/12/2026. **No aplicada al repo, no aprobada.**
La aprobación la decide `tvws-transmision-verifier`. v2 = v1 corregida según la revisión
independiente (8 correcciones exigidas; errores corregidos en §15).

Marcas: **[V]** verificado por simulación/código (script indicado) · **[C]** cálculo ·
**[S]** supuesto (a medir o a decidir). `ESQ/` = `/tmp/claude-1000/s/890697729072/scratchpad/esquema/`.

---

## 0. Alcance y decisiones que se respetan

- TDD de campo (Problema 1), FEC convolucional K=7 (133,171) (Problema 3), pilotos comb stride 8
  (Problema 4), regla "el frame cabe en el slot al MCS vigente" (Problema 5), DC = #256 nulo,
  control in-band sin canal fuera de banda: **no se reabren**.
- FD (4a-4) es solo de banco; no cambia el diseño de campo.
- CP: **1/4 sigue siendo el valor de campo** (riesgos, revisión del 10/12/2026, ítem 15; README §5.1).
  **CP 1/8 es la configuración del banco** (4a-3 y 4a-4) y la candidata para campo una vez medido el
  perfil de retardo (§1.3).

---

## 1. Numerología: una rejilla, dos variantes de CP

### 1.1 Parámetros comunes [V `ESQ/phy.py`]

| Parámetro | Valor |
|---|---|
| fs OFDM / FFT | 6.144 MSPS / 512 (Δf = 12 kHz) |
| Guardas | 0-25 y 487-511 (sin cambio) |
| DC | #256, nulo |
| Control DL | #254, #255, #257 a +3 dB (amplitud √2) |
| Control UL | **#252, #253, #259** a +3 dB |
| Rejilla común | en cada dirección, el conjunto de control de la otra dirección va **nulo** |
| Pool datos+pilotos | 457 (hoy) − 3 (control UL) = **454** posiciones |
| Pilotos | comb stride 8, offset `(n−1) % 8` (sin cambio) |
| Subportadoras de datos por símbolo | 397 (offsets 0-5) / 398 (offsets 6-7) |
| Estructura del slot | n=0 preámbulo (distinto DL/UL); n=1 cabecera PHY; n≥2 datos |
| Control | 32 bits de palabra en n=1..11 (3 bits/símbolo, 33 posiciones, la 33.ª = 1 fijo); referencia en n=12..N−1 |

La rejilla común es la misma en las dos variantes de CP y en HD/FD: un solo pool, un solo
entrelazador, una sola tabla de capacidades por variante. Costo frente al pool de hoy: 0.66 % de
capacidad [V: 7944 vs 7998 sc/slot]. Ventaja adicional: el control UL queda a 3-4 bins del DC en vez
de 1-2 (Problema 2).

Nota de imagen IQ [C]: la imagen de una subportadora k cae en 512−k. La imagen TX del **dato DL
#260 cae sobre el control UL #252**, y la del control DL #254 sobre el dato #258; #253↔#259 y
#255↔#257 son pares cerrados de control. En FD, la imagen del propio TX sobre #252 **no la cancela
la SIC lineal** (el modelo de SIC no tiene rama conjugada); a −50 dBc de imagen TX (AD9361 Rev. G,
Tabla 1) queda unos 30 dB bajo el piso de SIC residual (§7.3) → despreciable [C]. Si MT-xx mide una
imagen peor de −40 dBc, agregar una rama conjugada a la SIC.

### 1.2 Tabla de variantes [V `ESQ/throughput_v2.py`, C]

| | **Banco (4a-3, 4a-4): CP 1/8** | **Campo (hasta medir retardo): CP 1/4** |
|---|---|---|
| CP / símbolo | 64 / 576 muestras = 93.75 µs | 128 / 640 muestras = 104.17 µs |
| Símbolos por slot N | **22** | **20** (como hoy) |
| Datos | n = 2..21 (20 símbolos) | n = 2..19 (18 símbolos) |
| Referencia de control | n = 12..21 (10 símbolos) | n = 12..19 (8 símbolos, como hoy) |
| Slot | 12672 muestras = 2.0625 ms | 12800 muestras = 2.0833 ms |
| Ciclo HD | **46 × 576 = 26496 muestras = 4.3125 ms** | **26460 muestras = 4.306640625 ms** (el actual) |
| Guarda HD | 2 × 576 muestras (1 símbolo, 93.75 µs) | 2 × 430 muestras (70.0 µs) |
| Trama FD | 23 × 576 = 13248 muestras = 2.15625 ms; UL desfasado 11 símbolos (6336 muestras) | no aplica (FD es solo de banco) |
| Subportadoras de datos por slot | **7944** | **7150** |
| Cabecera (n=1) | 397 sc | 397 sc |
| Pérdida de energía por CP | 0.51 dB | 0.97 dB (CP 1/8 da +0.46 dB de SNR por subportadora a igual potencia TX) [C] |

`CICLO_TDD_MS` deja de ser una constante libre: se deriva de `CICLO_MUESTRAS / 6144`
(4.3125 ms en banco, 4.306640625 ms en campo; §9.1).

**Deriva del ciclo actual (corrección E2)** [C]: 4.307 ms × 6.144 MSPS = 26462.2 muestras (no
entero). La diferencia con 46 × 576 = 26496 es **33.8 muestras (5.5 µs)**, no 18. El ciclo real de
hoy, 26460 muestras, deja **resto 540 mod 576**: con CP 1/8 no cabe un número entero de símbolos
por ciclo, y en FD (tramas continuas) la rejilla UL no queda fija respecto del DL. Con CP 1/4 en HD,
26460 sí es coherente (2 slots de 12800 + 2 guardas de 430) y no se toca; lo que se corrige es que
el ciclo se defina en **muestras** (26460) y no en ms redondeados (4.307).

### 1.3 Cuándo pasar el campo a CP 1/8

- Hoy no existe en `claudedocs/protocolo_mediciones.md` una medición del perfil de retardo de campo
  (el índice llega a MT-29; **MT-31 no existe**). Propuesta: agregar **MT-30 "perfil de retardo del
  enlace de 4 km"** (estimación de |h(τ)| sobre los pilotos de la Prueba 16 en campo, percentil 99
  del retardo con energía > −25 dB respecto del rayo principal).
- Criterio propuesto [S]: CP 1/8 en campo si el percentil 99 del retardo excedido es < 48 muestras
  (7.8 µs), dejando 16 muestras para la ventana adelantada. Respaldo [V `ESQ/sim_canal.py`]: con
  eco40 (eco a 39 muestras) y ventana adelantada 8 muestras, la pérdida de estimación propuesta es
  ≤ 0.43 dB.
- Ganancia de pasar: +11.1 % de capacidad (7944/7150) y +0.46 dB de SNR por subportadora [C].

---

## 2. Tabla MCS y cadena de bits

### 2.1 MCS 0-9 [V `ESQ/sim_mcs.py`, `ESQ/per_awgn_a.json`, `ESQ/per_awgn_b.json`]

AWGN, CSI ideal, `fec.cc_decoder`, frames de 1500 B, Es/N0 por subportadora. El umbral de selección
es PER 10 % + 0.5 dB (pérdida de estimación de canal medida, §3). Valen igual para las dos variantes
de CP (están por subportadora).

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

Con ecos (PER 10 %) [V `ESQ/log_ganancias.txt`]: eco40 MCS1/4/7 = 5.37/15.33/22.45 dB; p16 =
4.09/13.46/20.47 dB.

Márgenes en el peor caso del link budget (698 MHz con 10 dB de fading: 28.07 dB por subportadora) [C]:

| Piso de EVM supuesto | SNR efectiva | MCS7 | MCS8 | MCS9 |
|---|---|---|---|---|
| Ninguno | 28.07 | +8.0 | +4.1 | +2.5 |
| −37.9 dB (TX+RX AD9361 de la hoja) | 27.4 | +7.3 | +3.4 | +1.8 |
| 33.8 dB (piso calibrado en `ESQ/sim_fd.py`, §7.3) | 27.0 | +6.9 | +3.0 | +1.4 |

El piso real se mide en banco (EVM TX/RX; con PA, MT-25/MT-27) [S]. El banco **no puede reproducir
SNR 39 dB** si el piso de EVM del bladeRF es ~34-38 dB: el criterio "reproducir el link budget por
SNR" queda acotado por ese piso, y debe reportarse SNR medida, no SNR de atenuador.

### 2.2 Cadena de bits [V]

| Etapa | Especificación | Respaldo |
|---|---|---|
| Codificador | K=7 (133,171), terminado con 6 bits de cola; orden de salida G1=133, G2=171 (el de `encode_ccsds_27_bb`, = 802.11) | encoder numpy idéntico bit a bit al de GR |
| Perforado | 2/3 (1,1,1,0); **3/4 (1,1,1,0,0,1)**; 5/6 (1,1,1,0,0,1,1,0,0,1) | dfree 6 / **5** / 4; el 3/4 de hoy (1,1,1,0,1,0) tiene dfree 4 y pierde 0.45-0.50 dB (MCS2 6.79 vs 6.34; MCS4 13.21 vs 12.71) |
| Entrelazador | 802.11 de dos permutaciones, N_COL=16, definido para 400 × N_BPSC y podado a 397/398 | +2.0 / +4.65 / +5.1 dB en eco40 (MCS1/4/7); ±0.1 dB en AWGN |
| Mapeo | Gray por eje (PAM), energía media 1 (factor 1/√(2(M−1)/3)), BPSK a 256QAM | `ESQ/phy.py` `Constelacion` |
| LLR | max-log ponderado por \|Ĥ\|²/σ̂²; LLR > 0 ↔ bit 1 | +3.7 / +6.8 dB frente a sin ponderar en eco40 (MCS4/7); +4 a 8 dB frente a decisión dura |
| Escalado | r = clip(LLR/10, ±1.27); con HARQ, LLR/(10·n_tx) | meseta 8-12 en `ESQ/cal_escala2.py` (cc_decoder) |
| Decodificador | `fec.cc_decoder`, polys [109, 79] (= 133/171 en la convención de GR), CC_TERMINATED, VOLK | 102 Mbit/s vs 6.25 de `decode_ccsds_27_fb` (i7-12700H) |

Nota de calibración [V/S]: `ESQ/cal_escala.py` (primera calibración, con `decode_ccsds_27_fb`) quedó
**contaminado por el bug de 2²³ símbolos** (§10) y no debe citarse. La calibración válida es la de
`cc_decoder`. La peor PER de `decode_ccsds_27_fb` en tasa 3/4 aún con proceso nuevo y < 2²³
símbolos (MCS2 a 6.5 dB: 0.41 vs 0.08; en 1/2 coinciden, 0.13 vs 0.14) **no se debe a la convención
de borrado** (la revisión lo descartó); la causa probable es la **retención fija de 32 bits del
decodificador en modo streaming**, que corta la traza de Viterbi antes de converger en tasas
perforadas [S]. Ambas razones refuerzan el cambio a `cc_decoder`, que no reabre el Problema 3 (mismo
código).

---

## 3. Estimación de canal y SNR [V `ESQ/trama.py`, `ESQ/sim_canal.py`]

Algoritmo propuesto:
1. LS en todos los pilotos del slot y en el preámbulo.
2. CPE iterativa por símbolo + rampa de fase de SFO derivada del CFO (referencia común; MT-16).
3. Suavizado LS ponderado en el dominio del retardo (taps −8..71, regularizado).
4. Interpolación conjunta de los N símbolos.

Pérdida frente al canal genio (dB), CP 1/8:

| Caso | Hoy | Propuesto |
|---|---|---|
| Ventana en el borde del CP | plano 2.1-2.3; p16 2.1-4.6; eco40 2.9-22.2 | 0.20-0.47 |
| Ventana adelantada 8 muestras | hasta 24.6 | 0.19-0.43 |
| Plano 32 dB, SFO sin compensar | ~10.1 | 1.28 |
| Plano 32 dB, PN 0.74° | ~10.2 | 1.26 |

Objetivo < 0.5 dB: se cumple con SFO compensado. Con CP 1/4 la cobertura de retardo es mayor
(taps hasta 127) y la pérdida no empeora [C].

**SNR del Formato C (corrección E9)**: el estimador "dejando uno afuera" (`FACTOR_LOO = 1.944`) es
inválido: sesgado (plano 5 dB → 0.66 dB, o −2.9 con ventana adelantada) y no sigue al SNR con ecos.
Se redefine como **SNR por residuo**: σ̂² = Σ|Y_p − Ĥ_p X_p|² / (N_p − g.l. del suavizado);
error ±0.3 dB, desviación 0.1-0.3 dB en todos los canales [V]. El campo de 5 bits del Formato C y su
mapeo (−3 + 1.5k dB) no cambian.

---

## 4. Cabecera PHY v2 (10 B) [V `ESQ/sim_cab_harq.py`]

| Campo | Bits | Contenido |
|---|---|---|
| MCS | 4 | 0..9; 10..15 reservados |
| N_frames | 3 | 0..4 frames MAC en el slot; 5..7 reservados |
| largo_i, i=0..3 | 4 × 11 | bytes del frame MAC i (incluye la cabecera MAC de 5 B), 0..2047 |
| bitmap_ACK | 4 | bit i = 1: frame i del slot reconocido llegó bien |
| ACK_ref | 3 | desplazamiento del ACK (§6.3); 7 = este slot no lleva ACK |
| bitmap_RTX | 4 | bit i = 1: el frame i es una retransmisión |
| reservados | 2 | 0 |
| CRC-16 | 16 | CCITT sobre los 64 bits anteriores |
| **Total** | **80 = 10 B** | |

Codificación: 80 bits + 6 de cola = 86 → tasa 1/2 → **172 bits codificados**, BPSK, en las 397
subportadoras de datos de n=1, con **repetición cíclica**: 2 copias completas (344) + los primeros
**53 bits de una tercera copia** (397 = 2 × 172 + 53). El RX combina por máxima razón las copias de
cada bit (2 o 3) antes de decodificar.

Robustez, HER [V]:

| SNR/sc | AWGN v1 | AWGN v2 | eco40 v1 | eco40 v2 |
|---|---|---|---|---|
| −4 dB | 0.064 | 0.033 | 0.156 | 0.095 |
| −3 dB | 0.0057 | 0.0047 | 0.027 | 0.014 |
| −2 dB | 0 | 0 | 0.0017 | 0.0013 |
| ≥ −1 dB | 0 | 0 | ≤ 0.0003 | 0 |

La v2 es igual o mejor que la v1 y queda > 2 dB bajo el umbral de MCS0.

Por qué 11 b por largo (corrección E6) [C]: el slot de MCS9 (banco) lleva 6597 B MAC en 4 frames;
4 × 2047 B lo cubre. Los bits liberados pagan ACK_ref y bitmap_RTX.

---

## 5. MAC (`mac_frame.py`) — cambios de formato **incompatibles**

### 5.1 Cabecera MAC (5 B, mismo tamaño, semántica nueva)

| Byte | Hoy | Propuesta |
|---|---|---|
| 0 | seq_num | seq_num (sin cambio) |
| 1 | frag_flags: bit 0 MF; bits 1-7 reservados, **deben ser 0** (`encapsular` lanza error si no) | bit 0 MF; **bits 1-3 frag_idx (0..7)**; bits 4-7 reservados = 0 |
| 2 | mod_scheme ∈ {0 BPSK, 1 QPSK, 2 16QAM} (validado) | **tipo**: 0 = IP, 1 = A-MSDU, 2 = gestión; 3..255 reservados |
| 3-4 | CRC-16 | CRC-16 (sin cambio) |

Incompatibilidad: un frame nuevo con frag_idx ≠ 0 es rechazado por el `encapsular`/`decapsular` de
hoy; el byte 2 cambia de significado con los mismos valores 0-2. El MCS ya viaja en la cabecera PHY
(§4), por eso `mod_scheme` era redundante.

### 5.2 Fragmentación y agregación (corrección E-frag)

Regla (Problema 5, reformulada): **un frame MAC debe caber en la capacidad del slot al MCS vigente.**
Se fragmenta un paquete cuando no cabe en `cap_MAC(MCS, variante)` de la tabla §8, y siempre por
encima de **2042 B** de payload (2047 − 5, límite del campo de 11 b).

Capacidad MAC por slot [V `ESQ/throughput_v2.py`] y fragmentos de un paquete IP de 1500 B:

| MCS | Banco CP 1/8: B/slot | frag. de 1500 B | Campo CP 1/4: B/slot | frag. de 1500 B |
|---|---|---|---|---|
| 0 | 490 | 4 | 441 | 4 |
| 1 | 987 | 2 | 888 | 2 |
| 2 | 1483 | 2 | 1334 | 2 |
| 3 | 1980 | 1 | 1781 | 1 |
| ≥ 4 | ≥ 2967 | 1 | ≥ 2669 | 1 |

- Un fragmento ocupa un slot entero; frag_idx (3 b) admite hasta 8 fragmentos (peor caso: 2042 B a
  MCS0 campo = 5 fragmentos).
- El MCS de los fragmentos de un mismo paquete puede cambiar entre slots (frag_idx los ordena).
- Reensamblado fuera de orden por (seq, frag_idx); timeout = vida máxima (§6.4).
- **A-MSDU** (tipo = 1): payload = subtramas [largo 2 B | paquete], solo paquetes enteros, límite =
  un frame (≤ 2042 B) que quepa en el slot. **Nunca se fragmenta** un A-MSDU.
- Varios frames por slot (hasta 4, campo N_frames) para llenar slots de MCS altos.
- Deduplicación: ventana de los últimos 64 seq por dirección.

---

## 6. HARQ con Chase

### 6.1 Combinación [V `ESQ/sim_cab_harq.py`]

Suma de LLR a nivel de código madre (después de desperforar); la RTX puede ir con otro MCS. Máximo
2 reintentos (3 transmisiones). Residual:

| MCS | SNR | tras 1 | tras 2 | tras 3 |
|---|---|---|---|---|
| 1 | 3.0 dB | 0.627 | 0 | 0 |
| 4 | 11.0 dB | 1.0 | 0.0075 | 0 |
| 7 | 18.0 dB | 0.922 | 0 | 0 |
| 9 | 23.5 dB | 0.917 | 0.005 | 0 |

### 6.2 Mapeo implícito (corrección E4) [C]

- **ACK**: el slot reconocido es implícito: el ACK va en el primer slot de la dirección opuesta que
  empieza ≥ **T_ack = 3.28 ms** (35 símbolos de 576) después del fin del slot reconocido.
- **RTX**: en el primer slot de la misma dirección que empieza ≥ **T_rtx = 3.28 ms** después del fin
  de la cabecera (n=1) del slot que llevó el ACK.
- T_ack/T_rtx son presupuesto de procesamiento [S, fuera de alcance: CPU].

| Modo | Datos → ACK (d nominal) | RTX | RTT |
|---|---|---|---|
| HD, CP 1/8 y CP 1/4 | DL k → UL k+1 (d=1) | DL k+3 | 3 ciclos = 12.94 ms (banco) / 12.92 ms (campo) |
| HD | UL k → DL k+2 (d=2) | UL k+3 | 3 ciclos |
| FD (banco) | DL k → UL k+2 (d=2 tramas) | DL k+5 | 5 tramas = 10.78 ms |
| FD | UL j → DL j+3 (d=3 tramas) | UL j+5 | 5 tramas |

d=1 en HD (DL→UL) vale solo con T_ack ≤ 4.38 ms (CP 1/4: hueco fin de DL k → inicio de UL k+1 =
26890 muestras) / 4.41 ms (CP 1/8); el UL k empieza 70-94 µs después del DL k y no puede llevar su
ACK.

### 6.3 ACK_ref (corrección E5 y punto 6 de la revisión)

**Definición**: ACK_ref = número de **oportunidades de portador** (slots de la dirección que lleva el
ACK) transcurridas entre el portador **nominal** y el slot actual. El slot reconocido es el que tiene
como portador nominal al slot (actual − ACK_ref). Se cuenta desde el nominal, no desde el slot de
datos, así que el retardo nominal d (1, 2 o 3) no entra en el campo.

| Modo | Rango de ACK_ref | D_max |
|---|---|---|
| HD | 0..1 | 1 ciclo |
| FD | 0..4 | 4 tramas |
| Ambos | 5, 6 reservados; **7 = sin ACK** | |

Con FD, d=2 y D_max=4, el valor absoluto sería hasta 6; como el campo es relativo al nominal, el
máximo es 4 y cabe en 3 bits sin ambigüedad.

Reglas:
- El ACK de un slot cuyo portador nominal no existe (VS1, salto, trama omitida) va en el siguiente
  portador disponible con ACK_ref = desplazamiento.
- Si el portador nominal llega con ACK_ref ≠ 0 (es decir, lleva el ACK de otro slot), el TX de datos
  toma de inmediato **NACK de todos** los frames del slot pendiente.
- Plazo: si no llega ACK hasta nominal + D_max, NACK de todos.
- La RTX conserva la posición i en la cabecera y marca bitmap_RTX; el RX intenta combinar con el
  buffer del mismo (posición, largo) y, si falla el CRC, decodifica la RTX sola.

### 6.4 Vida, saltos y ventanas

- Vida máxima de un buffer HARQ: 7 ciclos (HD) / 14 tramas (FD); después se descarta y el paquete
  vuelve a la cola MAC (si su seq no fue entregado).
- **VS1/VS2**: los slots omitidos no consumen intentos; el plazo D_max sigue corriendo (§6.3).
- **Salto (Formato A ejecutado)**: se vacían los buffers HARQ en los dos extremos (no se combina
  entre canales); los paquetes sin ACK vuelven a la cola MAC; seq no se reinicia.
- Reordenamiento por seq con timeout = vida máxima.

---

## 7. Adaptación de enlace

### 7.1 OLLA [V `ESQ/olla.py`, modelo abstracto con curvas AWGN]

- SNR reportada: EWMA α = 1/8 del SNR por residuo, cuantizada como el Formato C (1.5 dB).
- Selección: el MCS más alto con SNR_ef − Δ_OLLA ≥ umbral_sel; subir con +2 dB de histéresis,
  bajar con −1 dB.
- Δ_OLLA: +0.5 dB por NACK de primer intento, −0.056 dB por ACK (objetivo 10 % de BLER); límites
  −3..+10 dB.

Goodput MAC HD por dirección (Mbit/s), banco:

| Caso | sin OLLA | **+2/−1 + OLLA** | +1/0 + OLLA | ±0.5 + OLLA |
|---|---|---|---|---|
| SNR 39 / 28 | 12.24 | 12.24 | 12.24 | 12.24 |
| SNR 21 | 9.13 | 9.13 | 9.13 | 9.13 |
| SNR 21 con desajuste de 2 dB | 6.98 (BLER 0.31) | **7.76 (0.10)** | 7.73 | 7.73 |
| SNR variable 18 ± 3 dB, ~1 s | 6.75 | **6.82** | 6.80 | 6.77 |

Se adopta +2/−1 con OLLA.

### 7.2 Señalización del MCS

- DL: el Gateway elige el MCS del DL con el Formato C que recibe (SNR del Cliente).
- UL: el Gateway corre el OLLA del UL y emite **D1 solo cuando cambia el MCS** (4 repeticiones,
  como hoy).
- Arranque tras salto o Targeted Rendezvous: MCS inicial del campo `mcs_ini` del Formato B (§9.2).
- El MCS efectivo de cada slot lo lleva la cabecera PHY; D1/B solo fijan el que el Cliente **debe**
  usar.

---

## 8. Half-duplex (4a-3, y campo con CP 1/4)

- TDD 50/50, 1 slot por dirección por ciclo; regla "UL k solo tras DL k" de hoy (HD, el UL k va
  después del DL k del mismo ciclo).
- **VS1 en HD**: el Gateway omite el DL k; el Cliente no transmite el UL k (regla de MAC). Silencio
  común = 2 slots + 3 guardas = 1 ciclo + 1 guarda: **4.41 ms** (banco) / **4.38 ms** (campo) ≥ 4.17 ms
  (76800 muestras a 18.432 MSPS, `IA/nucleo.py:52`) [C]. Cada 35 ciclos (150.9 ms banco / 150.7 ms
  campo).
- Opción 2DL:1UL (no por defecto): ciclo de 3 slots + 2 guardas; el Formato C sale 1 vez cada 3
  slots; los contadores en ciclos deben pasar a unidades de 46 símbolos (banco) / 26460 muestras
  (campo) para no cambiar la semántica de t_hop y timeouts.

Throughput HD por dirección [C `ESQ/throughput_v2.py`]. Goodput* = MAC × (1 − 1/35 − 0.006) × 0.9.

| MCS | Banco MAC | Banco goodput* | Campo MAC | Campo goodput* |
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

El factor 0.9 es conservador (con SNR estable la OLLA simulada da BLER ≈ 0).
Latencia en un sentido: 4.3 a 8.6 ms. RTT HARQ: 12.9 ms; peor caso con 2 RTX: 38.8 ms.

---

## 9. Full-duplex (4a-4, solo banco, CP 1/8)

### 9.1 Tramas y "ciclo" en FD

- Tramas continuas de 23 símbolos (22 + 1 de guarda) en cada dirección; UL desfasado 11 símbolos.
- **Un ciclo en FD = 2 tramas = 46 símbolos = 4.3125 ms** (mismo `CICLO_TDD_MS` que el banco HD).
  El ciclo c abarca las tramas 2c y 2c+1 de cada dirección.
- Todo lo que está en ciclos (t_hop, D0, timeouts, VIDA del ConfirmadorControl, repeticiones de A
  y D1) conserva su valor y su significado en tiempo.
- Control en FD: las dos tramas de un ciclo llevan **la misma palabra**; el RX entrega al
  `ConfirmadorControl` **a lo sumo una decodificación válida por ciclo** (la primera con CRC
  correcto), con `ciclo = trama // 2`. Así el `ConfirmadorControl` (que exige recepciones de ciclos
  distintos) no cambia, y la segunda trama funciona como diversidad.
- Un evento A/D0 en el ciclo c se ejecuta al inicio de la trama DL 2c.
- Throughput FD por dirección [C]: MAC 1.82 (MCS0) … 24.48 Mbit/s (MCS9); goodput* (VS1 4/70)
  1.53 … 20.64 Mbit/s (tabla completa en `ESQ/throughput_v2.py`).
- Decodificación necesaria a MCS9 FD: 52960 bits / 2.156 ms ≈ 24.6 Mbit/s por dirección →
  `cc_decoder` (102) alcanza, `decode_ccsds_27_fb` (6.25) no [C].

### 9.2 Regla de habilitación del UL y VS1 (corrección E1 y opcional del punto 8)

Regla adoptada: **"UL k+1 solo tras DL k"** (el Cliente transmite su trama k+1 solo si decodificó
preámbulo y cabecera del DL k). Silencio común cuando el Gateway omite N tramas DL consecutivas
(desde la trama j) [C]: desde el fin del UL j (23j+33) hasta el inicio del DL j+N (23(j+N)) =
**23N − 33 símbolos**.

| N omitidas | Regla "UL k+1 tras DL k" | Regla "UL k tras DL k" (23N − 10) |
|---|---|---|
| 3 | 36 sím. = 3.375 ms **< 4.17** | 59 sím. = 5.53 ms |
| 4 | **59 sím. = 5.53 ms ≥ 4.17** | 82 sím. = 7.69 ms |

Elección: **"UL k+1 tras DL k" con 4 tramas omitidas (2 ciclos completos, empezando en trama par)**.
Justificación:
- "UL k tras DL k" deja **9 símbolos (0.84 ms)** entre el fin de la cabecera del DL k (fin de n=1,
  símbolo 2) y el inicio del UL k (símbolo 11) para: buffers USB de RX, sincronización, FFT,
  Viterbi de la cabecera, decisión, y encolar las muestras del UL k con timestamp en el buffer de TX
  del bladeRF. Las latencias de buffer USB/libbladeRF típicas son del orden de ms [S], sin medir (no
  hay MT que lo cubra).
- 3 tramas son 1.5 ciclos: la VS1 dejaría de estar alineada a ciclos y el planificador y el
  ConfirmadorControl verían ciclos con media trama.
- Costo de la tramita extra: 1/70 = 1.4 % del throughput FD.
- Revisable: si una medición futura muestra latencia RX→TX < 0.6 ms sostenida, pasar a "UL k tras
  DL k" con 3 tramas.
- VS1 cada 35 ciclos = 70 tramas (150.9 ms); costo 4/70 = 5.7 %.
- La VS1 de FD usa la geometría VS1 (LO en el centro del canal activo, el mismo LO de datos): no
  hay re-sintonía dentro del silencio.

### 9.3 SIC (corrección E10) [V `ESQ/sim_fd.py`, `ESQ/fd_barridos.py`]

Algoritmo (variante "td"):
1. Ĥ_SI en frecuencia sobre la rejilla DL propia (conocida), CPE de la SI en 2 pasadas, suavizada por
   trama con ajuste lineal.
2. Reconstrucción en el tiempo: ŝ = conv(x_propio, ĥ_SI) × e^{j·CPE(n)}, más el tono de fuga de
   portadora propio estimado (obligatorio: a −32 dBc se dispersa a los bins de control tras la
   desrotación de CFO).
3. Resta en el tiempo **antes** de desrotar el CFO del deseado.

Profundidad de SIC (deseado a SIR_in −40, sin ruido) [V]:

| Condición | Profundidad (datos) |
|---|---|
| Base (EVM TX −40 dB, PN 0.13°, ADC 12 b, CFO relativo 0.08 sc) | 38.8 |
| Δ (desalineación UL↔DL) de −62 a +32 muestras, variante td | 38.8-39.8 (plana) |
| Variante "fd" (resta por bin con rampa): Δ −56..+4 / −60 / −62 / +8 / +16 / +32 | ~39 / 30.2 / 21.8 / 19.3 / 14.0 / 10.3 → descartada |
| EVM TX −35 / −45 / sin EVM | 35.3 / 43.0 / 44.6 |
| PN 0.5° / 0.05° | 35.8 / 39.9 |
| ADC 10 b / sin ADC | 38.9 / 39.3 |

**La profundidad ~39.5 dB es un supuesto del modelo** (EVM TX propia −40 dB de la hoja del AD9361);
se mide en banco [S]. La EVM del TX propio es el límite; el ADC de 12 b no.

### 9.4 Modelo de SINR del UL en el Gateway (corrección de la Prueba 17)

1/SINR = 10^(−SNR/10) + 10^(−P/10) + 10^(−(SIR_in + G)/10)

con **P = 33.8 dB** (piso del deseado en el modelo de `ESQ/sim_fd.py`: impairments de RX y del
deseado, calibrado con SNR 60 / SIR_in 0 → 32.8 dB) y **G = 39.5 dB** (profundidad de SIC) [V del
ajuste, S como valores de banco]. Equivale a SNR_ef = −10·log10(10^(−SNR/10) + 10^(−P/10)) ≈ 32.65 dB
para SNR 39. Comparación con la simulación (SNR 39):

| SIR_in | Simulado (datos) | Modelo |
|---|---|---|
| 0 | 32.0 | 31.8 |
| −10 | 27.8 | 27.8 |
| −20 | 20.0 | 19.3 |
| −30 | 9.8 | 9.5 |

El criterio "± 1.5 dB de min(SNR, SIR_in + 39.5)" de la v1 queda retirado (en SIR_in 0 daba 39 contra
32.0 simulado).

### 9.5 Control UL en #252/#253/#259 [V `ESQ/log_fd_ctl_*.txt`, `ESQ/log_nosic_*.txt`]

Formato C con CRC, SNR 39, Δ = 0, CFO relativo 0.08 subportadoras salvo indicación:

| Variante | 100 % (≥ 99 %) hasta | Siguiente punto |
|---|---|---|
| Rejilla común, sin SIC | SIR_in −5 (−10: 55/56 = 98 %) | −15: 19 % |
| Misma rejilla (254/255/257 en las dos), sin SIC | SIR_in +5 | 0 dB: 0 % |
| Rejilla común, con SIC | SIR_in −30 | −33: 97 %; −36: 77 % |
| Misma rejilla, con SIC | SIR_in −25 | −30: 95.5 % |

Dependencia de Δ y CFO, rejilla común sin SIC (56 palabras por punto):

| Δ (muestras) | CFO relativo (sc) | SIR_in 0 / −5 / −10 |
|---|---|---|
| 0 | 0 | 100 / 100 / 100 % |
| 0 | 0.08 | 100 / 100 / 98 % |
| 0 | 0.10 | 100 / 100 / 95 % |
| −56 | 0.08 | 100 / 100 / 100 % |
| +4 | 0.08 | 100 / 100 / 100 % |
| +16 | 0.08 | 100 / 100 / **43 %** |

La rejilla común gana ~+10 a 15 dB al control sin SIC y +3 a 5 dB con SIC → se adopta. Sin SIC, el
control sobrevive hasta SIR_in −5 dB (Δ ∈ [−56, +4], |CFO| ≤ 0.1 sc): canal de rescate para un
Formato A si la SIC falla. El aislamiento de los bins nulos lo degradan el CFO relativo (la
desrotación del deseado esparce la SI hacia los nulos) y la ventana fuera del CP (Δ > +4).

### 9.6 Gate de FD (por enlace, antes de habilitar 4a-4)

SIR_in = P_deseada − P_SI en el puerto RX del Gateway (se mide con MT-20/MT-21). Con el modelo §9.4 y
un margen de 3 dB: FD con MCS m permitido si SINR_modelo − 3 ≥ umbral_sel(m) [C]:

| MCS | SIR_in mínimo (SNR 39) | SIR_in mínimo (SNR 28.07) |
|---|---|---|
| 0 | −35.2 | −35.2 |
| 4 | −23.2 | −22.9 |
| 7 | −15.9 | −14.2 |
| 8 | −11.1 | +7.7 |
| 9 | −8.7 | no alcanzable (piso P) |

Además: SIR_in ≥ −5 dB para que el control sobreviva sin SIC (§9.5); si no, FD solo con SIC
verificada en cada trama (profundidad medida ≥ 30 dB). Forma general (estructura del esquema
original): I ≥ SNR_req + 3 + A − G, con SNR_req = umbral_sel y G = 39.5 [S].

### 9.7 Timing advance

TA = Δ_loop + 2·τ_cable − τ_SI (corrección E3), con Δ_loop = desfase entre los timestamps TX y RX
del propio bladeRF en loopback (agregar a MT-14(b)). El Gateway verifica midiendo el desfase del
preámbulo UL: objetivo ventana dentro del CP con margen de ±16 muestras. Con SIC en el tiempo, el TA
no condiciona la SIC (plana en Δ ∈ [−62, +32]); sí condiciona el control sin SIC (Δ ≤ +4, §9.5).

---

## 10. Bug de `decode_ccsds_27_fb` (2²³ símbolos) — texto propuesto (no aplicado)

Hecho [V por la revisión]: el bloque deja de decodificar correctamente a partir de **2²³ = 8 388 608
símbolos de entrada acumulados** en la misma instancia; el fallo es **permanente hasta recrear el
`top_block`**. Causa probable: desborde de la métrica de camino int32 (2³¹/2⁸ = 2²³). Mis corridas:
primer frame erróneo a ~8.52 M símbolos con ruido; ~9.41 M sin ruido (ESQ/bug_ccsds2.py), lote 7
(~9.6 M) con el top_block persistente (ESQ/bug_ccsds.py). La diferencia sin ruido no cambia el
umbral (con métricas pequeñas el error puede no manifestarse en el primer frame); conviene que la
nueva Prueba 05 cruce 2²³ con y sin ruido.

**(a) `TRANSMISION/pruebas/fase1_unitarias/prueba05_fec_roundtrip/README.md`**, nueva subsección
después de "Arnés de pruebas: `top_block` persistente":

> ### Límite de 2²³ símbolos de `decode_ccsds_27_fb` (hallazgo 13/12/2026)
> El bloque falla de forma permanente a partir de 2²³ = 8 388 608 símbolos blandos acumulados en la
> misma instancia (≈ 350 frames de 1500 B a tasa 1/2; ≈ 4.6 s a MCS0 HD), probablemente por desborde
> de la métrica int32. Solo se recupera recreando el `top_block`. El arnés persistente de esta prueba
> no lo cruza (por eso pasó), pero cualquier uso en streaming sí. Además decodifica a ~6 Mbit/s y su
> retención fija de 32 bits degrada las tasas perforadas. Reemplazo: `fec.cc_decoder` (mismo código
> K=7 133/171, CC_TERMINATED, polys [109, 79] en la convención de GR), ~100 Mbit/s y sin el límite.
> El Problema 3 no se reabre: cambia el decodificador, no el código.

**(b) `TRANSMISION/pruebas/README.md`**, fila de la Prueba 5 / notas: "Aprobada con el arnés
persistente; `decode_ccsds_27_fb` tiene un límite de 2²³ símbolos por instancia (ver README de la
prueba) → migrar a `fec.cc_decoder` antes de cualquier flowgraph de streaming."

**(c) `claudedocs/riesgos_arquitectura_transmision.md`, Problema 3**, párrafo al final:

> **Implementación (13/12/2026).** El decodificador de GNU Radio usado hasta ahora,
> `decode_ccsds_27_fb`, falla de forma permanente tras 2²³ símbolos de entrada por instancia y no
> alcanza la velocidad de los MCS altos (~6 Mbit/s). La decisión de código (convolucional K=7) se
> mantiene; el decodificador pasa a `fec.cc_decoder`.

---

## 11. Coherencia con los tiempos en ciclos [C]

`CICLO_TDD_MS` = 4.3125 (banco) / 4.306640625 (campo; hoy 4.307). Diferencia con el valor actual:
+0.13 % / −0.008 %.

| Elemento | Banco (HD y FD) | Campo | Estado |
|---|---|---|---|
| t_hop máx. 255 ciclos | 1.100 s | 1.098 s | sin cambio de semántica |
| A × 20 repeticiones | 86.25 ms | 86.13 ms | sin cambio |
| D1 × 4 | 17.25 ms | 17.23 ms | sin cambio |
| Timeout 12 ciclos | 51.75 ms | 51.68 ms | sin cambio |
| VIDA ConfirmadorControl 64 ciclos | 276 ms | 275.6 ms | sin cambio |
| VS1 cada 35 ciclos | 150.9 ms (FD: 4 tramas) | 150.7 ms | coherente con 150 ms |
| Evacuación ~250 ms | ~58 ciclos | ~58 ciclos | coherente |
| D0 (inicio 0-31, duración 1-127 ciclos) | sin cambio | sin cambio | |
| Targeted Rendezvous (Top 4 del B) | sin cambio; buffers HARQ vacíos tras saltar | | |
| Formato C | sin cambio de bits; SNR por residuo | | |
| Prueba 16 | migrar a parámetros de variante (§1.2); criterios iguales | | |

El `PlanificadorControl` ya salta ciclos sin portador; en FD los 2 ciclos de la VS1 deben estar en
esa lista.

---

## 12. Formatos in-band — cambios **incompatibles**, con mínimo movimiento de bits

### 12.1 Formato B (Flag 01)

Hoy (`SDR/inband_control.py:103-104`, README §7.2): flag 0-1, rank 2-3, channel 4-9, **mod 10-11**
(0 BPSK, 1 QPSK, 2 16QAM), **power 12, quiet 13**, reservados 14-15.

Propuesta: **ningún bit se mueve**. Los bits 10-11 pasan a `mcs_ini` (MCS de arranque en el canal de
respaldo), con tabla:

| mcs_ini | MCS | Hoy significaba |
|---|---|---|
| 0 | MCS0 (BPSK 1/2) | BPSK |
| 1 | MCS1 (QPSK 1/2) | QPSK |
| 2 | MCS3 (16QAM 1/2) | 16QAM |
| 3 | MCS4 (16QAM 3/4) | (no usado) |

Justificación: al llegar a un canal de respaldo la SNR es desconocida; se arranca conservador y la
OLLA/D1 sube en decenas de ms. Los valores 0-2 conservan la modulación (con tasa 1/2), así que una
palabra vieja leída con reglas nuevas, o al revés, da una modulación igual o más robusta. Sigue
siendo un **cambio de semántica incompatible** (el valor 3 y la tasa implícita) y debe migrar junto.

### 12.2 Formato D1 (Flag 11, subtipo 01)

Hoy: flag 0-1, subtipo 2-3, **mod 4-5, tasa_34 6, atenuación 7-11**, reservados 12-15.

Propuesta: **atenuación queda en 7-11**; **MCS (4 b) en 12-15** (hoy reservados); bits 4-6 pasan a
reservados = 0.

Compatibilidad degradada segura: un RX viejo que lea una palabra nueva ve mod=0, tasa=0 (BPSK 1/2, lo
más robusto); un RX nuevo que lea una palabra vieja ve MCS0. Ningún cruce lleva a un MCS más agresivo
que el pedido. Sigue siendo incompatible (el MCS real se pierde en el cruce).

### 12.3 Archivos y pruebas a migrar (lista exacta)

**SDR/inband_control.py**
- `:50` comentario y `:54` `CICLO_TDD_MS = 4.307` → derivado de `CICLO_MUESTRAS / 6144` por variante
  (4.3125 banco / 4.306640625 campo); `:70` `ms_a_ciclos` lo usa (sin otro cambio).
- `build_format_b` (`:96-106`): `mod` → `mcs_ini` (validar 0-3), docstring con la tabla §12.1.
- `build_format_d_ajuste_ul` (`:168-180`): firma `(mcs, atenuacion_db)`, validar MCS 0-9, MCS en
  bits 12-15, bits 4-6 = 0.
- `campos()` (`:256-274`): B → `"mcs_ini"` en lugar de `"mod"`; D1 → `"mcs": (p >> 12) & 0xF`,
  `"atenuacion"`, sin `mod`/`tasa_34`.
- `ConfirmadorControl._clave` (claves de B y D1, hoy `c["mod"]`, `c["tasa_34"]`): usar `mcs_ini` y
  `mcs`.
- `PlanificadorControl`: lista de ciclos sin portador con los 2 ciclos de VS1 en FD.

**SDR/test_inband_control.py**: líneas 87, 127-146 (B con `mod`, D1 con `mod` 1→2→1 y
`r["mod"]`), 244-254 (`test_format_d_ajuste_ul` con `(2, 1, 17)` y el caso inválido `(3, 0, 0)`);
agregar casos de compatibilidad cruzada (§12.1-12.2).

**README.md**: §5.1 (tabla de numerología: variantes de CP, control UL), §5.2 (vector IFFT: nulos
#252/#253/#259 en DL), §5.4 (slot por variante, cabecera v2), §7.2 (Formato B), §7.3 (SNR por
residuo), §7.4b (Formato D1), línea 501 (`t_hop` en ciclos de 4.3125 / 4.3066 ms), §7.5; líneas 185,
717, 729 (4.31 ms).

**claudedocs/arquitectura_enlace_datos.md**: §1 (líneas 54-55: ciclo y eficiencia), §2.1, §2.4,
§2.5 (línea 168: VS1 HD; agregar VS1 FD de 4 tramas), §4.1 (tabla MCS y umbrales [V]), §4.3,
§7 (throughput, línea 366-368), §8 (abiertos: MT-30 nuevo, EVM).

**claudedocs/riesgos_arquitectura_transmision.md**: Problema 3 (§10 c), línea 400 (ciclo 4.307), y
nueva entrada "SNR LOO inválido" en el Problema 8/9.

**MAC** (§5): `TRANSMISION/pruebas/fase1_unitarias/prueba04_mac_encap_decap/mac_frame.py`
(`encapsular` :78-90 validación de frag_flags y `mod_scheme`; `decapsular`; `fragmentar` :114-140,
nuevo criterio por capacidad y frag_idx; `reensamblar` :143-, por frag_idx; constantes MOD_* → TIPO_*),
`test_mac_frame.py` (Prueba 04), `fase2_integracion_por_pares/prueba08_tun0_tuntap_mac/
verificar_frames.py` (:54-55 `MOD_SCHEME_ESPERADO`) y `flowgraph_prueba08.py` (:25-29),
`prueba09_mac_fec_mod_stream/cadena.py` (:8), `fase3_loopback_completo/prueba12_txrx_loopback_tun0/
loopback_block.py` (:43-50, :68-76, chequeo `mod_scheme != MOD_BPSK`) y `flowgraph_prueba12.py`,
`prueba14_paquete_grande/test_prueba14.py` (:123-167, firma de `fragmentar`).

**PHY**: `prueba05_fec_roundtrip/ccsds_fec.py` (:154 patrón 3/4; agregar 2/3 y 5/6; decodificador
`cc_decoder`), `test_puncturing_r34.py` (patrón), `prueba06_mod_demod_roundtrip/constelaciones.py`
(Gray normalizado, 64/256QAM), `ofdm_symbol.py` (CP_LEN y N_SIMBOLOS_SLOT por variante,
`SIMBOLOS_DATOS`, CTRL_UL, pool 454), `prueba16_trama_slot/trama_slot.py` (cabecera v2 con
repetición cíclica, `_estimar_canal` → estimador propuesto, `errores_piloto_loo`/`FACTOR_LOO` →
`snr_residuo`, referencia de control n=12..N−1) y su test (25/25 a migrar).

**Otros docs**: `TRANSMISION/pruebas/README.md` (Prueba 5 §10 b, Prueba 17, migraciones),
`TRANSMISION/ESQUEMA_POR_CABLE/README.md` §1.2 (modos 4a-3/4a-4), `claudedocs/
brief_pruebas_banco_cableado_fullduplex.md` (gate §9.6, SIC en el tiempo, VS1 de 4 tramas),
`claudedocs/protocolo_mediciones.md` (MT-14(b) Δ_loop; MT-30 nuevo).

---

## 13. Prueba 17 — canal FD sintético (fase 3, sin hardware)

Montaje: dos cadenas completas (Gateway, Cliente) con la rejilla común, CP 1/8; canal deseado con
atenuación, SNR ajustable y eco p16/eco40; SI propia con h_SI de 17 taps; TX con EVM −40 dB, PN 0.13°,
IQ, fuga de portadora −32 dBc; CFO/SFO relativo de hasta ±0.1 subportadoras (±1 ppm por nodo); ADC
12 b. Implementación de referencia: `ESQ/sim_fd.py` (con `SIGNO_RAMPA = 1`, índice global de símbolo y
`EPS_CFO` parametrizable).

Barrido: SIR_in ∈ {+10, 0, −10, −20, −30, −40} × SNR ∈ {39, 28, 15}; Δ ∈ {−56, −32, 0, +4};
CFO ∈ {0, 0.08}.

Criterios de aprobación:
1. **Profundidad de SIC** ≥ 36 dB para todo Δ ∈ [−56, +32] y CFO ≤ 0.1 sc, con EVM −40 dB.
2. **SINR de datos** dentro de ± 1.5 dB del modelo de suma de potencias §9.4, con P calibrado en la
   misma corrida (punto de referencia SIR_in = +40 dB, SNR 60) y G = profundidad medida en el
   criterio 1.
3. **Control UL** (Formato C con CRC, ≥ 200 palabras por punto): con SIC ≥ 99 % hasta SIR_in −30 dB;
   sin SIC ≥ 99 % hasta SIR_in −5 dB **con Δ ∈ [−56, +4] y |CFO| ≤ 0.1 sc**. Fuera de ese rango
   (p. ej. Δ = +16) se reporta, no se exige. 0 palabras aceptadas con CRC correcto y contenido
   distinto al transmitido.
4. Con el gate §9.6 aplicado, PER de 1500 B al MCS elegido ≤ 10 % al primer intento y ≤ 1 % tras
   HARQ.
5. VS1: 4 tramas DL omitidas empezando en trama par; el Cliente no transmite en el silencio; silencio
   común ≥ 59 símbolos (≥ 76800 muestras a 18.432 MSPS).
6. "UL k+1 tras DL k": si se borra el preámbulo del DL k, el Cliente no transmite el UL k+1.
7. Regresión HD (4a-3): PER ≤ curva AWGN + 0.5 dB en p16.

**Comportamiento nuevo sin prueba en esta propuesta**: HARQ (ACK_ref, NACK implícito, plazo D_max,
vida, vaciado al saltar), OLLA, A-MSDU, fragmentación por capacidad, deduplicación y reordenamiento.
Solo tienen la simulación abstracta (`ESQ/olla.py`, `ESQ/sim_cab_harq.py`). Propongo una **Prueba 18
(MAC/HARQ, fase 1)** y casos nuevos en `SDR/test_inband_control.py` (§12.3). El verificador lo va a
exigir.

---

## 14. Dependencias de mediciones

| Medición | Para qué |
|---|---|
| MT-02 | tasa compartida RX/TX |
| MT-09 | ancho de la fuga DC: si afecta a #252/#253/#254/#257/#259 |
| MT-11 | |
| MT-14(b) + Δ_loop | TA (§9.7) |
| MT-16 | SFO y CFO con referencia común (si no: +0.95 dB de pérdida de estimación) |
| MT-17 | |
| MT-20 / MT-21 | SIR_in del gate FD (§9.6) |
| MT-25 / MT-27 | EVM con PA (márgenes MCS8/9 de campo) |
| EVM TX/RX del bladeRF (sin MT asignado) | G (profundidad de SIC) y P (piso) del modelo §9.4 |
| MT-30 (nuevo) | perfil de retardo → CP 1/8 en campo |
| Latencia RX→TX del Cliente (sin MT) | regla "UL k tras DL k" con 3 tramas (§9.2) |
| T_ack ≤ 3.28 ms | CPU, fuera de alcance |

---

## 15. Errores del esquema original corregidos

| # | Problema | Corrección |
|---|---|---|
| E1 | VS1 FD con 3 tramas: 3.375 ms < 4.17 ms | 4 tramas (2 ciclos), 5.53 ms; alternativa evaluada y descartada (§9.2) |
| E2 | Ciclo 4.307 ms no entero en muestras (26462.2) y no alineado con 576 (resto 540 del ciclo real 26460; diferencia de 33.8 muestras con 46×576) | Ciclo en muestras por variante: 26496 (banco) / 26460 (campo) |
| E3 | "TA calibrado con MT-14" insuficiente | TA = Δ_loop + 2τ_cable − τ_SI |
| E4 | d=1 general | d=1 solo DL→UL en HD bajo T_ack; FD d=2/3 |
| E5 | ACK_válido de 1 b no cubre ACK diferido | ACK_ref relativo al nominal (0..D_max, 7 = sin ACK) |
| E6 | Largos de 12 b | 11 b |
| E7 | SNR_req estilo 802.11 sobreestimados | Umbrales [V] §2.1 |
| E8 | `decode_ccsds_27_fb`: límite 2²³ y 6 Mbit/s | `fec.cc_decoder` |
| E9 | SNR LOO inválido | SNR por residuo |
| E10 | SIC por bin falla fuera del CP | Estimar en frecuencia, restar en el tiempo |
| E11 | CP 1/8 como valor único | CP 1/8 banco; CP 1/4 campo hasta MT-30 |
| E12 | Fragmentar solo > 2042 B | Fragmentar cuando no cabe en el slot al MCS vigente (1500 B no cabe en MCS0-2) |

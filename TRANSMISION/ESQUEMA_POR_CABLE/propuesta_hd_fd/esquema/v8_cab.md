| N_frames | 3 | 0..4; 5..7 reservados. **0 = slot vacío** (§9.2) |
| largo_i, i = 0..3 | 4 × 11 | Bytes del frame MAC i, incluida su cabecera de 5 B; 0..2047 |
| bitmap_ACK | 4 | |
| ACK_ref | 3 | §6.3; 7 = sin ACK |
| bitmap_RTX | 4 | |
| **fase_vs1 (v8)** | **7** | Tramas FD (medios ciclos) hasta la próxima VS1; 127 = sin VS1 programada; 0 no se usa. Solo lo escribe el Gateway; en el UL va en 0 (§9.2, R8-1) |
| versión | 2 | **01** = PHY/MAC v2 (antes "reservados"; ver §5.3) |
| CRC-16 | 16 | CCITT sobre los 71 bits anteriores |
| **Total** | **87** | |

Codificación (v8):

- 87 + 6 bits de cola = 93 bits → tasa 1/2 → 186 bits codificados, BPSK, en las 397 subportadoras de n=1.
- Repetición cíclica: 2 copias completas más los primeros 25 bits de una tercera (397 = 2 × 186 + 25; con 80 bits eran 2 × 172 + 53).
- El RX combina las 2 o 3 copias de cada bit (MRC) antes de decodificar.
- La cabecera deja de caber en un número entero de bytes (87 bits); la cadena de bits la arma como vector de bits, no de bytes. La migración de `trama_slot.py` (§12.3) cambia `codificar_cabecera` y `decodificar_cabecera` en ese sentido.

**Costo en HER de los 7 bits** [V `ESQ/cab8.py`, `ESQ/logs8/cab8.txt`, 20 000 cabeceras por punto, SNR por subportadora]:

| SNR/sc | AWGN, 80 bits | AWGN, 87 bits | eco40, 80 bits | eco40, 87 bits |
|---|---|---|---|---|
| −5 dB | 0.185 | 0.254 | 0.309 | 0.420 |
| −4 dB | 0.034 | 0.054 | 0.095 | 0.138 |
| −3 dB | 0.0039 | 0.0050 | 0.019 | 0.029 |
| −2 dB | 0.0003 | 0.0001 | 0.0020 | 0.0042 |
| −1 dB | 0 | 0 | 0.0004 | 0.0007 |

La pérdida es de ~0.3 dB (menos copias de la tercera repetición). El MCS más robusto pide 0.76 dB para PER 10 % (§2.1), así que la cabecera sigue con ≥ 1.8 dB de margen sobre los datos en eco40 (HER < 10⁻³ desde −1 dB). Se acepta a cambio de un calendario de VS1 sin mensajes.

**Alternativas descartadas para llevar la fase:** en el preámbulo (variantes de secuencia por fase: multiplica las hipótesis del sincronizador y su tasa de falsa alarma); en un formato de control (es un mensaje, con confirmación doble de ±1 ciclo: justo la ambigüedad de B1); recortar otro campo de la cabecera (los largos de 11 bits y ACK_ref ya están al mínimo).

HER de la cabecera de 80 bits contra la v1 [V; modelo por subportadora, no depende del CP]:

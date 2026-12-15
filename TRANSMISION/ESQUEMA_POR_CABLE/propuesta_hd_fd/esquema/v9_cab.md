| **fase_vs1 (v8)** | **7** | Tramas FD (medios ciclos) hasta la próxima VS1; 127 = sin VS1 programada; 0 no se usa. Solo lo escribe el Gateway; en el UL va en 0 (§9.2, R8-1). **(v9)** Cuenta en los dos modos |
| **modo (v9)** | **1** | 1 = FD, 0 = HD. Solo lo escribe el Gateway; en el UL va en 0 y el Gateway lo ignora (§9.2, R9-3) |
| versión | 2 | **01** = PHY/MAC v2 (antes "reservados"; ver §5.3) |
| CRC-16 | 16 | **(v9)** CRC-16/CCITT-FALSE sobre los **72** bits anteriores (R9-7) |
| **Total** | **88** | |

**(v9) Convención del CRC-16 (R9-7).** Polinomio 0x1021, valor inicial 0xFFFF, bits procesados MSB primero en el orden de la tabla, sin reflexión de entrada ni de salida, sin xorout. Se calcula bit a bit sobre los 72 bits, porque 72 no es un número de bytes cómodo de empaquetar con los campos. Los 16 bits del CRC se transmiten MSB primero. Con entradas de 72 bits empaquetadas en 9 bytes da el mismo valor que `SDR.inband_control.crc16` (2000 de 2000 casos) [V `ESQ/cab9.py`, `ESQ/logs9/cab9.txt`].

Codificación (v9):

- 88 + 6 bits de cola = 94 bits → tasa 1/2 → 188 bits codificados, BPSK, en las 397 subportadoras de n = 1.
- Repetición cíclica: 2 copias completas más los primeros 21 bits de una tercera (397 = 2 × 188 + 21; con 87 bits eran 2 × 186 + 25).
- **(v9) Blanqueo (R9-6):** el bit de la subportadora i (i = 0..396, en el orden de `datos(offset(1))`) se hace XOR con el bit i de PRBS-9 (x⁹ + x⁵ + 1, semilla 0x0B5, la función `prbs9` de `trama_slot.py`). La secuencia se reinicia en cada cabecera y es la misma en DL y UL. El RX la deshace cambiando el signo de la LLR de cada subportadora **antes** del MRC de las copias, así que la ganancia del MRC no cambia.
- El RX combina las 2 o 3 copias de cada bit (MRC) antes de decodificar.
- 88 bits son 11 B, pero los campos no están alineados a byte. La cadena de bits la arma como vector de bits, no de bytes. La migración de `trama_slot.py` (§12.3) cambia `codificar_cabecera` y `decodificar_cabecera` en ese sentido.

**(v9) Por qué hace falta el blanqueo.** En un slot vacío casi todos los campos van en 0 y el código convolucional produce largas corridas iguales. El símbolo n = 1 queda con un pico p99.9 de **18.3 dB**, contra 10.5 dB del resto del slot (verificador, `verif9/logs/papr9.txt`; mío, igual). Con el blanqueo baja a **10.5 dB** [V `ESQ/cab9.py`, `ESQ/logs9/cab9.txt`; 40 slots vacíos por MCS, sobremuestreo 4, potencia respecto de la media del slot]:

| Slot vacío, cabecera real de 88 bits | n = 1, p99.9 | n = 1, máx. | Slot completo, p99.9 | Slot completo, máx. |
|---|---|---|---|---|
| BPSK, sin blanqueo | 18.3 dB | 22.1 dB | 10.9 dB | 22.1 dB |
| **BPSK, con blanqueo** | **10.5 dB** | **12.2 dB** | **10.4 dB** | 16.1 dB |
| 64-QAM, sin blanqueo | 18.2 dB | 22.0 dB | 10.9 dB | 22.0 dB |
| **64-QAM, con blanqueo** | **10.6 dB** | **12.3 dB** | **10.5 dB** | 14.2 dB |

El blanqueo se aplica a todas las cabeceras y no solo a las del slot vacío: así el RX no tiene dos hipótesis, y una cabecera con datos y largos chicos tampoco queda con corridas.

**Costo en HER del bit `modo` y efecto del blanqueo** [V `ESQ/cab9.py`, `ESQ/logs9/cab9.txt`, 20 000 cabeceras por punto, SNR por subportadora; la cifra de 87 bits reproduce la de la v8 dentro del ruido de Monte Carlo]:

| SNR/sc | AWGN 87 | AWGN 88 | AWGN 88, blanqueo | eco40 87 | eco40 88 | eco40 88, blanqueo |
|---|---|---|---|---|---|---|
| −5 dB | 0.256 | 0.261 | 0.259 | 0.417 | 0.418 | 0.417 |
| −4 dB | 0.054 | 0.053 | 0.053 | 0.135 | 0.140 | 0.136 |
| −3 dB | 0.0045 | 0.0047 | 0.0060 | 0.030 | 0.029 | 0.025 |
| −2 dB | 0.0001 | 0.0002 | 0.0005 | 0.0042 | 0.0042 | 0.0038 |
| −1 dB | 0 | 0 | 0 | 0.0006 | 0.0004 | 0.0004 |

- El bit `modo` no cambia la HER de forma medible: pasar de 25 a 21 bits de tercera copia cuesta < 0.1 dB.
- El blanqueo no cambia la HER: las diferencias entre columnas están dentro del ruido de 20 000 muestras (por ejemplo, 0.0047 contra 0.0060 en AWGN a −3 dB son 94 contra 120 errores). Era lo esperado, porque deshacerlo es un cambio de signo de LLR conocido.
- El CRC no dejó pasar ninguna cabecera errónea en el modelo del verificador (`verif9/logs/cab9_agregado.txt`), y el blanqueo no lo afecta: se aplica después del código y se deshace antes del Viterbi.

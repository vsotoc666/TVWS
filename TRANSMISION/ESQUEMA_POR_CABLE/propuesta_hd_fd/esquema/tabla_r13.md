**Evidencia de (d) (v13, R13-1)** [V `ESQ/ia14/pa14.py` y `pa14b.py`, VS1 de 4.17 ms con el LO en el centro de A, con los dos ONNX del repo en solo lectura, los generadores de `verif13/ia/gv13.py` y `verif12/det/g12.py`. Cuatro modelos de fuga: Wiener 0.5° con piso blanco de fase de −140 dBc/Hz (los dos generadores), Wiener 2° con −140 dBc/Hz y Wiener 0.5° con −130 dBc/Hz. 180 VS1 sin primario y 60 por primario, por nivel y modelo. Tiempos hasta D1 con R12-3 y las extras por extensión: `ESQ/ia14/regla14.py`, logs `ESQ/ia14/logs/`]. Fracción de VS1 con A **no libre** (p_A ≥ 0.20), mínimo-máximo sobre los 4 modelos de fuga y los 2 ONNX:

| Primario en A | Método | Fuga 30 dB | 35 dB | 40 dB | 45 dB | 50 dB | 60 dB | 70 dB |
|---|---|---|---|---|---|---|---|---|
| **Ninguno** (tiene que dar 0) | sin máscara | **0** | 0-0.02 | 0-0.33 | 0-0.68 | 0-0.69 | 0.32-1 | 1 |
| | máscara DC ±0.5 MHz | **0** | **0** | **0** | **0** | 0-0.24 | (±0.6: 0.03-1) | (±1.5: 1) |
| | piso calibrado con el TX en ceros | — | — | — | 0-0.05 | 0-0.48 | 0-0.40 | 0-0.38 |
| | ídem, fuga 2 dB sobre la calibración | — | — | — | 0-0.12 | 0-0.42 | 0.18-0.72 | 0-1 |
| ISDB-Tb −8 dB | sin máscara | 0.98-1 | 1 | 1 | 0.93-1 | 0.80-1 | — | — |
| | máscara ±0.5 MHz | **0.05-0.28** | 0-0.38 | 0.10-0.45 | 0.02-0.58 | — | — | — |
| | piso calibrado | — | — | — | 0.37-0.98 | 0.17-0.78 | 0-0.57 | 0-0.52 |
| ISDB-Tb −6 dB | máscara ±0.5 MHz | 0.97-1 | 0.90-1 | 0.93-1 | 0.92-1 | — | — | — |
| ISDB-Tb −4 / +10 dB | máscara ±0.5 MHz | ≥ 0.98 | 1 | ≥ 0.98 | 1 | — | — | — |
| NTSC −4 dB | sin máscara / máscara ±0.5 | 0.95-1 / 0.73-1 | — / 0.82-1 | — / 0.80-1 | — / 0.62-1 | — | — | — |
| NTSC 0 / +10 dB | máscara ±0.5 MHz | 1 | 1 | 1 | 1 | — | — | — |
| ISDB-Tb +10 dB, NTSC +10 dB | piso calibrado, fuga de 70 dB con −130 dBc/Hz | — | — | — | — | — | — | **0** (la zona tapada cubre todo A) |

- **Sin primario, 0 D1 en 10 s** con la regla (d) en todo el rango: sin máscara hasta 30 dB y con la máscara de ±0.5 MHz entre 30 y 45 dB, en los 4 modelos de fuga, con los dos ONNX, y con la fuga remota de 30 dB a 0-2 kHz agregada a una propia de 45 dB (0/180).
- **Costo en Pd de A:** la máscara corre unos 2 dB el punto de detección del ISDB-Tb: a −6 dB, D1 en 10 s en el 100 % de las corridas (mediana 17.2 ms); a −8 dB, en 4-100 % según el modelo de fuga (mediana 0.8-5.6 s). Sin máscara, a −8 dB, mediana 17.2 ms. NTSC: el ensamble no cambia (≥ 0.98 no libre a −8 dB); `modelos_v3` ya leía libre el NTSC de −8 dB sin máscara. El costo es el mismo con fuga de 30 dB, así que es de la máscara (un hueco en el medio de la meseta del ISDB-Tb, que el modelo no vio en el entrenamiento) y no de la fuga: por eso la máscara se aplica solo sobre 30 dB.
- **Por qué no restar el piso calibrado con el TX en ceros** (la alternativa): (i) a 45 dB es comparable, pero sin primario da 0.05 con Wiener 2°; (ii) desde 50 dB deja 0.38-0.48 de VS1 no libres sin primario, y una deriva de 2 dB respecto de la calibración sube eso a 0.72-1; (iii) con fuga de 70 dB y −130 dBc/Hz el piso de fase sube todo A 13 dB, la zona a tapar cubre el canal entero y A se lee libre aun con un ISDB-Tb de +10 dB, que es la falla insegura; (iv) necesita una tabla por canal y ganancia, medida en banco, y la máscara solo necesita L_DC, que se mide en cada captura. Ningún método de software lee A con la fuga a ≥ 60 dB: el ruido de fase sube todo el canal (huella en `ESQ/ia14/logs/huella14.txt`: +5 dB promedio entre 1 y 2.8 MHz con 70 dB y Wiener 0.5°, +13 dB con 2°). Por eso, sobre 45 dB se saca la fuga del aire (TX deshabilitado en la VS1) en lugar de corregirla.

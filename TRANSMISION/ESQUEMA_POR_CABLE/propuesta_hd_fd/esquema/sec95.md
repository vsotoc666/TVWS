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

**Con SIC (rehecho en v4)**: M = 20, todos los bins, SIC adaptativa, tono de 2 componentes, ≥ 600 palabras por punto [V `ESQ/fd_ctl_v4.py`, `ESQ/log_v4ctl_*.txt`]:

| Lado | SIR_in | CFO | Δ = −56 | Δ = 0 | Δ = +4 | SINR de control |
|---|---|---|---|---|---|---|
| Gateway | −27 | 0 | 600/600 | 600/600 | 600/600 | 14.6-14.7 dB |
| Gateway | −27 | 0.12 | 600/600 | 600/600 | 600/600 | 14.4-14.5 dB |
| Cliente | −27 | 0 | 600/600 | 600/600 | 600/600 | 14.7 dB |
| Cliente | −27 | 0.12 | **595/600** | **596/600** | **595/600** | 13.2 dB |
| Cliente | −24 | 0 | 600/600 | 600/600 | 600/600 | 17.6-17.7 dB |
| Cliente | −24 | 0.12 | 600/600 | 600/600 | 600/600 | 16.2 dB |
| Cliente | −21 | 0.12 | | 600/600 | | 19.2 dB |

- Las filas con SIC de la v3 se corrieron con M = 6 aunque la v3 fijaba M = 20; quedan retiradas.
- **El Cliente con CFO máximo falla en −27 dB** (4-5 errores en 600) aunque su SINR medio de control es 13.2 dB. Los errores son esporádicos, no un SINR medio bajo.
- Probé tres mejoras del tono en el Cliente con CFO 0.12 y SIR_in −30 (120 palabras por variante) [V `ESQ/fd_tono_var.py`]:
  - Tono de 2 componentes: 10.1 dB (base sin DC estático: 10.1 dB; con DC estático de −20 dB: 9.0 → 10.1 dB).
  - Tono estimado en una trama limpia, la siguiente a una VS1, cuando el otro nodo calla: 10.1 dB.
  - Ninguna mejora el caso base. Por eso **el piso del control con SIC se fija en SIR_in ≥ −24 dB** (0 fallos en 600 en todas las esquinas, los dos lados).
- La causa de los errores esporádicos del Cliente con CFO máximo queda **abierta** [S]. Es candidata a investigarse en la Prueba 17, por ejemplo la distribución de errores por trama y por bin.
- El control DL (Cliente) aísla mejor que el UL sin SIC (#255 y #257 tienen vecinos nulos), pero peor con SIC y CFO máximo, porque está junto al DC.
- Con Δ = +16 (ventana fuera del CP) y CFO 0.08, el control sin SIC en SIR_in −10 cae a 43 % [V v2]. El TA (§9.7) debe mantener Δ ∈ [−56, +4].

### 9.6 Gate de FD

**Medición de SIR_in** (P_deseada − P_SI en el puerto RX):

- Ganancias TX/RX con MT-05.
- Aislamiento intra-placa I con MT-11.
- Verificación directa en MT-21, que debe incluir #252/#253/#259.
- Con ganancias TX iguales en los dos nodos: SIR_in = I − A, con A = atenuación del cable (≈ 19-20 dB).

**SNR**: el medido con la otra dirección apagada (MT-17).

**Pisos** [C], usando el modelo §9.4 con E = 34.5 y G = 39.7:

| MCS | Piso de datos, SNR medido 39 | Piso de datos, SNR medido 28.07 | **Gate efectivo = max(piso de datos, −24 dB del control con SIC)**, SNR 39 |
|---|---|---|---|
| 0 | −35.4 | −35.4 | **−24** |
| 3 | −26.8 | −26.6 | **−24** |
| 4 | −23.4 | −23.1 | −23.4 |
| 7 | −16.2 | −14.4 | −16.2 |
| 8 | −11.5 | +1.2 | −11.5 |
| 9 | −9.2 | no alcanzable (techo con SIC: 27.2 dB) | −9.2 |

- El piso de datos exige SINR_modelo − 3 dB ≥ umbral_sel(m).
- El piso del control con SIC (−24 dB) sale de §9.5 y **domina para MCS0-3**. Sin él, el gate admitiría MCS0 hasta −35.4 dB, donde el control del Cliente ya no es fiable.
- **Canal de rescate sin SIC:** SIR_in ≥ −4 dB (1 dB sobre el punto de −5 dB verificado). Si no se cumple, FD solo con SIC verificada (ρ ≥ 30 dB) en cada VS1.
- **Traducido a aislamiento en el banco** (A = 20 dB, ganancias iguales): SIR_in = I − 20 dB.
  - El gate efectivo de MCS0-3 (−24 dB) se cumple con cualquier I ≥ 0 dB.
  - MCS9 exige I ≥ 10.8 dB.
  - El canal de rescate exige I ≥ 16 dB.
  - El límite real pasa a ser la saturación del RX por la SI (MT-05; límite de +2.5 dBm en el puerto, `ESQUEMA_POR_CABLE` §5). Reemplaza al criterio 0 de 4a-4 (§0.3).


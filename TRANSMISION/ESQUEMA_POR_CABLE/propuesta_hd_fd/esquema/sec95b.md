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


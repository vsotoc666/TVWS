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
   - Con un DC estático de −20 dB respecto del deseado, el modelo de una sola componente (v3) baja el SINR del control DL del Cliente de 10.1 a 9.0 dB; el de dos componentes lo devuelve a 10.1 dB (SIR_in −30, CFO 0.12, M = 20) [V `ESQ/fd_tono_var.py`, `ESQ/log_tono_*.txt`].
   - **Estado del seguimiento de DC del AD9361** (RF DC / BB DC tracking): se fija y se registra en MT-09 y MT-21 (§14). Con el tracking activo, b es casi 0, pero el tracking puede atenuar también la parte de a que cae en el bin DC.
4. **Orden:** la resta se hace antes de desrotar el CFO del deseado.

**Profundidad** (deseado en SIR_in −40, sin ruido, CFO 0.12 subportadoras, M = 20) [V `ESQ/prof_v3.py`; ~40 dB confirmado por la verificación independiente]:

| Δ (muestras) | Datos | Bins de control |
|---|---|---|
| −56, −32, 0, +4, +32 | 39.4 dB en todos | 25.7-29.0 dB |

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
| −20 | 52.4 | CPE por símbolo | 19.9 / −19.2 (SNR 60) | |
| −40 | ~52 | CPE por símbolo | 0.1 / −39.2 | 0.1 / −39.2 |

- En todo el barrido, SINR(con SIC) ≥ SINR(sin SIC), con margen de 0 dB en +40 (SIC apagada). La verificación independiente lo confirmó con su propio modelo.
- **Salvaguarda:** en cada VS1, el Gateway compara el SNR por residuo de los pilotos del deseado con y sin la resta. Si la resta empeora el SNR en más de 0.5 dB, la SIC queda apagada hasta la siguiente comparación (con la misma histéresis de período).


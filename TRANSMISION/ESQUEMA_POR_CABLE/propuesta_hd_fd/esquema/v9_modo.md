**(v9, R9-3) Cambio de modo FD ↔ HD y cambio de fase de VS1 con 2 cabeceras concordantes.**

La v8 decía "vuelta a HD" (R8-4) sin decir cómo se entera el Cliente, y movía el calendario del Cliente con una sola cabecera. Una cabecera que pasa el CRC con un error (≈ 2⁻¹⁶ por cabecera errónea) o un Gateway con un error de implementación movían el silencio del Cliente sin redundancia. Reglas nuevas:

1. **Señal explícita de modo.** El Gateway pone `modo` = 1 en todas sus cabeceras DL mientras opera en FD y `modo` = 0 en HD (§4). El valor cambia en la primera cabecera DL del modo nuevo: no hay aviso previo ni cuenta regresiva.
   - La trama DL es la misma en los dos modos: el DL k empieza en k·13230 en FD y el DL del ciclo c en 2c·13230 en HD. Por eso el Cliente sigue decodificando las cabeceras DL durante el cambio, en un sentido o en el otro.
2. **Concordancia.** "2 cabeceras concordantes" son las 2 últimas cabeceras DL válidas que recibió el Cliente, sin importar cuántas tramas perdió entre ellas, con el mismo `modo` y con `fase_vs1` apuntando a la misma trama absoluta j (fase avanzada con el contador de tramas, ±0).
3. **FD → HD (Cliente en FD).**
   - Con **una** cabecera `modo` = 0, el Cliente **deja de transmitir UL FD** de inmediato (silencio conservador) y no transmite UL HD todavía.
   - Con **dos** concordantes en `modo` = 0, pasa a HD: "UL k solo tras DL k" con la trama HD.
   - Si la siguiente cabecera vuelve a `modo` = 1 (la de `modo` = 0 era un error que pasó el CRC), el Cliente sigue callado hasta tener 2 concordantes en FD, y vuelve a FD sin pasar por la secuencia de arranque, porque su TX no cambió.
4. **HD → FD (Cliente en HD).**
   - El Cliente sigue en HD ("UL k solo tras DL k") hasta tener 2 cabeceras concordantes con `modo` = 1.
   - Entra a FD por la regla de respaldo (R8-3), igual que en la v8.
   - En la transición no hay riesgo de silencio: en HD el Cliente solo transmite después de un DL, y el Gateway en FD omite los DL de la VS1.
5. **Cambio de fase de VS1 (reemplaza la "Regla del Cliente" de R8-1).** El Cliente guarda la fase confirmada f₀ (la de 2 cabeceras concordantes).
   - Si llega una cabecera cuya fase avanzada no coincide con f₀, la toma como **candidata** f₁ y cuenta un evento `fase_incoherente`.
   - Mientras tenga una candidata, calla en las UL de **las dos** VS1 (la de f₀ y la de f₁).
   - Con una 2.ª cabecera concordante con f₁, f₁ pasa a ser la confirmada y se descarta f₀. Con 2 concordantes con f₀ seguidas, se descarta f₁.
   - **Arranque:** sin fase confirmada el Cliente está en la regla de respaldo (R8-3) y calla en la VS1 de la primera cabecera. Pasa a "UL en todas las tramas" recién con 2 concordantes. N_conf = 4 sigue contando cabeceras válidas con `fase_vs1` ≠ 127.
   - El costo es un UL de más callado por candidata espuria, durante como mucho 4 tramas, y solo cuando hay una cabecera incoherente.
6. **Lo que no cambia:** el Gateway no cambia la fase de VS1 durante una sesión FD (R8-1). El único cambio legítimo de fase es al pasar a HD y volver, y allí las 2 concordantes las da el arranque.

**Evacuación con el cambio de modo (R9-8).** La v8 calculaba 267 / 276 ms. El verificador agregó el offset de la captura en FD: la ventana de 33 290 muestras de silencio común empieza al final del último UL, (j+1)·13230 + 6400, no en el inicio de la VS1. Con eso quedan **≈ 271 / 280 ms**. Falta sumar cuánto tarda el Cliente en callarse cuando el Gateway pasa a HD:

| Caso | Evacuación (peor) |
|---|---|
| Nominal: hasta 150.7 ms a la VS1 + captura y decisión + pre-anuncio del Formato A (A × 20 = 86.1 ms) | ~250 ms |
| VS1 contaminada, extensión de 8 tramas, con el offset de captura en FD | ≈ **271 ms** |
| Extensión sin éxito: el Gateway pasa a HD (`modo` = 0). El Cliente calla con la 1.ª cabecera `modo` = 0, o con la 2.ª si pierde una (2 ciclos = 8.6 ms). Luego la VS1 en HD (≈ 2 ciclos) | ≈ 280 + 8.6 ≈ **289 ms** |
| Ídem, perdiendo 2 cabeceras `modo` = 0 seguidas (un ciclo más) | ≈ **293 ms** |
| Esperar la VS1 FD siguiente (equivale a N = 2) | ≈ 250 + 150.7 ≈ **400 ms** |

- Sigue bajo 300 ms con N = 1, con 7 ms de margen en el peor caso que se modela.
- Si el Cliente pierde 3 cabeceras seguidas ya no cumple N_conf: deja el UL FD por R8-3 a más tardar 4 tramas DL después de la última que recibió. Ese caso queda acotado por N_conf y no por este cálculo.
- Si la VS1 en HD también sale contaminada, el Cliente no cumple ninguna regla. Entonces el Gateway deja de transmitir DL (con el TX habilitado), y el Cliente calla a más tardar al vencer el timeout de enlace caído (24 tramas = 51.7 ms). Ese caso es de falla y no entra en el presupuesto de evacuación.

**Fuga del TX propio en capturas con el LO de RX corrido (R7-5, ampliado en la v8 como R8-6).** En la VS2 el LO de RX se mueve al borde entre dos canales, pero el LO de TX se queda en el centro del canal activo. Lo mismo pasa con las capturas re-sintonizadas en geometría VS1 que pide `cola_confirmacion_vs1()` sobre un canal que no es el activo: el LO de RX va al centro de ese canal y el activo, si es adyacente, queda en la captura con el 96 % de su ancho visible, sobre `FRACCION_DECISION` = 0.9 (verificador). En los dos casos la fuga cae **dentro del canal activo, no en el DC**, y la CNN puede marcarlo ocupado y disparar un Formato A espurio.

| Opción | Efecto en el enlace | Efecto en el sensado |
|---|---|---|
| Deshabilitar el TX en la captura | Invalida Ĥ_SI y el tono (§9.3 paso 5): re-estimación de ≈ 86 ms en HD después de cada captura (VS2 nivel 2 cada ~1-2 s: 4-9 % del tiempo en HD) y un corte del tono sincronizado a la muestra, que es justo lo que la ronda 6 evitó | Sin fuga |
| Mover el LO de TX fuera de la captura | Re-sintonía del PLL de TX con fase nueva: Ĥ_SI y tono inválidos igual que arriba, más un T_retune sin medir | Sin fuga |
| Excluir solo el tramo de la fuga | Ninguno | El canal activo se decide igual con el resto de sus tramos, pero depende de que la fuga no se ensanche (ruido de fase, MT-09) |
| **Descartar el canal activo de toda captura con LO de RX ≠ LO de TX (la elegida)** | **Ninguno**: el TX sigue habilitado y la SIC no se toca | El canal activo se evalúa solo en la VS1 (cada 150 ms, más seguido que cualquier otra captura), donde la fuga cae en el DC ya excluido. Una lectura del canal activo con el LO corrido nunca lo libera ni lo ocupa |

Es la opción robusta porque no agrega estado a la SIC y porque, para el canal activo, esas capturas no aportan nada que la VS1 no cubra con más frecuencia. Por eso mismo la VS1 tiene que ser confiable (B1, R8-1 a R8-4).

**Alias de la fuga (v8).** Si el TX queda fuera de la banda de la captura pero a menos de una tasa de muestreo, |f_TX − f_LO_RX| ∈ (9.216, 18.432) MHz (por ejemplo, una VS2 dos canales más allá: ±12-15 MHz), la fuga que pase el filtro del AD9361 aparece en f_TX − f_LO_RX ∓ 18.432 MHz, **dentro de otro canal**. El atenuado del filtro a esa distancia no está medido para este caso: se agrega a MT-09 (§14) y el requisito para IA excluye el tramo del alias y sus dos vecinos hasta que MT-09 muestre el alias bajo el piso calibrado.

**Requisito para el módulo IA (otro chat; este agente no modifica `IA/`):** en §12.3. [S: nivel, ancho y alias de la fuga en RX2 con el TX habilitado sin tramas, MT-09 y MT-11.]

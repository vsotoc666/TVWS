**Alias de la fuga (v8, generalizado en la v9 como R9-4; acotado en la v10 como R10-3).** Sea Δ = f_TX − f_LO_RX. Si \|Δ\| > 9.216 MHz, la fuga del TX queda fuera de la banda de la captura. La parte que pase el filtro del AD9361 aparece en

  Δ_a = ((Δ + 9.216) mod 18.432) − 9.216 MHz,

dentro de la captura, **en otro canal**. Ejemplos: con Δ = ±12-15 MHz, Δ_a = ∓6.4..∓3.4 MHz; con Δ = 20 MHz, Δ_a = +1.6 MHz. MT-09 (§14) mide el alias para Δ hasta ±30 MHz.

**(v10) Exclusión solo donde cae el alias y solo mientras MT-09 no diga otra cosa.** Se excluyen el tramo de 192 kHz que contiene Δ_a y sus dos vecinos, y nada más.

- Si MT-09 se midió y el alias de ese Δ queda bajo el piso calibrado, no se excluye nada.
- Si MT-09 no se midió, rige el **supuesto conservador**: se excluye para todo \|Δ\| > 9.216 MHz.
- La exclusión no se agranda por geometría ni por canal. La v9 no lo decía explícito.

**(v9, se mantiene) Ningún canal se libera ni se confirma con una captura en la que algún tramo suyo esté excluido.** Esa captura puede marcarlo ocupado o dejarlo como estaba. Un tramo excluido es justo donde podría estar una piloto o un primario angosto, y la asimetría de `UMBRAL_LIBRE` pide que una lectura incompleta no libere. **Qué cuenta como exclusión (corrige una contradicción de la v9):** solo el alias de la fuga y la falda de la fuga que MT-09 mida. **No cuentan:**

- la zona DC de `agrupar_por_canal`: está en todas las capturas y el modelo se entrenó con ella excluida (la tabla de R9-4 la listaba como exclusión, y el texto no);
- los tramos de un canal que caen fuera de la banda útil por el borde de la captura (por ejemplo, 1 tramo del vecino a +6 MHz en la VS1, fracción visible 0.964): los cubre la regla de fracción visible (`FRACCION_DECISION` = 0.9), con la que el modelo se entrenó;
- la marca del detector de contaminación (R10-1), que tiene su propia regla ("solo ocupado").

**(v10) La posición del alias respecto del canal objetivo no depende del LO de RX.** Sea X el canal a confirmar y A el activo, con f_A = f_X + 6k MHz. En cualquier captura que contenga a X, el alias de la fuga cae en f_X + 6k − m·18.432 MHz, sea el LO de RX el centro de X (VS1 re-sintonizada), el borde de X (VS2, a cualquier lado) o el centro de un vecino de X. Mover el LO de RX corre por igual a X y al alias. [C `ESQ/alias10.py`: cinco geometrías por canal (VS1 en X, VS2 con X a la izquierda o a la derecha, VS1 de cada vecino), \|k\| ≤ 37.]

| k (canales de X al activo) | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| Alias de la fuga respecto del centro de X: 6k − m·18.432 MHz | (A visible, R8-6) | −6.43 | **−0.43** | +5.57 | −6.86 | **−0.86** | +5.14 | −7.30 |
| ¿Cae en X (±3 MHz más un tramo)? Las 5 geometrías dan lo mismo | — | No | **Sí** | No | No | **Sí** | No | No |

En total, 26 de las 74 distancias 1 ≤ \|k\| ≤ 37 tienen el alias dentro de X en **todas** las geometrías (\|k\| = 3, 6, 9, 12, 15, 18, 21, 22, 25, 28, 31, 34, 37). Ninguna otra geometría a 18.432 MSPS resuelve esos casos. La v9 suponía que sí (la "captura alternativa" de B2).

**(v10) Captura que confirma un canal tocado por el alias: con el módulo TX deshabilitado.** Sin TX no hay fuga ni alias.

- Deshabilitar el TX invalida Ĥ_SI y el tono en FD (tabla de arriba, re-estimación de ≈ 86 ms en HD). Por eso esta captura se toma **solo donde la re-estimación ya ocurre**: al arrancar, antes de habilitar el TX (el barrido inicial carga Top 4 y la lista de respaldo), después de un salto y al volver de un enlace caído.
- El `CognitiveEngine` puede pedirla además a demanda, si un canal de Top 4 lleva más de T_conf sin confirmar, pagando la re-estimación. T_conf es un parámetro del `CognitiveEngine`, no de esta especificación.
- Así **ningún canal queda imposible de liberar**: en el peor caso se confirma en la próxima re-estimación.
- **Con MT-09 medido** (es parte de 4a-0, previa a 4a-3 y 4a-4), los Δ con el alias bajo el piso dejan de excluir, y esta captura no hace falta para ellos. El filtro de diezmado del AD9361 debería atenuar mucho un alias a 18 MHz, pero no se supone: se mide.
- [S] MT-09 mide también la fuga con el TX **deshabilitado** (no en ceros) y el tiempo de deshabilitar/habilitar (§14). Si con el TX deshabilitado queda una fuga del LO sobre el piso, el camino que queda es mover el LO de TX fuera de la captura durante esa ventana (misma re-estimación).

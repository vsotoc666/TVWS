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

**(v11) Cuántas distancias.** Depende de la ventana del canal que se use. Con la ventana de decisión de `nucleo` (centro ± 2.8 MHz, `MEDIA_VENTANA_CANAL_MHZ`) y el tramo del alias ±1 sobre la rejilla de tramos de 192 kHz, el verificador cuenta **22 de 74** (\|k\| = 3, 6, 9, 12, 15, 18, 25, 28, 31, 34, 37; `verif11/alias/alias11.py`). Ese es el criterio que vale, porque es la ventana con la que la CNN decide. Mi `alias10.py` usaba ±3 MHz más un tramo y contaba 26: agregaba k = 21 y 22, cuyo alias cae a ≈ 3.0 MHz del centro, en la guarda de 0.2 MHz que `agrupar_por_canal` ya no mira. En las dos cuentas el resultado vale en todas las geometrías.

**(v11, R11-4; reemplaza la versión de la v10) Captura que confirma un canal tocado por el alias: con el TX del Gateway deshabilitado, solo en HD o en el arranque.**

- **Excepción explícita a "el TX nunca se deshabilita en operación"** (decisión de la ronda 6, §9.3 paso 5). Es la única. No se usa nunca en FD. Si hace falta a demanda, el Gateway pasa antes a **HD planificado** (`modo` = 0, 2 concordantes) y vuelve a FD con la secuencia normal (M = 20 slots de estimación).
- **Cuándo:** (1) en el **arranque**, antes de que ningún nodo habilite el TX (el Cliente habilita su TX recién con su primera cabecera DL válida); (2) en **HD planificado**. Se retira el caso "al volver de un enlace caído" de la v10: ahí el Cliente tiene el TX habilitado (abajo).
- **Fuga del TX remoto (corrige la v10).** El Cliente, con el TX habilitado sin tramas, tiene su propia fuga de portadora (−32 dBc típica) en f_A, que llega al Gateway por el enlace y cae, por alias, en la misma posición que la fuga propia. En HD el Cliente calla los UL de los DL omitidos, pero su TX sigue habilitado. Por eso la captura de (2) **solo limpia el alias si la fuga remota en esa posición queda bajo el piso**. Lo mide MT-12 (§14): nivel de la fuga del Cliente en RX2 del Gateway, a través del enlace, en f_A y en el tramo del alias. Por la atenuación del enlace (72-87 dB en el banco) se espera muy por debajo de la propia, pero no se supone. Si queda sobre el piso, los canales tocados por el alias se confirman solo con (1) o después de un salto, que cambia k.
- **Secuencia (el Gateway sensa; HD planificado).** El Gateway anuncia la ventana con una D0 de d ciclos (el Cliente no cuenta esos ciclos para su timeout) y además la ventana entera cabe holgada en el timeout, por si la D0 se pierde:
  1. después del último UL del ciclo c − 1, deshabilita el módulo TX (T_off) y marca Ĥ_SI y el tono como inválidos;
  2. re-sintoniza el LO de RX al canal X (T_retune) y captura 4.17 ms en geometría VS1 de X, con el margen de colocación de §9.2;
  3. vuelve el LO de RX a A (T_retune), habilita el TX (T_on) y espera que se asiente;
  4. retoma el DL en el primer ciclo libre.

  **Cota:** desde el último DL hasta el siguiente, **≤ 8 ciclos (34.5 ms)**, contra el timeout de enlace caído del Cliente de 12 ciclos = 24 tramas = 51.7 ms: deja 4 ciclos (17.2 ms) de margen aunque se pierda la D0. Con T_retune = 1 ms (sin medir) eso exige T_off + T_on ≤ 34.5 − 2 − 4.17 − 0.2 − 8.6 (2 ciclos de alineación) ≈ **19.5 ms**. MT-09 mide T_off y T_on. Si no entran, esta captura no se habilita y queda solo la del arranque.
- **Ningún canal queda imposible de liberar:** la captura del arranque siempre está limpia. Durante la operación, la de HD planificado vale si MT-12 deja la fuga remota bajo el piso, y un salto cambia qué canales toca el alias.
- **Con MT-09 medido** (parte de 4a-0, previa a 4a-3 y 4a-4), los Δ con el alias bajo el piso dejan de excluir, y esta captura no hace falta para ellos. El filtro de diezmado del AD9361 debería atenuar mucho un alias a 18 MHz, pero no se supone: se mide.
- Prueba exigida: Prueba 18, caso "captura con el TX deshabilitado"; criterio 12, deshabilitación planificada frente a falla.

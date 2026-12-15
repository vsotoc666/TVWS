**(v10, R10-1 y R10-2; reglas de uso reemplazadas en la v11 por R11-1 y generalizadas en la v12 por R12-1, R12-3 y R12-4) Detector de contaminación por UL en las capturas de sensado.** El detector de energía de la v9 confundía un primario con contaminación (`verif10/det/det10_resumen.txt`). La v10 lo cambió por el detector por CP, la v11 corrigió cómo se usa la marca y la v12 extiende la máscara a toda emisión propia.

**(v12) Regla de uso de las capturas: tres reglas.** La CNN no es monótona entre canales: con contenido fuerte en un canal, un vecino con un primario débil se lee libre (B1 de las rondas 11 y 12). Por eso ninguna regla depende de la Pd del detector.

- **(a) Máscara de emisión propia (R12-1; reemplaza la máscara de A de R11-1 y la exclusión por alias de R10-3).**
  - **Posiciones de emisión propia** de una captura: toda imagen **f_A + m·18.432 MHz** (m entero) cuya zona de ±3.2 MHz toque la banda de la captura [LO − 9.216, LO + 9.216] MHz. Con m = 0 es A directo, entero o parcial. Con m ≠ 0 es el alias Δ_a (§9.2, alias), y también la parte plegada de un A parcial en el borde. **"A visible"** quiere decir que alguna de estas zonas toca la captura (fracción visible > 0). Un A en ±9 MHz con fracción visible 0.43 cuenta: sin máscara, un vecino débil sale libre en 15/32 (verificador).
  - Para decidir o confirmar cualquier canal X ≠ A, los bins de cada posición ±3.2 MHz se fijan a **0 dB sobre el piso** antes de `escalar_entrada` y la CNN. El resguardo de 3.2 MHz es la ventana de decisión de A (±2.8 MHz, `MEDIA_VENTANA_CANAL_MHZ`) más dos guardas de 0.2 MHz.
  - **A directo (m = 0) se tapa siempre.** Lleva el UL remoto, la fuga propia y la remota. **Las imágenes con m ≠ 0 se tapan mientras MT-09 no muestre el alias de ese Δ bajo el piso calibrado.** Hoy MT-09 no está medido, así que se tapan siempre.
  - **(v13, R13-4) Exclusión por tramo.** Un X con **algún tramo de agregación** (`mascara_tramos`, tramos de 192 kHz) que contenga un bin tapado no se libera ni se confirma con esa captura. Sí puede quedar ocupado. La v12 lo definía por bin (±2.8 MHz), y con el adyacente k = ±1 las dos definiciones dan distinto: la zona de A llega a 2.83 MHz del centro de X y entra en su último tramo. Por tramo es lo más conservador y es lo que la CNN agrega. Efecto: el adyacente queda excluido en la VS1 centrada en X con A en +6 y en la VS2 con X en +3 y A en −3 (verificador, `verif13/misc/excl13.txt`); se decide con la VS1 de A (geometría "VS1 vecino") y con la VS2 del otro lado, que no lo excluyen. Para \|k\| ≥ 2 la cuenta no cambia: 48 de 74, igual por bin y por tramo, en las 5 geometrías.
  - A se evalúa **solo en la VS1** (R8-6), sin la máscara de (a) y con la regla (d) para la fuga en DC.
- **(b) Bloqueo.** Una captura marcada (por el detector o por los timestamps, regla (c)), o una VS1 con A no libre (p_A ≥ `UMBRAL_LIBRE`), **no libera ni confirma ningún canal**. Sí puede marcar canales ocupados. Ninguna captura se descarta: toda captura pasa por la CNN.
- **(c) Marca por timestamps del TX propio (R12-4).** El Gateway conoce el timestamp de cada ráfaga que entrega al TX. Si alguna muestra propia, corrida por la latencia fija del camino TX (calibrada, §14 MT-09), cae a menos de 100 µs de la captura, la captura queda marcada aunque el detector no la vea. Ver "Colocación" abajo.
- **(d) (v13, R13-1) Fuga en DC al leer A en la VS1.** En la VS1 el TX sigue habilitado y el LO de RX está en el centro de A, así que la fuga de portadora propia (y la del Cliente, corrida por su CFO) cae en DC, dentro de A. La zona DC de `nucleo` es de ±0.2 MHz, pero la falda de una fuga fuerte sale de ahí, y la CNN la lee como primario: con 60 dB, v3 da p_A ≥ 0.95 en el 67-100 % de las VS1 sin primario, y con R12-3 eso es un salto cada 150-300 ms (verificador, `verif13/ia/regla_fuga.txt`). Regla:
  1. **Nivel en línea.** En cada VS1 se mide L_DC = 10·log10(Σ_{\|f\| ≤ 0.2 MHz}(PSD − piso) / Σ_todos piso), la potencia de lo que hay en DC en dB sobre el ruido por muestra. Incluye la fuga propia y la remota, sin calibración aparte. Error < 0.1 dB entre 30 y 70 dB; un primario no la mueve (ISDB-Tb de +10 dB: −5.8 dB; NTSC de +30 dB: +3.8 dB) [V `ESQ/ia14/nivel14.py`, `logs/nivel14.txt`].
  2. **L_DC ≤ 30 dB:** A se evalúa sin máscara.
  3. **30 dB < L_DC ≤ 45 dB:** los bins de \|f\| ≤ **0.5 MHz** van a 0 dB sobre el piso antes de leer A.
  4. **L_DC > 45 dB:** esa VS1 **no juzga a A** (ni libre ni no libre) y no libera ni confirma nada. El Gateway pasa a HD con **VS1 con el TX deshabilitado** (la secuencia de R11-4, con el LO de RX en A, en cada VS1), donde no hay fuga propia. Para saber cuándo volver, 1 de cada 10 VS1 de ese modo se hace con el TX habilitado en ceros solo para medir L_DC (no juzga a A); vuelve a FD con 3 mediciones seguidas ≤ 45 dB, por la secuencia normal. Evacuación en ese modo: ≤ 290.0 ms.
  5. **MT-09 reemplaza los umbrales (30 / 45 dB) y el ancho (0.5 MHz)** con la huella real de la fuga: piso con el TX habilitado en ceros en la geometría VS1, por canal y por ganancia de TX, y la deriva en 3 h. Hasta entonces rigen estos valores, derivados del modelo de fuga más pesimista que se simuló (ruido de fase de Wiener de 2° rms).


**(v12, R12-3) Qué hace el `CognitiveEngine` con A según `clasificar_estado`.** La v11 no definía la acción para p_A en [0.20, 0.65): con un NTSC de −4 dB en A, la VS1 quedaba bloqueada en 25-30/60 sin disparar D1, y por tiempo indefinido (verificador). Regla de la v12, con el umbral por geometría de VS1:

| p_A en la VS1 | Estado (`clasificar_estado`) | Acción |
|---|---|---|
| < 0.20 | libre | Nada. La captura puede liberar y confirmar otros canales (si no está marcada) |
| 0.20 a 0.95 | ocupado o sospechoso | La captura queda bloqueada por (b). **(v13, R13-2)** Se piden **2 VS1 extra por la extensión de R8-4** (el Cliente calla por la regla "UL k solo tras DL k" en los DL omitidos; con el calendario fijo una VS1 adelantada saldría contaminada). **D1 si A no se lee libre en 2 de esas 3 VS1**, o en **4 de las últimas 10 VS1** |
| ≥ 0.95 | emergencia | D1 inmediato (Formato A) |

- No queda ningún estado indefinido: cada VS1 con A no libre termina en D1 con la 1.ª o la 2.ª extra (277.0 / 281.3 ms en el peor caso de evacuación), o en una VS1 con A libre, que vuelve a permitir confirmar destinos. La ventana de 10 VS1 atrapa un A que alterna.
- **(v13, R13-2) Una captura marcada nunca cuenta como libre.** Dentro de una confirmación abierta, una VS1 extra marcada cuenta como **no libre** (si el Cliente ignora la extensión, D1 sale con la 1.ª extra). Fuera de una confirmación, una VS1 marcada sigue R8-4 (extensión; si sigue marcada, HD y VS1 HD en j+18; si esa también, D1 por R12-2). Una VS1 que no juzga a A por la regla (d) paso 4 no cuenta.
- **(v13, R13-3) D1 sin destino confirmado.** Si al disparar D1 no hay ningún destino en Top 4 con confirmación vigente (la confirmación vence a los 30 s), el Gateway **deja de transmitir en A** (TX deshabilitado) dentro del presupuesto de evacuación, y pasa a Targeted Rendezvous sobre la lista de respaldo; si tampoco hay lista, al arranque (que tiene la captura con el TX deshabilitado para confirmar canales). Nunca se queda en A esperando un destino. **Cuántos destinos hay:** hasta MT-09, por la exclusión del alias, solo son decidibles **12-15 de los 36 canales** por cada A (media 13.8; para A = 30: 16, 19, 22, 25, 28, 29, 31, 32, 35, 38, 41, 44, 47 y 50; verificador `verif13/misc/excl13.txt`). Con esa lista corta y la confirmación de 30 s, quedarse sin destino confirmado es un caso real, no teórico.
- En el camino degradado (VS1 HD después de una extensión sin éxito, tabla de evacuación) no hay confirmación: cualquier p_A ≥ 0.20, o la captura marcada, dispara D1 (R12-2). Ahí no hay margen para las 2 VS1 extra.
- [V `ESQ/ia13/pa13.py` y `ESQ/ia13/regla_b13.py`, 300 VS1 por punto con los dos ONNX, logs `ESQ/ia13/logs/pa_*.txt` y `regla_b13.txt`; VS1 = 35 ciclos, VS1 extra = 1 ciclo; fuga de 30 dB. **(v13)** Con las extras por la extensión (+4 y +1 ciclos) los tiempos suben a 17.2 ms en la mediana; la tabla de (d) más abajo ya los usa] Tiempo desde la 1.ª VS1 con el primario hasta D1:

  | Primario en A | `modelos_v3`: fracción libre / ocupado-sospechoso / emergencia por VS1 | D1 (`modelos_v3`) | `modelos_v3b_ens`: libre / oc.-sosp. / emerg. | D1 (`modelos_v3b_ens`) |
  |---|---|---|---|---|
  | Nada (fuga de 30 dB) | 1.00 / 0 / 0 | nunca en 10 s | 1.00 / 0 / 0 | nunca en 10 s |
  | ISDB-Tb −8 dB | 0.003 / 0.85 / 0.15 | mediana 4.3 ms, p99 4.3 ms | 0 / 0.86 / 0.14 | p99 4.3 ms |
  | ISDB-Tb −6 / −4 dB | 0 / ≤ 0.10 / ≥ 0.90 | p99 4.3 ms | 0 / ≤ 0.24 / ≥ 0.76 | p99 4.3 ms |
  | NTSC 0 dB | 0.04 / 0.96 / 0 | mediana 4.3 ms, p99 155 ms | 0 / 0.93 / 0.07 | p99 4.3 ms |
  | NTSC −4 dB | **0.41** / 0.59 / 0 | mediana 155 ms, **p99 1.07 s** | 0 / 0.91 / 0.09 | p99 4.3 ms |
  | NTSC −6 dB | **0.93** / 0.07 / 0 | 47 % en 10 s | 0 / 0.87 / 0.13 | p99 4.3 ms |
  | NTSC −8 dB | **0.997** / 0.003 / 0 | 0.1 % en 10 s | 0.02 / 0.92 / 0.06 | p99 155 ms |

  - Sin primario no hay D1 espurio. Con todo lo que el modelo ve, la regla decide en ≤ 2 ciclos (≤ 8.6 ms) en la mediana.
  - **Límite que la regla no puede arreglar:** con `modelos_v3`, un NTSC de −6 a −8 dB **en A** se lee libre en 93-99.7 % de las VS1. Es la Pd del modelo sobre el canal activo, no la regla. Pasa al pedido a IA (§12.3). El ensamble lo ve, con fracción libre ≤ 0.02.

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

**Evidencia de (a) generalizada** [V `ESQ/ia13/ia13.py <escenario> 60` (copia de `verif12/ia/ia_v12.py` con la máscara de todas las posiciones y la exclusión), con los dos ONNX del repo en solo lectura, `~/envs/IA`, los generadores de `verif12/det/g12.py` y el umbral de libre del repo, 0.20. Logs en `ESQ/ia13/logs/`]. Se cuentan capturas que declaran libre a X sobre 60:

Formato: `modelos_v3` / `modelos_v3b_ens`, "crudo → con R12-1 y (b)". "Excluido" = X tiene un bin tapado en su ventana y no se libera (cuenta 0 por regla); entre paréntesis, lo que daría la máscara sin la exclusión.

| Escenario (A = activo; posiciones tapadas respecto del LO) | X con ISDB-Tb −8 dB | X con ISDB-Tb −6 dB | X con NTSC −8 dB | X sin primario: sigue libre |
|---|---|---|---|---|
| Re-sintonizada en X, k = 2, alias de 60 dB (−6.43 MHz) | 1 / 5 → **0 / 0** | 0 / 0 → 0 / 0 | 60 / 30 → **0 / 0** | 0 / 0 |
| Ídem, alias de 70 dB | 56 / 60 → **0 / 0** | 32 / 53 → **0 / 0** | 58 / 60 → **0 / 0** | 0 / 0 |
| Ídem, alias de 70 dB + UL de 25 dB | 18 / 60 → **0 / 0** | 0 / 48 → 0 / 0 | 57 / 60 → **0 / 0** | 0 / 0 |
| k = 4, alias de 60 dB (+5.57 MHz): **excluido** | 2 / 5 → 0 / 0 | 0 / 0 → 0 / 0 | 60 / 3 → 0 / 0 (sin exclusión: 9 / 0) | excluido |
| k = 4, alias de 70 dB: excluido | 33 / 60 → 0 / 0 | 4 / 51 → 0 / 0 | 59 / 60 → 0 / 0 | excluido |
| k = 5, alias de 60 dB (−6.86 MHz) | 1 / 4 → 0 / 0 | 0 / 0 → 0 / 0 | 60 / 11 → 10 / 0 | 0 / 0 |
| k = 5, alias de 70 dB | 55 / 60 → **0 / 0** | 27 / 54 → 0 / 0 | 60 / 60 → **0 / 0** | 0 / 0 |
| k = 8, alias de 60 dB (−7.30 MHz) | 2 / 3 → 0 / 0 | 0 / 0 → 0 / 0 | 60 / 7 → 13 / 0 | 0 / 6 |
| k = 8, alias de 70 dB | 57 / 60 → **0 / 0** | 19 / 51 → 0 / 0 | 60 / 60 → **0 / 0** | 0 / 0 |
| k = 11, alias de 70 dB (−7.73 MHz) | 54 / 60 → **0 / 0** | 12 / 53 → 0 / 0 | 60 / 60 → **0 / 0** | 0 / 1 |
| VS2 con A a +21 MHz, alias de 60 dB (+2.57 MHz; X a −3): **excluido** | 20 / 29 → 0 / 0 | 0 / 0 → 0 / 0 | 47 / 9 → 0 / 0 (sin exclusión: 3 / 0) | excluido |
| Ídem, alias de 70 dB: excluido | 11 / 39 → 0 / 0 | 5 / 20 → 0 / 0 | 18 / 28 → 0 / 0 | excluido |
| Ídem, alias de 70 dB + UL de 25 dB: excluido | 24 / 42 → 0 / 0 | 7 / 27 → 0 / 0 | 29 / 5 → 0 / 0 | excluido |
| VS2 con A parcial en +9 MHz (fracción 0.43; tapa +9.0 y la parte plegada en −9.43), fuga de 60 dB | 11 / 26 → **0 / 0** | 0 / 2 → 0 / 0 | 45 / 7 → **0 / 0** | 3 / 2 |
| Ídem, fuga de 70 dB + UL de 25 dB | 29 / 44 → **0 / 0** | 6 / 20 → 0 / 0 | 32 / 6 → **0 / 0** | 0 / 0 |
| VS1, UL de 25 dB en A | 8 / 58 → **0 / 0** | 0 / 6 → 0 / 0 | 12 / 1 → 0 / 0 | 0 / 0 (A no libre) |
| VS1, ISDB-Tb de 30 dB en A + UL de 25 dB (el detector no marca) | 33 / 60 → **0 / 0** | 1 / 13 → 0 / 0 | 37 / 0 → 0 / 0 | 0 / 0 (A no libre) |
| VS2, fuga de 60 dB + UL de 25 dB en A (+3) | 32 / 9 → 0 / 0 | 2 / 0 → 0 / 0 | 56 / 1 → 0 / 0 | 0 / 0 (marcada) |
| VS2, fuga de 70 dB en A | 10 / 42 → 0 / 0 | 1 / 12 → 0 / 0 | 19 / 33 → 0 / 0 | 0 / 0 |
| **Referencias sin emisión propia fuerte:** VS1 | 1 / 1 → 0 / 1 | 0 / 0 | 8 / 34 → 6 / 33 | 60 / 60 |
| VS2 | 8 / 20 → 3 / 3 | 0 / 0 | 45 / 17 → 55 / 18 | 60 / 60 |
| Re-sintonizada, k = 2, alias de 30 dB | 0 / 0 | 0 / 0 | 54 / 1 → 60 / 1 | 60 / 60 |

- **Con R12-1 y (b), un X con ISDB-Tb de −8 o −6 dB sale libre en 0/60 en todos los escenarios con emisión propia**, con los dos modelos. Con la regla de la v11 (solo A directo) los casos de alias daban lo mismo que el crudo: 56/60 y 60/60 con k = 2 y 70 dB, 55/60 y 60/60 con k = 5, 54/60 y 60/60 con k = 11.
- **NTSC de −8 dB:** con emisión propia, 0-13/60 con `modelos_v3` y 0/60 con el ensamble. Es menos que la referencia sin emisión del mismo modelo (6-60/60 según la geometría): el límite es la Pd de `modelos_v3` con NTSC débil, no la regla (pedido a IA, §12.3).
- **La exclusión hace falta:** con k = 4 y con A a +21 MHz, tapar sin excluir deja a X libre con NTSC −8 dB en 9/60 y 3/60 (`modelos_v3`), porque la zona tapada se come el borde de su ventana.
- **Costo:** con un alias de 60-70 dB tapado a 6.4-7.7 MHz de X, X sin primario sigue libre solo en 0-6/60 (el derrame fuera de ±3.2 MHz lo hace ver ocupado). Esos canales esperan a MT-09, a la captura con el TX deshabilitado o a un salto. A los 30 dB del escenario de referencia no hay costo (60/60).

**Detector (sobre la captura de RX2 a 18.432 MSPS).** Usa la periodicidad del OFDM propio: el CP (128 muestras) repite el final del símbolo 512 muestras después, con período de símbolo de 640 muestras a 6.144 MSPS. El piso, un primario ISDB-Tb (CP de 1024 sobre FFT de 8192 a 8.127 MSPS, en todos los modos y GI), un NTSC, un LTE, una TV adyacente o la fuga no tienen esa estructura.

1. z(t) = captura·e^{−j2πΔt}, con Δ = f_activo − f_LO_RX.
2. FIR paso bajo de 301 coeficientes con corte en 2.9 MHz (`firwin(301, 2.9e6, fs=18.432e6)`) y diezmado ×3, a 6.144 MSPS: y[n].
3. **(v11) Se resta la media móvil de NDC = 16 muestras** (2.6 µs). Saca la fuga del TX, que con el corrimiento por Δ cae en DC.
4. p[n] = y[n]·y*[n+512].
5. **(v11) e[n] = (|y[n]|² + |y[n+512]|²)/2.**
6. Se pliegan p y e con período 640: P[m] = Σ_k p[m + 640k] y E[m] = Σ_k e[m + 640k]. Se suman 128 muestras circulares: S[m] = Σ_{i=0..127} P[(m+i) mod 640] y Es[m] igual con E.
7. **M = max_m |S[m] − media(S)| / media(Es)**. La captura queda **marcada si M > ETA = 0.30**.

No usa piso calibrado ni bloques, y no depende de la potencia absoluta.

**(v12, R12-4; reemplaza la colocación de la v11) Colocación de la captura respecto del TX propio y del UL remoto.**

- **Márgenes:** la captura empieza **≥ 100 µs después** del último símbolo propio y del último UL esperado, y termina **≥ 100 µs antes** del siguiente, medido en timestamps de RX y TX. Cuando el silencio sobra, la captura se centra: VS1 FD, (5.418 − 4.17)/2 = **624 µs** por lado; VS1 HD, 4.377 ms de silencio, **103.3 µs** por lado; VS2 con d = 2, 3 capturas de 1 ms con T_retune de 1 ms en 8.68 ms.
- **Presupuesto de error** contra el que se dimensionan los 100 µs: los timestamps de TX y RX salen del mismo reloj del AD9361 y se cuentan en muestras (54 ns a 18.432 MSPS); la latencia del camino TX es fija y se calibra en MT-09; la llegada del UL remoto se corre por la propagación (≤ 13.3 µs a 4 km, ~0 en el banco) y por el error de sincronismo del Cliente, que tiene que quedar dentro del CP (≤ 20.8 µs) para que el UL decodifique. **Peor error ≈ 35 µs**, contra 100 µs de margen. La holgura de la VS1 HD (7 µs de silencio sin usar con 100 µs de cada lado) no es error de colocación: son muestras exactas.
- **El DL propio siempre marca (regla (c)).** Con el detector solo, un DL propio de 50 dB que entra hasta 108 µs en la captura no marca (0/200), y A se lee ≥ 0.65 en 60/60: una evacuación espuria (verificador, escenarios `vs1_dl1000` y `vs1_dl2000`). La regla (c) lo marca por timestamps antes de la CNN, así que esa VS1 va a la extensión de R8-4 en lugar de a D1. Para que un DL propio entre sin marca haría falta un error de la latencia del camino TX > 100 µs, que MT-09 descarta. Se retira la frase de la v11 sobre "un error de colocación de hasta ~200 µs".

**Validez en Δ (R10-2, sin cambios).** A 18.432 MSPS, correr la captura por Δ o por Δ_a = ((Δ + 9.216) mod 18.432) − 9.216 MHz da las mismas muestras. El detector aplica a todo Δ, y no existe la categoría "sin verificación de UL".

**Desempeño (v12, cifras del verificador)** [`verif12/det/logs/pfa.txt`, `ady_2000.txt`, `pd.txt`, `uldl.txt`; mis corridas de la v11 en `ESQ/det12/logs/`]:

- **Falsas alarmas, como tasa** (cota superior Clopper-Pearson al 95 %, una cola):

  | Geometría y entorno | Marcadas / capturas | Tasa | Cota 95 % |
  |---|---|---|---|
  | VS1, toda la grilla (incluida TV adyacente) | 0 / 17 600 | 0 | 1.7·10⁻⁴ |
  | VS2 sin TV adyacente | 0 / 70 000 | 0 | 4.3·10⁻⁵ |
  | VS2 con TV adyacente de 30-60 dB con multitrayecto (Δ = ±3, −15, +21) | 5 / 18 000 (3/12 000 en `ady_2000.txt`) | 2.8·10⁻⁴ | 5.8·10⁻⁴ |
  | Total | 5 / 105 600 | 4.7·10⁻⁵ | 1.0·10⁻⁴ |

  Una falsa alarma cuesta eficiencia, no seguridad: en la VS2 se pierde esa VS2, y en la VS1 se pasa a la extensión de R8-4. La señal del grillado: ISDB-Tb (modo 3 con los cuatro GI de −8 a +50 dB, modos 1 y 2 a 30 dB, en todos los canales de la captura); NTSC de −8 a +60 dB; LTE de 5 y 10 MHz; TV adyacente de 30 a 60 dB; piso +1 a +3 dB; fuga de 45 a 70 dB (0.5°) y de 60 dB (2°); imagen IQ.
- **Detección:**

  | UL en A | VS1 | VS2 |
  |---|---|---|
  | 25, 10, 5 dB | 200/200 | 200/200 |
  | 0 dB | 200/200 | **180-187/200** (la v11 decía 200/200) |
  | −3 dB | 0/200 | 0/200 (0-2/200 en mis corridas) |
  | 25 dB + TV adyacente de 60 dB | 187-200/200 | 187-200/200 |
  | 25 dB + fuga de 60 dB | 200/200 | 200/200 |
  | 25 dB + fuga de 70 dB | 175/200 | **0/200** |
  | 10 dB + fuga de 60 o 70 dB | 0/200 | 0/200 |
  | 25 dB + ISDB-Tb o NTSC de 30 dB en A | 0/200 | 0/200 |
  | Otro par TVWS con la misma numerología en A, 0 y 10 dB | 199-200/200 (bloqueo: conservador) | 199-200/200 |

  Las fallas (fuga de 70 dB, primario en A, UL ≤ 0 dB) quedan cubiertas por (a) y (b), no por la Pd. Un UL no detectado en una VS1 hace que A se lea no libre: cuesta una confirmación o una evacuación espuria (R12-3).
- **(v11) Riesgo a medir:** en 4a-4 RX2 queda en la antena de sensado (`brief_pruebas_banco_cableado_fullduplex.md`) y el UL que le llega por acoplamiento no está medido. Puede estar cerca de 0 dB, donde la Pd en VS2 es 90-94 %. MT-12 mide el nivel del UL remoto en RX2 del Gateway en 4a-4 (§14). Como (a) y (b) no dependen de la Pd, el riesgo es de eficiencia.
- [S] El filtro analógico del AD9361 no está modelado. MT-09 mide la banda útil y el alias (§14).

**Qué hace el Gateway con una captura marcada:** en la VS1 FD, R8-4 (extensión y, si sigue, HD), y la captura entra a la CNN bloqueada por (b); A no se juzga con ella. En la VS1 HD después de una extensión sin éxito, D1 (R12-2). En la VS2, entra bloqueada por (b) y no se reintenta en esa VS2.
